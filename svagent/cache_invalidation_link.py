""" CIL — Cache Invalidation Link 只读体检探针（Agent Memory Bitter Lesson 借鉴）。

一手出处（详见 AGENT_MEMORY_BITTER_LESSON_DEEP_READ_20261205.md）：
- Hatchery 官方博客《The bitter lesson for agent memory》(Arjun Kumar, 2026-12-02)
  "Memory as a cache over past events" 段：
  "the user's location could be cached with reference to the events where this information
  was derived from and stored within the context window"; "When a new event contradicts
  something stored in cache (e.g., user moves to new location), it could be invalidated
  and linked to the new event. This design also allows for more sophisticated patterns
  like invalidating certain information when an event happens (e.g., invalidate after a
  certain time period)."
- L0 Hot Cache 物化视图零跳，须携带原始日志引用以便失效更新。

为什么是新牙（严格去重）：
- memory_provenance_honesty 判'抽象记忆保留回到证据的可用路径/压缩不可恢复'，是抽象
  记忆溯源；本探针判'物化缓存携带源事件引用 + 新事件矛盾触发失效 + 失效链接新事件 +
  时间段/条件失效语义'——缓存层失效联动拦截面不同；
- 全仓 grep 'cache invalid / 矛盾事件失效 / 物化视图 / hot cache' 命中的是授权失效/
  跨代证据失效语义，无专门缓存矛盾联动判据；
- 只判声明自洽，不承诺真有缓存在跑（存在≠有效性 KB-RSI07）。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 CIL.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag CIL_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_INVALIDATION = frozenset({"event_driven", "time_period", "conditional"})

_A = {
    "invalid": "CIL.INVALID_INPUT",
    "no_source_ref": "CIL.NO_SOURCE_EVENT_REF",
    "contradiction_not_invalidated": "CIL.CONTRADICTION_NOT_INVALIDATED",
    "no_new_event_link": "CIL.NO_NEW_EVENT_LINK",
    "no_conditional_invalidation": "CIL.NO_CONDITIONAL_INVALIDATION",
    "cache_ok": "CIL.CACHE_OK",
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _bad_bool(*vals) -> bool:
    return any(type(v) is not bool for v in vals)


def _mk(subject, code):
    return {"subject": subject, "cil_code": code, **_boundary_fields()}


def check_source_ref(subject, *, carries_source_ref: bool = True,
                     source_event_addressable: bool = True) -> dict:
    """缓存物化视图须携带其派生自的原始事件引用，可回源。"""
    if _bad_bool(carries_source_ref, source_event_addressable):
        return _mk(subject, _A["invalid"])
    if not carries_source_ref or not source_event_addressable:
        return _mk(subject, _A["no_source_ref"])
    return _mk(subject, _A["cache_ok"])


def check_contradiction_invalidation(subject, *, contradiction_invalidates: bool = True,
                                     stale_cache_detectable: bool = True) -> dict:
    """新事件与缓存矛盾时须触发失效，陈化缓存须可被检出。"""
    if _bad_bool(contradiction_invalidates, stale_cache_detectable):
        return _mk(subject, _A["invalid"])
    if not contradiction_invalidates or not stale_cache_detectable:
        return _mk(subject, _A["contradiction_not_invalidated"])
    return _mk(subject, _A["cache_ok"])


def check_new_event_link(subject, *, linked_to_new_event: bool = True,
                         invalidation_reason_traced: bool = True) -> dict:
    """失效须链接到触发它的新事件，且失效理由可追溯。"""
    if _bad_bool(linked_to_new_event, invalidation_reason_traced):
        return _mk(subject, _A["invalid"])
    if not linked_to_new_event or not invalidation_reason_traced:
        return _mk(subject, _A["no_new_event_link"])
    return _mk(subject, _A["cache_ok"])


def check_conditional_invalidation(subject, *, mode: str = "event_driven",
                                   declared: bool = True) -> dict:
    """须声明失效模式（事件驱动/时间段/条件三选一），未声明即盲。"""
    if mode not in _INVALIDATION or _bad_bool(declared):
        return _mk(subject, _A["invalid"])
    if not declared:
        return _mk(subject, _A["no_conditional_invalidation"])
    return _mk(subject, _A["cache_ok"])


def audit(subject, *, carries_source_ref: bool = True, source_event_addressable: bool = True,
          contradiction_invalidates: bool = True, stale_cache_detectable: bool = True,
          linked_to_new_event: bool = True, invalidation_reason_traced: bool = True,
          mode: str = "event_driven", declared: bool = True) -> dict:
    """缓存失效联动全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_source_ref(subject, carries_source_ref=carries_source_ref,
                         source_event_addressable=source_event_addressable),
        check_contradiction_invalidation(subject, contradiction_invalidates=contradiction_invalidates,
                                         stale_cache_detectable=stale_cache_detectable),
        check_new_event_link(subject, linked_to_new_event=linked_to_new_event,
                             invalidation_reason_traced=invalidation_reason_traced),
        check_conditional_invalidation(subject, mode=mode, declared=declared),
    ]
    for s in steps:
        if s["cil_code"] != _A["cache_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["cil_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_no_source_ref_detected": check_source_ref("c1", carries_source_ref=False)["cil_code"] == _A["no_source_ref"],
        "C1_unaddressable_detected": check_source_ref("c1b", source_event_addressable=False)["cil_code"] == _A["no_source_ref"],
        "C1_clean": check_source_ref("c1c")["cil_code"] == _A["cache_ok"],
        "C2_no_invalidate_detected": check_contradiction_invalidation("c2", contradiction_invalidates=False)["cil_code"] == _A["contradiction_not_invalidated"],
        "C2_stale_undetectable_detected": check_contradiction_invalidation("c2b", stale_cache_detectable=False)["cil_code"] == _A["contradiction_not_invalidated"],
        "C2_clean": check_contradiction_invalidation("c2c")["cil_code"] == _A["cache_ok"],
        "C3_no_link_detected": check_new_event_link("c3", linked_to_new_event=False)["cil_code"] == _A["no_new_event_link"],
        "C3_no_reason_detected": check_new_event_link("c3b", invalidation_reason_traced=False)["cil_code"] == _A["no_new_event_link"],
        "C3_clean": check_new_event_link("c3c")["cil_code"] == _A["cache_ok"],
        "C4_undeclared_detected": check_conditional_invalidation("c4", declared=False)["cil_code"] == _A["no_conditional_invalidation"],
        "C4_bad_mode_detected": check_conditional_invalidation("c4b", mode="whenever")["cil_code"] == _A["invalid"],
        "C4_time_period_ok": check_conditional_invalidation("c4c", mode="time_period")["cil_code"] == _A["cache_ok"],
        "C4_clean": check_conditional_invalidation("c4d")["cil_code"] == _A["cache_ok"],
        "enum_guard": check_conditional_invalidation("c5", mode="yes")["cil_code"] == _A["invalid"],
        "bool_guard": check_source_ref("c6", carries_source_ref=1)["cil_code"] == _A["invalid"],
        "audit_no_source_detected": audit("c7", carries_source_ref=False)["ok"] is False,
        "audit_no_invalidate_detected": audit("c8", contradiction_invalidates=False)["ok"] is False,
        "audit_no_link_detected": audit("c9", linked_to_new_event=False)["ok"] is False,
        "audit_clean": audit("c10")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "CIL_PROBE_SCORED" if ok else "CIL_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "no_source_ref": audit("live_c1", carries_source_ref=False)["ok"] is False,
        "no_invalidate": audit("live_c2", contradiction_invalidates=False)["ok"] is False,
        "no_link": audit("live_c3", linked_to_new_event=False)["ok"] is False,
        "undeclared": audit("live_c4", declared=False)["ok"] is False,
        "time_period_ok": audit("live_c5", mode="time_period")["ok"] is True,
    }
    ok = clean and all(shots.values())
    return {"flag": "CIL_LIVE_GREEN" if ok else "CIL_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
