"""Plan, verify and cache the weighted SFT parquet mixture."""

from __future__ import annotations

import argparse
import math
import os
import random
import re
import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

from utils.artifacts.hub import REVISIONS


# ── Planning (pure — no network, no disk) ──


@dataclass
class SourcePlan:
    """What we intend to fetch for one repo."""

    repo: str
    weight: float = 1.0
    total_rows: int = 0  # rows in the whole repo (measured)
    total_shards: int = 0  # parquet shards in the whole repo (measured)
    total_bytes: int = 0  # bytes of all shards (measured)
    target_rows: int = 0  # rows we need (computed)
    shards_needed: int = 0  # shards to fetch (computed)
    selected: List[str] = field(default_factory=list)
    est_bytes: int = 0

    @property
    def rows_per_shard(self) -> float:
        return self.total_rows / self.total_shards if self.total_shards else 0.0

    @property
    def bytes_per_shard(self) -> float:
        return self.total_bytes / self.total_shards if self.total_shards else 0.0


def target_rows_for(total_rows: int, weight: float, weights_sum: float) -> int:
    """Rows one source must supply.

    Mirrors data/training/qa.py's interleave EXACTLY: with no per-source `weight` the interleave is
    uniform round-robin (equal share); if ANY source sets a weight, qa.py switches to
    `probabilities=[w/sum(w)]` and the shares become proportional. Keep these in step — if this
    disagrees with qa.py, a source runs dry mid-run and `all_exhausted` silently repeats it.
    """
    if weights_sum <= 0:
        raise ValueError("weights must sum to > 0")
    return int(math.ceil(total_rows * (weight / weights_sum)))


def shards_for_rows(target_rows: int, rows_per_shard: float, headroom: float) -> int:
    """Shards needed to cover target_rows, with headroom, rounded up.

    Headroom matters because rows_per_shard is an AVERAGE and real shards vary (science-qa's
    shard 0 holds 55,355 rows against a ~44.9k mean). Landing short doesn't error — the source
    just restarts and repeats — so we over-provision slightly by default.
    """
    if rows_per_shard <= 0:
        return 0
    return int(math.ceil((target_rows * headroom) / rows_per_shard))


def select_shards(files: List[str], n: int, mode: str, seed: int, repo: str) -> List[str]:
    """Pick n shards. `random` (default) is a seeded sample; `head` is files[:n].

    `head` is what precache_hf.sh does and is biased: an epoch needs ~12% of science-qa, so the
    head is a 12% slice of whatever the shard order correlates with (topic/source/date). The
    seed is mixed with the repo name so different repos don't select correlated positions.
    Deterministic in (repo, seed, n) => re-running resumes instead of re-picking.
    """
    n = max(0, min(n, len(files)))
    if mode == "head":
        return list(files[:n])
    if mode != "random":
        raise ValueError(f"unknown selection mode: {mode!r} (want 'random' or 'head')")
    rng = random.Random(f"{seed}:{repo}")
    return sorted(rng.sample(list(files), n))


def build_plan(
    sources: List[SourcePlan],
    total_rows: int,
    headroom: float,
    mode: str,
    seed: int,
    files_by_repo: Dict[str, List[str]],
) -> List[SourcePlan]:
    """Fill in target_rows / shards_needed / selected / est_bytes for every source."""
    wsum = sum(s.weight for s in sources)
    for s in sources:
        s.target_rows = target_rows_for(total_rows, s.weight, wsum)
        s.shards_needed = shards_for_rows(s.target_rows, s.rows_per_shard, headroom)
        files = files_by_repo.get(s.repo, [])
        s.selected = select_shards(files, s.shards_needed, mode, seed, s.repo)
        s.est_bytes = int(len(s.selected) * s.bytes_per_shard)
    return sources


def format_plan(sources: List[SourcePlan], total_rows: int, headroom: float) -> str:
    out = [
        f"{'repo':52s} {'need':>9s} {'shards':>12s} {'est GB':>8s} {'of repo':>8s}",
        "-" * 95,
    ]
    tot_b = tot_r = 0
    for s in sources:
        got = int(len(s.selected) * s.rows_per_shard)
        tot_b += s.est_bytes
        tot_r += got
        pct = (100.0 * len(s.selected) / s.total_shards) if s.total_shards else 0.0
        out.append(
            f"{s.repo[:52]:52s} {s.target_rows:9,d} "
            f"{len(s.selected):5d}/{s.total_shards:<6d} {s.est_bytes / 1e9:8.2f} {pct:7.1f}%"
        )
    out.append("-" * 95)
    out.append(f"{'TOTAL':52s} {total_rows:9,d} {'':12s} {tot_b / 1e9:8.2f}")
    out.append(f"(headroom {headroom:.2f}x -> ~{tot_r:,d} rows on disk)")
    return "\n".join(out)


