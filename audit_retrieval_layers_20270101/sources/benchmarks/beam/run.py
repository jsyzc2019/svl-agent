"""Run matched four-GPU BEAM 1M requests from the repository root.

Prepare the conversations with python -m benchmarks.beam.prepare --stage.
Run python -m benchmarks.beam --help.

"""

import argparse
import hashlib
import json
import math
import os
import time
from importlib.metadata import version
from pathlib import Path

from utils.artifacts.hub import RL300, resolve_export
from utils.runtime.text import split_thinking

REVISION = "3205395e897e7318c7b094ef4e6047b9b82dbb03"
MODELS = {
    "qwen3_4b": ("Qwen/Qwen3-4B", "1cfa9a7208912126459214e8b04321603b3df60c"),
    "qwen35_4b": ("Qwen/Qwen3.5-4B", "851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a"),
}
OTHER_ARMS = ("snapkv32", "msa_direct", "msa_interleave")
RELAY_ARMS = ("relay_sft", "relay_rl300")
SAMPLING = dict(temperature=0.6, top_p=0.95, top_k=20, max_tokens=4096)
SEEDS = (1, 2, 3)
TP = 4
GIB = 2**30
VLLM_VERSION = "0.28.0"


class Runner:
    """Drives engine.step() for a set of concurrent single-sample requests and records per-request timing."""

    def __init__(self, llm, tok):
        self.llm, self.engine, self.tok = llm, llm.llm_engine, tok
        self.t = {}

    def add(self, rid, ids, sp):
        self.t[rid] = dict(add=time.perf_counter(), first=None, fin=None, n=0, ids=[], reason=None, cached=0)
        self.engine.add_request(rid, {"prompt_token_ids": ids}, sp)

    def step(self):
        evs = []
        for o in self.engine.step():
            r = self.t.get(o.request_id)
            if r is None:
                continue
            c = o.outputs[0]
            n = len(c.token_ids)
            now = time.perf_counter()
            if r["first"] is None and n >= 1:
                r["first"] = now
                evs.append(("first", o.request_id))
            if n > r["n"]:
                metrics = getattr(o, "metrics", None)
                if hasattr(metrics, "first_token_ts") and hasattr(metrics, "last_token_ts"):
                    r["engine_first"] = metrics.first_token_ts
                    r["engine_last"] = metrics.last_token_ts
            r["n"], r["ids"] = n, list(c.token_ids)
            r["cached"] = getattr(o, "num_cached_tokens", 0) or 0
            if o.finished:
                r["fin"], r["reason"] = now, c.finish_reason
                evs.append(("fin", o.request_id))
        return evs

    def drain(self, rids):
        while any(self.t[r]["fin"] is None for r in rids):
            self.step()

    def warmup(self):
        from vllm import SamplingParams

        sp = SamplingParams(temperature=0.0, max_tokens=8, ignore_eos=True)
        self.add("warmup", self.tok("Hello world. " * 40, add_special_tokens=False)["input_ids"][:256], sp)
        self.drain(["warmup"])
        self.t.pop("warmup", None)


class BeamWorkerIdentity:
    """Expose rank and device through vLLM's named, serializable worker RPC."""

    def beam_worker_identity(self):
        return [self.rank, str(self.device)]


def atomic_write(path, payload):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(payload, indent=2) + "\n")
    temporary.replace(path)


def guard(path):
    import shutil

    path.parent.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(path.parent).free < 1024**3:
        raise RuntimeError("Less than 1 GiB free on the output volume")


def load_conversation(stage, cid):
    cohort = json.loads((stage / "cohort.json").read_text())
    archive = cohort["split"] == "archived_128k"
    if archive:
        if cohort["n_questions"] != 39 or len(cohort["revision"]) != 64:
            raise ValueError("Invalid archive identity")
    elif cohort["revision"] != REVISION or cohort["split"] not in ("1M", "custom_256k", "custom_512k"):
        raise ValueError("Unexpected BEAM dataset or split")
    manifest = next(row for row in cohort["conversations"] if row["conversation_id"] == cid)
    conversation = json.loads((stage / "conversations" / f"{cid}.json").read_text())
    if conversation["context"] != "\n\n".join(doc["text"] for doc in conversation["docs"]):
        raise ValueError("ReLay documents differ from the full-context conversation")
    digest = hashlib.sha256(conversation["context"].encode()).hexdigest()
    assert digest == conversation["context_sha256"] == manifest["context_sha256"]
    expected = manifest["n_questions"] if archive else 2
    if conversation["conversation_id"] != cid or len(conversation["qa"]) != expected:
        raise ValueError("Unexpected conversation or question count")
    conversation["dataset_revision"] = cohort["revision"]
    conversation["split"] = cohort["split"]
    if not archive and cohort["split"] != "1M":
        budget = {"custom_256k": 262144, "custom_512k": 524288}[cohort["split"]]
        gold = {i for q in conversation["qa"] for i in q["source_chat_ids"]}
        if (
            conversation["tokens_qwen3"] > budget
            or not gold
            or not gold <= {d["id"] for d in conversation["docs"]}
        ):
            raise ValueError("Invalid nested BEAM inputs")
    return conversation


