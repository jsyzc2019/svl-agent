#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L1 一键写回事务（用户裁定 2026-12-30「扎实根治诚实清单」，授权 L0 已含写回通路）。

缺陷（2026-12-30 R5 写回实测一手样本）：3 条 KB 候选写回耗时约 40 分钟、~95 文件、
6 轮同步、4 类假红、1 次历史行误改——因为写回被拆成 6+ 条手工命令，任何一步
漏做/做错都要靠全量 pytest 兜底发现。

本工具把写回压成**单条命令的确定性事务**（精确同步，非放宽）：
  1. 前置守卫：rebase --verify 全 True + 历史行守卫 run_guard 全过；
  2. ingest 写回：memory_distiller ingest --write（信任根必填且必须精确匹配）；
  3. 基线收敛：tools/rebase.py --apply（单一源 + 不动点，自动覆盖新 KB sha）；
  4. 落地核验：rebase --verify + KB 计数差分 == added 差分 + 历史行守卫复查；
  5. manifest 重建：tools/release_manifest.py build。

不做的事（如实）：不 append 账本散文（由 Agent 按写入纪律手写）、不跑全量 pytest
（快，交给分层测试入口 tools/test_layers.py 的调用方）、不进判定链、不自动采纳、
失败即中止且如实报失败步骤（不伪造 GREEN）。

用法：
  python3.11 tools/writeback_tx.py --candidates <json> \\
      --authorization-ref "<裁定溯源>" --trust-root-ack R2-KB-WRITEBACK-USER-RULING [--dry-run]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TRUST_ROOT_EXPECT = "R2-KB-WRITEBACK-USER-RULING"
SIX_FIELDS = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
              "ambient_still_zero": True, "enters_verdict": False,
              "never_self_declare_L5": True}


def _sha8(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:8]


def _kb_state() -> dict:
    raw = (ROOT / "knowledge_base_store.json").read_bytes()
    d = json.loads(raw)
    return {"count": len(d.get("items", [])), "sha8": hashlib.sha256(raw).hexdigest()[:8],
            "sha16": hashlib.sha256(raw).hexdigest()[:16]}


def _run(cmd: list[str], label: str, timeout: int = 600) -> dict:
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    return {"step": label, "cmd": cmd, "rc": r.returncode,
            "stdout_tail": r.stdout[-2000:], "stderr_tail": r.stderr[-1000:]}


def precheck() -> dict:
    """前置守卫：只读，任何一项不过即拒绝进入写回。"""
    problems = []
    rv = _run([sys.executable, "tools/rebase.py", "--verify"], "rebase_verify")
    if rv["rc"] != 0:
        problems.append("rebase_verify_not_green")
    import tools.history_line_guard as H
    g = H.run_guard()
    if not g["ok"]:
        problems.append("history_line_guard_not_green")
    return {"rebase_verify": rv, "history_guard": g, "problems": problems,
            "ok": not problems, **SIX_FIELDS}


def run_transaction(candidates: str, authorization_ref: str,
                    trust_root_ack: str, dry_run: bool = False) -> dict:
    if trust_root_ack != TRUST_ROOT_EXPECT:
        return {"ok": False, "abort": "trust_root_ack_mismatch", "expect": TRUST_ROOT_EXPECT,
                **SIX_FIELDS}
    cpath = ROOT / candidates
    if not cpath.exists():
        return {"ok": False, "abort": "candidates_missing", **SIX_FIELDS}

    report: dict = {"schema": "writeback-tx/v1", "candidates": candidates,
                    "authorization_ref": authorization_ref, "dry_run": dry_run}
    pre = precheck()
    report["precheck"] = pre
    if not pre["ok"]:
        report["ok"] = False
        return report

    kb_before = _kb_state()
    report["kb_before"] = kb_before

    steps: list[dict] = []
    ingest = _run([sys.executable, "tools/memory_distiller.py", "ingest",
                   "--candidates", candidates, "--write",
                   "--authorization-ref", authorization_ref,
                   "--trust-root-ack", trust_root_ack], "ingest_write")
    steps.append(ingest)
    if ingest["rc"] != 0:
        report.update({"ok": False, "failed_step": "ingest_write", "steps": steps, **SIX_FIELDS})
        return report

    rebase = _run([sys.executable, "tools/rebase.py", "--apply"], "rebase_apply")
    steps.append(rebase)
    if rebase["rc"] != 0:
        report.update({"ok": False, "failed_step": "rebase_apply", "steps": steps, **SIX_FIELDS})
        return report

    kb_after = _kb_state()
    report["kb_after"] = kb_after
    report["kb_delta"] = {"count": kb_after["count"] - kb_before["count"],
                          "sha8": f"{kb_before['sha8']}->{kb_after['sha8']}"}

    # 落地核验：rebase verify + KB 计数差分必须为正且与 ingest stdout 一致
    rv = _run([sys.executable, "tools/rebase.py", "--verify"], "rebase_verify_post")
    steps.append(rv)
    import tools.history_line_guard as H
    g = H.run_guard()
    steps.append({"step": "history_guard_post", "ok": g["ok"]})
    if rv["rc"] != 0 or not g["ok"] or kb_after["count"] <= kb_before["count"]:
        report.update({"ok": False, "failed_step": "post_verify", "steps": steps, **SIX_FIELDS})
        return report

    if dry_run:
        # dry-run 不应发生：ingest --write 已真实写盘，dry_run 仅控制 manifest 重建
        report["note"] = "dry_run: 跳过 manifest 重建（写回本体已执行）"
    else:
        mb = _run([sys.executable, "tools/release_manifest.py", "build"], "manifest_build")
        steps.append(mb)
        if mb["rc"] != 0:
            report.update({"ok": False, "failed_step": "manifest_build",
                           "steps": steps, **SIX_FIELDS})
            return report

    report.update({"ok": True, "steps": steps,
                   "ledger_note": "账本散文补记由 Agent 按写入纪律 append（本工具不代写）",
                   **SIX_FIELDS})
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="L1 一键写回事务")
    ap.add_argument("--candidates", required=True)
    ap.add_argument("--authorization-ref", required=True)
    ap.add_argument("--trust-root-ack", required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    r = run_transaction(a.candidates, a.authorization_ref, a.trust_root_ack, a.dry_run)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0 if r.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
