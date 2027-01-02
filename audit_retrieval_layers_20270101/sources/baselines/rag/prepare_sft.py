"""Prepare four capped sources concurrently, then merge an equal-sized training pool."""

import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import torch

from baselines.rag.sft_data import SOURCES, file_sha256


def merge(parts, out, cap, minimum):
    audits = [json.loads((p / "length_audit.json").read_text()) for p in parts]
    count = min(cap, *(a["examples"] for a in audits))
    if count < minimum:
        raise ValueError(f"Only {count} accepted rows/source; need at least {minimum}")
    offsets, prompts, ids = [0], [], []
    audit = dict(
        audits[0],
        sources={},
        sample_only=False,
        examples=count * 4,
        pool_policy="Equal accepted rows per source",
        accepted_rows_per_source=count,
        requested_rows_per_source=cap,
        source_row_offsets=[a.get("row_offset", 0) for a in audits],
        source_exhaustive=False,
    )
    with (out / "tokens.bin").open("wb") as target:
        for source_id, (part, source_audit) in enumerate(zip(parts, audits)):
            for name, expected in source_audit["files"].items():
                if file_sha256(part / name) != expected:
                    raise ValueError(f"Checksum mismatch: {part / name}")
            local_offsets = np.load(part / "offsets.npy")[: count + 1]
            local_prompts = np.load(part / "prompts.npy")[:count]
            local_ids = np.load(part / "sources.npy")[:count]
            assert np.all(local_ids == source_id)
            remaining = int(local_offsets[-1]) * 4
            with (part / "tokens.bin").open("rb") as src:
                while remaining:
                    block = src.read(min(remaining, 8 * 1024 * 1024))
                    if not block:
                        raise ValueError("Truncated token file")
                    target.write(block)
                    remaining -= len(block)
            base = offsets[-1]
            offsets.extend((local_offsets[1:] + base).tolist())
            prompts.extend(local_prompts.tolist())
            ids.extend(local_ids.tolist())
            lengths = np.diff(local_offsets)
            responses = lengths - local_prompts
            stats = dict(source_audit["sources"][SOURCES[source_id]])
            # Evidence aggregates describe the source artifact, not a trimmed pool.
            stats["prepared_source_stats"] = dict(stats)
            for key in ("gold_chunks", "negative_chunks", "no_negative_examples", "seen", "rejected"):
                stats.pop(key, None)
            stats.update(
                accepted=count,
                length_percentiles=dict(
                    zip(
                        ["p50", "p90", "p95", "p99", "max"],
                        np.percentile(lengths, [50, 90, 95, 99, 100]).tolist(),
                    )
                ),
                response_percentiles=np.percentile(responses, [50, 90, 95, 99, 100]).tolist(),
                overflow_counts={str(c): int(sum(lengths > c)) for c in [4096, 5120, 6144, 8192]},
            )
            audit["sources"][SOURCES[source_id]] = stats
    for name, values, dtype in [
        ("offsets", offsets, "<i8"),
        ("prompts", prompts, "<i4"),
        ("sources", ids, "i1"),
    ]:
        np.save(out / f"{name}.npy", np.asarray(values, dtype=dtype))
    audit["max_observed_length"] = max(s["length_percentiles"]["max"] for s in audit["sources"].values())
    audit["files"] = {
        name: file_sha256(out / name) for name in ["tokens.bin", "offsets.npy", "prompts.npy", "sources.npy"]
    }
    from transformers import AutoTokenizer

    tok = AutoTokenizer.from_pretrained(audit["model"], revision=audit["revision"])
    torch.save(dict(format="memmap-v1", pad_id=tok.pad_token_id, manifest=audit), out / "examples.pt")
    audit["artifact_sha256"] = file_sha256(out / "examples.pt")
    (out / "length_audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    print(f"Balanced pool ready: {count} rows/source, {count * 4} total", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--revisions-from", type=Path)
    ap.add_argument("--per-source", type=int, default=500000)
    ap.add_argument("--minimum-per-source", type=int, default=400000)
    ap.add_argument("--workers-per-source", type=int, default=24)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    if (a.out / "examples.pt").exists():
        raise FileExistsError(a.out / "examples.pt")
    parts = [a.out / f"part_{i}" for i in range(4)]

    def prepare(i):
        part = parts[i]
        part.mkdir(exist_ok=True)
        if (part / "length_audit.json").exists():
            prior = json.loads((part / "length_audit.json").read_text())
            assert set(prior["sources"]) == {SOURCES[i]}
            assert prior["examples"] <= a.per_source
            assert prior["requested_per_source"] == a.per_source
            assert prior["row_offset"] == i * a.per_source
            return
        cmd = [
            sys.executable,
            "-u",
            "-m",
            "baselines.rag.sft_data",
            "--out",
            str(part),
            "--per-source",
            str(a.per_source),
            "--max-length",
            "5120",
            "--workers",
            str(a.workers_per_source),
            "--sources",
            SOURCES[i],
            "--row-offset",
            str(i * a.per_source),
        ]
        if a.revisions_from:
            cmd.extend(["--revisions-from", str(a.revisions_from)])
        with (part / "prepare.log").open("w") as log:
            subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, check=True)
        print(f"{SOURCES[i]} complete", flush=True)

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(prepare, range(4)))
    merge(parts, a.out, a.per_source, a.minimum_per_source)


if __name__ == "__main__":
    main()
