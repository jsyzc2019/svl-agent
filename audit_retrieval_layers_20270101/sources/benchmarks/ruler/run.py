"""RULER from the ReLay evaluation release or official NVIDIA JSONL.

The released plans use isolated needles. Local JSONL uses overlapping chunks.
Context is split using the task's template delimiters, never gold answers.
"""

import argparse
import importlib.util
import json
import os
import re
import time
from pathlib import Path

from utils.artifacts.hub import REVISIONS, RL300, RULER, resolve_export
from .release import LENGTHS, TASKS, plan_file, release_inputs


def load_rows(path, example=None):
    # Large-context datasets can contain several GiB per line. Keep one example
    # resident at a time instead of copying the entire JSONL into memory.
    path = Path(path)
    offsets_path = path.with_suffix(".offsets.json")
    if example is not None and offsets_path.exists():
        index = json.loads(offsets_path.read_text())
        stat = path.stat()
        assert index["size"] == stat.st_size and index["mtime_ns"] == stat.st_mtime_ns, "Stale JSONL offsets"
        if not 0 <= example < len(index["offsets"]):
            raise IndexError(f"Example {example} is absent from {path}")
        with path.open("rb") as handle:
            handle.seek(index["offsets"][example])
            yield json.loads(handle.readline())
        return
    with Path(path).open() as f:
        for index, line in enumerate(f):
            if example is not None and index != example:
                continue
            yield json.loads(line)
            if example is not None:
                return
    if example is not None:
        raise IndexError(f"Example {example} is absent from {path}")


def encode(a):
    import numpy as np
    import torch
    from transformers import AutoTokenizer

    from inference.serving.bank_builder import TrainedBankEncoder

    torch.set_num_threads(8)
    tok = AutoTokenizer.from_pretrained(str(Path(a.export) / "model"))
    enc = TrainedBankEncoder(a.export, docs_per_batch=64, compile=True)
    rows = [(a.example, None)] if a.task else enumerate(load_rows(a.data))
    for i, row in rows:
        if a.example is not None and i != a.example:
            continue
        out = Path(a.out) / f"example_{i}"
        if out.with_suffix(".pt").exists() and out.with_suffix(".json").exists():
            continue
        if a.task:
            chunks, valid, metadata = release_inputs(a.data, a.task, a.length, i, tok.pad_token_id)
        else:
            prefix, sep, rest = row["input"].partition("\n")
            context, sep2, question = rest.rpartition("\nWhat ")
            assert sep and sep2 and context and question
            question = "What " + question
            assert prefix + "\n" + context + "\n" + question == row["input"]
            ids = np.asarray(tok(context, add_special_tokens=False)["input_ids"], dtype=np.int32)
            starts = np.arange(0, len(ids), 196)
            ix = starts[:, None] + np.arange(256)[None, :]
            valid = ix < len(ids)
            chunks = np.where(valid, ids[np.minimum(ix, len(ids) - 1)], tok.pad_token_id or 0)
            metadata = dict(
                context_tokens=len(ids),
                official_length=row["length"],
                answer_token_position=row["token_position_answer"],
                depth_fraction=row["token_position_answer"] / (row["length"] - 128),
                reader_user=prefix + "\n" + question + row["answer_prefix"],
                references=row["outputs"],
            )
        t0 = time.perf_counter()
        keys, values = enc.encode_docs(chunks, valid)
        encode_s = time.perf_counter() - t0
        torch.save(dict(keys=keys, values=values), out.with_suffix(".pt"))
        meta = dict(
            example=i,
            **metadata,
            bank_slots=len(keys),
            encoder_timings=enc.timings,
            encode_wall_s=encode_s,
        )
        out.with_suffix(".json").write_text(json.dumps(meta, indent=2))
        print("ENCODED", i, "slots", len(keys), "seconds", round(encode_s, 2), flush=True)
        del keys, values
    enc.close()