# ── Hub I/O ──────────────────────────────────────────────────────────────────────────────


def _hf_retry(what: str, fn, attempts: int = 10):
    """Backoff on 429. The whole point of this script is to stop hammering the Hub, but even
    listing/downloading can trip the quota if something else is running."""
    for a in range(attempts):
        try:
            return fn()
        except Exception as e:  # noqa: BLE001
            if "429" not in str(e) or a == attempts - 1:
                raise
            d = min(30 * (a + 1), 240) + random.uniform(0, 10)
            print(f"  429 during {what}; retry in {d:.0f}s ({a + 1}/{attempts})", flush=True)
            time.sleep(d)


_SPLIT_ALIASES = {
    "train": "train",
    "validation": "validation",
    "valid": "validation",
    "val": "validation",
    "dev": "validation",
    "test": "test",
}


def parquet_split(path: str) -> Optional[str]:
    """The split a parquet file belongs to by HF repo layout, or None if the path doesn't say.

    Recognizes `data/<split>-00000[-of-N].parquet` (file-name prefix) and `<split>/xxx.parquet`
    (directory). Pass a path RELATIVE to the repo root, so unrelated parent directories (say a
    `/tmp/test/...` checkout) can't be mistaken for a split.
    """
    parts = [p for p in re.split(r"[/\\]", path) if p]
    m = re.match(r"([A-Za-z]+)(?:[-_.]|$)", parts[-1]) if parts else None
    if m and m.group(1).lower() in _SPLIT_ALIASES:
        return _SPLIT_ALIASES[m.group(1).lower()]
    for comp in reversed(parts[:-1]):
        if comp.lower() in _SPLIT_ALIASES:
            return _SPLIT_ALIASES[comp.lower()]
    return None


def list_parquet(api, repo: str, token: Optional[str], split: str = "train") -> List[str]:
    """Parquet files of `split` (plus files whose path names no split). Exclude other splits."""
    files = _hf_retry(
        f"list {repo}",
        lambda: api.list_repo_files(repo, repo_type="dataset", revision=REVISIONS.get(repo), token=token),
    )
    return sorted(f for f in files if f.endswith(".parquet") and parquet_split(f) in (split, None))


def repo_totals(api, repo: str, token: Optional[str], files: List[str]) -> tuple[int, int]:
    """(total_rows, total_bytes) for a repo.

    Bytes come from the repo tree. Rows are the awkward part: the datasets-server /size endpoint
    is one cheap call but 404s on PRIVATE repos, so we fall back to reading ONE shard's parquet
    footer and extrapolating. Either way the count is an estimate; actual rows are verified from
    local footers after download and topped up (see download_source).
    """
    total_bytes = 0
    try:
        info = _hf_retry(
            f"tree {repo}",
            lambda: api.list_repo_tree(
                repo,
                repo_type="dataset",
                revision=REVISIONS.get(repo),
                recursive=True,
                expand=True,
                token=token,
            ),
        )
        for e in info:
            path = getattr(e, "path", "")
            if path.endswith(".parquet"):
                size = getattr(e, "size", None)
                lfs = getattr(e, "lfs", None)
                total_bytes += getattr(lfs, "size", None) or size or 0
    except Exception as e:  # noqa: BLE001
        print(f"  tree failed for {repo} ({str(e)[:60]}); bytes unknown", flush=True)

    rows = _rows_via_datasets_server(repo, token)
    if rows is None:
        rows = _rows_via_first_shard(repo, token, files)
    return rows or 0, total_bytes


def _rows_via_datasets_server(repo: str, token: Optional[str]) -> Optional[int]:
    import json
    import urllib.request

    url = f"https://datasets-server.huggingface.co/size?dataset={repo}"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"} if token else {})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.load(r)
        return ((d.get("size") or {}).get("dataset") or {}).get("num_rows")
    except Exception:  # noqa: BLE001
        return None  # private repo / not converted -> caller falls back


