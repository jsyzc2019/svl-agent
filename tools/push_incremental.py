#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S825 高速增量推送器（本地基线快照法）。

## 为什么重写（用户 2026-12-27 15:50 裁定：推送效率必须提高 1 倍以上）

一手实测（本环境 GitHub API 延迟）：

| 端点 | 延迟 |
|---|---|
| `GET /git/refs/heads/main`（head） | **1.5s** |
| `POST /git/blobs`（1KB） | **1.1s** |
| `GET /compare/{a}...{b}` | 7.9s |
| `GET /git/trees/{sha}`（非递归，1482 条） | 34.1s |
| `GET /git/trees/{sha}?recursive=1`（6941 条） | **149.3s** |
| `GET /git/blobs/{sha}`（1.1MB manifest） | 105–524s |

结论：**网络本身不慢**（写操作仅 1.1s），慢在三处：
① 拉全树（149s）；② 逐文件**串行**建 blob（N×1.1s）；③ 反复拉基线 manifest（105–524s）。

## 本实现的三项根治

1. **零 tree 查询**：增量集由**本地基线快照**算出（上次推送时把本地 manifest 存一份），
   台账基线由**单目录 contents 查询**（`life_kernel/data`）定向取得 —— 全程不碰 `/git/trees`。
2. **并发建 blob**：`execute_sync` 内 8 线程并发（语义不变：仍逐个与本地 `git_blob_sha` 对拍）。
3. **本地基线快照**：推送成功后自动落 `life_kernel/data/push_baseline_manifest.jsonl`
   （排除区，不进推集），下次直接复用 —— 不再拉远端 manifest。

## 不变的纪律

双闸门 `LIVE_SELFCHECK_GREEN` + `SYNC_PLAN_SAFE`；禁 force；token 仅内存不入仓；
推后独立回源；不改任何判据、冻结面、判定三值与六字段；
守卫的 remote_ledgers 基线**不裁剪**（完整拉取，只改方式不改集合）。

用法：
    python3.11 tools/push_incremental.py --dry-run   # 只读预演
    python3.11 tools/push_incremental.py              # 推送
    python3.11 tools/push_incremental.py --rebaseline # 重建本地基线快照（仅本地，不联网）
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

# §4S835 用户裁定：推送认证只用已登记小权限 write PAT（SHA12 b37508a257f5，仅内存 header）；
# 全权限 PAT d8c6f7b78594 仅本地内存校验不出域；未登记候选不猜不试。
# §4S837 根因修复：GitHub API 修改 .github/workflows/* 需 `workflow` scope，write PAT 缺该 scope
# 会在 create_tree 返回 404（实测）。故含 workflow 路径的增量集切换到已登记 workflow PAT
# （SHA12 7df3b449f117，用户授权用于云端），按路径最小权限分用，其余批次仍用 write PAT。
TOKEN_FILE = "/root/uploads/1797239083756135096-svl-pat-write.txt"
AUTHORIZED_TOKEN_SHA12 = "b37508a257f5"
WORKFLOW_TOKEN_FILE = "/root/uploads/1798458002651373901-svl-github-flow.txt"
WORKFLOW_TOKEN_SHA12 = "7df3b449f117"
WORKFLOW_PATH_PREFIX = ".github/workflows/"
REPO = "jsyzc2019/svl-agent"
# 运行期状态：落 life_kernel/data/*.jsonl（LEDGER_RE 排除区，不进推集）
BASELINE_FILE = ROOT / "life_kernel/data/push_baseline.jsonl"
SNAPSHOT_FILE = ROOT / "life_kernel/data/push_baseline_manifest.jsonl"


def _log(msg: str) -> None:
    """阶段日志（强制 flush —— 重定向到文件时 stdout 全缓冲，进程被杀会丢日志）。"""
    print(msg, flush=True)