def predict(a):
    os.environ.update(
        RELAY_BACKEND="cagra",
        RELAY_CAGRA_PROFILE="selected" if not a.bank_bf16 else "multihop",
        RELAY_CAGRA_DIRECT_INT8="0" if a.bank_bf16 else "1",
    )
    from benchmarks.common.protocol import GEN
    from inference.serving.runtime import RelayVLLM

    assert not (a.cached and a.bank_bf16), "BF16 control requires a freshly encoded BF16 bank"
    out = Path(a.out) / f"example_{a.example}"
    meta = json.loads(out.with_suffix(".json").read_text())
    eng = RelayVLLM(
        Path(a.export) / "model",
        capacity=meta["bank_slots"],
        retrieval="cagra",
        bank_path=Path(str(out) + ".recipe.json") if getattr(a, "cached", False) else out.with_suffix(".pt"),
        bank_int8=not a.bank_bf16,
        max_model_len=8192,
        kv_cache_gib=a.kv_cache_gib,
        cagra_itopk=2048,
        cagra_candidates=256,
        max_num_batched_tokens=128,
        tensor_parallel_size=a.tp,
        enforce_eager=bool(a.diagnostic_temperatures),
    )
    assert eng.trained_weights_loaded
    assert len(eng.blocks_by_rank) == a.tp
    assert all(b["trained"] and b["cagra_dataset_bytes"] > 0 for rank in eng.blocks_by_rank for b in rank)
    assert sum(b["bank_slots"] for rank in eng.blocks_by_rank for b in rank) == meta["bank_slots"]
    eng.generate(eng.chat_prompt_ids("Hello."), max_new_tokens=8, temperature=0.6, seed=1)
    prompt = eng.chat_prompt_ids(meta["reader_user"], enable_thinking=True)
    temperatures = a.diagnostic_temperatures or [float(os.environ.get("RELAY_RETRIEVAL_TEMPERATURE", "1.0"))]
    for retrieval_temperature in temperatures:
        if a.diagnostic_temperatures:
            assert retrieval_temperature > 0

            # Eager only: captured CUDA graphs would retain the previous scalar.
            def update(w):
                for b in w.get_model().retrieval_blocks():
                    b.cagra.softmax_temperature = retrieval_temperature
                return [b.cagra.softmax_temperature for b in w.get_model().retrieval_blocks()]

            current = eng.llm.collective_rpc(update)
            assert all(v == retrieval_temperature for rank in current for v in rank)
            for rank in eng.blocks_by_rank:
                for b in rank:
                    b["retrieval_temperature"] = retrieval_temperature
        gen = eng.generate(
            prompt,
            max_new_tokens=GEN["max_tokens"],
            temperature=GEN["temperature"],
            top_p=GEN["top_p"],
            top_k=GEN["top_k"],
            seed=42 + a.example,
        )
        save_prediction(a, meta, eng, gen, retrieval_temperature, out)