def _rows_via_first_shard(repo: str, token: Optional[str], files: List[str]) -> Optional[int]:
    """Extrapolate: rows(shard 0) x n_shards. Downloads one shard."""
    if not files:
        return None
    try:
        from huggingface_hub import hf_hub_download
        import pyarrow.parquet as pq

        p = _hf_retry(
            f"probe {repo}",
            lambda: hf_hub_download(
                repo,
                files[0],
                revision=REVISIONS.get(repo),
                repo_type="dataset",
                token=token,
                local_dir=os.path.expanduser(f"~/.cache/hf_probe/{repo.replace('/', '__')}"),
            ),
        )
        n = pq.ParquetFile(p).metadata.num_rows
        print(f"  {repo}: probed shard 0 = {n:,} rows -> est {n * len(files):,} total", flush=True)
        return n * len(files)
    except Exception as e:  # noqa: BLE001
        print(f"  row probe failed for {repo}: {str(e)[:70]}", flush=True)
        return None


def local_rows(paths: List[str]) -> int:
    """Exact rows on disk, from parquet footers (no data read)."""
    import pyarrow.parquet as pq

    n = 0
    for p in paths:
        try:
            n += pq.ParquetFile(p).metadata.num_rows
        except Exception:  # noqa: BLE001
            pass
    return n


def download_source(
    s: SourcePlan,
    out_root: str,
    token: Optional[str],
    api,
    files: List[str],
    mode: str,
    seed: int,
    verify: bool,
) -> int:
    """Download s.selected; then VERIFY exact rows and top up if the estimate fell short.

    The top-up is why this is worth doing: rows_per_shard is an average, so a source can land
    under target and then silently repeat all run under `all_exhausted`.
    """
    from huggingface_hub import hf_hub_download

    dest = os.path.join(out_root, s.repo.replace("/", "__"))
    got: List[str] = []
    for f in s.selected:
        p = _hf_retry(
            f"get {s.repo}:{f}",
            lambda f=f: hf_hub_download(
                s.repo, f, revision=REVISIONS.get(s.repo), repo_type="dataset", token=token, local_dir=dest
            ),
        )
        got.append(p)
    if not verify:
        return len(got)

    have = local_rows(got)
    extra = [f for f in files if f not in set(s.selected)]
    rng = random.Random(f"{seed}:{s.repo}:topup")
    rng.shuffle(extra)
    while have < s.target_rows and extra:
        f = extra.pop()
        p = _hf_retry(
            f"top-up {s.repo}:{f}",
            lambda f=f: hf_hub_download(
                s.repo, f, revision=REVISIONS.get(s.repo), repo_type="dataset", token=token, local_dir=dest
            ),
        )
        got.append(p)
        have = local_rows(got)
        print(f"  {s.repo}: topping up -> {have:,}/{s.target_rows:,} rows", flush=True)
    if have < s.target_rows:
        print(
            f"  WARNING {s.repo}: only {have:,} rows available (< {s.target_rows:,} needed). "
            f"interleave stopping_strategy='all_exhausted' will REPEAT this source.",
            flush=True,
        )
    else:
        print(f"  {s.repo}: {have:,} rows on disk (target {s.target_rows:,})", flush=True)
    return len(got)


# ── Source resolution ────────────────────────────────────────────────────────────────────


def sources_from_dataset_cfg(name: str) -> List[SourcePlan]:
    """Read hf_name + weight out of configs/dataset/<name>.yaml via Hydra.

    Compose the training defaults to resolve the same source repositories and weights.
    """
    from hydra import compose, initialize_config_dir

    root = Path(__file__).resolve().parents[2]
    with initialize_config_dir(config_dir=str(root / "configs"), version_base="1.2"):
        cfg = compose(config_name="experiments/train", overrides=[f"dataset={name}"])
    srcs = cfg.dataset.get("sources") or {}
    if not srcs:
        raise SystemExit(f"dataset '{name}' has no `sources:` (single-source configs use --repos)")
    return [SourcePlan(repo=s["hf_name"], weight=float(s.get("weight", 1.0))) for s in srcs.values()]


def sources_from_args(specs: List[str]) -> List[SourcePlan]:
    out = []
    for spec in specs:
        repo, _, w = spec.partition("=")
        out.append(SourcePlan(repo=repo, weight=float(w) if w else 1.0))
    return out


