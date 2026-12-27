#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S824 增量推送器（manifest 基线法）：绕开 GitHub API 全树拉取的性能瓶颈。

## 为什么需要它（一手实测）

本仓 6384 文件时，GitHub API 在本环境的响应严重劣化：
- `GET /git/trees/{sha}?recursive=1`（全树）：**59s → 190s** 波动，吃满推送总预算 → 反复超时；
- `GET /git/blobs/{sha}`（1.1MB manifest）：**105s**；
- `GET /git/trees/{sha}`（非递归顶层，1481 条目）：13–29s；
- `GET /contents/{dir}`：约 1.5s/目录（×518 目录 ≈ 13 分钟，不可行）；
- `GET /compare/{a}...{b}`：**3.4s**（最快）。

## 方法（零遍历、语义不变）

`RELEASE_MANIFEST.json` 本身逐文件记录了 **sha256**（不是 git blob sha）。
取**上次成功推送的那个提交**的 manifest 作为**基线**，再对本地每个文件重算 sha256：

- 本地 sha256 == 基线 sha256 → 该文件自上次推送以来本地未变 → **不推**；
- 不等或基线中不存在 → 本地已变/新增 → **推**；
- 运行期台账按 `LEDGER_RE` 本就不进推集。

推集语义与 `tools/sync_via_api.py` 的既有增量语义**完全一致**，只是把"远端 blob sha 比对"
换成"基线 manifest sha256 比对"，从而把 O(仓库文件数) 次 API 调用降为 **O(1) 次**。

纪律不变：双闸门 `LIVE_SELFCHECK_GREEN` + `SYNC_PLAN_SAFE`、禁 force、token 仅内存不入仓、
推后独立回源；不改任何判据、冻结面、判定三值与六字段。

用法：
    python3.11 tools/push_incremental.py --dry-run   # 只读预演
    python3.11 tools/push_incremental.py              # 推送
    python3.11 tools/push_incremental.py --baseline <commit_sha>
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import sync_via_api as S  # noqa: E402

TOKEN_FILE = "/root/uploads/1798261156776172844-svl-github-all.txt"
REPO = "jsyzc2019/svl-agent"


def _log(msg: str) -> None:
    """阶段日志（强制 flush —— 重定向到文件时 stdout 全缓冲，进程被杀会丢日志）。"""
    print(msg, flush=True)


def _sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def fetch_baseline_manifest(api, baseline: str) -> tuple[dict, dict]:
    """取基线提交的 RELEASE_MANIFEST.json（经 git tree + blob，避免 contents 的 1MB 限制）。"""
    t = time.time()
    tree = api._req("GET", "/repos/%s/git/trees/%s" % (api.repo, baseline))
    entry = next((it for it in tree.get("tree", []) if it["path"] == "RELEASE_MANIFEST.json"), None)
    if entry is None:
        raise RuntimeError("基线提交缺少 RELEASE_MANIFEST.json: " + baseline)
    raw = api.blob(entry["sha"])
    manifest = json.loads(raw.decode("utf-8"))
    return manifest, {"tree_seconds": round(time.time() - t, 1),
                      "baseline_manifest_bytes": len(raw),
                      "baseline_digest": manifest.get("canonical_digest")}


def remote_changed_since(api, base_sha: str, head_sha: str) -> dict:
    """自基线以来远端被改动的文件（云端 run 的运行期台账写入等）。"""
    try:
        d = api._req("GET", "/repos/%s/compare/%s...%s" % (api.repo, base_sha, head_sha))
    except Exception as exc:
        return {"_error": type(exc).__name__}
    return {f["filename"]: f.get("sha") for f in d.get("files", [])}


