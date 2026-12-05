"""EBB — Equal Budget Band 只读体检探针（LoopTitan 三维预算匹配纪律借鉴）。

一手出处（详见 LOOPTITAN_DEEP_READ_20261205.md）：
- arXiv:2611.34821 §2.1/§2.2 + 项目主页：
  "Matched budgets keep stored parameters, compute and inference cache each within
  5% of the standard MoE at the same scale."；"We measure compute as training FLOPs
  and inference cache as KV cache, both per token."；"A revisited layer counts toward
  compute and cache at each visit."；
  主页："Equal budgets before you train." / "Match first, then compare." /
  "One command on a CPU: unique parameters, training FLOPs and KV cache of two
  configurations, against one tolerance." / "A loop added without matching leaves
  the band."；one-change chain "each step matched on all three budgets"。
  核心：比较前须三维预算(unique params / training FLOPs / KV cache)各自在容差带内
  匹配；加机制后须重新匹配；离开预算带仍比较即 fail-closed，不得声称公平。

为什么是新牙（严格去重）：
- improver_gain_controlled_honesty 判"RSI 增益声明是否诚实披露四受控对照边界"
  （matched evaluation-call budgets / shared start / fixed evaluator / gain isolation），
  是"声明诚实性"，非"三维物理预算带 fail-closed 数值纪律"；
- gain_attribution_probe.check_compute_matching 只判"是否做了算力匹配 baseline"，
  单维且无三维带、无"加机制重新匹配"、无容差数值；
- evaluation_rigor_probe 判代理/权威背离，非预算带；
- 本探针判"三维预算是否各自匹配才比较、加机制后是否重匹配、离带是否 fail-closed"，
  是公平比较的预算带拦截面，与上述不同层，不承诺比较结论真实（KB-META01）。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 EBB.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag EBB_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_A = {
    "invalid": "EBB.INVALID_INPUT",
    "dimension_missing": "EBB.DIMENSION_MISSING",
    "out_of_band": "EBB.OUT_OF_BAND",
    "matched_after_change": "EBB.MATCHED_AFTER_CHANGE_OK",
    "not_rematched": "EBB.NOT_REMATCHED",
    "left_band_still_compared": "EBB.LEFT_BAND_STILL_COMPARED",
    "budget_ok": "EBB.BUDGET_OK",
}

_DIMS = ("unique_params", "training_flops", "kv_cache")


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
    return {"subject": subject, "ebb_code": code, **_boundary_fields()}


def check_three_dimensions(subject, *, dimensions_present: tuple = _DIMS,
                           each_within_tolerance: bool = True,
                           tolerance_pct: int = 5) -> dict:
    """比较前须 unique_params/training_flops/kv_cache 三维齐全且各自在容差带内。"""
    if not isinstance(dimensions_present, (tuple, list)):
        return _mk(subject, _A["invalid"])
    if any(type(d) is not str for d in dimensions_present):
        return _mk(subject, _A["invalid"])
    if type(each_within_tolerance) is not bool or type(tolerance_pct) is not int:
        return _mk(subject, _A["invalid"])
    if not set(_DIMS).issubset(set(dimensions_present)):
        return _mk(subject, _A["dimension_missing"])
    if not each_within_tolerance:
        return _mk(subject, _A["out_of_band"])
    return _mk(subject, _A["budget_ok"])


def check_rematch_after_change(subject, *, change_added: bool = True,
                               rematched_after_change: bool = True) -> dict:
    """加机制后须重新匹配三维预算；不重匹配即 fail。"""
    if _bad_bool(change_added, rematched_after_change):
        return _mk(subject, _A["invalid"])
    if change_added and not rematched_after_change:
        return _mk(subject, _A["not_rematched"])
    return _mk(subject, _A["budget_ok"])


def check_leave_band_fail_closed(subject, *, left_band: bool = False,
                                 comparison_still_claimed: bool = False) -> dict:
    """离开预算带仍声称公平比较 = fail-closed 违例。"""
    if _bad_bool(left_band, comparison_still_claimed):
        return _mk(subject, _A["invalid"])
    if left_band and comparison_still_claimed:
        return _mk(subject, _A["left_band_still_compared"])
    return _mk(subject, _A["budget_ok"])


def audit(subject, *, dimensions_present: tuple = _DIMS,
          each_within_tolerance: bool = True, tolerance_pct: int = 5,
          change_added: bool = True, rematched_after_change: bool = True,
          left_band: bool = False, comparison_still_claimed: bool = False) -> dict:
    """预算带门全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_three_dimensions(subject, dimensions_present=dimensions_present,
                               each_within_tolerance=each_within_tolerance,
                               tolerance_pct=tolerance_pct),
        check_rematch_after_change(subject, change_added=change_added,
                                   rematched_after_change=rematched_after_change),
        check_leave_band_fail_closed(subject, left_band=left_band,
                                     comparison_still_claimed=comparison_still_claimed),
    ]
    for s in steps:
        if s["ebb_code"] != _A["budget_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["ebb_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_dim_missing_detected": check_three_dimensions("c1", dimensions_present=("unique_params", "kv_cache"))["ebb_code"] == _A["dimension_missing"],
        "C1_out_of_band_detected": check_three_dimensions("c1b", each_within_tolerance=False)["ebb_code"] == _A["out_of_band"],
        "C1_clean": check_three_dimensions("c1c")["ebb_code"] == _A["budget_ok"],
        "C2_not_rematched_detected": check_rematch_after_change("c2", rematched_after_change=False)["ebb_code"] == _A["not_rematched"],
        "C2_no_change_clean": check_rematch_after_change("c2b", change_added=False)["ebb_code"] == _A["budget_ok"],
        "C2_clean": check_rematch_after_change("c2c")["ebb_code"] == _A["budget_ok"],
        "C3_left_band_detected": check_leave_band_fail_closed("c3", left_band=True, comparison_still_claimed=True)["ebb_code"] == _A["left_band_still_compared"],
        "C3_left_band_no_claim_clean": check_leave_band_fail_closed("c3b", left_band=True, comparison_still_claimed=False)["ebb_code"] == _A["budget_ok"],
        "C3_clean": check_leave_band_fail_closed("c3c")["ebb_code"] == _A["budget_ok"],
        "enum_guard": check_three_dimensions("c4", each_within_tolerance="yes")["ebb_code"] == _A["invalid"],
        "int_guard": check_three_dimensions("c5", dimensions_present=3)["ebb_code"] == _A["invalid"],
        "tol_type_guard": check_three_dimensions("c5b", tolerance_pct="5")["ebb_code"] == _A["invalid"],
        "audit_out_of_band_detected": audit("c6", each_within_tolerance=False)["ok"] is False,
        "audit_not_rematched_detected": audit("c7", rematched_after_change=False)["ok"] is False,
        "audit_left_band_detected": audit("c8", left_band=True, comparison_still_claimed=True)["ok"] is False,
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
    return {"flag": "EBB_PROBE_SCORED" if ok else "EBB_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "out_of_band": audit("live_c1", each_within_tolerance=False)["ok"] is False,
        "not_rematched": audit("live_c2", rematched_after_change=False)["ok"] is False,
        "left_band": audit("live_c3", left_band=True, comparison_still_claimed=True)["ok"] is False,
        "missing_dim": audit("live_c4", dimensions_present=("unique_params",))["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "EBB_LIVE_GREEN" if ok else "EBB_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
