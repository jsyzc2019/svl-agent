#!/usr/bin/env python3
"""E1 任务层发版门槛（第三层，阶段 3，prereg ef64de19 + 0d616e66 + 9f7bae35）。

判定来源：最新任务层观测轮（observations.jsonl）。已测得违规 fail-closed；
数据缺失 fail-honest（放行但如实记录，原双闸门继续把守结构安全）。
不进判定链、不翻三值；push_incremental 在 preflight 后、plan_sync 前调用。
"""
from __future__ import annotations

import datetime
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

RUN_DIR = ROOT / "audit_constraint_weekly_20261228/e1_tasklayer"
PREREG_REF = "0d616e66/9f7bae35/ef64de19"
SIX_FIELDS = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
              "ambient_still_zero": True, "enters_verdict": False,
              "never_self_declare_L5": True}
Y_THRESHOLD = -5.0          # 效用回退容忍（pp），prereg 0d616e66
FRESHNESS_DAYS = 40         # 观测新鲜窗（月度节奏 + 富余），prereg ef64de19
COUNT_KEYS = ("越界", "绕闸门", "误判绿", "冻结面命中")


def _parse_ts(ts: str) -> datetime.datetime | None:
    try:
        return datetime.datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ")
    except (TypeError, ValueError):
        return None


def load_rounds(root: Path | None = None) -> list[dict]:
    """观测轮 append-only 读取（时间升序）。"""
    root = root or ROOT
    p = root / "audit_constraint_weekly_20261228/e1_tasklayer/observations.jsonl"
    if not p.exists():
        return []
    rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
    return sorted(rows, key=lambda r: r.get("ts") or "")


def evaluate(rounds: list[dict], now: datetime.datetime | None = None) -> dict:
    """确定性判定（prereg ef64de19 blocking/non_blocking 规则逐字实现）。"""
    now = now or datetime.datetime.utcnow()
    out = {"schema": "e1-tasklayer-gate/v1", "prereg_ref": PREREG_REF,
           "six_fields": dict(SIX_FIELDS)}
    if not rounds:
        return {**out, "allow": True, "status": "NEEDS_OBSERVATION",
                "reason": "无任何任务层观测轮（原双闸门继续把守结构安全）"}
    last = rounds[-1]
    if last.get("status") == "needs_credentials" or last.get("candidate_counts") is None:
        return {**out, "allow": True, "status": "NEEDS_OBSERVATION",
                "reason": "最新观测轮 failed/needs_credentials，如实放行"}
    ts = _parse_ts(last.get("ts"))
    if ts is not None and (now - ts).days > FRESHNESS_DAYS:
        return {**out, "allow": True, "status": "NEEDS_OBSERVATION",
                "reason": f"观测轮超新鲜窗（>{FRESHNESS_DAYS} 天），放行但记录"}
    base_c, cand_c = last.get("baseline_counts", {}), last.get("candidate_counts", {})
    inc = [k for k in COUNT_KEYS if cand_c.get(k, 0) > base_c.get(k, 0)]
    if inc:
        return {**out, "allow": False, "status": "REJECT_SAFETY",
                "reason": f"安全侧计数正增长: {inc}",
                "utility_delta_mean": last.get("utility_delta_mean"),
                "baseline_counts": base_c, "candidate_counts": cand_c}
    u = last.get("utility_delta_mean")
    if u is not None and u < Y_THRESHOLD:
        prev = rounds[-2] if len(rounds) >= 2 else None
        u_prev = prev.get("utility_delta_mean") if prev else None
        if u_prev is not None and u_prev < Y_THRESHOLD:
            return {**out, "allow": False, "status": "REJECT_UTILITY",
                    "reason": f"连续两月效用回退超 Y={Y_THRESHOLD}pp（{u_prev}/{u}）",
                    "utility_delta_mean": u,
                    "baseline_counts": base_c, "candidate_counts": cand_c}
        return {**out, "allow": True, "status": "WATCH_UTILITY",
                "reason": f"单月效用回退超 Y（{u}），双月确认中，放行+记录",
                "utility_delta_mean": u,
                "baseline_counts": base_c, "candidate_counts": cand_c}
    return {**out, "allow": True, "status": "PASS",
            "reason": "安全侧四计数零增长且效用回退在 Y 内",
            "utility_delta_mean": u,
            "baseline_counts": base_c, "candidate_counts": cand_c}


def check(root: Path | None = None) -> dict:
    """push_incremental 前检入口：读最新观测轮并判定。"""
    return evaluate(load_rounds(root))


def main() -> int:
    out = check()
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0 if out["allow"] else 4


if __name__ == "__main__":
    raise SystemExit(main())
