"""Encode a shared corpus once and answer held-out queries with the trained vLLM model."""

import argparse
import json
from pathlib import Path

from benchmarks.common.protocol import GEN, temperature
from data.corpus.cohorts import DATASETS, cohort, documents
from inference.serving.validation import export_metadata
from utils.artifacts.hub import HELDOUT, RL300, evaluation_file, resolve_export


def main():
    p = argparse.ArgumentParser(prog="python -m benchmarks.multihop", description=__doc__)
    model = p.add_mutually_exclusive_group()
    model.add_argument("--export", type=Path, help=f"Local export directory (default {RL300})")
    model.add_argument("--rag-reader", help="Base Qwen3-4B or a trained HF reader directory")
    p.add_argument("--k", type=int, choices=(2, 3, 5, 10, 20))
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--dataset", choices=DATASETS, help="Load the published cohort and its passage bank")
    source.add_argument("--cohort", type=Path, help="Local evaluation questions")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--tp", "--tensor-parallel-size", type=int, default=1, help="GPUs for the ReLay reader")
    p.add_argument("--sft", action="store_true")
    p.add_argument("--retrieval", choices=["exact", "cagra"], default=None)
    p.add_argument("--retrieval-temperature", type=temperature)
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--documents", type=Path)
    p.add_argument(
        "--trace",
        action="store_true",
        help="Measure gold mass in eager mode. Timings from this mode include instrumentation.",
    )
    p.add_argument(
        "--audit",
        action="store_true",
        help="Record decode queries from the first eight questions for CAGRA recall and CUDA timing",
    )
    a = p.parse_args()
    if a.tp != 1 and (a.trace or a.audit or a.rag_reader):
        p.error("Tracing, audits and the RAG baseline require --tp 1")
    if a.out.exists():
        p.error("Choose a fresh output file")
    if a.dataset:
        if a.documents is not None:
            p.error("Use --cohort to supply a custom --documents file")
        a.cohort = evaluation_file(HELDOUT, f"cohorts/{a.dataset}_heldout256.json")
        a.documents = evaluation_file(HELDOUT, f"corpora/{a.dataset}_heldout256_docs.jsonl")
    data = cohort(a.cohort)
    ds = data["dataset"]
    if a.rag_reader:
        if not a.k or a.retrieval or a.retrieval_temperature or a.audit or a.trace or a.sft:
            p.error("Use --rag-reader with --k and no ReLay options")
        from baselines.rag.reader import Reader

        reader = Reader(a.rag_reader, documents(data, a.documents))
        a.out.parent.mkdir(parents=True, exist_ok=True)
        with a.out.open("x") as f:
            for i, q in enumerate(data["queries"]):
                sample_seed = a.seed * 1_000_003 + i * 101 + a.k
                row = reader.answer(i, q, a.k, sample_seed)
                row.update(
                    dataset=ds,
                    seed=a.seed,
                    sample_seed=sample_seed,
                    retrieval="rag",
                    reader=a.rag_reader,
                    k=a.k,
                )
                print(json.dumps(row), file=f, flush=True)
        return
    if a.k or a.retrieval_temperature is None:
        p.error("ReLay needs --retrieval-temperature and does not take --k")
    a.retrieval = a.retrieval or "cagra"
    if a.audit:
        if a.retrieval != "cagra" or a.retrieval_temperature != 0.5:
            p.error("Use --retrieval cagra --retrieval-temperature 0.5 for the audit")
        a.trace = True
        sample_path = a.out.with_suffix(".queries.pt")
        audit_path = a.out.with_suffix(".audit.json")
        if sample_path.exists() or audit_path.exists():
            p.error("Use a new output stem")

    if a.sft and not a.export:
        p.error("--sft requires a local SFT --export")
    a.export = resolve_export(a.export or RL300)
    meta = export_metadata(a.export, rl300=not a.sft)
    from transformers import AutoTokenizer

    from data.corpus.chunks import chunk_docs
    from inference import RelayVLLM, TrainedBankEncoder
    from utils.runtime.text import split_thinking

    docs = documents(data, a.documents)
    tok = AutoTokenizer.from_pretrained(a.export / "model")
    ids, masks, doc_index, _ = chunk_docs(tok, docs["text"], max_chunks=4)
    enc = TrainedBankEncoder(a.export)
    try:
        k, v = enc.encode_docs(ids, masks)
    finally:
        enc.close()
    eng = RelayVLLM.from_bank(
        a.export,
        bank=(k, v),
        retrieval=a.retrieval,
        retrieval_temperature=a.retrieval_temperature,
        enforce_eager=a.trace,
        tensor_parallel_size=a.tp,
    )
    for _ in range(2):
        eng.generate(eng.chat_prompt_ids("warmup question?"), max_new_tokens=48, temperature=0.6, seed=1)
    if a.trace:
        import numpy as np

        from benchmarks.multihop.trace import DecodeTrace, get_block

        if "id" not in docs.column_names:
            p.error("Tracing requires integer document IDs")
        mapping = np.repeat(np.asarray(docs["id"], np.int64)[doc_index], masks.sum(axis=1))
        trace = DecodeTrace(get_block(eng), mapping)
        if a.audit and len(data["queries"]) < 8:
            p.error("Audit requires eight questions")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("x") as f:
        for i, q in enumerate(data["queries"]):
            prompt = eng.chat_prompt_ids(q["question"])
            if a.trace:
                trace.begin(len(prompt), q["gold_doc_ids"], a.audit and i < 8)
            g = eng.generate(
                prompt,
                max_new_tokens=GEN["max_tokens"],
                temperature=0.6,
                top_p=0.95,
                top_k=20,
                seed=a.seed * 1_000_003 + i * 101,
            )
            answer = split_thinking(g["text"])[1]
            print(
                json.dumps(
                    dict(
                        dataset=ds,
                        question=q["question"],
                        ground_truth=q["ground_truth"],
                        generated=answer,
                        raw=g["text"],
                        timing=None if a.trace else g["timing"],
                        attn_mass_gold=trace.finish(len(g["token_ids"])) if a.trace else None,
                        eager_trace=a.trace,
                        seed=a.seed,
                        sample_seed=a.seed * 1_000_003 + i * 101,
                        retrieval=a.retrieval,
                        retrieval_temperature=a.retrieval_temperature,
                        rl_step=meta.get("rl_step"),
                        encoder=meta["embed_model_id"],
                        rl_sha256=meta.get("rl_sha256"),
                        slots=len(k),
                    )
                ),
                file=f,
                flush=True,
            )

    if a.audit:
        from benchmarks.multihop.trace import audit

        trace.save(sample_path, a.seed)
        report = audit(trace.block, k, v, sample_path)
        report.update(dataset=ds, rl_sha256=meta.get("rl_sha256"), seed=a.seed)
        with audit_path.open("x") as out:
            json.dump(report, out, indent=2)


if __name__ == "__main__":
    main()
