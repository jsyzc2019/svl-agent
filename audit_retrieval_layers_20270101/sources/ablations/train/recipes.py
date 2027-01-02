"""Launch one paper SFT ablation from a prepared training host.

    python -m ablations.train L34 --seed 42 --dry-run
    python -m ablations.train no-stage-1 --seed 43

Run from the repository root with the hard-negative data and model weights
available to train.sft. Use the same --start-time YYYY-MM-DD-HH-MM-SS on all
workers of a distributed job and on resume. Seeds control dataset shuffle only.
The paper uses seeds 42..43 for L9, L18 and access-1, and 42..48 for
L29 through L35, access-0 and access-0.01. Use 42..44 elsewhere. L34 is
also the access-0.1 default. For freezing, staging and multilayer tables,
take only the first three L34 seeds.
"""

import argparse
import tomllib
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

with (ROOT / "configs/experiments/recipes.toml").open("rb") as file:
    recipes = tomllib.load(file)
LAYERS = recipes["layers"]
VARIANTS = recipes["variants"]


def overrides(arm, seed, start_time=None):
    layer = arm if arm in LAYERS else "L34"
    variant = {} if arm in LAYERS else VARIANTS[arm]
    suffix = "_" + variant["tag"] if variant else ""
    trainer = variant.get("trainer", "cosine_10k")
    name = f"sft10k_{layer}{suffix}_seed{seed}"
    args = [
        "model=relay_lm",
        "model.main_model.model_id=Qwen/Qwen3-4B",
        f"model.retrieval.layers={LAYERS[layer]}",
        "model.retrieval.o_proj_zero_init=true",
        "model.retrieval.approx_topk=true",
        "+model.retrieval.fused_access_loss=true",
        "+model.retrieval.gather_topk_grad=true",
        "+model.retrieval.topk_t_chunk=32",
        "dataset=qa_hard_neg_think_sft4b",
        f"dataset.shuffle_seed={seed}",
        "dataset.num_workers=4",
        f"trainer={trainer}",
        "trainer.checkpoint_interval=500",
        "trainer.nan_abort_after_samples=3",
        "trainer.wandb_run_id=auto",
        f"+trainer.run_name={name}",
    ]
    if variant.get("dense"):
        args.extend(
            [
                "model.retrieval.attention_mode=dense",
                "+model.retrieval.dense_chunked=true",
            ]
        )
    elif chunks := variant.get("chunks"):
        args.extend(
            [
                f"model.retrieval.top_k={256 * chunks}",
                "+model.retrieval.pool_search=256",
                "+model.retrieval.pool_read_kchunk=64",
            ]
        )
    # Stage-removal and freezing recipes already set a zero floor.
    if trainer == "cosine_10k" or variant.get("zero_floor"):
        args.append("trainer.training_stages.3.min_lr=0.0")
    if start_time:
        args.append(f"trainer.run_start_time={start_time}")
    return args


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("arm", choices=[*LAYERS, *VARIANTS])
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--start-time")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    cmd = [
        sys.executable,
        "-m", "train.sft",
        *overrides(args.arm, args.seed, args.start_time),
    ]
    if args.dry_run:
        print(shlex.join(cmd))
    else:
        subprocess.run(cmd, cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
