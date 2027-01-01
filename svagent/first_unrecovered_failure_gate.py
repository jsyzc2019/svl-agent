# -*- coding: utf-8 -*-
"""FUF — 首个不可恢复失败步形式化（AgentRx 语义本仓化，原型 v0，advisor-only）。

来源（2026-12-31 研读借鉴）：arXiv:2602.02475《AgentRx: Diagnosing AI Agent Failures
from Execution Trajectories》（Microsoft Research）—— critical failure 定义为轨迹中
**第一个不可恢复的失败步**（first unrecoverable failure step）；该文以约束合成 +
可审计 violation log 定位该步。对应本仓研读 §4.3 缺口 2。

与 shift_left 的分工（不重造）：
  - shift_left 红→绿见证回答「哪个检查能抓到这个缺陷」（检查层左移）；
  - 本模块回答「轨迹中哪一步发生之后就注定失败、其后均不可挽回」（轨迹层归因）。
    两者正交，不互替。

映射语义（保守判据，如实声明）：
  - 轨迹 = 按序检查结果事件（check_id, ok, obj, ts, step）；
  - 失败步若其后续存在**同 (check_id, obj)** 的显式成功事件，视为已修复（resolved），
    继续向后扫描下一个新失败；否则该步即 critical failure step；
  - 只认同对象同检查的显式成功为修复证据，不做启发式推断（宁缺勿滥）；
  - 无失败 → found=False（NO_CRITICAL_FAILURE）；无事件 → NO_LIVE_INPUT。

边界：确定性纯函数；不联网、不 spawn、不读 key、不写外部；不进判定链、不注册
_LAZY、不自动采纳；六字段恒定随结果输出。
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List, Tuple

SCHEMA = "fuf-first-unrecovered-failure/v0"

# 六字段恒定（与全仓判定边界一致；本探针不进判定链，仅为携带声明）
SIX_FIELDS: Dict[str, Any] = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

# 事件契约与 DEW（drift_early_warning_probe.normalize_events）一致：
# {"check_id": str, "ok": bool, "obj": str="", "ts": str="", "step": int}。
# 特意自包含（不跨模块导入）：孤立部署与 shift-left 见证临时副本中本模块
# 必须单文件可用；两实现的一致性由 tests/test_first_unrecovered_failure.py
# 的 cross-check 测试锁住。
_EVENT_KEYS = ("check_id", "ok")


def _normalize(events: Iterable[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], int]:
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


def first_unrecovered_failure(events: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    """扫描按序事件，定位首个未被后续成功修复的失败步。"""
    norm, invalid = _normalize(events)
    if not norm:
        return {
            "schema": SCHEMA,
            "status": "NO_LIVE_INPUT",
            "found": False,
            "invalid_events": invalid,
            "reason": "zero valid check-result events",
            **SIX_FIELDS,
        }
    for idx, ev in enumerate(norm):
        if ev["ok"]:
            continue
        # 向后找同 (check_id, obj) 的显式成功修复证据
        repaired = any(
            later["ok"] and later["check_id"] == ev["check_id"] and later["obj"] == ev["obj"]
            for later in norm[idx + 1 :]
        )
        if repaired:
            continue
        return {
            "schema": SCHEMA,
            "status": "CRITICAL_FAILURE_FOUND",
            "found": True,
            "step": ev["step"],
            "check_id": ev["check_id"],
            "obj": ev["obj"],
            "ts": ev.get("ts", ""),
            "resolved_later": False,
            "events_total": len(norm),
            "events_after_critical": len(norm) - idx - 1,
            **SIX_FIELDS,
        }
    return {
        "schema": SCHEMA,
        "status": "NO_CRITICAL_FAILURE",
        "found": False,
        "events_total": len(norm),
        "events_failed": sum(1 for e in norm if not e["ok"]),
        **SIX_FIELDS,
    }
