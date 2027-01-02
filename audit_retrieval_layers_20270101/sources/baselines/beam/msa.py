"""Use a separately installed MSA checkout for one cold request per process."""

import json
import os
import sys
import time
from pathlib import Path

MSA_REPO = Path(os.environ["MSA_REPO"]).resolve()
WORK = Path(os.environ["MSA_WORK"]).resolve()
ANSWER_MARK = "The answer to the question is:"
PROMPT_MARK = "\nPlease answer the question based"
BARE = "<|im_start|>user\n{q}<|im_end|>\n<|im_start|>assistant\n"


def extract_answer(resp):
    """Text after the reference's answer marker; else the tail after <End-of-Retrieve>/'?' (JAX port fallback); else ''."""
    r = resp.replace("<|endoftext|>", "")
    if ANSWER_MARK in r:
        return r.split(ANSWER_MARK)[-1].split("<|im_end|>")[0].strip()
    if "<End-of-Retrieve>" in r:
        tail = r.split("<End-of-Retrieve>", 1)[1].split("<|im_end|>")[0]
        if "?" in tail:
            tail = tail.split("?", 1)[1]
        return tail.strip()
    return ""


def post_prompt(text):
    """Model output after the echoed prompt (benchmark.py keeps the text from the prompt marker on)."""
    t = text.replace("<|endoftext|>", "")
    return t.split(PROMPT_MARK)[1] if PROMPT_MARK in t else t


class MsaRunner:
    """One engine (one document file) answering one query at a time."""

    def __init__(self, docs, mode, prompt_style, max_new, temperature, top_p, seed, corpus_name):
        sys.path.insert(0, str(MSA_REPO))
        os.chdir(MSA_REPO)
        os.environ.setdefault(
            "MASTER_PORT", str(20000 + (os.getpid() * 7) % 30000)
        )  # engines on the same node must not share NCCL's 29500
        os.environ["MSA_DIRECT"] = "1" if mode == "direct" else "0"
        os.environ["MSA_SEED"] = str(seed)
        os.environ["MSA_TOP_K"] = "20"
        from src.msa_service import GenerateConfig, MemoryConfig, ModelConfig, MSAEngine

        WORK.mkdir(parents=True, exist_ok=True)
        corpus_path = WORK / f"{corpus_name}.json"
        corpus_path.write_text(json.dumps(docs))
        mc = json.load(open(MSA_REPO / "ckpt/MSA-4B/config.json"))["msa_config"]
        self.mode, self.style, self.max_new = mode, prompt_style, max_new
        model_config = ModelConfig(
            model_path=str(MSA_REPO / "ckpt/MSA-4B"),
            doc_top_k=16,
            pooling_kernel_size=64,
            router_layer_idx=mc["router_layer_idx"],
        )
        gen = GenerateConfig(
            devices=None,
            template="QWEN3_INSTRUCT_TEMPLATE",
            max_generate_tokens=max_new,
            max_seq_len=0,
            max_query_seq_len=0,
            max_batch_size=1,
            top_p=top_p,
            temperature=temperature,
            qa_mode=True,
        )
        index_config = MemoryConfig(
            block_size=2048,
            slice_chunk_size=16384,
            pooling_kernel_size=64,
            memory_file_path=str(corpus_path),
        )
        t0 = time.time()
        self.engine = MSAEngine(gen, model_config, index_config)
        self.start_s = time.time() - t0
        self.encode_s = float(getattr(self.engine, "encode_s", float("nan")))
        self.rounds_cap = 4
        if prompt_style == "bare":
            eng = self.engine

            def bare_template(p):
                ids = eng.tokenizer(BARE.format(q=p), add_special_tokens=False)
                return (
                    ids["input_ids"],
                    ids["attention_mask"],
                    [-1] * len(ids["input_ids"]),
                )

            eng._apply_template = bare_template

    def _generate(self, prompt):
        t0 = time.perf_counter()
        texts, rec, _ = self.engine.generate([prompt], require_recall_topk=False)
        wall = time.perf_counter() - t0
        tm = (rec or {}).get("timing", [{}])[0]
        return texts[0], tm, wall

    def answer(self, question):
        prompt = question
        pre = dec = 0.0
        ntok = 0
        rounds = 0
        wall_total = 0.0
        resp = ""
        empty_context = False
        for _ in range(self.rounds_cap if self.mode == "interleave" else 1):
            text, tm, wall = self._generate(prompt)
            empty_context |= tm.get("empty_interleave_context", False)
            rounds += 1
            wall_total += wall
            pre += tm.get("prefill_s", 0.0)
            dec += tm.get("decode_s", 0.0)
            ntok += sum(tm.get("n_gen_tokens", [0]))
            resp = post_prompt(text)
            if self.mode == "direct":
                break
            # benchmark.should_regenerate: ends at <|object_ref_end|> without an answer -> another round
            if resp.endswith("<|object_ref_end|>") and ANSWER_MARK not in resp:
                prompt = "<regenerate>" + PROMPT_MARK + resp
            else:
                break
        return dict(
            msa_response=resp,
            answer=extract_answer(resp),
            prefill_s=pre,
            decode_s=dec,
            n_gen_tokens=ntok,
            end_to_end_s=wall_total,
            rounds=rounds,
            empty_interleave_context=empty_context,
        )


CHUNK_TOKENS = 256  # per_row.chunk_size of the TPU MSA tasks: each 256-token chunk of the row's context is one indexed document


def chunk_docs(text, size=CHUNK_TOKENS):
    from transformers import AutoTokenizer

    tok = AutoTokenizer.from_pretrained(str(MSA_REPO / "ckpt/MSA-4B"))
    ids = tok(text, add_special_tokens=False)["input_ids"]
    return [tok.decode(ids[i : i + size]) for i in range(0, len(ids), size)], len(ids)
