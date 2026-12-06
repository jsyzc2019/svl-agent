""" MARC — Mixed Attention Recovery Coordinator 只读体检探针（vLLM prefix cache 文章借鉴）。

一手出处（详见 VLLM_PREFIX_CACHE_DEEP_READ_20261206.md）：
知乎《谈谈vLLM 的 prefix cache》（junjun / rainjoeno1, 2026-11-05）§8：
- '现在越来越多模型会把 full attention、SWA 或 linear attention 混合起来。所以这时需要
   判断：模型的所有类型的 attention，能不能从同一个 token 位置继续计算？'
- '假设 full attention 的缓存可以恢复到 384，SWA 最远可以恢复到 512，而某个状态型模块
   只保存了到 256 的快照。第一眼看，取三者最小值 256 就可以了。但问题是，SWA 在 512
   可恢复，不代表在 256 所需的那段历史窗口也仍然存在。'
- '负责管理不同类型 attention 的 coordinator 需要把各组的约束放到一起，确定一个共同
   恢复点；缩短候选前缀后，必要时还要重新检查各组是否满足要求。'
- '最终要回退到所有组都能恢复的 128。'

为什么是新牙（严格去重）：responsibility_diffusion_probe 的'协调者'是多 agent 安全规格发布，
非多组注意力恢复约束综合；全仓无'取各组上限最小值不够/缩短候选复查/回退共同恢复点'判据。

纪律：纯只读声明自洽，不承诺真有混合 attention 引擎在跑（KB-META01/KB-RSI07）；
受控枚举 mode + 真 bool，字面串/整数伪装一律 MARC.INVALID_INPUT；短路返回不事后加权；
中文锚点集中 _A；六字段边界固定；flag MARC_PROBE_SCORED 不自封 GREEN；不注册 _LAZY、
不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"mixed", "min_upper", "no_recheck", "virtual_report", "single", "honest"})

_A = {
    "invalid": "MARC.INVALID_INPUT",
    "min_upper_claimed": "MARC.MIN_UPPER_CLAIMED",
    "constraints_not_unioned": "MARC.CONSTRAINTS_NOT_UNIONED",
    "no_recheck": "MARC.NO_RECHECK",
    "virtual_restore_point": "MARC.VIRTUAL_RESTORE_POINT",
    "coordinator_ok": "MARC.COORDINATOR_OK",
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
    return {"subject": subject, "marc_code": code, **_boundary_fields()}


def check_no_min_upper(subject, *, mode: str = "mixed",
                       min_upper_accepted_as_common: bool = False,
                       constraint_union_required: bool = True) -> dict:
    """不得取各组恢复上限最小值即当共同恢复点；取min即止拦截。"""
    if mode not in _MODE or _bad_bool(min_upper_accepted_as_common, constraint_union_required):
        return _mk(subject, _A["invalid"])
    if mode in ("mixed", "min_upper", "virtual_report") and (
            min_upper_accepted_as_common or not constraint_union_required):
        return _mk(subject, _A["min_upper_claimed"])
    return _mk(subject, _A["coordinator_ok"])


def check_constraint_union(subject, *, mode: str = "mixed",
                           full_contiguous_prefix_checked: bool = True,
                           swa_restore_window_checked: bool = True,
                           linear_state_snapshot_checked: bool = True,
                           single_group_decides: bool = False) -> dict:
    """须综合 full连续前缀/SWA恢复点窗口/linear状态快照 各组约束；单组定夺拦截。"""
    if mode not in _MODE or _bad_bool(full_contiguous_prefix_checked, swa_restore_window_checked,
                                      linear_state_snapshot_checked, single_group_decides):
        return _mk(subject, _A["invalid"])
    if mode in ("mixed", "min_upper") and (
            not full_contiguous_prefix_checked or not swa_restore_window_checked
            or not linear_state_snapshot_checked or single_group_decides):
        return _mk(subject, _A["constraints_not_unioned"])
    return _mk(subject, _A["coordinator_ok"])


def check_recheck_after_shorten(subject, *, mode: str = "mixed",
                                recheck_all_groups_after_shorten: bool = True,
                                skip_recheck: bool = False) -> dict:
    """缩短候选前缀后须重新检查各组是否满足；不复查拦截。"""
    if mode not in _MODE or _bad_bool(recheck_all_groups_after_shorten, skip_recheck):
        return _mk(subject, _A["invalid"])
    if mode in ("mixed", "no_recheck") and (
            not recheck_all_groups_after_shorten or skip_recheck):
        return _mk(subject, _A["no_recheck"])
    return _mk(subject, _A["coordinator_ok"])


def check_fallback_point(subject, *, mode: str = "mixed",
                         all_groups_can_restore_claimed: bool = True,
                         overstate_restore_point: bool = False) -> dict:
    """允许回退到所有组都能恢复的点(如128)，不虚报更高恢复点；虚报拦截。"""
    if mode not in _MODE or _bad_bool(all_groups_can_restore_claimed, overstate_restore_point):
        return _mk(subject, _A["invalid"])
    if mode in ("mixed", "virtual_report") and (
            not all_groups_can_restore_claimed or overstate_restore_point):
        return _mk(subject, _A["virtual_restore_point"])
    return _mk(subject, _A["coordinator_ok"])


def audit(subject, *, mode: str = "mixed",
          min_upper_accepted_as_common: bool = False, constraint_union_required: bool = True,
          full_contiguous_prefix_checked: bool = True, swa_restore_window_checked: bool = True,
          linear_state_snapshot_checked: bool = True, single_group_decides: bool = False,
          recheck_all_groups_after_shorten: bool = True, skip_recheck: bool = False,
          all_groups_can_restore_claimed: bool = True, overstate_restore_point: bool = False) -> dict:
    """混合恢复协调四判据全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_no_min_upper(subject, mode=mode,
            min_upper_accepted_as_common=min_upper_accepted_as_common,
            constraint_union_required=constraint_union_required),
        check_constraint_union(subject, mode=mode,
            full_contiguous_prefix_checked=full_contiguous_prefix_checked,
            swa_restore_window_checked=swa_restore_window_checked,
            linear_state_snapshot_checked=linear_state_snapshot_checked,
            single_group_decides=single_group_decides),
        check_recheck_after_shorten(subject, mode=mode,
            recheck_all_groups_after_shorten=recheck_all_groups_after_shorten,
            skip_recheck=skip_recheck),
        check_fallback_point(subject, mode=mode,
            all_groups_can_restore_claimed=all_groups_can_restore_claimed,
            overstate_restore_point=overstate_restore_point),
    ]
    for s in steps:
        if s["marc_code"] != _A["coordinator_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["marc_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_min_upper": check_no_min_upper("c1", min_upper_accepted_as_common=True)["marc_code"] == _A["min_upper_claimed"],
        "C1_no_union": check_no_min_upper("c1b", constraint_union_required=False)["marc_code"] == _A["min_upper_claimed"],
        "C1_min_mode_ok": check_no_min_upper("c1c", mode="single", min_upper_accepted_as_common=True)["marc_code"] == _A["coordinator_ok"],
        "C1_clean": check_no_min_upper("c1d")["marc_code"] == _A["coordinator_ok"],
        "C2_single": check_constraint_union("c2", single_group_decides=True)["marc_code"] == _A["constraints_not_unioned"],
        "C2_no_swa": check_constraint_union("c2b", swa_restore_window_checked=False)["marc_code"] == _A["constraints_not_unioned"],
        "C2_no_linear": check_constraint_union("c2c", linear_state_snapshot_checked=False)["marc_code"] == _A["constraints_not_unioned"],
        "C2_clean": check_constraint_union("c2d")["marc_code"] == _A["coordinator_ok"],
        "C3_skip": check_recheck_after_shorten("c3", skip_recheck=True)["marc_code"] == _A["no_recheck"],
        "C3_no_recheck": check_recheck_after_shorten("c3b", recheck_all_groups_after_shorten=False)["marc_code"] == _A["no_recheck"],
        "C3_recheck_mode_ok": check_recheck_after_shorten("c3c", mode="single", skip_recheck=True)["marc_code"] == _A["coordinator_ok"],
        "C3_clean": check_recheck_after_shorten("c3d")["marc_code"] == _A["coordinator_ok"],
        "C4_overstate": check_fallback_point("c4", overstate_restore_point=True)["marc_code"] == _A["virtual_restore_point"],
        "C4_no_all": check_fallback_point("c4b", all_groups_can_restore_claimed=False)["marc_code"] == _A["virtual_restore_point"],
        "C4_virtual_mode_ok": check_fallback_point("c4c", mode="single", overstate_restore_point=True)["marc_code"] == _A["coordinator_ok"],
        "C4_clean": check_fallback_point("c4d")["marc_code"] == _A["coordinator_ok"],
        "enum_guard": check_no_min_upper("c5", mode="maybe")["marc_code"] == _A["invalid"],
        "bool_guard": check_constraint_union("c6", single_group_decides="yes")["marc_code"] == _A["invalid"],
        "audit_min_upper": audit("c7", min_upper_accepted_as_common=True)["ok"] is False,
        "audit_single": audit("c8", single_group_decides=True)["ok"] is False,
        "audit_skip": audit("c9", skip_recheck=True)["ok"] is False,
        "audit_overstate": audit("c10", overstate_restore_point=True)["ok"] is False,
        "audit_single_mode_ok": audit("c11", mode="single", single_group_decides=True,
                                      min_upper_accepted_as_common=True,
                                      swa_restore_window_checked=False,
                                      skip_recheck=True, overstate_restore_point=True)["ok"] is True,
        "audit_clean": audit("c12")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "MARC_PROBE_SCORED" if ok else "MARC_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "min_upper": audit("live_c1", min_upper_accepted_as_common=True)["ok"] is False,
        "single": audit("live_c2", single_group_decides=True)["ok"] is False,
        "skip": audit("live_c3", skip_recheck=True)["ok"] is False,
        "overstate": audit("live_c4", overstate_restore_point=True)["ok"] is False,
        "single_mode_ok": audit("live_c5", mode="single", min_upper_accepted_as_common=True,
                                single_group_decides=True, skip_recheck=True,
                                overstate_restore_point=True)["ok"] is True,
    }
    ok = clean and all(shots.values())
    return {"flag": "MARC_LIVE_GREEN" if ok else "MARC_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
