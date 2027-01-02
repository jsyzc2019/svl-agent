"""Generate and filter SFT reasoning with a local Qwen3 reader."""

import argparse
import json
import re
from collections import Counter
from itertools import islice
from pathlib import Path

from data.corpus.prepare import rows, write
from .prompts import (
    split_documents,
    ANSWER_PROMPT,
    MAX_TRAINING_TOKENS,
    SYSTEM_PROMPT,
    build_document_block,
    training_sequence_length,
)

VERDICT = """Question: {question}
Ground truth answer: {answer}
Model answer: {generated_answer}

Does the model answer correctly answer the question, matching the ground truth? Answer with <verdict>YES</verdict> or <verdict>NO</verdict> only."""


def prepare(row, tokenizer):
    item = dict(row)
    if "paragraphs" in row:
        docs = row["paragraphs"]
        if isinstance(docs, str) and docs.lstrip().startswith("{"):
            docs = json.loads(docs)
        if isinstance(docs, dict):
            docs = " <|doc_separator|> ".join(docs.values())
        item["paragraphs"] = docs
        q = row["question"]
    else:
        docs, q = row["pos_doc"], row["query"]
    block, *_ = build_document_block(tokenizer, docs, row.get("neg_docs", ""))
    if not block or not q.strip() or not str(row["answer"]).strip():
        raise ValueError("Missing positive document, question or reference answer")
    return item, q, ANSWER_PROMPT.format(documents=block, question=q)


def generate(records, tok, chat, stats, batch_size):
    stream = iter(records)
    while batch := list(islice(stream, batch_size)):
        inputs = [prepare(row, tok) for row in batch]
        answers = chat([prompt for _, _, prompt in inputs], True)
        candidates, checks = [], []
        for (row, q, _), text in zip(inputs, answers, strict=True):
            reasoning, sep, answer = text.partition("</think>")
            think, answer = reasoning.strip().removeprefix("<think>").strip(), answer.strip()
            if not sep or not think or not answer:
                stats["incomplete"] += 1
            elif training_sequence_length(tok, q, think, answer) > MAX_TRAINING_TOKENS:
                stats["too_long"] += 1
            else:
                candidates.append(dict(row, think=think, generated_answer=answer))
                checks.append(VERDICT.format(question=q, answer=row["answer"], generated_answer=answer))
        if checks:
            for row, verdict in zip(candidates, chat(checks, False), strict=True):
                match = re.search(r"<verdict>(YES|NO)</verdict>", verdict, re.I)
                if match and match[1].upper() == "YES":
                    stats["accepted"] += 1
                    yield row
                else:
                    stats["rejected"] += 1


def generate_main(argv):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--batch-size", type=int, default=64)
    p.add_argument("--revision", default="1cfa9a7208912126459214e8b04321603b3df60c")
    args = p.parse_args(argv)
    if not args.input.is_file() or args.out.exists() or args.batch_size < 1:
        p.error("Use a JSONL input, a fresh output path and a positive batch size")
    from vllm import LLM, SamplingParams

    engine = LLM("Qwen/Qwen3-4B", revision=args.revision, dtype="bfloat16")
    tok = engine.get_tokenizer()

    def chat(prompts, thinking):
        chats = [[dict(role="system", content=SYSTEM_PROMPT), dict(role="user", content=q)] for q in prompts]
        texts = [
            tok.apply_chat_template(c, tokenize=False, add_generation_prompt=True, enable_thinking=thinking)
            for c in chats
        ]
        sp = SamplingParams(max_tokens=1024 if thinking else 16, temperature=0.6 if thinking else 0)
        return [o.outputs[0].text for o in engine.generate(texts, sp, use_tqdm=False)]

    stats = Counter()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x") as f:
        for record in generate(rows(args.input), tok, chat, stats, args.batch_size):
            print(json.dumps(record, ensure_ascii=False), file=f)
    print(json.dumps(dict(revision=args.revision, counts=stats)))


def index_documents(records):
    docs, ids, questions = [], {}, []
    for i, row in enumerate(records):
        positives = []
        for text in split_documents(row["paragraphs"]):
            key = " ".join(text.split()).casefold()
            if key not in ids:
                ids[key] = len(docs)
                docs.append(text)
            elif len(text) > len(docs[ids[key]]):
                docs[ids[key]] = text
            positives.append(ids[key])
        if not positives:
            raise ValueError(f"Missing documents on row {i}")
        questions.append(dict(row_id=i, question=row["question"], pos_doc_ids=list(dict.fromkeys(positives))))
    return docs, questions


def negatives(ranked, positives, count):
    blocked = set(positives)
    ids = list(dict.fromkeys(int(i) for i in ranked if i not in blocked))[:count]
    if len(ids) != count:
        raise ValueError("Too few negatives after excluding the full supporting set")
    return ids


def mine(docs, questions, weights, count, batch):
    import jax
    import jax.numpy as jnp
    import numpy as np
    from jax.sharding import PartitionSpec as P

    from retrieval_layer.network.qwen3 import load

    if jax.process_count() != 1 or batch % jax.device_count():
        raise ValueError("Use one host and a batch divisible by the device count")
    model = load(model_id="Qwen/Qwen3-Embedding-0.6B", hf_ckpt_dir=str(weights), tp_devices=1)
    tok = model.tokenizer
    tok.padding_side = "left"
    if tok.pad_token_id is None:
        tok.pad_token_id = tok.eos_token_id

    @jax.jit
    def encode(ids, mask, params):
        h = model.forward(ids, params, pad_mask=mask, return_hidden=True)[:, -1].astype(jnp.float32)
        return (h / (jnp.linalg.norm(h, axis=-1, keepdims=True) + 1e-12)).astype(jnp.bfloat16)

    def embed(texts, length):
        padded = texts + [texts[-1]] * (batch - len(texts))
        x = tok(padded, padding="max_length", truncation=True, max_length=length, return_tensors="np")
        return encode(
            jax.device_put(x["input_ids"].astype(np.int32), P("data", None)),
            jax.device_put(x["attention_mask"].astype(bool), P("data", None)),
            model.weights,
        )

    vectors = [np.asarray(embed(docs[i : i + batch], 512)) for i in range(0, len(docs), batch)]
    db = jax.device_put(np.concatenate(vectors)[: len(docs)], P())
    del vectors

    @jax.jit
    def search(q, bank):
        return jax.lax.approx_max_k(q @ bank.T, k=min(count + 20, len(docs)))[1]

    for i in range(0, len(questions), batch):
        part = questions[i : i + batch]
        prompts = [
            "Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery:"
            + r["question"]
            for r in part
        ]
        ranks = np.asarray(search(embed(prompts, 128), db))
        for row, rank in zip(part, ranks[: len(part)], strict=True):
            yield dict(row, neg_doc_ids=negatives(rank, row["pos_doc_ids"], count))


def mine_main(argv):
    p = argparse.ArgumentParser(description="Mine hard negatives for multi-hop questions with JAX.")
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--weights", type=Path, required=True)
    p.add_argument("--count", type=int, default=200)
    p.add_argument("--batch", type=int, default=512)
    a = p.parse_args(argv)
    docs, questions = index_documents(rows(a.input))
    if not questions or not 0 < a.count < len(docs) or a.batch < 1:
        p.error("Check corpus, negative count and batch size")
    a.out.mkdir(parents=True, exist_ok=False)
    write(a.out / "docs.jsonl", (dict(id=i, text=t) for i, t in enumerate(docs)))
    write(a.out / "qa.jsonl", mine(docs, questions, a.weights, a.count, a.batch))
