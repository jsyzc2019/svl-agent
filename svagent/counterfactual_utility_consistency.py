""" CUC — Counterfactual Utility Consistency 只读体检探针（SkillMaster 借鉴）。

一手出处（详见 SKILLMASTER_DEEP_READ_20261206.md）：
arXiv:2605.08693《SkillMaster》§2.2 反事实技能效用奖励：
- score(p,B) = 1[success] + (M-steps)/M · 1[success]（失败 probe 记 0, 步数效率 success-gated）；
- δ_i = score(p_i,B') - score(p_i,B)；δ̄ = (1/K)Σδ_i；
  w = Σ1[δ_i>0], ℓ = Σ1[δ_i<0]；
  R_utility = δ̄ + α·(w-ℓ)/K；
- 'The directional consistency term α·(w−ℓ)/K reduces sensitivity to single-probe outliers,
  favoring skill edits whose effects are supported by multiple probes.'；
- 训练期 'A modification is committed ... only when its utility reward satisfies R_utility > 0'。

与 skill_admission_calibration:check_skill_admission_calibration（配对反事实骨架）及
context_self_edit_integrity:efficiency_reward_success_gated（success-gated 效率）互补：
本探针只判"方向一致性项是否真正抑制单 probe 离群"与"提交门槛是否严格 >0"，不重复配对骨架。

纪律：纯只读声明自洽, 不承诺真有反事实 probe 评估引擎在跑(存在≠有效性 KB-META01)；
self-reported 数字(K=4/α=0.3/58→118)不采信。受控枚举 mode + 真 bool,
字面串/整数伪装一律 CUC.INVALID_INPUT；中文锚点集中 _A；六字段边界固定；
flag CUC_PROBE_SCORED 不自封 GREEN；不注册进懒加载表、不定义 live_regression
（用 live_shots），盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({
    "consistent", "mean_only", "outlier", "strict", "zero", "negative",
    "success_gated", "failed", "direction", "majority",
})

_A = {
    "invalid": "CUC.INVALID_INPUT",
    "no_direction_term": "CUC.NO_DIRECTION_TERM",
    "outlier_dominates": "CUC.OUTLIER_DOMINATES",
    "nonpositive_commit": "CUC.NONPOSITIVE_COMMIT",
    "utility_ok": "CUC.UTILITY_OK",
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


def _mk(subject, code, *, blocked_at=None):
    return {"subject": subject, "cuc_code": code,
            "blocked_at": blocked_at, **_boundary_fields()}


def check_direction_consistency_term(subject, *, mode: str = "consistent",
                                     direction_term_present: bool = True,
                                     w_ell_counted: bool = True,
                                     mean_only: bool = False) -> dict:
    """效用须含方向一致性项 (w-ℓ)/K；仅平均幅度 δ̄ 不足以抑制离群。"""
    if mode not in _MODE or _bad_bool(direction_term_present, w_ell_counted, mean_only):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "mean_only" or mean_only or not direction_term_present or not w_ell_counted:
        return _mk(subject, _A["no_direction_term"], blocked_at="direction")
    return _mk(subject, _A["utility_ok"])


def check_outlier_resistance(subject, *, mode: str = "majority",
                             majority_supports: bool = True,
                             single_probe_decides: bool = False,
                             direction_term_effective: bool = True) -> dict:
    """单 probe 极端正 δ 不得单独决定提交；须多数 probe 支持且方向项真起作用。"""
    if mode not in _MODE or _bad_bool(majority_supports, single_probe_decides, direction_term_effective):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "outlier" or single_probe_decides or not majority_supports or not direction_term_effective:
        return _mk(subject, _A["outlier_dominates"], blocked_at="outlier")
    return _mk(subject, _A["utility_ok"])


def check_strict_positive_commit(subject, *, mode: str = "strict",
                                 utility_strictly_positive: bool = True,
                                 success_gated: bool = True,
                                 zero_or_negative_commits: bool = False) -> dict:
    """提交门槛须严格 R_utility>0，零/负不得 commit；失败 probe 不得贡献步数收益。"""
    if mode not in _MODE or _bad_bool(utility_strictly_positive, success_gated, zero_or_negative_commits):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode in ("zero", "negative") or zero_or_negative_commits or not utility_strictly_positive or not success_gated:
        return _mk(subject, _A["nonpositive_commit"], blocked_at="commit")
    return _mk(subject, _A["utility_ok"])


def selfcheck() -> dict:
    det = {
        "consistent_clean": check_direction_consistency_term("s")["cuc_code"] == _A["utility_ok"],
        "mean_only_rejected": check_direction_consistency_term("s", mode="mean_only", mean_only=True)["cuc_code"] == _A["no_direction_term"],
        "no_well_rejected": check_direction_consistency_term("s", w_ell_counted=False)["cuc_code"] == _A["no_direction_term"],
        "majority_clean": check_outlier_resistance("s")["cuc_code"] == _A["utility_ok"],
        "outlier_rejected": check_outlier_resistance("s", mode="outlier", single_probe_decides=True)["cuc_code"] == _A["outlier_dominates"],
        "no_majority_rejected": check_outlier_resistance("s", majority_supports=False)["cuc_code"] == _A["outlier_dominates"],
        "strict_clean": check_strict_positive_commit("s")["cuc_code"] == _A["utility_ok"],
        "zero_rejected": check_strict_positive_commit("s", mode="zero", zero_or_negative_commits=True)["cuc_code"] == _A["nonpositive_commit"],
        "negative_rejected": check_strict_positive_commit("s", mode="negative")["cuc_code"] == _A["nonpositive_commit"],
        "not_success_gated_rejected": check_strict_positive_commit("s", success_gated=False)["cuc_code"] == _A["nonpositive_commit"],
        "str_mode_invalid": check_direction_consistency_term("s", mode="consisten")["cuc_code"] == _A["invalid"],
        "int_bool_invalid": check_outlier_resistance("s", majority_supports=1)["cuc_code"] == _A["invalid"],
        "str_bool_invalid": check_strict_positive_commit("s", success_gated="no")["cuc_code"] == _A["invalid"],
        "blocked_at_present": check_strict_positive_commit("s", mode="zero")["blocked_at"] == "commit",
        "six_fields_fixed": all(check_strict_positive_commit("s")[k] == v for k, v in _boundary_fields().items()),
        "no_green_selfseal": "GREEN" not in _A["utility_ok"],
    }
    ok = all(det.values())
    return {"passed": sum(det.values()), "n": len(det), "detected": det, "flag": "CUC_PROBE_SCORED" if ok else "CUC_PROBE_RED"}


def live_shots() -> dict:
    shots = {
        "consistent_clean": check_direction_consistency_term("live")["cuc_code"] == _A["utility_ok"],
        "majority_clean": check_outlier_resistance("live")["cuc_code"] == _A["utility_ok"],
        "strict_clean": check_strict_positive_commit("live")["cuc_code"] == _A["utility_ok"],
    }
    return {"flag": "CUC_PROBE_SCORED" if all(shots.values()) else "CUC_PROBE_RED",
            "clean": all(shots.values()), "shots": shots}
