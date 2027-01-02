"""Preview the training settings. Only --execute starts training and paid judging."""

import argparse
import json
import os
import sys
import tomllib
from pathlib import Path

from data.corpus.cohorts import DATASETS
from utils.artifacts.hub import HELDOUT, SFT100K, resolve_cohorts, resolve_sft

ROOT = Path(__file__).resolve().parents[2]
with (ROOT / "configs/experiments/recipes.toml").open("rb") as file:
    CONTROLS = tomllib.load(file)["rl"]

ENV = dict(
    RELAY_SOFTMAX_TEMP="1.0",
    JAX_FORCE_SINGLE_HOST="1",
    RELAY_APPROX_TOPK="0",
    RELAY_SKIP_SCORES_AUX="1",
    XLA_PYTHON_CLIENT_PREALLOCATE="false",
)


def configure_environment():
    """Apply the RL300 GPU settings before JAX initializes its backend."""
    os.environ.update(ENV)
    # The original H100 launcher disabled XLA command buffers for cached decode.
    # Keep unrelated XLA flags and respect an explicit command-buffer setting.
    flags = os.environ.get("XLA_FLAGS", "")
    option = "--xla_gpu_enable_command_buffer"
    if not any(flag.partition("=")[0] == option for flag in flags.split()):
        os.environ["XLA_FLAGS"] = f"{flags} {option}=".strip()


def settings(argv=None):
    parser = argparse.ArgumentParser(prog="python -m train.rl", description=__doc__)
    parser.add_argument("recipe", choices=["rl300", *CONTROLS])
    parser.add_argument("--sft-ckpt", default=SFT100K, help=f"Orbax step directory (default {SFT100K})")
    parser.add_argument("--cohorts", default=HELDOUT, help=f"Evaluation question directory (default {HELDOUT})")
    parser.add_argument("--out")
    parser.add_argument("--resume", help="Trusted local LoRA checkpoint with optimizer sidecars")
    parser.add_argument("--execute", action="store_true")
    a = parser.parse_args(argv)
    return argparse.Namespace(
        sft_ckpt=a.sft_ckpt,
        heldout_cohort_dir=a.cohorts,
        out_dir=a.out or f"outputs/{a.recipe}",
        resume=a.resume,
        datasets=",".join(DATASETS),
        freeze_encoder_control=a.recipe in CONTROLS,
        steps=300,
        questions=32,
        group=16,
        max_new=1024,
        prompt_pad=128,
        encoder_batch=64,
        fast_lookup=1024,
        save_every=5,
        eval_every=10000,
        lora_rank=64,
        lora_alpha=32.0,
        encoder_lora_rank=64,
        encoder_lora_alpha=32.0,
        lr=3e-5,
        encoder_lr=1e-4,
        warmup=5,
        grad_clip=1.0,
        temperature=0.7,
        overlong_cache=384,
        overlong_weight=0.2,
        seed=0,
        judge_model="openai/gpt-oss-safeguard-20b",
        judge_fallback="anthropic/claude-sonnet-5",
        trl_python=os.getenv("RELAY_TRL", sys.executable),
    ), a.execute


def main():
    args, execute = settings()
    print(json.dumps(vars(args), indent=2), flush=True)
    if not execute:
        return
    configure_environment()
    from dotenv import load_dotenv

    from data.corpus.cohorts import cohort
    from data.corpus.prepare import cohort_questions

    load_dotenv(".env")
    out = Path(args.out_dir)
    if out.exists() and not args.resume:
        raise SystemExit("Use a fresh output directory or pass --resume")
    if args.resume and not Path(args.resume).is_file():
        raise SystemExit("Missing resume checkpoint")
    if not os.getenv("OPENROUTER_API_KEY"):
        raise SystemExit("Missing OPENROUTER_API_KEY")
    if not Path(args.trl_python).is_file():
        raise SystemExit("Missing TRL interpreter")
    args.heldout_cohort_dir = str(resolve_cohorts(args.heldout_cohort_dir))
    if {cohort(p)["dataset"] for p in Path(args.heldout_cohort_dir).glob("*.json")} != set(DATASETS):
        raise SystemExit("Use a directory with held-out cohorts for all three benchmarks")
    cohort_questions(args.heldout_cohort_dir)
    args.sft_ckpt = resolve_sft(args.sft_ckpt)
    from train.rl.train import train

    train(args)


if __name__ == "__main__":
    main()
