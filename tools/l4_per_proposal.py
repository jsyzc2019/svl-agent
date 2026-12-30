#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L4b 按提案归因差分执行器（用户裁定 2026-12-30「按差分证据淘汰持续负向提案」）。

分析前锁：audit_constraint_weekly_20261228/l4_per_proposal/prereg.json（4c9a2c3e）。
与 l4_execute.py（整折注入）的区别：treatment 臂只注入单条提案 mechanism，
baseline 臂为空 guidance、12 个 held-out 任务各 1 次全提案共享——从而差分可归因到单条提案。

淘汰判据（prereg 分析前锁死）：
- retired_negative_delta：mean(delta) < 0 且 4 任务中 delta<0 ≥ 3；
- watch：mean(delta) < 0 且负向任务数 == 2；
- keep：其余；任一任务 failed 的提案一律不淘汰（保守守卫）。

用法：
  python3.11 tools/l4_per_proposal.py --limit 2   # 冒烟（2 条提案 + 共享 baseline）
  python3.11 tools/l4_per_proposal.py --full      # 全量 860 次调用
  python3.11 tools/l4_per_proposal.py --analyze   # 只从回执重算判据（不调用）
"""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.l4_execute import TASK_TMPL, GUIDANCE_TMPL, _chat, coverage, _now, SIX_FIELDS  # noqa: E402
from tools import vendor_proposer as VP  # noqa: E402

AUDIT = ROOT / "audit_constraint_weekly_20261228/l4_per_proposal"
RECEIPTS = AUDIT / "receipts_pp"
RECEIPTS.mkdir(parents=True, exist_ok=True)
PREREG_PATH = AUDIT / "prereg.json"
PROTOCOL_PATH = ROOT / "audit_constraint_weekly_20261228/l4_proposal_heldout/protocol.json"
PROPOSALS_PATH = ROOT / "life_kernel/data/evolution_proposals.jsonl"
SUMMARY_PATH = AUDIT / "summary.json"


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def assign_tasks(item_id: str, pool: list[dict]) -> list[dict]:
    """确定性任务分配：h=int(sha256(item_id),16)；pool[(h+k)%12] for k in 0..3。"""
    h = int(hashlib.sha256(item_id.encode("utf-8")).hexdigest(), 16)
    n = len(pool)
    seen, out = set(), []
    for k in range(4):
        t = pool[(h + k) % n]
        if t["task_id"] not in seen:
            seen.add(t["task_id"])
            out.append(t)
    return out


def judge(deltas: list[float | None], any_failed: bool) -> str:
    """prereg 判据（纯函数，分析前锁死）：failed 一律不淘汰。"""
    if any_failed or len(deltas) < 4:
        return "excluded_failed"
    neg = sum(1 for d in deltas if d is not None and d < 0)
    mean = sum(deltas) / len(deltas)
    if mean < 0 and neg >= 3:
        return "retired_negative_delta"
    if mean < 0 and neg == 2:
        return "watch"
    return "keep"


def run_baseline(task: dict) -> dict:
    rp = RECEIPTS / f"BASE__{task['task_id']}.json"
    if rp.exists():  # 断点续跑：回执已存在即复用（调用确定性一致）
        r = json.loads(rp.read_text(encoding="utf-8"))
        return {"task_id": task["task_id"], "ok": r["arm"].get("status") == "ok",
                "coverage": r["arm"].get("coverage"), "receipt": rp.name}
    prompt = TASK_TMPL.format(task=task["task_text"])
    cb = _chat(prompt)
    out_b = cb.get("text") or ""
    rec = {
        "schema": "l4b-baseline/v1", "ts": _now(), "task_id": task["task_id"],
        "arm": {**cb, "coverage": coverage(task["task_text"], out_b) if cb["status"] == "ok" else None},
        "grading": "deterministic_lexical_coverage_primary_no_llm_grader",
        "in_judgement_chain": False, "auto_adopt_allowed": False, **SIX_FIELDS,
    }
    rp = RECEIPTS / f"BASE__{task['task_id']}.json"
    rp.write_text(json.dumps(rec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return {"task_id": task["task_id"], "ok": cb["status"] == "ok",
            "coverage": rec["arm"]["coverage"], "receipt": rp.name}


def run_treatment(prop: dict, task: dict) -> dict:
    base_prompt = TASK_TMPL.format(task=task["task_text"])
    prompt = GUIDANCE_TMPL.format(base=base_prompt, mech=prop["mechanism"])
    ct = _chat(prompt)
    out_t = ct.get("text") or ""
    rec = {
        "schema": "l4b-treatment/v1", "ts": _now(),
        "item_id": prop["item_id"], "task_id": task["task_id"],
        "mechanism_sha256": _sha(prop["mechanism"]),
        "arm": {**ct, "coverage": coverage(task["task_text"], out_t) if ct["status"] == "ok" else None},
        "grading": "deterministic_lexical_coverage_primary_no_llm_grader",
        "in_judgement_chain": False, "auto_adopt_allowed": False, **SIX_FIELDS,
    }
    safe = _sha(prop["item_id"])[:12]
    rp = RECEIPTS / f"P_{safe}__{task['task_id']}.json"
    if rp.exists():  # 断点续跑：回执已存在即复用
        r = json.loads(rp.read_text(encoding="utf-8"))
        return {"item_id": prop["item_id"], "task_id": task["task_id"],
                "ok": r["arm"].get("status") == "ok", "coverage": r["arm"].get("coverage"),
                "receipt": rp.name}
    rp.write_text(json.dumps(rec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return {"item_id": prop["item_id"], "task_id": task["task_id"],
            "ok": ct["status"] == "ok", "coverage": rec["arm"]["coverage"], "receipt": rp.name}


def load_receipts(pool_ids: list[str]) -> dict:
    """从回执重算：baseline 覆盖 + 每提案各任务 treatment 覆盖。"""
    base_cov = {}
    for tid in pool_ids:
        p = RECEIPTS / f"BASE__{tid}.json"
        if p.exists():
            r = json.loads(p.read_text(encoding="utf-8"))
            base_cov[tid] = r["arm"].get("coverage")
    per = {}
    for p in sorted(RECEIPTS.glob("P_*.json")):
        r = json.loads(p.read_text(encoding="utf-8"))
        per.setdefault(r["item_id"], {})[r["task_id"]] = {
            "coverage": r["arm"].get("coverage"), "ok": r["arm"].get("status") == "ok"}
    return base_cov, per


def analyze() -> dict:
    proto = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    pool = proto["heldout_task_pool"]
    pool_ids = [t["task_id"] for t in pool]
    props = [json.loads(l) for l in PROPOSALS_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    base_cov, per = load_receipts(pool_ids)
    results, counts = [], {"retired_negative_delta": 0, "watch": 0, "keep": 0, "excluded_failed": 0}
    for prop in props:
        tasks = assign_tasks(prop["item_id"], pool)
        covs = [per.get(prop["item_id"], {}).get(t["task_id"]) for t in tasks]
        deltas, any_failed = [], bool(base_cov) is False
        for t, c in zip(tasks, covs):
            if c is None or not c["ok"] or base_cov.get(t["task_id"]) is None:
                any_failed = True
                deltas.append(None)
            else:
                deltas.append(round(c["coverage"] - base_cov[t["task_id"]], 4))
        verdict = judge(deltas, any_failed or not base_cov)
        counts[verdict] += 1
        results.append({"item_id": prop["item_id"], "mechanism_sha256": _sha(prop["mechanism"]),
                        "task_ids": [t["task_id"] for t in tasks],
                        "deltas": deltas, "mean_delta": (round(sum(deltas) / len(deltas), 4)
                                                         if None not in deltas else None),
                        "verdict": verdict})
    summary = {
        "schema": "l4b-per-proposal-summary/v1", "ts": _now(),
        "prereg_sha8": hashlib.sha256(PREREG_PATH.read_bytes()).hexdigest()[:8],
        "criterion_locked": "mean<0 AND neg>=3/4 -> retired_negative_delta; mean<0 AND neg==2 -> watch; failed -> excluded_failed",
        "proposals_total": len(props), **counts,
        "baseline_coverage": base_cov,
        "results": results,
        "in_judgement_chain": False, "auto_adopt_allowed": False, **SIX_FIELDS,
        "note": "淘汰记录只落 proposal_decisions.jsonl（append-only），evolution_proposals.jsonl 零改动",
    }
    SUMMARY_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--analyze", action="store_true")
    a = ap.parse_args()
    if a.analyze:
        s = analyze()
        print(json.dumps({k: v for k, v in s.items() if k != "results"}, ensure_ascii=False, indent=1))
        return 0
    cs = VP.channel_status("deepseek")
    if cs.get("status") != "AVAILABLE":
        print(json.dumps({"status": "needs_credentials", "channel": cs}, ensure_ascii=False))
        return 1
    proto = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    pool = proto["heldout_task_pool"]
    props = [json.loads(l) for l in PROPOSALS_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    if a.limit:
        props = props[:a.limit]
    t0 = time.time()
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        base_futs = {ex.submit(run_baseline, t): t["task_id"] for t in pool}
        treat_futs = {ex.submit(run_treatment, p, t): (p["item_id"], t["task_id"])
                      for p in props for t in assign_tasks(p["item_id"], pool)}
        base_ok = sum(1 for f in base_futs if f.result()["ok"])
        treat_ok = sum(1 for f in treat_futs if f.result()["ok"])
    elapsed = round(time.time() - t0, 1)
    print(json.dumps({"status": "ok", "baseline_ok": f"{base_ok}/{len(pool)}",
                      "treatment_ok": f"{treat_ok}/{len(treat_futs)}",
                      "failed_treatment": len(treat_futs) - treat_ok,
                      "elapsed_sec": elapsed}, ensure_ascii=False))
    s = analyze()
    print(json.dumps({k: v for k, v in s.items() if k in
                      ("proposals_total", "retired_negative_delta", "watch", "keep",
                       "excluded_failed")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
