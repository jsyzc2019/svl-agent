#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""月度增益差分曲线执行器（用户裁定 2026-12-30「把月度评估变成增益差分月报」）。

协议：audit_constraint_weekly_20261228/gain_curve/protocol.json（c6a2bbdc，先锁）。
口径与 L4b 完全一致：12 条冻结 held-out 缺陷任务、deepseek-flash、temperature 0、
单样本、确定性词面覆盖评分。两臂：
  baseline = 空 guidance（逐月不变）；
  corpus   = 当前活跃机制语料（未 retired/rejected 的提案 mechanism 全量拼接，
             随月演进：淘汰收缩、采纳扩充）。
月度 delta = corpus − baseline，append-only 写入 curve.jsonl —— 逐月连线即
「变强/没变强」连续曲线；模型与任务冻结，唯一变量是语料。

用法：
  python3.11 tools/gain_curve_monthly.py --run      # 当月数据点（已有则跳过）
  python3.11 tools/gain_curve_monthly.py --show     # 打印曲线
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

AUDIT = ROOT / "audit_constraint_weekly_20261228/gain_curve"
RECEIPTS = AUDIT / "receipts"
RECEIPTS.mkdir(parents=True, exist_ok=True)
PROTOCOL_PATH = AUDIT / "protocol.json"
CURVE_PATH = AUDIT / "curve.jsonl"
PROPOSALS_PATH = ROOT / "life_kernel/data/evolution_proposals.jsonl"
DECISIONS_PATH = ROOT / "life_kernel/data/proposal_decisions.jsonl"
RETIRED_OR_REJECTED = ("retired_negative_delta", "rejected")


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def active_corpus(proposals: list[dict], decisions: list[dict]) -> list[str]:
    """协议锁定的语料选取规则（纯函数）：未被 retired/rejected 的提案 mechanism。"""
    dead = {d["proposal_id"] for d in decisions
            if d.get("decision") in RETIRED_OR_REJECTED}
    return [p["mechanism"] for p in proposals
            if p.get("item_id") not in dead and p.get("mechanism")]