def tokenize_prompt(tokenizer, context, question):
    message = (
        f"Read the documents and answer the question.\n\n{context}\n\n"
        f"Question: {question}\nThink briefly (a few sentences), then answer concisely."
    )
    prompt = tokenizer.apply_chat_template(
        [{"role": "user", "content": message}],
        tokenize=False,
        add_generation_prompt=True,
    )
    return tokenizer(prompt, add_special_tokens=False)["input_ids"]


def config_for(model_dir, conversation, arm, limit):
    from transformers import AutoConfig

    config = AutoConfig.from_pretrained(model_dir, local_files_only=True).get_text_config()
    bfloat_bytes = 2
    head_dim = getattr(config, "head_dim", None) or config.hidden_size // config.num_attention_heads
    assert config.num_key_value_heads % TP == 0
    layer_types = getattr(config, "layer_types", None)
    dense_layers = layer_types.count("full_attention") if layer_types else config.num_hidden_layers
    assert dense_layers > 0
    bytes_per_token = dense_layers * 2 * config.num_key_value_heads * head_dim * bfloat_bytes // TP
    hybrid = dense_layers < config.num_hidden_layers
    kv_bytes = math.ceil(limit * bytes_per_token * 1.04) + (2 * GIB if hybrid else GIB // 4)
    if arm == "qwen35_4b":
        factor = float(math.ceil(limit / 262144))
        rope = dict(
            rope_type="yarn",
            factor=factor,
            original_max_position_embeddings=262144,
            mrope_interleaved=True,
            mrope_section=[11, 11, 10],
            rope_theta=10000000,
            partial_rotary_factor=0.25,
        )
        overrides = {"text_config": dict(max_position_embeddings=limit, rope_parameters=rope)}
        return overrides, kv_bytes, {"language_model_only": True}
    factor = float(max(6, math.ceil((conversation["tokens_qwen3"] + 4096 + 1024) / 32768)))
    assert limit <= factor * 32768
    rope = dict(rope_type="yarn", rope_theta=1000000, factor=factor, original_max_position_embeddings=32768)
    return dict(max_position_embeddings=limit, rope_parameters=rope), kv_bytes, {}


def run(args):
    guard(args.output)
    os.environ["VLLM_ALLOW_LONG_MAX_MODEL_LEN"] = "1"
    os.environ["VLLM_USE_FLASHINFER_SAMPLER"] = "0"
    import torch
    from dotenv import load_dotenv
    from transformers import AutoTokenizer
    from vllm import LLM, SamplingParams

    assert version("vllm") == VLLM_VERSION
    assert torch.cuda.device_count() == TP
    load_dotenv(args.repo / ".env")
    model, revision = MODELS[args.arm]
    model_dir = args.hub / f"models--{model.replace('/', '--')}" / "snapshots" / revision
    assert (model_dir / "config.json").is_file()
    conversation = load_conversation(args.stage, args.conversation)
    context = conversation["context"]
    questions = conversation["qa"]
    tokenizer = AutoTokenizer.from_pretrained(model_dir, local_files_only=True)
    counts = [len(tokenize_prompt(tokenizer, context, q["question"])) for q in questions]
    context_tokens = conversation["tokens_qwen35" if args.arm == "qwen35_4b" else "tokens_qwen3"]
    assert all(n >= context_tokens for n in counts)
    limit = max(counts) + SAMPLING["max_tokens"] + 256
    hf_overrides, kv_bytes, extra = config_for(model_dir, conversation, args.arm, limit)
    engines = dict(
        tensor_parallel_size=TP,
        dtype="bfloat16",
        kv_cache_dtype="auto",
        max_model_len=limit,
        gpu_memory_utilization=0.90,
        enable_prefix_caching=False,
        seed=0,
        max_num_seqs=1,
        max_num_batched_tokens=8192,
        kv_cache_memory_bytes=kv_bytes,
        disable_custom_all_reduce=True,
        hf_overrides=hf_overrides,
        disable_log_stats=False,
        worker_extension_cls="benchmarks.beam.run.BeamWorkerIdentity",
        compilation_config={"pass_config": {"fuse_allreduce_rms": False}},
        **extra,
    )
    llm = LLM(model=str(model_dir), **engines)
    devices = llm.collective_rpc("beam_worker_identity")
    assert sorted(rank for rank, _ in devices) == list(range(TP))
    assert len({device for _, device in devices}) == TP
    engine = Runner(llm, tokenizer)
    engine.warmup()
    rows = []
    gpu_ids = os.environ.get("CUDA_VISIBLE_DEVICES", "0,1,2,3").split(",")
    meta = dict(
        arm=args.arm,
        model=model,
        model_revision=revision,
        dataset_revision=conversation["dataset_revision"],
        split=conversation["split"],
        conversation_id=args.conversation,
        context_sha256=conversation["context_sha256"],
        vllm=version("vllm"),
        torch=version("torch"),
        hub_path=str(model_dir),
        hardware={"name": torch.cuda.get_device_name(0), "devices": gpu_ids},
        active_ranks=devices,
        engine=engines,
        sampling=SAMPLING,
        cold_conversation=True,
        nccl_nvls=os.environ.get("NCCL_NVLS_ENABLE"),
        smoke=args.smoke,
        timing_source="vllm_engine_monotonic_token_timestamps",
    )
    for seed in SEEDS[:1] if args.smoke else SEEDS:
        for index, question in enumerate(questions[:1] if args.smoke else questions):
            guard(args.output)
            rid = f"{seed}-{question['idx']}"
            start = time.monotonic()
            ids = tokenize_prompt(tokenizer, context, question["question"])
            assert len(ids) == counts[index]
            step_seed = seed * 100003 + question["idx"]
            sampling = dict(SAMPLING, max_tokens=8) if args.smoke else SAMPLING
            engine.add(rid, ids, SamplingParams(seed=step_seed, stream_interval=1, **sampling))
            print(
                f"{args.arm} {rid} admitted at {len(ids)} prompt tokens on {len(devices)} ranks", flush=True
            )
            engine.drain([rid])
            r = engine.t.pop(rid)
            first, last = r["engine_first"], r["engine_last"]
            assert start < first <= last <= time.monotonic() and r["cached"] == 0
            assert 1 <= r["n"] <= sampling["max_tokens"]
            assert r["n"] == 1 or last > first
            decoded = tokenizer.decode(r["ids"], skip_special_tokens=True)
            answer_stream = ("<think>\n" + decoded) if args.arm == "qwen35_4b" else decoded
            answer = split_thinking(answer_stream)[1] or decoded.strip()
            rows.append(
                dict(
                    qi=question["idx"],
                    seed=seed,
                    seed_i=step_seed,
                    question=question["question"],
                    ground_truth=question["ground_truth"],
                    conversation_id=args.conversation,
                    raw_output=decoded,
                    generated_answer=answer,
                    answer_extraction="historical_beam",
                    prompt_tokens=len(ids),
                    finish_reason=r["reason"],
                    prefill_s=first - start,
                    ttft_s=first - start,
                    decode_s=last - first,
                    n_gen_tokens=r["n"],
                    end_to_end_s=last - start,
                    online_total_s=last - start,
                    prefix_cached_tokens=r["cached"],
                )
            )
            print(f"{args.arm} {rid} {r['n']} tokens after {last - start:.2f}s", flush=True)
    atomic_write(args.output, dict(meta=meta, rows=rows))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--arm", choices=(*MODELS, *RELAY_ARMS, *OTHER_ARMS), required=True)
    p.add_argument("--conversation", required=True)
    p.add_argument("--stage", type=Path, required=True)
    p.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    p.add_argument("--export", type=Path, help="Local joint RL300 or SFT export for the selected ReLay arm")
    p.add_argument("--hub", type=Path, default=Path.home() / ".cache/huggingface/hub")
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--smoke", action="store_true")
    p.add_argument("--question", type=int)
    p.add_argument("--seed", type=int, choices=SEEDS)
    args = p.parse_args()
    if args.arm in OTHER_ARMS:
        if args.question is None or args.seed is None or args.smoke:
            p.error("Provide --question and --seed for a single baseline request")
    elif args.question is not None or args.seed is not None:
        p.error("This worker runs both questions and all seeds")
    if args.arm == "relay_sft" and not args.export:
        p.error("relay_sft requires a local SFT --export")
    if args.arm not in RELAY_ARMS and args.export:
        p.error("--export is only valid for ReLay arms")
    if args.output.exists():
        p.error("Output exists. Choose a new file to keep smoke and measured results separate.")
    # Match the four-GPU BEAM runs on H100 containers without NVSwitch
    # multicast support. Honor an explicit user choice on other systems.
    os.environ.setdefault("NCCL_NVLS_ENABLE", "0")
    guard(args.output)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.arm in OTHER_ARMS:
        from baselines.beam.run import run as run_baseline

        run_baseline(args)
    elif args.arm in RELAY_ARMS:
        from .relay import run as run_relay

        args.export = resolve_export(args.export or RL300)

        run_relay(args)
    else:
        run(args)
