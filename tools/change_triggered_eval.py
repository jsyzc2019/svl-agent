#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""评测变更级触发器（评审建议#1，用户指令 2026-12-31 15:43「先做第 1 条，
重大机制变更后自动跑 held-out 差分」；触发判据 prereg c1052ad7 分析前锁）。

机制面指纹（确定性，--now 可复现）：
  AGENTS.md sha8 + tools/*.py 逐文件 sha8（排序）+ 差分 corpus 实际输入
  （evolution_proposals.jsonl / proposal_decisions.jsonl）sha8。
指纹 != baseline（life_kernel/data/mech_surface_baseline.json）即
MECH_CHANGE_DETECTED → 自动跑协议 e5b9fea1 全量 held-out 差分（12 任务×双臂，
评分口径零改动，event 点 row 增 point_key/trigger 字段）。

纪律（prereg 锁定）：
  - 首次运行（baseline 缺失）= inaugural：跑一次验证事件点后武装基线；
  - 同日至多一次评估（重复变更 THROTTLED_SAME_DAY 如实记录，不消音）；
  - needs_credentials / failed 不推进基线（保持 pending，下轮自动复跑）；
  - advisor-only：不进判定链、不翻 verdict、不改冻结面、不自动采纳。
"""
from __future__ import annotations

import datetime
import glob
import hashlib
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

BASELINE_PATH = os.path.join(ROOT, "life_kernel/data/mech_surface_baseline.json")
LOG_PATH = os.path.join(ROOT, "life_kernel/data/change_eval_log.jsonl")
CURVE_PATH = os.path.join(ROOT, "audit_constraint_weekly_20261228/gain_curve/curve.jsonl")
SIX_FIELDS = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
              "ambient_still_zero": True, "enters_verdict": False,
              "never_self_declare_L5": True}


def _sha8_file(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:8]


def _now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def fingerprint() -> dict:
    """机制面指纹（确定性纯函数）。"""
    tools_map = {os.path.relpath(p, ROOT): _sha8_file(p)
                 for p in sorted(glob.glob(os.path.join(ROOT, "tools", "*.py")))}
    agents = _sha8_file(os.path.join(ROOT, "AGENTS.md"))
    corpus = _sha8_file(os.path.join(ROOT, "life_kernel/data/evolution_proposals.jsonl"))
    dec_p = os.path.join(ROOT, "life_kernel/data/proposal_decisions.jsonl")
    decisions = _sha8_file(dec_p) if os.path.isfile(dec_p) else None
    blob = json.dumps({"agents_sha8": agents, "tools_map": tools_map,
                       "corpus_sha8": corpus, "decisions_sha8": decisions},
                      sort_keys=True, ensure_ascii=False)
    return {"components": {"agents_sha8": agents, "tools_map": tools_map,
                           "corpus_sha8": corpus, "decisions_sha8": decisions},
            "fingerprint_sha8": hashlib.sha256(blob.encode("utf-8")).hexdigest()[:8]}


def _log(event: str, fp: dict, prev: str | None, status: str, detail: str,
         duration_ms: int | None = None, stderr_tail: str | None = None) -> dict:
    # 评审建议#1 补强（用户指令 2026-12-31 15:56）：耗时 + stderr 式失败归因
    row = {"schema": "change-eval-log/v1", "ts": _now(), "event": event,
           "fingerprint_sha8": fp["fingerprint_sha8"], "prev_fingerprint": prev,
           "status": status, "detail": detail,
           "duration_ms": duration_ms, "stderr_tail": stderr_tail,
           "in_judgement_chain": False, "auto_adopt_allowed": False, **SIX_FIELDS}
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row


def _load_baseline() -> dict | None:
    if not os.path.isfile(BASELINE_PATH):
        return None
    with open(BASELINE_PATH, encoding="utf-8") as f:
        return json.load(f)


def _baseline_fingerprint() -> str | None:
    b = _load_baseline()
    return b.get("fingerprint_sha8") if b else None


def _today() -> str:
    return datetime.date.today().isoformat()


def _evaluated_today() -> bool:
    """一日至多一次评估闸（读台账，确定性）。"""
    if not os.path.isfile(LOG_PATH):
        return False
    today = _today()
    with open(LOG_PATH, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            r = json.loads(line)
            if r.get("event") == "EVAL_ATTEMPT" and r.get("ts", "")[:10] == today:
                return True
    return False


def _set_baseline(fp: dict) -> None:
    os.makedirs(os.path.dirname(BASELINE_PATH), exist_ok=True)
    with open(BASELINE_PATH, "w", encoding="utf-8") as f:
        json.dump({"schema": "mech-surface-baseline/v1", "ts": _now(),
                   "fingerprint_sha8": fp["fingerprint_sha8"],
                   "components": fp["components"]}, f, ensure_ascii=False, indent=1)
        f.write("\n")


def check() -> dict:
    """只读检查：当前指纹 vs 基线 + 今日闸状态。"""
    fp = fingerprint()
    base = _baseline_fingerprint()
    return {"fingerprint_sha8": fp["fingerprint_sha8"],
            "baseline_sha8": base,
            "changed": base is not None and base != fp["fingerprint_sha8"],
            "armed": base is not None,
            "evaluated_today": _evaluated_today()}


def run() -> dict:
    fp = fingerprint()
    base = _baseline_fingerprint()
    # 首次运行：inaugural（武装 + 验证事件点）
    if base is None:
        return _evaluate(fp, None, trigger="inaugural")
    if base == fp["fingerprint_sha8"]:
        return {"status": "NO_CHANGE", "fingerprint_sha8": fp["fingerprint_sha8"]}
    if _evaluated_today():
        _log("THROTTLED_SAME_DAY", fp, base, "throttled",
             "机制面已变更但今日已评估过一次（prereg c1052ad7 闸）")
        return {"status": "THROTTLED_SAME_DAY", "fingerprint_sha8": fp["fingerprint_sha8"],
                "baseline_sha8": base}
    return _evaluate(fp, base, trigger="mech_change")


def _failure_attribution(t0_epoch: float, curve_row: dict) -> str:
    """失败归因（stderr 式）：扫描 eval 窗口内新写入的 receipt，列非 ok 调用明细。

    receipt 是 run_arm 落下的一手逐调用证据（task/arm/http/status）——归因不取自
    散文自述，取自窗口内工件（负面断言：扫不到=如实说扫不到，不硬造）。
    """
    import glob as _glob
    from tools.gain_curve_monthly import RECEIPTS
    bad = []
    for p in sorted(_glob.glob(os.path.join(RECEIPTS, "*.json"))):
        try:
            if os.path.getmtime(p) < t0_epoch:
                continue
            with open(p, encoding="utf-8") as f:
                r = json.load(f)
            if r.get("status") != "ok":
                bad.append({"receipt": os.path.basename(p), "arm": r.get("arm"),
                            "task": r.get("task_id"), "status": r.get("status"),
                            "http": r.get("http"), "latency_sec": r.get("latency_sec")})
        except (json.JSONDecodeError, OSError):
            continue
    if bad:
        return json.dumps({"failed_calls": bad[:8], "failed_total": len(bad)},
                          ensure_ascii=False)
    return ("curve status=%s calls_ok=%s；eval 窗口内 receipts 未捕获失败明细（如实报告，不硬造）"
            % (curve_row.get("status"), curve_row.get("calls_ok")))


def _evaluate(fp: dict, prev: str | None, trigger: str) -> dict:
    _log("EVAL_ATTEMPT", fp, prev, "started", "trigger=%s" % trigger)
    point_key = "chg-" + datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M")
    t0 = time.time()
    from tools.gain_curve_monthly import run_month
    row = run_month(point_key=point_key, trigger=trigger)
    status = row.get("status")
    duration_ms = int((time.time() - t0) * 1000)
    if status == "ok":
        _set_baseline(fp)
        _log("EVAL_DONE", fp, prev, "ok",
             "point_key=%s delta=%s baseline_mean=%s corpus_mean=%s calls_ok=%s elapsed=%ss"
             % (point_key, row.get("delta"), row.get("baseline_mean"),
                row.get("corpus_mean"), row.get("calls_ok"), row.get("elapsed_sec")),
             duration_ms=duration_ms)
    elif status == "needs_credentials":
        _log("EVAL_SKIPPED", fp, prev, "needs_credentials",
             "凭据缺失如实记录不伪造；基线不推进保持 pending，下轮复跑",
             duration_ms=duration_ms)
    else:
        _log("EVAL_FAILED", fp, prev, "failed",
             "curve row status=%s calls_ok=%s" % (status, row.get("calls_ok")),
             duration_ms=duration_ms,
             stderr_tail=_failure_attribution(t0, row))
    return {"status": status, "point_key": point_key, "trigger": trigger,
            "delta": row.get("delta"), "duration_ms": duration_ms, "curve_row": row}


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="只读：指纹 vs 基线")
    ap.add_argument("--run", action="store_true", help="变更触发评估（含 inaugural）")
    a = ap.parse_args()
    if a.check:
        print(json.dumps(check(), ensure_ascii=False, indent=1))
    elif a.run:
        print(json.dumps(run(), ensure_ascii=False, indent=1))
    else:
        ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
