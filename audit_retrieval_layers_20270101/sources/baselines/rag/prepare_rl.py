"""Build fixed RAG@20 prompts for the same 300 round-robin steps as ReLay."""

import argparse
import hashlib
import json
from pathlib import Path

from data.corpus.cohorts import DATASETS

from .reader import Embedder, build_rag_prompt, chat_prompt, chunks


def prepare(inputs, root):
    import torch
    from transformers import AutoTokenizer

    from data.corpus.prepare import (
        cohort_questions,
        draw_questions,
        normalized_question,
        question_order,
    )
    from utils.artifacts.hub import load_rl_split, resolve_cohorts

    excluded = cohort_questions(inputs / "cohorts" if inputs else resolve_cohorts())
    pools = {}
    for ds in DATASETS:
        qa = [q for q in load_rl_split(ds, "qa", namespace=inputs) if q["question"] and q["answer"]]
        pools[ds] = [q for q in qa[8:] if normalized_question(q["question"]) not in excluded]
        if not pools[ds]:
            raise ValueError(f"Empty training pool for {ds}")
    order = question_order(pools, 0)
    cursor = dict.fromkeys(DATASETS, 0)
    steps = [draw_questions(i, pools, order, cursor, 32) for i in range(1, 301)]
    out = root / "prompts"
    out.mkdir(exist_ok=False)
    tok = AutoTokenizer.from_pretrained(root / "export_100000")
    emb = Embedder()
    manifest = {}
    for ds in DATASETS:
        docs = load_rl_split(ds, "docs", namespace=inputs)
        texts, ids = chunks(docs, tok)
        matrix = torch.tensor(emb(texts, 256), device="cuda")
        for step, (name, batch) in enumerate(steps, 1):
            if name != ds:
                continue
            queries = emb([q["question"] for q in batch], 128, bs=32)
            ranks = torch.topk(torch.tensor(queries, device="cuda") @ matrix.T, 20, dim=1).indices.tolist()
            questions = []
            for q, idx in zip(batch, ranks, strict=True):
                prompt = chat_prompt(tok, build_rag_prompt(q["question"], [texts[i] for i in idx]))
                tokens = tok.encode(prompt, add_special_tokens=False)
                if len(tokens) + 1024 > 12288:
                    raise ValueError("RAG prompt exceeds model context")
                questions.append(
                    dict(
                        question=q["question"],
                        answer=q["answer"],
                        prompt_ids=tokens,
                        chunk_indices=idx,
                        doc_ids=[ids[i] for i in idx],
                    )
                )
            path = out / f"input_{step:03d}.json"
            path.write_text(json.dumps(dict(dataset=name, questions=questions)))
            manifest[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        del matrix
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--inputs", type=Path, help="Override published training splits and cohorts with local data"
    )
    p.add_argument("--root", required=True, type=Path)
    a = p.parse_args()
    prepare(a.inputs, a.root)
