"""Convert RL metrics into complete three-benchmark means and a 64-step EMA."""

import argparse
import json
import math
from pathlib import Path
from statistics import mean

from data.corpus.cohorts import DATASETS

FIELDS = {"relay": "reward_raw", "frozen": "reward_raw", "rag20": "correctness"}


def paired_qa(steps, joint, frozen):
    """Correct counts on the same 256 questions, including shared SFT at step 0."""
    if list(steps) != list(range(0, 301, 15)) or len(joint) != 21 or len(frozen) != 21:
        raise ValueError("Expected SFT and twenty paired checkpoints at 15-step intervals")
    if joint[0] != frozen[0] or any(type(n) is not int or not 0 <= n <= 256 for n in (*joint, *frozen)):
        raise ValueError("Expected shared SFT and integer correct counts out of 256")
    gaps = [(j - f) * 100 / 256 for j, f in zip(joint[1:], frozen[1:], strict=True)]
    return dict(
        joint_wins=sum(gap > 0 for gap in gaps),
        mean_gap_pp=mean(gaps),
        joint_final_pct=joint[-1] * 100 / 256,
        frozen_final_pct=frozen[-1] * 100 / 256,
    )


def cycles(rows, arm="relay"):
    field = FIELDS[arm]
    alpha = 1 - (1 - 2 / 65) ** len(DATASETS)
    ema = None
    values = []
    step = 0
    for row in rows:
        if field not in row:
            if "dataset" in row or "step" in row:
                raise ValueError("Missing unshaped correctness")
            continue
        if row["step"] != step + 1 or row["dataset"] != DATASETS[step % len(DATASETS)]:
            raise ValueError("Missing, duplicate or reordered step")
        value = row[field]
        if not math.isfinite(value) or not 0 <= value <= 1:
            raise ValueError("Invalid correctness")
        values.append(value)
        step += 1
        if len(values) == len(DATASETS):
            avg = mean(values)
            ema = avg if ema is None else (1 - alpha) * ema + alpha * avg
            yield dict(step=step, cycle_mean=avg, ema=ema)
            values = []
    if values or not step:
        raise ValueError("Incomplete benchmark cycle")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("metrics", type=Path)
    p.add_argument("--arm", default="relay", choices=FIELDS)
    args = p.parse_args()
    with args.metrics.open() as stream:
        print(json.dumps(list(cycles(map(json.loads, stream), args.arm))))
