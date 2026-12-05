""" compression timing gate — 压缩时机选择纪律只读体检探针（Agent Memory Bitter Lesson 借鉴）。

一手出处（详见 AGENT_MEMORY_BITTER_LESSON_DEEP_READ_20261205.md）：
- Hatchery 官方博客《The bitter lesson for agent memory》(Arjun Kumar, 2026-12-02)：
  "memory systems lose valuable task-relevant information during compression... agentic
  search over an event log defers compression until query time"；写入时压缩=盲猜未来
  查询（押题），丢掉看似不重要后续恰好用得上的细节。
- Anthropic/Letta sleep-time compute：'offline pre-computation of a memory store helped
  most when queries were predictable from context. When queries are hard to predict,
  they conclude that test-time compute is preferable.'——预计算价值取决于查询可预测性。

为什么是新牙（严格去重）：
- adaptive_compute_routing_probe 判'按 prompt 难度分配推理算力(compute-optimal/apply
  test-time compute)',是算力预算路由；本探针判'写入时压缩 vs 查询时检索的时机二选一
  是否依查询可预测性选择、难预测场景是否保留无损原始日志、预计算是否带源引用可回退'；
- memory_lifecycle_probe 判'压缩前 judge 筛查保全'、memory_provenance_honesty 判'抽象
  记忆溯源'——均非'压缩时机选择'拦截面；全仓 grep 无专门判据；
- 只判声明自洽，不承诺真有不可变日志/预计算在跑（存在≠有效性 KB-RSI07）。

纪律：纯只读；受控枚举 strategy + 真 bool，字面串/整数伪装一律 CTG.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag CTG_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_STRATEGY = frozenset({"query_time", "write_time", "hybrid_scaffold"})

_A = {
    "invalid": "CTG.INVALID_INPUT",
    "write_time_blind": "CTG.WRITE_TIME_BLIND_GUESS",
    "hard_predict_no_log": "CTG.HARD_PREDICT_NO_RAW_LOG",
    "precompute_no_source": "CTG.PRECOMPUTE_NO_SOURCE_REF",
    "timing_ok": "CTG.TIMING_OK",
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
    return {"subject": subject, "ctg_code": code, **_boundary_fields()}


def check_strategy_declared(subject, *, strategy: str = "query_time",
                            timing_disclosed: bool = True) -> dict:
    """须声明压缩时机策略并披露（write_time/query_time/hybrid_scaffold 三选一）。"""
    if strategy not in _STRATEGY or _bad_bool(timing_disclosed):
        return _mk(subject, _A["invalid"])
    if not timing_disclosed:
        return _mk(subject, _A["write_time_blind"])
    return _mk(subject, _A["timing_ok"])


def check_predictability_fit(subject, *, queries_predictable: bool = True,
                             strategy: str = "query_time",
                             raw_log_retained: bool = True) -> dict:
    """查询可预测时可用预计算；难预测时须用查询时检索并保留无损原始日志。"""
    if strategy not in _STRATEGY or _bad_bool(queries_predictable, raw_log_retained):
        return _mk(subject, _A["invalid"])
    # 难预测 + 写入时压缩 + 未保留原始日志 = 盲猜丢证据
    if not queries_predictable and strategy == "write_time" and not raw_log_retained:
        return _mk(subject, _A["hard_predict_no_log"])
    # 难预测场景即便混合策略，也须保留无损原始日志兜底
    if not queries_predictable and not raw_log_retained:
        return _mk(subject, _A["hard_predict_no_log"])
    return _mk(subject, _A["timing_ok"])


def check_precompute_source(subject, *, uses_precompute: bool = False,
                            source_ref_kept: bool = True) -> dict:
    """写入时预计算（押题）须携带原始事件引用以便失效/回退。"""
    if _bad_bool(uses_precompute, source_ref_kept):
        return _mk(subject, _A["invalid"])
    if uses_precompute and not source_ref_kept:
        return _mk(subject, _A["precompute_no_source"])
    return _mk(subject, _A["timing_ok"])


def audit(subject, *, strategy: str = "query_time", timing_disclosed: bool = True,
          queries_predictable: bool = True, raw_log_retained: bool = True,
          uses_precompute: bool = False, source_ref_kept: bool = True) -> dict:
    """压缩时机全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_strategy_declared(subject, strategy=strategy, timing_disclosed=timing_disclosed),
        check_predictability_fit(subject, queries_predictable=queries_predictable,
                                 strategy=strategy, raw_log_retained=raw_log_retained),
        check_precompute_source(subject, uses_precompute=uses_precompute,
                                source_ref_kept=source_ref_kept),
    ]
    for s in steps:
        if s["ctg_code"] != _A["timing_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["ctg_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_undisclosed_detected": check_strategy_declared("c1", timing_disclosed=False)["ctg_code"] == _A["write_time_blind"],
        "C1_bad_strategy_detected": check_strategy_declared("c1b", strategy="compress_all")["ctg_code"] == _A["invalid"],
        "C1_clean": check_strategy_declared("c1c")["ctg_code"] == _A["timing_ok"],
        "C2_hard_predict_write_no_log_detected": check_predictability_fit("c2", queries_predictable=False, strategy="write_time", raw_log_retained=False)["ctg_code"] == _A["hard_predict_no_log"],
        "C2_hard_predict_no_log_detected": check_predictability_fit("c2b", queries_predictable=False, raw_log_retained=False)["ctg_code"] == _A["hard_predict_no_log"],
        "C2_predictable_write_ok": check_predictability_fit("c2c", queries_predictable=True, strategy="write_time")["ctg_code"] == _A["timing_ok"],
        "C2_clean": check_predictability_fit("c2d")["ctg_code"] == _A["timing_ok"],
        "C3_precompute_no_source_detected": check_precompute_source("c3", uses_precompute=True, source_ref_kept=False)["ctg_code"] == _A["precompute_no_source"],
        "C3_no_precompute_ok": check_precompute_source("c3b", uses_precompute=False, source_ref_kept=False)["ctg_code"] == _A["timing_ok"],
        "C3_clean": check_precompute_source("c3c")["ctg_code"] == _A["timing_ok"],
        "enum_guard": check_strategy_declared("c4", strategy="yes")["ctg_code"] == _A["invalid"],
        "bool_guard": check_predictability_fit("c5", queries_predictable="yes")["ctg_code"] == _A["invalid"],
        "audit_blind_detected": audit("c6", timing_disclosed=False)["ok"] is False,
        "audit_hard_no_log_detected": audit("c7", queries_predictable=False, raw_log_retained=False)["ok"] is False,
        "audit_precompute_no_source_detected": audit("c8", uses_precompute=True, source_ref_kept=False)["ok"] is False,
        "audit_clean": audit("c9")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "CTG_PROBE_SCORED" if ok else "CTG_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "blind_write": audit("live_c1", timing_disclosed=False)["ok"] is False,
        "hard_predict_no_log": audit("live_c2", queries_predictable=False, raw_log_retained=False)["ok"] is False,
        "precompute_no_source": audit("live_c3", uses_precompute=True, source_ref_kept=False)["ok"] is False,
        "predictable_write_ok": audit("live_c4", queries_predictable=True, strategy="write_time")["ok"] is True,
    }
    ok = clean and all(shots.values())
    return {"flag": "CTG_LIVE_GREEN" if ok else "CTG_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