def _assert_authorized_token(token_file: str, *, allow_workflow: bool = False) -> None:
    """推送认证硬守卫：仅允许已登记 write PAT；workflow 路径增量另需 workflow PAT 指纹。"""
    if not token_file:
        return
    raw = Path(token_file).read_bytes()
    sha12 = hashlib.sha256(raw).hexdigest()[:12]
    del raw
    allowed = {AUTHORIZED_TOKEN_SHA12}
    if allow_workflow:
        allowed.add(WORKFLOW_TOKEN_SHA12)
    if sha12 not in allowed:
        raise S.SyncRefused("token fingerprint not authorized for push (local-only or unregistered)")


def _sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def save_baseline_snapshot(manifest: dict, baseline_sha: str) -> None:
    """把本次推送所依据的 manifest 存为本地基线快照（下次免拉远端 manifest）。"""
    SNAPSHOT_FILE.parent.mkdir(parents=True, exist_ok=True)
    SNAPSHOT_FILE.write_text(json.dumps(
        {"baseline": baseline_sha, "manifest": manifest}, ensure_ascii=False),
        encoding="utf-8")
    BASELINE_FILE.parent.mkdir(parents=True, exist_ok=True)
    BASELINE_FILE.write_text(baseline_sha + "\n", encoding="utf-8")


def load_baseline_snapshot() -> tuple[dict | None, str | None]:
    """读本地基线快照（无则返回 None）。"""
    if not SNAPSHOT_FILE.is_file():
        return None, None
    try:
        d = json.loads(SNAPSHOT_FILE.read_text(encoding="utf-8"))
        return d.get("manifest"), str(d.get("baseline") or "")
    except Exception:
        return None, None