def save_prediction(a, meta, eng, gen, retrieval_temperature, out, extra=None):
    from benchmarks.common.protocol import GEN

    text = gen["text"]
    if "</think>" in text:
        answer = text.split("</think>", 1)[1].strip()
    elif gen["timing"]["finish_reason"] == "length":
        answer = ""
    else:
        answer = text.strip()
    answer = re.sub(r"[\x00-\x1f]", "\n", answer).strip()
    # NVIDIA evaluate.py scores the entire prediction after whitespace /
    # control-character normalization; reasoning is not removed there.
    prediction = re.sub(r"[\x00-\x1f]", "\n", text.strip()).strip()
    if a.ruler:
        spec = importlib.util.spec_from_file_location(
            "official_ruler_metrics", Path(a.ruler) / "scripts/eval/synthetic/constants.py"
        )
        metrics = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(metrics)

        def score_response(response):
            return metrics.string_match_all([response], [meta["references"]])
    else:
        # Released SA1–SA3 questions have exactly one reference each.
        (reference,) = meta["references"]

        def score_response(response):
            return 100.0 * (reference.lower() in response.lower())

    score = score_response(prediction)
    final_answer_score = score_response(answer)
    result = dict(
        **meta,
        checkpoint=a.export,
        generation_settings=dict(GEN, thinking=True, seed=42 + a.example),
        storage="BF16 bank control"
        if a.bank_bf16
        else "INT8 bank; " + os.environ.get("RELAY_CAGRA_DATASET_DTYPE", "int8").upper() + " CAGRA dataset",
        tp=a.tp,
        blocks_by_rank=eng.blocks_by_rank,
        engine_start_s=eng.start_s,
        generation=gen,
        scored_answer=answer,
        score_percent=score,
        scored_prediction=prediction,
        final_answer_score_percent=final_answer_score,
        scoring_protocol="nvidia_full_response_v1",
        raw_response_score_percent=score_response(text),
    )
    result["index_settings"] = dict(
        dataset_dtype=os.environ.get("RELAY_CAGRA_DATASET_DTYPE", "int8" if not a.bank_bf16 else "fp16"),
        norm_dims=int(os.environ.get("RELAY_CAGRA_NORM_DIMS", "1")),
    )
    result["search_backend"] = os.environ.get("RELAY_SEARCH", "cagra")
    if result["search_backend"] == "dense_exact":
        result["index_settings"] = dict(dataset_dtype="bf16_exact", norm_dims=0)
        result["storage"] = "INT8 bank; BF16 dense search-key copy; no CAGRA index"
    result["adjusted_score_percent"] = (
        0.0
        if gen["timing"]["finish_reason"] == "length" or len(gen["token_ids"]) >= GEN["max_tokens"]
        else score
    )
    result["retrieval_temperature"] = retrieval_temperature
    result["kv_cache_gib_per_rank"] = a.kv_cache_gib
    result["enforce_eager"] = bool(a.diagnostic_temperatures)
    if extra:
        result.update(extra)
    suffix = f".t{retrieval_temperature:g}.eager.result.json" if a.diagnostic_temperatures else ".result.json"
    result_path = Path(str(out) + suffix)
    temporary = result_path.with_suffix(result_path.suffix + ".tmp")
    temporary.write_text(json.dumps(result, indent=2))
    temporary.replace(result_path)
    print(
        "RESULT",
        a.example,
        "official_score",
        score,
        "final_answer_score",
        final_answer_score,
        "answer",
        repr(answer),
        "gold",
        meta["references"],
        flush=True,
    )
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["encode", "predict"])
    p.add_argument("--export", default=RL300, help=f"Local export directory (default {RL300})")
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--data", help="Override with local NVIDIA RULER JSONL")
    source.add_argument("--task", choices=TASKS, help="Fetch an evaluation plan from Hugging Face")
    p.add_argument("--length", choices=LENGTHS, type=int, help="Released context budget in tokens")
    p.add_argument("--out", required=True)
    p.add_argument("--ruler", help="NVIDIA/RULER checkout for local JSONL and official scoring")
    p.add_argument("--example", type=int)
    p.add_argument("--tp", "--tensor-parallel-size", type=int, default=1)
    p.add_argument(
        "--kv-cache-gib",
        type=float,
        default=2.0,
        help="Reader KV cache reservation per GPU; vLLM validates that max_model_len fits",
    )
    p.add_argument("--cached", action="store_true")
    p.add_argument(
        "--bank-bf16",
        action="store_true",
        help="Small diagnostic control only; do not use with cached INT8 recipes",
    )
    p.add_argument(
        "--diagnostic-temperatures",
        type=float,
        nargs="+",
        help="Eager-only diagnostic: reuse one CAGRA index across retrieval temperatures; separate result files",
    )
    p.add_argument("--retrieval-temperature", type=float, default=0.5)
    a = p.parse_args()
    if a.task:
        if a.length is None or a.example is None:
            p.error("A published task requires --length and --example")
        if not 0 <= a.example < (64 if a.length <= 1_000_000 else 32):
            p.error("Example is outside the published split")
        a.data = plan_file(a.task, a.length)
    elif a.length is not None or not a.ruler:
        p.error("Use --data with --ruler and omit --length for local inputs")
    if a.mode == "predict" and a.example is None:
        p.error("predict requires --example")
    from benchmarks.common.protocol import temperature
    from inference.serving.validation import export_metadata

    a.export = str(resolve_export(a.export))
    meta = export_metadata(Path(a.export), rl300=True)
    os.environ.update(
        RELAY_RETRIEVAL_TEMPERATURE=str(temperature(a.retrieval_temperature)),
        RELAY_CAGRA_NORM_DIMS="128",
        RELAY_CAGRA_DATASET_DTYPE="fp16" if a.bank_bf16 else "int8",
    )
    root = Path(a.out)
    root.mkdir(parents=True, exist_ok=True)
    stamp = root / "source.json"
    data = Path(a.data)
    identity = dict(
        overlay=meta["rl_sha256"],
        checkpoint=str(Path(a.export).resolve()),
        data=str(data.resolve()),
        size=data.stat().st_size,
        mtime=data.stat().st_mtime_ns,
    )
    if a.task:
        identity.update(task=a.task, length=a.length, release=REVISIONS[RULER])
    if stamp.exists():
        if json.loads(stamp.read_text()) != identity:
            p.error("Changed model or dataset. Choose a fresh output directory.")
    elif a.mode == "predict" or any(root.glob("example_*")):
        p.error("Run encode in a fresh directory")
    else:
        stamp.write_text(json.dumps(identity))
    (encode if a.mode == "encode" else predict)(a)
