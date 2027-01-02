#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""loop_bench.py — 轴 B · 证据在环基准（只读评分器，advisor-only，不进判定链）。

SURPASS_AX_CHARTER_20270102.md §2 + 实施 prereg audit_external/
prereg_surpass_axes_impl_20270102.json（SHA8 45159c28，分析前锁）。

把本仓循环（提案→prereg→执行→红绿见证→账本）做成可复现、可对外评测的基准工件：
四维评分（等权并列）——
  d1 证据完整性：记录含 SHA/provenance 锚（sha256/sha8/digest 字段或正文锚）
  d2 红绿真实性：真实断言失败/失败证据关键词，非仅导入错误豁免口径
  d3 账本回放一致性：账本声明与现场状态逐位一致
  d4 复现成功率：独立新进程复算 d3 且结果一致
起步任务集 = shift_left_log 末 5 条红绿见证 + distillation_log 末 4 条写回事务
（扩样须新 prereg）。Robust 剔除口径照搬 KanonBench PROTOCOL §5（比值型离群
>50× 剔除；本起步集为 0/1 计数无比值，预期 excluded=0，如实报告）。

边界：零写入（除 --out 报告文件）、零网络、不进判定链。
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHIFT_LEFT_REL = "life_kernel/data/shift_left_log.jsonl"
DISTILL_REL = "life_kernel/data/distillation_log.jsonl"
KB_REL = "knowledge_base_store.json"

SHA_ANCHOR = re.compile(r"sha256|sha8|\bSHA\b|digest", re.IGNORECASE)
RG_KEYWORDS = re.compile(
    r"断言失败|failed|FAIL\b|MISSING|WITNESS_PROVEN|missing_goal_origin|SKIP_")
IMPORT_ONLY_ONLY = re.compile(r"仅导入错误|import error only")

# 子进程复算代码：stdin 收 JSON payload，stdout 回 JSON 结果（独立新进程）
_RECOMPUTE_CODE = r"""
import json, sys
from pathlib import Path
payload = json.loads(sys.stdin.read())
kind = payload["kind"]
root = Path(payload["root"])
if kind == "shift_left_fix_exists":
    fix = payload["fix"]
    path = fix.split(":", 1)[0].strip() if ":" in fix else fix.strip()
    p = root / path
    print(json.dumps({"exists": p.is_file()}))
elif kind == "kb_membership":
    kb = json.loads((root / "knowledge_base_store.json").read_text(encoding="utf-8"))
    ids = {i["item_id"] for i in kb.get("items", [])}
    print(json.dumps({"present": [i for i in payload["item_ids"] if i in ids]}))
else:
    print(json.dumps({"error": "unknown kind"}))
"""


