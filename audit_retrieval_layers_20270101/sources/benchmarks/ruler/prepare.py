"""Generate one official NVIDIA/RULER NIAH task in a fresh local directory."""

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from utils.artifacts.hub import resolve_export

from .run import load_rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ruler", type=Path, required=True)
    p.add_argument("--model", help="Local tokenizer directory (default ReLay-LM RL300)")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--task", choices=[f"niah_single_{i}" for i in range(1, 4)], required=True)
    p.add_argument("--length", type=int, required=True)
    p.add_argument("--seed", type=int, default=45)
    p.add_argument("--execute", action="store_true")
    a = p.parse_args()
    if a.out.exists() or a.length <= 0:
        p.error("Choose a fresh output and positive token budget")
    count = 64 if a.length <= 1048576 else 32
    revision = subprocess.check_output(["git", "-C", a.ruler, "rev-parse", "HEAD"], text=True).strip()
    if a.execute and not a.model:
        a.model = str(resolve_export(tokenizer_only=True) / "model")
    cmd = [
        sys.executable,
        str((a.ruler / "scripts/data/prepare.py").resolve()),
        "--benchmark",
        "synthetic",
        "--task",
        a.task,
        "--tokenizer_type",
        "hf",
        "--tokenizer_path",
        a.model or "<cached RL300 tokenizer>",
        "--max_seq_length",
        str(a.length),
        "--num_samples",
        str(count),
        "--random_seed",
        str(a.seed),
        "--model_template_type",
        "base",
        "--save_dir",
        str(a.out.resolve()),
    ]
    print(json.dumps(dict(commit=revision, command=cmd)))
    if a.execute:
        a.out.mkdir(parents=True)
        subprocess.run(cmd, check=True)
        task = a.out / a.task / "validation.jsonl"
        if sum(1 for row in load_rows(task) if row["input"] and row["outputs"]) != count:
            raise ValueError("Incomplete RULER task")
        with task.open("rb") as f:
            sha = hashlib.file_digest(f, "sha256").hexdigest()
        (a.out / "manifest.json").write_text(json.dumps(dict(commit=revision, command=cmd, sha256=sha)))


if __name__ == "__main__":
    main()