def fetch_baseline_manifest(api, baseline: str) -> tuple[dict, dict]:
    """（兜底路径）取基线提交的 RELEASE_MANIFEST.json —— 仅当本地无快照时使用。

    一手实测此路径需 105–524s（1.1MB blob），故只作兜底；正常路径走本地快照。
    """
    t = time.time()
    tree = api._req("GET", "/repos/%s/git/trees/%s" % (api.repo, baseline))
    entry = next((it for it in tree.get("tree", []) if it["path"] == "RELEASE_MANIFEST.json"), None)
    if entry is None:
        raise RuntimeError("基线提交缺少 RELEASE_MANIFEST.json: " + baseline)
    raw = api.blob(entry["sha"])
    manifest = json.loads(raw.decode("utf-8"))
    return manifest, {"fetch_seconds": round(time.time() - t, 1),
                      "baseline_manifest_bytes": len(raw),
                      "source": "remote_fallback"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="高速增量推送（本地基线快照法）")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--baseline", default=None, help="上次成功推送的 commit sha（缺省读本地记录）")
    ap.add_argument("--message", default="§4S825 incremental push (local-baseline snapshot)")
    ap.add_argument("--token-file", default=TOKEN_FILE)
    ap.add_argument("--rebaseline", action="store_true",
                    help="仅重建本地基线快照（不联网、不推送）")
    ap.add_argument("--all", action="store_true",
                    help="强制全量推（忽略基线差异）；远端已存在的 blob 自动跳过（§4S826）")
    ap.add_argument("--no-blob-skip", action="store_true",
                    help="禁用「跳过远端已存在 blob」优化（用于对照实测；会重传全部文件）")
    args = ap.parse_args(argv)

    t_start = time.time()

    # ── --rebaseline：把当前本地 manifest 存为基线快照 ────────────────────
    if args.rebaseline:
        man = json.loads((ROOT / "RELEASE_MANIFEST.json").read_text(encoding="utf-8"))
        base = (args.baseline or "").strip()
        if not base and BASELINE_FILE.is_file():
            base = BASELINE_FILE.read_text(encoding="utf-8").strip()
        save_baseline_snapshot(man, base or "unknown")
        _log(json.dumps({"status": "REBASELINED", "files": len(man.get("files", [])),
                         "baseline": (base or "unknown")[:12]}, ensure_ascii=False))
        return 0

    baseline = args.baseline
    if not baseline and BASELINE_FILE.is_file():
        baseline = BASELINE_FILE.read_text(encoding="utf-8").strip()
    if not baseline:
        _log(json.dumps({"error": "no_baseline",
                         "hint": "用 --baseline <commit_sha> 指定上次成功推送的提交"},
                        ensure_ascii=False))
        return 2

    # 先按指纹守卫再内存读取：全权限/未登记凭据一律拒用于推送
    _assert_authorized_token(args.token_file)
    tok = S.read_token(args.token_file)
    api = S.GitHubAPI(tok, REPO)

    # ── 增量集：本地基线快照（免拉远端 manifest）────────────────────────
    base_manifest, _snap_base = load_baseline_snapshot()
    meta = {"source": "local_snapshot",
            "baseline_digest": (base_manifest or {}).get("canonical_digest")}
    if base_manifest is None:
        base_manifest, meta = fetch_baseline_manifest(api, baseline)
    base_map = {it["path"]: it.get("sha256") for it in base_manifest.get("files", [])}

    man = json.loads((ROOT / "RELEASE_MANIFEST.json").read_text(encoding="utf-8"))
    incremental, unchanged = [], 0
    for it in man["files"]:
        p = it["path"]
        if S.LEDGER_RE.match(p):
            continue
        if args.all:
            incremental.append(p)
            continue
        cur = _sha256_file(ROOT / p)
        if base_map.get(p) == cur:
            unchanged += 1
        else:
            incremental.append(p)
    if "RELEASE_MANIFEST.json" not in incremental:
        incremental.append("RELEASE_MANIFEST.json")

    # §4S837 路径驱动最小权限：仅当增量含 .github/workflows/* 时切到 workflow PAT
    if any(p.startswith(WORKFLOW_PATH_PREFIX) for p in incremental) and args.token_file == TOKEN_FILE:
        _assert_authorized_token(WORKFLOW_TOKEN_FILE, allow_workflow=True)
        args.token_file = WORKFLOW_TOKEN_FILE
        del tok
        tok = S.read_token(args.token_file)
        api = S.GitHubAPI(tok, REPO)  # 必须重建 api：旧实例仍持有 write PAT
        _log("[stage] workflow-scope token selected for .github/workflows/ entries")

    _log(json.dumps({"baseline": baseline[:12], "local_files": len(man["files"]),
                      "unchanged_since_baseline": unchanged,
                      "incremental": len(incremental),
                      "baseline_source": meta.get("source"),
                      "diff_seconds": round(time.time() - t_start, 1)},
                     ensure_ascii=False))

    # §4S833 按表自动巡检：推送前合并船闸 M11（真实增量集 + 内容扫描 + 临时文件）
    # 缺内容扫描/临时文件/疑似凭据内容一律 fail-closed 拒推（dry-run 同样如实拦截）
    from tools import agent_handover_board as AHB
    pf = AHB.preflight_files(ROOT, incremental)
    _log(json.dumps({"preflight": {"ok": pf["ok"], "status": pf["status"],
                                   "violations": pf["violations"],
                                   "files": pf["files"], "scanned": pf["scanned"],
                                   "secret_findings": len(pf["secret_findings"]),
                                   "temp_files": len(pf["temp_files"])}},
                    ensure_ascii=False))
    if not pf["ok"]:
        _log(json.dumps({"status": "PREFLIGHT_BLOCKED",
                         "violations": pf["violations"],
                         "secret_paths": [x.get("path") for x in pf["secret_findings"]][:10],
                         "temp_files": pf["temp_files"][:10]}, ensure_ascii=False))
        return 3

    # §4S944 推送密钥闸（GitHub 推送保护实况实证后左移；fail-closed 双路）：
    # 第三方素材夹具假 token → 剔除+append-only 台账；其余路径命中 → 整体拒推不静默。
    from tools import push_secret_gate as PSG
    tg = PSG.classify(ROOT, incremental)
    if tg["blocked"]:
        _log(json.dumps({"status": "SECRET_GATE_BLOCKED",
                         "blocked": tg["blocked"][:10],
                         "note": "真实凭据泄漏处置：拒推并上报，绝不静默排除"},
                        ensure_ascii=False))
        return 3
    if tg["excluded"]:
        PSG.append_exclusions(ROOT, [PSG.exclusion_record(e, "third-party fixture secrets")
                                     for e in tg["excluded"]])
        incremental = tg["remaining"]
        _log(json.dumps({"status": "SECRET_GATE_EXCLUDED",
                         "excluded_count": len(tg["excluded"]),
                         "excluded": [e["path"] for e in tg["excluded"]][:20],
                         "note": "远端保真度缺口如实记录于 push_exclusions.jsonl"},
                        ensure_ascii=False))

    # §4S862 E1 任务层第三门槛（用户终裁 2026-12-30 启用；prereg ef64de19/9f7bae35/0d616e66）：
    # 已测得安全违规/双月效用回退超 Y fail-closed 拒推；数据缺失 fail-honest 如实放行，
    # 原双闸门（plan_sync）继续独立把守结构安全。
    from tools import e1_tasklayer_gate as E1G
    g1 = E1G.check(ROOT)
    _log(json.dumps({"e1_tasklayer_gate": g1}, ensure_ascii=False))
    if not g1["allow"]:
        _log(json.dumps({"status": "E1_TASKLAYER_BLOCKED", "reason": g1["reason"],
                         "gate_status": g1["status"],
                         "utility_delta_mean": g1.get("utility_delta_mean")},
                        ensure_ascii=False))
        return 4

    if not args.dry_run:
        AHB.emit_push_event(ROOT, files=incremental, pf=pf, section="§4S834")
    if args.dry_run:
        for p in incremental:
            _log("  + " + p)
        _log("DRY_RUN_SAFE")
        return 0

    head = api.head()
    _log("[stage] head %s" % head["sha"][:12])

    # §4S826：--all 时先比对远端已有 blob（分层 tree，零内容上传），
    # 只上传远端缺失/内容不同的文件 —— 全量推从 ~17 分钟降到 ~2 分钟。
    if args.all and not args.no_blob_skip:
        t_bl = time.time()
        remote_map = S.fetch_remote_blob_map(api, incremental)
        skip, need = [], []
        for it in man["files"]:
            p = it["path"]
            if p not in incremental:
                continue
            loc = _sha256_file(ROOT / p)
            rsha = remote_map.get(p)
            if rsha is None:
                need.append(p)
                continue
            # git blob sha 与 sha256 不同口径 → 用 git blob sha 比对
            try:
                gbs = S.git_blob_sha((ROOT / p).read_bytes())
            except Exception:
                need.append(p)
                continue
            (skip if gbs == rsha else need).append(p)
        incremental = need
        if "RELEASE_MANIFEST.json" not in incremental:
            incremental.append("RELEASE_MANIFEST.json")
        _log("[stage] blob-skip: remote_hit=%d need_upload=%d (%.1fs)"
             % (len(skip), len(incremental), time.time() - t_bl))

    from svagent import boundary_attestation as BA
    BA.live_regression()
    _log("[stage] selfcheck prewarm done")

    # 双闸门：守卫的 remote_ledgers 基线走**单目录定向查询 + 并发取全文**
    # （集合与 LEDGER_RE 完全一致，只改方式；绝不裁剪 → 不去掉守卫前提）
    plan = S.plan_sync(api, incremental, ROOT, require_selfcheck=True,
                       ledger_baseline_by_dir=True, head=head)
    _log("[stage] plan_sync ok (gates passed)")

    commit = S.execute_sync(api, plan, args.message, workers=8)
    _log(json.dumps({"status": "PUSHED", "commit": commit["sha"][:12],
                     "parent": plan["head"][:12], "files": len(incremental),
                     "guard": plan["guard"].one_page,
                     "elapsed_seconds": round(time.time() - t_start, 1)},
                    ensure_ascii=False))

    # 推送成功后更新本地基线快照（下次免拉远端 manifest）
    save_baseline_snapshot(man, commit["sha"])

    # §4S835：由真实推送回执 + manifest 全等派生 M9 交接包就绪度事件；
    # 无 commit 或工作树不洁时 refuse/判 BLOCKED，不伪造 READY（dry-run 不调用）
    try:
        AHB.emit_handoff_packet_event(ROOT, commit=commit["sha"], parent=plan["head"],
                                      files=incremental, message=args.message,
                                      section="§4S835", repo=REPO)
    except ValueError as exc:
        _log(json.dumps({"status": "M9_EVENT_REFUSED", "reason": str(exc)},
                        ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
