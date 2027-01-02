"""Aggregate one arm and one read temperature at a time. Each seed gets equal weight."""

import argparse
import json
from pathlib import Path
from statistics import mean, stdev

from data.corpus.cohorts import DATASETS
from utils.artifacts.checkpoint_names import normalize_keys


def summarize(rows, metric):
    groups = {}
    settings = set()
    for row in rows:
        row = normalize_keys(row)
        ds = row["dataset"]
        if ds not in DATASETS:
            raise ValueError(ds)
        settings.add(
            tuple(
                row.get(k)
                for k in (
                    "retrieval_temperature",
                    "rl_step",
                    "trace_tokens",
                    "retrieval",
                    "judge",
                    "reader",
                    "k",
                    "rl_sha256",
                )
            )
        )
        seed = row["seed"]
        g = groups.setdefault(seed, {}).setdefault(ds, {})
        key = " ".join(row["question"].lower().split())
        value = row[metric]
        if not key or key in g or value is None or not 0 <= value <= 1:
            raise ValueError("Invalid or duplicate measurement")
        g[key] = value
    if len(settings) != 1:
        raise ValueError("Missing data or mixed protocols")
    cohorts = None
    scores = []
    for group in groups.values():
        if set(group) != set(DATASETS):
            raise ValueError("Incomplete benchmark triple")
        current = {ds: set(group[ds]) for ds in DATASETS}
        if cohorts is not None and current != cohorts:
            raise ValueError("Cohort differs across seeds")
        cohorts = current
        scores.append(mean(mean(group[ds].values()) for ds in DATASETS))
    return dict(
        metric=metric, n=len(scores), mean=mean(scores), sample_sd=stdev(scores) if len(scores) > 1 else None
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs", type=Path, nargs="+")
    p.add_argument("--metric", choices=["correct", "attn_mass_gold"], required=True)
    a = p.parse_args()
    print(
        json.dumps(
            summarize(
                (json.loads(line) for path in a.inputs for line in path.read_text().splitlines()), a.metric
            )
        )
    )
