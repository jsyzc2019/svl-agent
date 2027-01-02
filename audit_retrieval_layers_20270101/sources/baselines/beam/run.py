"""Adapters for matched BEAM questions. Each process handles a single cold request."""

import math
import os
import time

from benchmarks.beam.run import MODELS, SAMPLING, TP, atomic_write, load_conversation
from utils.runtime.text import split_thinking


def run(args):
    data = load_conversation(args.stage, args.conversation)
    if not 0 <= args.question < len(data["qa"]):
        raise ValueError("Invalid question index")
    question = data["qa"][args.question]
    seed = args.seed * 100003 + question["idx"]
    output = args.output.resolve()
    row = dict(
        question=question["question"],
        ground_truth=question["ground_truth"],
        seed=args.seed,
        qi=question["idx"],
        conversation_id=args.conversation,
    )
    meta = dict(
        arm=args.arm,
        split=data["split"],
        dataset_revision=data["dataset_revision"],
        context_sha256=data["context_sha256"],
        sampling=SAMPLING,
        timing_source="adapter_wall_clock",
        cold_conversation=True,
    )
    if args.arm.startswith("msa_"):
        from .msa import MsaRunner, chunk_docs

        start = time.perf_counter()
        docs, _ = chunk_docs(data["context"])
        runner = MsaRunner(docs, args.arm[4:], "reference", 4096, 0.6, 0.95, seed, f"beam_{os.getpid()}")
        result = runner.answer(question["question"])
        row.update(result, generated_answer=result["answer"], online_total_s=time.perf_counter() - start)
        # Includes initialization. Keep separate from the warmed-worker paper timings.
        meta["includes_engine_startup"] = True
        atomic_write(output, dict(meta=meta, rows=[row]))
        return

    import torch
    import torch.distributed as dist

    from .snapkv import Qwen3Engine, has_repetition

    if int(os.getenv("WORLD_SIZE", "0")) != TP:
        raise ValueError("SnapKV requires torchrun with four processes")
    rank = int(os.environ["LOCAL_RANK"])
    torch.cuda.set_device(rank)
    dist.init_process_group("nccl")
    model, rev = MODELS["qwen3_4b"]
    factor = max(6, math.ceil((data["tokens_qwen3"] + 5120) / 32768))
    engine = Qwen3Engine(
        model,
        revision=rev,
        device=f"cuda:{rank}",
        tensor_parallel_size=TP,
        yarn_factor=factor,
        temperature=0.6,
        top_p=0.95,
        top_k=20,
    )
    try:
        with torch.inference_mode():
            row.update(snapkv_answer(engine, data["context"], question["question"], seed, has_repetition))
        if dist.get_rank() == 0:
            atomic_write(output, dict(meta=dict(meta, tp=TP, yarn_factor=factor), rows=[row]))
    finally:
        engine.close()
        dist.destroy_process_group()


def snapkv_answer(eng, context, question, seed, loop_check):
    start = time.perf_counter()
    tok = eng.tok
    shell = tok.apply_chat_template(
        [
            dict(
                role="user",
                content=(
                    "Read the documents and answer the question.\n\n\x00DOCS\x00\n\n"
                    f"Question: {question}\nThink briefly (a few sentences), then answer concisely."
                ),
            )
        ],
        tokenize=False,
        add_generation_prompt=True,
    )
    head, tail = shell.split("\x00DOCS\x00")

    def ids(text):
        return tok(text, add_special_tokens=False)["input_ids"]

    stream, suffix = ids(head + context), ids(tail)
    probe = (ids(f"Question: {question}") + [eng.NL] * eng.win)[: eng.win]
    n = len(stream)
    keep = max(n // 32, 8)
    eng.alloc_big(n + eng.win)
    eng.alloc_compact(keep + len(suffix) + 4096 + 128)
    eng.prefill(stream, eng.kb, eng.vb)
    eng.probe_and_compact(n, probe, keep)
    logits = eng.prefill(suffix, eng.ck, eng.cv, pos0=keep, want_logits=True)
    result = eng.decode(
        "compact",
        logits,
        keep + len(suffix),
        4096,
        seed,
        loop_check=loop_check,
        force_ids=ids("\n</think>\n\n"),
        main_max=3840,
    )
    text = tok.decode(result["tokens"], skip_special_tokens=True)
    return dict(
        generated_answer=split_thinking(text)[1] or text.strip(),
        raw_output=text,
        decode_s=result["decode_s"],
        n_gen_tokens=len(result["tokens"]),
        online_total_s=time.perf_counter() - start,
    )