# ── main ─────────────────────────────────────────────────────────────────────────────────


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Download an epoch-sized, source-balanced subset of HF parquet shards.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--dataset", help="Hydra dataset config name (reads its sources + weights)")
    src.add_argument("--repos", nargs="+", metavar="REPO[=WEIGHT]", help="explicit repo list")

    ap.add_argument("--steps", type=int, default=100_000, help="training steps to cover")
    ap.add_argument("--batch-size", type=int, default=16, help="per-step examples")
    ap.add_argument(
        "--total-rows", type=int, default=None, help="rows to cover (overrides --steps x --batch-size)"
    )
    ap.add_argument(
        "--headroom",
        type=float,
        default=1.25,
        help="over-provision factor; shards vary in rows and a short source silently repeats",
    )
    ap.add_argument(
        "--select",
        choices=["random", "head"],
        default="random",
        help="'random' = seeded sample (unbiased); 'head' = files[:n] (what precache_hf.sh does)",
    )
    ap.add_argument("--seed", type=int, default=42, help="shard-selection seed (deterministic => resumable)")
    ap.add_argument(
        "--out",
        default=os.environ.get("GROUND_HF_PARQUET", "~/hf_parquet"),
        help="output root; pass as GROUND_HF_PARQUET at train time",
    )
    ap.add_argument("--plan", action="store_true", help="print the plan and exit; downloads nothing")
    ap.add_argument("--max-gb", type=float, default=None, help="abort if the plan exceeds this many GB")
    ap.add_argument(
        "--min-free-gb",
        type=float,
        default=5.0,
        help="abort if the plan would leave less than this much free disk",
    )
    ap.add_argument(
        "--no-verify", action="store_true", help="skip the post-download row verification + top-up"
    )
    args = ap.parse_args(argv)

    token = os.environ.get("HF_TOKEN")
    out_root = os.path.expanduser(args.out)
    total_rows = args.total_rows or (args.steps * args.batch_size)

    sources = sources_from_dataset_cfg(args.dataset) if args.dataset else sources_from_args(args.repos)

    from huggingface_hub import HfApi

    api = HfApi()

    print(
        f"Sizing for {total_rows:,} rows ({args.steps:,} steps x {args.batch_size})"
        if not args.total_rows
        else f"Sizing for {total_rows:,} rows",
        flush=True,
    )
    print(
        f"Sources: {len(sources)}  select={args.select} seed={args.seed} "
        f"headroom={args.headroom}x  out={out_root}\n",
        flush=True,
    )

    files_by_repo: Dict[str, List[str]] = {}
    for s in sources:
        files_by_repo[s.repo] = list_parquet(api, s.repo, token)
        s.total_shards = len(files_by_repo[s.repo])
        s.total_rows, s.total_bytes = repo_totals(api, s.repo, token, files_by_repo[s.repo])
        if not s.total_rows:
            raise SystemExit(f"could not determine row count for {s.repo}")

    build_plan(sources, total_rows, args.headroom, args.select, args.seed, files_by_repo)
    print()
    print(format_plan(sources, total_rows, args.headroom))
    print()

    plan_gb = sum(s.est_bytes for s in sources) / 1e9
    if args.max_gb and plan_gb > args.max_gb:
        raise SystemExit(f"plan is {plan_gb:.1f} GB > --max-gb {args.max_gb}")
    free_gb = shutil.disk_usage(os.path.dirname(out_root) or "/").free / 1e9
    print(f"disk: {free_gb:.1f} GB free; plan needs ~{plan_gb:.1f} GB", flush=True)
    if free_gb - plan_gb < args.min_free_gb:
        raise SystemExit(
            f"would leave {free_gb - plan_gb:.1f} GB free (< --min-free-gb {args.min_free_gb}). "
            f"Free space or lower --steps/--headroom."
        )

    if args.plan:
        print("\n--plan: nothing downloaded.")
        return 0

    os.makedirs(out_root, exist_ok=True)
    for s in sources:
        print(f"\n=== {s.repo}: {len(s.selected)} shards ===", flush=True)
        download_source(
            s, out_root, token, api, files_by_repo[s.repo], args.select, args.seed, verify=not args.no_verify
        )

    print(f"\nDONE -> {out_root}")
    print(f"Launch with:  HF_HUB_OFFLINE=1 GROUND_HF_PARQUET={out_root}")
    print("(BOTH are required: qa.py's offline branch is gated on HF_HUB_OFFLINE==1.)")
    return 0