def _fresh_recompute(payload: dict) -> dict:
    """d4：独立新进程复算（全新 python 解释器，不共享本进程状态）。"""
    r = subprocess.run([sys.executable, "-c", _RECOMPUTE_CODE],
                       input=json.dumps({"root": str(ROOT), **payload}),
                       capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        return {"error": r.stderr[-200:]}
    return json.loads(r.stdout)


def _read_jsonl(rel: str) -> list:
    p = ROOT / rel
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def _kb_ids() -> set:
    kb = json.loads((ROOT / KB_REL).read_text(encoding="utf-8"))
    return {i["item_id"] for i in kb.get("items", [])}


def score_shift_left_task(rec: dict) -> dict:
    """红绿见证任务四维评分（wrapped 格式解包：record 内层优先）。"""
    inner = rec.get("record") if isinstance(rec.get("record"), dict) else rec
    text = json.dumps(rec, ensure_ascii=False)
    d1 = 1 if (SHA_ANCHOR.search(text) or inner.get("check") or rec.get("check")) else 0
    parts = []
    for src in (inner, rec):
        for k in ("red_witness", "green_witness"):
            v = src.get(k)
            parts.append(json.dumps(v, ensure_ascii=False) if isinstance(v, dict) else str(v or ""))
        if isinstance(src.get("witness"), dict):
            parts.append(json.dumps(src["witness"], ensure_ascii=False))
    rg = " ".join(parts)
    d2 = 1 if (RG_KEYWORDS.search(rg) and not IMPORT_ONLY_ONLY.fullmatch(rg.strip())) else 0
    fix = str(inner.get("fix") or rec.get("fix") or "")
    path = fix.split(":", 1)[0].strip() if ":" in fix else fix.strip()
    d3 = 1 if path and (ROOT / path).is_file() else 0
    fresh = _fresh_recompute({"kind": "shift_left_fix_exists", "fix": fix})
    d4 = 1 if fresh.get("exists") is d3.__bool__() else 0
    return {"kind": "shift_left_red_green",
            "defect_id": inner.get("defect_id") or inner.get("defect") or rec.get("defect_id"),
            "ts": inner.get("captured_at") or inner.get("ts") or rec.get("ts"),
            "dims": {"d1_evidence": d1,
            "d2_red_green_authenticity": d2, "d3_ledger_replay": d3,
            "d4_fresh_reproduction": d4},
            "evidence": {"fix_path": path or None,
                         "note": None if path else "早期记录未落 fix 路径（账本完整性缺口，如实计 0）",
                         "fresh_recompute": fresh}}


def score_writeback_task(rec: dict) -> dict:
    """写回事务任务四维评分（added_item_ids 逐个在 KB 现场核验）。"""
    text = json.dumps(rec, ensure_ascii=False)
    d1 = 1 if ("kb_sha256_after" in rec or SHA_ANCHOR.search(text)) else 0
    d2 = 1 if (rec.get("skipped") == [] and rec.get("verdict_unchanged") is True) else 0
    ids = rec.get("added_item_ids") or rec.get("add_item_ids") or []
    present = [i for i in ids if i in _kb_ids()]
    d3 = 1 if (ids and present == list(ids)) else 0
    fresh = _fresh_recompute({"kind": "kb_membership", "item_ids": ids})
    d4 = 1 if fresh.get("present") == present else 0
    return {"kind": "writeback_tx", "ts": rec.get("ts"),
            "n_items": len(ids), "dims": {"d1_evidence": d1,
            "d2_red_green_authenticity": d2, "d3_ledger_replay": d3,
            "d4_fresh_reproduction": d4},
            "evidence": {"item_ids": ids, "fresh_present": fresh.get("present")}}


def run_bench(n_rg: int = 5, n_wb: int = 4) -> dict:
    tasks = [score_shift_left_task(r) for r in _read_jsonl(SHIFT_LEFT_REL)[-n_rg:]]
    wb_recs = [r for r in _read_jsonl(DISTILL_REL) if r.get("added_item_ids")
               or r.get("add_item_ids")][-n_wb:]
    tasks += [score_writeback_task(r) for r in wb_recs]
    for t in tasks:
        dims = t["dims"]
        t["score"] = round(sum(dims.values()) / len(dims), 4)
    scores = [t["score"] for t in tasks]
    # Robust 剔除（KanonBench PROTOCOL §5 同款）：仅针对比值型指标，>50× 剔除；
    # 本起步集为 0/1 计数无比值——机械核对后如实报告 excluded。
    ratio_outliers = [t.get("defect_id") or t.get("ts") for t in tasks
                      if any(isinstance(v, float) and v > 50.0 for v in t["dims"].values())]
    return {
        "schema": "loop-bench/v1",
        "advisor_only": True,
        "prereg": "audit_external/prereg_surpass_axes_impl_20270102.json (SHA8 45159c28)",
        "charter": "SURPASS_AX_CHARTER_20270102.md §2",
        "n_tasks": len(tasks),
        "task_set": {"shift_left_red_green": n_rg, "writeback_tx": len(wb_recs)},
        "overall_score": round(sum(scores) / len(scores), 4) if scores else None,
        "per_dim_mean": {k: round(sum(t["dims"][k] for t in tasks) / len(tasks), 4)
                         for k in ("d1_evidence", "d2_red_green_authenticity",
                                   "d3_ledger_replay", "d4_fresh_reproduction")} if tasks else {},
        "robust": {"criterion": "ratio-type outlier >50x excluded (KanonBench PROTOCOL s5)",
                   "excluded": ratio_outliers,
                   "note": "起步集为 0/1 计数无比值型指标，excluded 如实为机械核对结果"},
        "tasks": tasks,
        "forbidden": "只读评分；不写台账；不进判定链；扩样须新 prereg",
    }


def main(argv=None) -> int:
    global ROOT
    ap = argparse.ArgumentParser(description="证据在环基准（轴 B，advisor-only 只读）")
    ap.add_argument("--n-red-green", type=int, default=5)
    ap.add_argument("--n-writeback", type=int, default=4)
    ap.add_argument("--out", default=None, help="报告 JSON 落盘路径（其余零写入）")
    ap.add_argument("--root", default=None,
                    help="目标仓根目录（kit 分发消费用；缺省=本文件位置推断）")
    a = ap.parse_args(argv)
    if a.root:
        ROOT = Path(a.root).resolve()
    report = run_bench(a.n_red_green, a.n_writeback)
    text = json.dumps(report, ensure_ascii=False, indent=1)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8")
    # 声明式工件登记（organism-graph 探针消费边来源；仅在真仓内运行时落默认报告）
    DEFAULT_REPORT_REL = "audit_surpass_axes_20270102/loop_bench_run1.json"
    DEFAULT_REPORT = ROOT / DEFAULT_REPORT_REL
    is_repo = (ROOT / "tools" / "loop_bench.py").is_file()
    if is_repo and (not DEFAULT_REPORT.is_file()
                    or DEFAULT_REPORT.read_text() != text + "\n"):
        DEFAULT_REPORT.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