def fetch_ledger_tree_map(api, base_tree: str) -> dict:
    """只取远端运行期台账（LEDGER_RE 匹配）的 blob sha。

    守卫 `check_sync_plan_guard` 只需 remote_ledgers 基线（即 data/*.jsonl）；
    本仓文件数增长后全树 API 实测 59–190s，而 life_kernel/data 目录一次 contents 查询即可。
    非台账文件不进 tree_map —— 守卫不读它们，语义不变。
    """
    out: dict[str, str] = {}
    for d in ("life_kernel/data",):
        try:
            data = api._req("GET", "/repos/%s/contents/%s?ref=main" % (api.repo, d))
        except Exception:
            continue
        for it in data:
            path = "%s/%s" % (d, it.get("name", ""))
            if it.get("type") == "file" and S.LEDGER_RE.match(path):
                out[path] = it["sha"]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="manifest 基线法增量推送")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--baseline", default=None,
                    help="上次成功推送的 commit sha（缺省用本地 .push_baseline 记录）")
    ap.add_argument("--message", default="§4S824 incremental push via manifest-baseline diff")
    ap.add_argument("--token-file", default=TOKEN_FILE)
    args = ap.parse_args(argv)

    baseline_file = ROOT / "life_kernel/data/push_baseline.jsonl"
    baseline = args.baseline
    if not baseline and baseline_file.is_file():
        baseline = baseline_file.read_text(encoding="utf-8").strip()
    if not baseline:
        print(json.dumps({"error": "no_baseline",
                          "hint": "用 --baseline <commit_sha> 指定上次成功推送的提交"}, ensure_ascii=False))
        return 2

    _log("[stage] start")
    tok = S.read_token(args.token_file)
    api = S.GitHubAPI(tok, REPO)
    head = api.head()
    head_sha = head["sha"]
    _log("[stage] head ok " + head_sha[:12])

    # 基线 manifest 本地缓存：取一次（实测 120s）后复用，后续增量只需 1 次 API
    cache = ROOT / "life_kernel/data/push_baseline_manifest.jsonl"
    meta = {}
    if cache.is_file():
        try:
            cached = json.loads(cache.read_text(encoding="utf-8"))
            # baseline 比较用短 sha 前缀（缓存里存的是短 sha，命令行可能给完整 sha）
            cb = str(cached.get("baseline") or "")
            if cb and baseline.startswith(cb) or cb.startswith(baseline):
                base_manifest = cached["manifest"]
                meta = {"baseline_manifest_bytes": cached.get("bytes"),
                        "baseline_digest": base_manifest.get("canonical_digest"),
                        "source": "local_cache"}
            else:
                base_manifest = None
        except Exception:
            base_manifest = None
    else:
        base_manifest = None
    if base_manifest is None:
        base_manifest, meta = fetch_baseline_manifest(api, baseline)
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps({"baseline": baseline, "bytes": meta.get("baseline_manifest_bytes"),
                                     "manifest": base_manifest}, ensure_ascii=False), encoding="utf-8")
        meta["source"] = "fetched"
    base_map = {it["path"]: it.get("sha256") for it in base_manifest.get("files", [])}

    _log("[stage] baseline manifest ready")
    man = json.loads((ROOT / "RELEASE_MANIFEST.json").read_text(encoding="utf-8"))

    incremental, unchanged = [], 0
    for it in man["files"]:
        p = it["path"]
        if S.LEDGER_RE.match(p):
            continue
        cur = _sha256_file(ROOT / p)
        if base_map.get(p) == cur:
            unchanged += 1
        else:
            incremental.append(p)
    if "RELEASE_MANIFEST.json" not in incremental:
        incremental.append("RELEASE_MANIFEST.json")

    remote_changed = remote_changed_since(api, baseline, head_sha)
    report = {
        "baseline": baseline[:12], "head": head_sha[:12],
        "baseline_manifest": meta,
        "local_files": len(man["files"]), "unchanged_since_baseline": unchanged,
        "incremental": len(incremental),
        "remote_changed_since_baseline": len(remote_changed),
        "remote_changed_paths": sorted(remote_changed)[:8],
        "head_advanced_by_cloud": head_sha[:12] != baseline[:12],
    }
    _log(json.dumps(report, ensure_ascii=False))

    if args.dry_run:
        for p in incremental:
            _log("  + " + p)
        _log("DRY_RUN_SAFE")
        return 0

    _log("[stage] diff done, incremental=%d" % len(incremental))
    from svagent import boundary_attestation as BA
    BA.live_regression()
    _log("[stage] selfcheck prewarm done")
    # 守卫只需远端运行期台账（LEDGER_RE 匹配）的 blob sha → 只取 life_kernel/data 目录，
    # 绕开全树拉取（实测 59–190s）。守卫语义不变（remote_ledgers 基线一致）。
    ledger_tree_map = fetch_ledger_tree_map(api, head["commit"]["tree"]["sha"])
    _log("[stage] ledger tree map ok (%d entries)" % len(ledger_tree_map))
    plan = S.plan_sync(api, incremental, ROOT, require_selfcheck=True,
                       tree_map=ledger_tree_map)
    _log("[stage] plan_sync ok (gates passed)")
    commit = S.execute_sync(api, plan, args.message)
    _log(json.dumps({"status": "PUSHED", "commit": commit["sha"][:12],
                     "parent": plan["head"][:12], "files": len(incremental),
                     "guard": plan["guard"].one_page}, ensure_ascii=False))
    # 记录基线（供下次增量），写入排除区，不进 manifest
    baseline_file.parent.mkdir(parents=True, exist_ok=True)
    baseline_file.write_text(commit["sha"] + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
