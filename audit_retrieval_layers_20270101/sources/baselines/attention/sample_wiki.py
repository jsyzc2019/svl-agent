"""Deterministic sample of DPR Wikipedia passages, the distractor pool for the gold-mass-vs-distractors experiment
(baselines/attention/gold_mass.py).

Streams psgs_w100.tsv.gz (21,015,324 passages of 100 words; columns id, text, title) and keeps every passage whose
integer id is divisible by --every. No full copy is stored. The output TSV keeps the same columns; its order is the
order of the source file (sorted by article), so the consumer shuffles it with a fixed seed.

    curl -s https://dl.fbaipublicfiles.com/dpr/wikipedia_split/psgs_w100.tsv.gz | gunzip -c | \\
        python baselines/attention/sample_wiki.py --every 80 --out wiki_every80.tsv
"""

import argparse
import csv
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--every", type=int, default=80)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    csv.field_size_limit(1 << 24)
    reader = csv.reader(sys.stdin, delimiter="\t")
    header = next(reader)
    if header[:3] != ["id", "text", "title"]:
        raise SystemExit(f"unexpected header {header}")
    seen = kept = 0
    with open(args.out, "w", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(header[:3])
        for row in reader:
            seen += 1
            if int(row[0]) % args.every == 0:
                w.writerow(row[:3])
                kept += 1
            if seen % 2_000_000 == 0:
                print(f"[wiki_sample] {seen:,} read, {kept:,} kept", flush=True)
    print(f"[wiki_sample] done: {seen:,} read, {kept:,} kept -> {args.out}", flush=True)


if __name__ == "__main__":
    main()
