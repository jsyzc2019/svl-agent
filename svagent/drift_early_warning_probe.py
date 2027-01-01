# -*- coding: utf-8 -*-
"""DEW — 长程漂移早期预警探针（原型 v0，advisor-only）。

来源与定位（2026-12-31 研读借鉴，详见 audit_context_rot_harness_read_20261231/report.md）：
- 一手：arXiv:2603.29231《Beyond pass@1: A Reliability Science Framework for Long-Horizon
  LLM Agents》Def.6 MOP —— 滑动窗口工具调用分布熵 H(t) 超阈且突增（ΔH>δ）判定崩溃起点；
  §3.5 提出 MOP 前 n 步 H(t) 上升趋势可检测，可提前中止/换窗（对应本仓研读 §4.3 缺口 1）。
- 本仓差异（如实声明）：本仓无连续 per-step tool-call 轨迹数据面，事件流改用台账/看板类
  「检查结果事件」（check_id, ok, obj, ts）。MOP 判据在本仓映射为三条确定性判据：
    D1 REPEAT_FAILURE：滑动窗口内同一 check_id 失败 ≥ repeat_threshold 次（对应
      「同一错误第二次出现」即应触发，本仓 §4S838 缺口触发语义）；
    D2 FAIL_RATE_SPIKE：相邻两窗失败率差 > delta 且当前失败率 > 0（对应 ΔH>δ 突增条件，
      以失败率替代工具分布熵——无连续调用流时的保守替代）；
    D3 REWORK：同一 (check_id, obj) 曾判通过后又失败（修复后复现 = 返工）。
  这是类比原型，不宣称等同论文实测语义，不背书论文任何数字。

严格去重（不重造）：
  - drift_attribution_gate（RSI-Drift 审读）/ three_level_failure_attribution_gate
    （2612.38007 审读）/ judge_drift_recalibration_probe：均为静态审读类诚实判据，
    不实现连续事件流检测；本模块为实现层增量。

边界：确定性纯函数；不联网、不 spawn、不读 key、不写外部；不进判定链、不注册
_LAZY、不自动采纳；六字段恒定随结果输出；无事件如实 NO_LIVE_INPUT 不伪造。
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List, Sequence, Tuple

SCHEMA = "dew-drift-early-warning/v0"

# 六字段恒定（与全仓判定边界一致；本探针不进判定链，仅为携带声明）
SIX_FIELDS: Dict[str, Any] = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

_DEFAULTS = {"window": 5, "repeat_threshold": 2, "delta": 0.2}

_EVENT_KEYS = ("check_id", "ok")


def normalize_events(events: Iterable[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], int]:
    """校验并排序事件流。缺字段/类型错的事件被丢弃并计入 invalid。

    事件契约：{"check_id": str, "ok": bool, "obj": str="", "ts": str="", "step": int}
    排序键：(step, ts)；step 缺省按出现顺序补齐。
    """
    out: List[Dict[str, Any]] = []
    invalid = 0
    for i, ev in enumerate(events or []):
        if not isinstance(ev, dict):
            invalid += 1
            continue
        if any(k not in ev for k in _EVENT_KEYS) or not isinstance(ev["check_id"], str) or not isinstance(ev["ok"], bool):
            invalid += 1
            continue
        item = dict(ev)
        item.setdefault("obj", "")
        item.setdefault("ts", "")
        if not isinstance(item["obj"], str):
            item["obj"] = str(item["obj"])
        item.setdefault("step", i)
        out.append(item)
    out.sort(key=lambda e: (e.get("step", 0), e.get("ts", "")))
    for idx, item in enumerate(out):
        item["step"] = idx
    return out, invalid


def _fail_rate(events: Sequence[Dict[str, Any]]) -> float:
    if not events:
        return 0.0
    return sum(1 for e in events if not e["ok"]) / len(events)


def evaluate_drift(
    events: Iterable[Dict[str, Any]],
    window: int = _DEFAULTS["window"],
    repeat_threshold: int = _DEFAULTS["repeat_threshold"],
    delta: float = _DEFAULTS["delta"],
) -> Dict[str, Any]:
    """DEW 主判定。返回 status ∈ {NO_LIVE_INPUT, NO_SIGNAL, DRIFT_DETECTED} + alerts。"""
    if window < 1 or repeat_threshold < 1 or delta <= 0:
        raise ValueError("window>=1, repeat_threshold>=1, delta>0 required")
    norm, invalid = normalize_events(events)
    if not norm:
        return {
            "schema": SCHEMA,
            "status": "NO_LIVE_INPUT",
            "alerts": [],
            "invalid_events": invalid,
            "reason": "zero valid check-result events (两门口径：零事件)",
            **SIX_FIELDS,
        }

    alerts: List[Dict[str, Any]] = []
    n = len(norm)

    # D1：滑动窗口内同一 check_id 连续失败 >= repeat_threshold
    for end in range(n):
        lo = max(0, end - window + 1)
        seg = norm[lo : end + 1]
        counts: Dict[str, int] = {}
        for e in seg:
            if not e["ok"]:
                counts[e["check_id"]] = counts.get(e["check_id"], 0) + 1
        for cid, c in counts.items():
            if c >= repeat_threshold:
                alerts.append({
                    "code": "D1_REPEAT_FAILURE",
                    "check_id": cid,
                    "fails_in_window": c,
                    "window_end_step": end,
                    "window": window,
                })
    # 同一窗口可能因步进产生重复告警：按 (code, check_id, window_end_step) 去重
    alerts = _dedup_alerts(alerts)

    # D2：相邻两窗失败率突增（事件数 >= 2*window 才有可比的前窗）
    if n >= 2 * window:
        prev, curr = norm[n - 2 * window : n - window], norm[n - window :]
        fr_prev, fr_curr = _fail_rate(prev), _fail_rate(curr)
        if fr_curr - fr_prev > delta and fr_curr > 0:
            alerts.append({
                "code": "D2_FAIL_RATE_SPIKE",
                "fail_rate_prev": round(fr_prev, 4),
                "fail_rate_curr": round(fr_curr, 4),
                "delta": delta,
                "prev_events": len(prev),
                "curr_events": len(curr),
            })

    # D3：同一 (check_id, obj) 曾判通过后又失败（修复后复现 = 返工）
    seen_ok: set = set()
    reworked: set = set()
    for e in norm:
        key = (e["check_id"], e["obj"])
        if e["ok"]:
            seen_ok.add(key)
        elif key in seen_ok and key not in reworked:
            reworked.add(key)
            alerts.append({
                "code": "D3_REWORK",
                "check_id": e["check_id"],
                "obj": e["obj"],
                "at_step": e["step"],
            })

    alerts = _dedup_alerts(alerts)
    codes = sorted({a["code"] for a in alerts})
    return {
        "schema": SCHEMA,
        "status": "DRIFT_DETECTED" if alerts else "NO_SIGNAL",
        "alerts": alerts,
        "alert_codes": codes,
        "events_total": n,
        "invalid_events": invalid,
        "events_failed": sum(1 for e in norm if not e["ok"]),
        "params": {"window": window, "repeat_threshold": repeat_threshold, "delta": delta},
        **SIX_FIELDS,
    }


def _dedup_alerts(alerts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen: set = set()
    out: List[Dict[str, Any]] = []
    for a in alerts:
        key = tuple(sorted((k, str(v)) for k, v in a.items()))
        if key not in seen:
            seen.add(key)
            out.append(a)
    return out
