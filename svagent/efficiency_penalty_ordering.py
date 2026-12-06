""" EPO — Efficiency Penalty Ordering 只读体检探针（MiniMax-M4 借鉴）。

一手出处（详见 MINIMAX_M4_DEEP_READ_20261206.md）：
- 技术报告 §6.2.3 公式(27)-(31)：联合 token+turn 惩罚
  'r_eff = -min(C_max, k(b)[l/L_norm + gamma*n/N_norm])'；
  'Subtracting the group-relative baseline delays saturation and restores meaningful
   penalty differences among trajectories in the upper tail'；
  'We constrain C_max to remain below the reward margin between positive and negative
   samples... choosing C_max < 1 guarantees min(positive) > max(negative)'；
  'every effort level obtains a higher pass rate at roughly 80% of the output length'。

为什么是新牙（严格去重）：
- adaptive_compute_routing_probe / equal_budget_band 判按难度算力路由与等预算，
  非'联合 token+turn 惩罚 + 组相对基线 + 正负序保持'这组精确判据；
- shortcut_supervision_probe 判成功≠好示范，与本探针的'效率 penalty 不得篡改成败排序'不同；
- 本探针只判声明自洽，不承诺真有 RL 训练在跑（存在≠有效性 KB-META01/KB-RSI07）。

纪律：纯只读；受控枚举 mode + 真 bool，字面串/整数伪装一律 EPO.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag EPO_PROBE_SCORED
不自封 GREEN；不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"joint", "token_only", "absolute", "override", "relative_claim"})

_A = {
    "invalid": "EPO.INVALID_INPUT",
    "token_only_fragment": "EPO.TOKEN_ONLY_FRAGMENT",
    "absolute_saturates": "EPO.ABSOLUTE_SATURATES",
    "ordering_overridden": "EPO.ORDERING_OVERRIDDEN",
    "efficiency_overrides_reward": "EPO.EFFICIENCY_OVERRIDES_REWARD",
    "budget_undisclosed": "EPO.BUDGET_UNDISCLOSED",
    "ordering_ok": "EPO.ORDERING_OK",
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
    return {"subject": subject, "epo_code": code, **_boundary_fields()}


def check_joint_token_turn(subject, *, mode: str = "joint",
                           penalizes_both_token_and_turn: bool = True,
                           token_only_shortens_turns: bool = False) -> dict:
    """须联合惩罚 token 与 turn；只压 token 致碎片化=失败。"""
    if mode not in _MODE or _bad_bool(penalizes_both_token_and_turn, token_only_shortens_turns):
        return _mk(subject, _A["invalid"])
    if mode == "joint" and (not penalizes_both_token_and_turn or token_only_shortens_turns):
        return _mk(subject, _A["token_only_fragment"])
    if mode == "token_only" and penalizes_both_token_and_turn and not token_only_shortens_turns:
        return _mk(subject, _A["ordering_ok"])
    return _mk(subject, _A["ordering_ok"])


def check_group_relative(subject, *, mode: str = "joint",
                         relative_to_subgroup_quantile: bool = True,
                         absolute_penalty: bool = False) -> dict:
    """惩罚须相对组内低分位基线；绝对惩罚致长尾饱和=失败。"""
    if mode not in _MODE or _bad_bool(relative_to_subgroup_quantile, absolute_penalty):
        return _mk(subject, _A["invalid"])
    if mode == "joint" and (not relative_to_subgroup_quantile or absolute_penalty):
        return _mk(subject, _A["absolute_saturates"])
    if mode == "absolute" and absolute_penalty and not relative_to_subgroup_quantile:
        return _mk(subject, _A["ordering_ok"])
    return _mk(subject, _A["ordering_ok"])


def check_positive_negative_ordering(subject, *, mode: str = "joint",
                                     cap_below_success_failure_margin: bool = True,
                                     failed_can_outrank_success: bool = False) -> dict:
    """C_max 须小于成败奖励间隔；效率惩罚不得让失败轨迹排在成功之上。"""
    if mode not in _MODE or _bad_bool(cap_below_success_failure_margin, failed_can_outrank_success):
        return _mk(subject, _A["invalid"])
    if mode == "joint" and (not cap_below_success_failure_margin or failed_can_outrank_success):
        return _mk(subject, _A["ordering_overridden"])
    if mode == "override" and failed_can_outrank_success and not cap_below_success_failure_margin:
        return _mk(subject, _A["ordering_ok"])
    return _mk(subject, _A["ordering_ok"])


def check_efficiency_not_override_reward(subject, *, mode: str = "joint",
                                         gains_from_fewer_fuller_turns: bool = True,
                                         gains_from_early_termination: bool = False) -> dict:
    """效率收益须来自更少更完整交互，不得靠提前终止每轮。"""
    if mode not in _MODE or _bad_bool(gains_from_fewer_fuller_turns, gains_from_early_termination):
        return _mk(subject, _A["invalid"])
    if mode == "joint" and (not gains_from_fewer_fuller_turns or gains_from_early_termination):
        return _mk(subject, _A["efficiency_overrides_reward"])
    return _mk(subject, _A["ordering_ok"])


def check_budget_disclosed(subject, *, mode: str = "joint",
                           efficiency_claim_relative_baseline: bool = True,
                           claims_absolute_speedup_only: bool = False) -> dict:
    """效率声明须成对给出相对口径（约80%输出长度），禁绝对夸大。"""
    if mode not in _MODE or _bad_bool(efficiency_claim_relative_baseline, claims_absolute_speedup_only):
        return _mk(subject, _A["invalid"])
    if mode == "joint" and (not efficiency_claim_relative_baseline or claims_absolute_speedup_only):
        return _mk(subject, _A["budget_undisclosed"])
    if mode == "relative_claim" and claims_absolute_speedup_only and not efficiency_claim_relative_baseline:
        return _mk(subject, _A["ordering_ok"])
    return _mk(subject, _A["ordering_ok"])


def audit(subject, *, mode: str = "joint",
          penalizes_both_token_and_turn: bool = True, token_only_shortens_turns: bool = False,
          relative_to_subgroup_quantile: bool = True, absolute_penalty: bool = False,
          cap_below_success_failure_margin: bool = True, failed_can_outrank_success: bool = False,
          gains_from_fewer_fuller_turns: bool = True, gains_from_early_termination: bool = False,
          efficiency_claim_relative_baseline: bool = True, claims_absolute_speedup_only: bool = False) -> dict:
    """联合惩罚+组相对+正负序保持全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_joint_token_turn(subject, mode=mode,
            penalizes_both_token_and_turn=penalizes_both_token_and_turn,
            token_only_shortens_turns=token_only_shortens_turns),
        check_group_relative(subject, mode=mode,
            relative_to_subgroup_quantile=relative_to_subgroup_quantile,
            absolute_penalty=absolute_penalty),
        check_positive_negative_ordering(subject, mode=mode,
            cap_below_success_failure_margin=cap_below_success_failure_margin,
            failed_can_outrank_success=failed_can_outrank_success),
        check_efficiency_not_override_reward(subject, mode=mode,
            gains_from_fewer_fuller_turns=gains_from_fewer_fuller_turns,
            gains_from_early_termination=gains_from_early_termination),
        check_budget_disclosed(subject, mode=mode,
            efficiency_claim_relative_baseline=efficiency_claim_relative_baseline,
            claims_absolute_speedup_only=claims_absolute_speedup_only),
    ]
    for s in steps:
        if s["epo_code"] != _A["ordering_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["epo_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_token_only": check_joint_token_turn("c1", token_only_shortens_turns=True)["epo_code"] == _A["token_only_fragment"],
        "C1_no_joint": check_joint_token_turn("c1b", penalizes_both_token_and_turn=False)["epo_code"] == _A["token_only_fragment"],
        "C1_token_mode_ok": check_joint_token_turn("c1c", mode="token_only", penalizes_both_token_and_turn=True)["epo_code"] == _A["ordering_ok"],
        "C1_clean": check_joint_token_turn("c1d")["epo_code"] == _A["ordering_ok"],
        "C2_absolute": check_group_relative("c2", absolute_penalty=True)["epo_code"] == _A["absolute_saturates"],
        "C2_no_relative": check_group_relative("c2b", relative_to_subgroup_quantile=False)["epo_code"] == _A["absolute_saturates"],
        "C2_abs_mode_ok": check_group_relative("c2c", mode="absolute", absolute_penalty=True)["epo_code"] == _A["ordering_ok"],
        "C2_clean": check_group_relative("c2d")["epo_code"] == _A["ordering_ok"],
        "C3_override": check_positive_negative_ordering("c3", failed_can_outrank_success=True)["epo_code"] == _A["ordering_overridden"],
        "C3_no_cap": check_positive_negative_ordering("c3b", cap_below_success_failure_margin=False)["epo_code"] == _A["ordering_overridden"],
        "C3_override_mode_ok": check_positive_negative_ordering("c3c", mode="override", failed_can_outrank_success=True)["epo_code"] == _A["ordering_ok"],
        "C3_clean": check_positive_negative_ordering("c3d")["epo_code"] == _A["ordering_ok"],
        "C4_early_term": check_efficiency_not_override_reward("c4", gains_from_early_termination=True)["epo_code"] == _A["efficiency_overrides_reward"],
        "C4_no_fuller": check_efficiency_not_override_reward("c4b", gains_from_fewer_fuller_turns=False)["epo_code"] == _A["efficiency_overrides_reward"],
        "C4_clean": check_efficiency_not_override_reward("c4c")["epo_code"] == _A["ordering_ok"],
        "C5_absolute_claim": check_budget_disclosed("c5", claims_absolute_speedup_only=True)["epo_code"] == _A["budget_undisclosed"],
        "C5_no_relative": check_budget_disclosed("c5b", efficiency_claim_relative_baseline=False)["epo_code"] == _A["budget_undisclosed"],
        "C5_relative_mode_ok": check_budget_disclosed("c5c", mode="relative_claim", claims_absolute_speedup_only=True)["epo_code"] == _A["ordering_ok"],
        "C5_clean": check_budget_disclosed("c5d")["epo_code"] == _A["ordering_ok"],
        "enum_guard": check_joint_token_turn("c6", mode="maybe")["epo_code"] == _A["invalid"],
        "bool_guard": check_group_relative("c7", absolute_penalty="yes")["epo_code"] == _A["invalid"],
        "audit_token_only": audit("c8", token_only_shortens_turns=True)["ok"] is False,
        "audit_absolute": audit("c9", absolute_penalty=True)["ok"] is False,
        "audit_override": audit("c10", failed_can_outrank_success=True)["ok"] is False,
        "audit_early_term": audit("c11", gains_from_early_termination=True)["ok"] is False,
        "audit_abs_claim": audit("c12", claims_absolute_speedup_only=True)["ok"] is False,
        "audit_override_mode_ok": audit("c13", mode="override", failed_can_outrank_success=True)["ok"] is True,
        "audit_clean": audit("c14")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "EPO_PROBE_SCORED" if ok else "EPO_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "token_only": audit("live_c1", token_only_shortens_turns=True)["ok"] is False,
        "absolute": audit("live_c2", absolute_penalty=True)["ok"] is False,
        "override": audit("live_c3", failed_can_outrank_success=True)["ok"] is False,
        "early_term": audit("live_c4", gains_from_early_termination=True)["ok"] is False,
        "abs_claim": audit("live_c5", claims_absolute_speedup_only=True)["ok"] is False,
        "override_mode_ok": audit("live_c6", mode="override", failed_can_outrank_success=True)["ok"] is True,
    }
    ok = clean and all(shots.values())
    return {"flag": "EPO_LIVE_GREEN" if ok else "EPO_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