def run_arm(arm: str, task: dict, corpus_text: str, receipt_tag: str | None = None) -> dict:
    base_prompt = TASK_TMPL.format(task=task["task_text"])
    prompt = base_prompt if arm == "baseline" else GUIDANCE_TMPL.format(
        base=base_prompt, mech=corpus_text)
    r = _chat(prompt)
    out = r.get("text") or ""
    cov = coverage(task["task_text"], out) if r["status"] == "ok" else None
    rec = {
        "schema": "gain-curve-receipt/v1", "ts": _now(), "month": _month(),
        "arm": arm, "task_id": task["task_id"],
        "point_key": receipt_tag,
        "corpus_sha256": _sha(corpus_text) if arm == "corpus" else None,
        "prompt_sha256": r["prompt_sha256"], "response_sha256": r["response_sha256"],
        "http": r["http"], "latency_sec": r["latency_sec"], "status": r["status"],
        "coverage": cov,
        "in_judgement_chain": False, "auto_adopt_allowed": False, **SIX_FIELDS,
    }
    # receipt_tag（event 点 point_key）入文件名隔离，防 event 点覆盖月度 receipt
    # （§4S889 inaugural 覆盖月度 24 张 receipt 的已证实缺陷，§4S891 修根因）
    suffix = f"__{receipt_tag}" if receipt_tag else ""
    (RECEIPTS / f"{_month()}__{arm}__{task['task_id']}{suffix}.json").write_text(
        json.dumps(rec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return rec


def _month() -> str:
    return datetime.date.today().strftime("%Y-%m")


def month_row_exists(month: str) -> bool:
    if not CURVE_PATH.exists():
        return False
    return any(json.loads(l).get("month") == month
               for l in CURVE_PATH.read_text(encoding="utf-8").splitlines() if l.strip())


def run_month(force: bool = False, point_key: str | None = None,
              trigger: str | None = None) -> dict:
    """跑一个差分数据点。

    point_key=None 为既有月度口径（按月去重，协议 c6a2bbdc 不变）；
    point_key 非空为 event 点（变更级触发，prereg c1052ad7）——评分/模型/任务
    零改动，仅 row 增 point_key/trigger 字段，按 point_key 去重。
    """
    month = _month()
    if point_key is None:
        if month_row_exists(month) and not force:
            return {"status": "already_recorded", "month": month}
    else:
        if point_row_exists(point_key):
            return {"status": "already_recorded", "point_key": point_key}
    cs = VP.channel_status("deepseek")
    if cs.get("status") != "AVAILABLE":
        row = {"schema": "gain-curve-point/v1", "month": month, "ts": _now(),
               "status": "needs_credentials", "channel": cs.get("status"),
               "in_judgement_chain": False, "auto_adopt_allowed": False, **SIX_FIELDS}
        if point_key is not None:
            row["point_key"], row["trigger"] = point_key, trigger
        with CURVE_PATH.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        return row
    proto = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    l4p = json.loads((ROOT / proto["frozen_task_pool_source"]).read_text(encoding="utf-8"))
    pool = l4p["heldout_task_pool"]
    proposals = [json.loads(l) for l in PROPOSALS_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    decisions = [json.loads(l) for l in DECISIONS_PATH.read_text(encoding="utf-8").splitlines() if l.strip()] \
        if DECISIONS_PATH.exists() else []
    corpus = active_corpus(proposals, decisions)
    corpus_text = "\n".join(f"- {m}" for m in corpus)
    t0 = time.time()
    tag = point_key
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(run_arm, arm, t, corpus_text, tag)
                for arm in ("baseline", "corpus") for t in pool]
        recs = [f.result() for f in futs]
    ok = all(r["status"] == "ok" for r in recs)
    row = {
        "schema": "gain-curve-point/v1", "month": month, "ts": _now(),
        "protocol_sha8": hashlib.sha256(PROTOCOL_PATH.read_bytes()).hexdigest()[:8],
        "corpus_size": len(corpus), "corpus_sha256": _sha(corpus_text),
        "baseline_mean": (round(sum(r["coverage"] for r in recs
                                    if r["arm"] == "baseline" and r["coverage"] is not None) / len(pool), 4)
                          if ok else None),
        "corpus_mean": (round(sum(r["coverage"] for r in recs
                                  if r["arm"] == "corpus" and r["coverage"] is not None) / len(pool), 4)
                        if ok else None),
        "delta": None, "calls_ok": f"{sum(1 for r in recs if r['status'] == 'ok')}/{len(recs)}",
        "elapsed_sec": round(time.time() - t0, 1),
        "grading": "deterministic_lexical_coverage_primary_no_llm_grader",
        "in_judgement_chain": False, "auto_adopt_allowed": False, **SIX_FIELDS,
    }
    if ok:
        row["delta"] = round(row["corpus_mean"] - row["baseline_mean"], 4)
    row["status"] = "ok" if ok else "failed"
    if point_key is not None:
        row["point_key"], row["trigger"] = point_key, trigger
    with CURVE_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row


def point_row_exists(point_key: str) -> bool:
    if not CURVE_PATH.exists():
        return False
    return any(json.loads(l).get("point_key") == point_key
               for l in CURVE_PATH.read_text(encoding="utf-8").splitlines() if l.strip())


def show_curve() -> list[dict]:
    if not CURVE_PATH.exists():
        return []
    return [json.loads(l) for l in CURVE_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--show", action="store_true")
    a = ap.parse_args()
    if a.run:
        print(json.dumps(run_month(), ensure_ascii=False, indent=1))
    if a.show:
        for r in show_curve():
            print(r.get("month"), r.get("status"),
                  "delta=", r.get("delta"), "corpus_size=", r.get("corpus_size"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
