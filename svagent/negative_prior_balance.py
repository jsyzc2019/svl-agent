""" NPB — Negative Prior Balance 只读体检探针（能力画像改进借鉴）。

一手出处（详见 CAPABILITY_PROFILE_IMPROVEMENT_20261206.md）：
三轮 Safari 出门试水最有价值的自我发现（R3 §4.2）：盲预测器系统性偏负面——
R2 3 落空 + R3 5 落空，几乎全是"我盲猜目标有缺陷、证据显示它是良好实践/
诚实披露"。这不是判据错，是我的先验把陌生目标默认当成需被揭穿的对象。

判据纪律（本仓迁移）：盲预测须满足三条结构纪律——①对称性：对每个负面假设
同时列出至少一个可被证伪的正面假设；②落空记账：预测被揭盲证伪须记入台账，
不许事后改写预测文本；③先验中立：不得把"陌生"直接映射为"有缺陷"。
三条缺一给专属警示码。本探针只把"结构纪律"落为可检查判据，不代码化"人"的
先验心理，也不承诺能消除认知偏差（描述性工具非预测系统）。

纪律：纯只读声明自洽，不承诺真有预测记账流程在跑(存在≠有效性 KB-META01)；
受控枚举 mode + 真 bool，字面串/整数伪装一律 NPB.INVALID_INPUT；中文锚点集中 _A；
六字段边界固定；flag NPB_PROBE_SCORED 不自封 GREEN；不注册进懒加载表、不定义
live_regression（用 live_shots），盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({
    "clean", "symmetric", "asymmetric", "accounted", "unaccounted",
    "neutral", "default_negative", "negative_only", "balanced",
})

_A = {
    "invalid": "NPB.INVALID_INPUT",
    "symmetric": "NPB.SYMMETRIC",
    "asymmetric": "NPB.ASYMMETRIC",
    "miss_accounted": "NPB.MISS_ACCOUNTED",
    "miss_unaccounted": "NPB.MISS_UNACCOUNTED",
    "prior_neutral": "NPB.PRIOR_NEUTRAL",
    "default_negative": "NPB.DEFAULT_NEGATIVE",
    "balance_ok": "NPB.BALANCE_OK",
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
    return {"subject": subject, "npb_code": code,
            "blocked_at": blocked_at, **_boundary_fields()}


def check_symmetric_hypotheses(subject, *, mode: str = "symmetric",
                               negative_hypotheses_present: bool = True,
                               positive_hypotheses_present: bool = True,
                               negative_only: bool = False) -> dict:
    """每个负面假设须配可被证伪的正面假设。"""
    if mode not in _MODE or _bad_bool(negative_hypotheses_present, positive_hypotheses_present, negative_only):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode in ("asymmetric", "negative_only") or negative_only or (negative_hypotheses_present and not positive_hypotheses_present):
        return _mk(subject, _A["asymmetric"], blocked_at="symmetry")
    return _mk(subject, _A["symmetric"])


def check_miss_accounted(subject, *, mode: str = "accounted",
                         prediction_falsified: bool = True,
                         miss_recorded: bool = True,
                         prediction_rewritten_posthoc: bool = False) -> dict:
    """落空预测须记账，禁止事后改写预测文本。"""
    if mode not in _MODE or _bad_bool(prediction_falsified, miss_recorded, prediction_rewritten_posthoc):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if (mode == "unaccounted" or prediction_rewritten_posthoc
            or (prediction_falsified and not miss_recorded)):
        return _mk(subject, _A["miss_unaccounted"], blocked_at="accounting")
    return _mk(subject, _A["miss_accounted"])


def check_prior_not_default_negative(subject, *, mode: str = "neutral",
                                     target_is_unfamiliar: bool = True,
                                     treated_as_defect: bool = False,
                                     neutral_baseline_declared: bool = True) -> dict:
    """陌生目标不得默认映射为有缺陷，须显式中立基线。"""
    if mode not in _MODE or _bad_bool(target_is_unfamiliar, treated_as_defect, neutral_baseline_declared):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if (mode == "default_negative" or treated_as_defect
            or (target_is_unfamiliar and not neutral_baseline_declared)):
        return _mk(subject, _A["default_negative"], blocked_at="prior")
    return _mk(subject, _A["prior_neutral"])


def selfcheck() -> dict:
    det = {
        "symmetry_clean": check_symmetric_hypotheses("s")["npb_code"] == _A["symmetric"],
        "asymmetric_rejected": check_symmetric_hypotheses("s", mode="asymmetric", negative_only=True)["npb_code"] == _A["asymmetric"],
        "negative_only_rejected": check_symmetric_hypotheses("s", negative_only=True)["npb_code"] == _A["asymmetric"],
        "no_positive_rejected": check_symmetric_hypotheses("s", positive_hypotheses_present=False)["npb_code"] == _A["asymmetric"],
        "accounting_clean": check_miss_accounted("s")["npb_code"] == _A["miss_accounted"],
        "unaccounted_rejected": check_miss_accounted("s", mode="unaccounted", miss_recorded=False)["npb_code"] == _A["miss_unaccounted"],
        "rewrite_rejected": check_miss_accounted("s", prediction_rewritten_posthoc=True)["npb_code"] == _A["miss_unaccounted"],
        "falsified_no_record_rejected": check_miss_accounted("s", miss_recorded=False)["npb_code"] == _A["miss_unaccounted"],
        "prior_clean": check_prior_not_default_negative("s")["npb_code"] == _A["prior_neutral"],
        "default_neg_rejected": check_prior_not_default_negative("s", mode="default_negative", treated_as_defect=True)["npb_code"] == _A["default_negative"],
        "treated_defect_rejected": check_prior_not_default_negative("s", treated_as_defect=True)["npb_code"] == _A["default_negative"],
        "str_mode_invalid": check_symmetric_hypotheses("s", mode="sym")["npb_code"] == _A["invalid"],
        "int_bool_invalid": check_miss_accounted("s", miss_recorded=1)["npb_code"] == _A["invalid"],
        "str_bool_invalid": check_prior_not_default_negative("s", treated_as_defect="no")["npb_code"] == _A["invalid"],
        "blocked_at_present": check_miss_accounted("s", mode="unaccounted")["blocked_at"] == "accounting",
        "six_fields_fixed": all(check_prior_not_default_negative("s")[k] == v for k, v in _boundary_fields().items()),
        "no_green_selfseal": "GREEN" not in _A["balance_ok"],
    }
    ok = all(det.values())
    return {"passed": sum(det.values()), "n": len(det), "detected": det, "flag": "NPB_PROBE_SCORED" if ok else "NPB_PROBE_RED"}


def live_shots() -> dict:
    shots = {
        "symmetry_clean": check_symmetric_hypotheses("live")["npb_code"] == _A["symmetric"],
        "accounting_clean": check_miss_accounted("live")["npb_code"] == _A["miss_accounted"],
        "prior_clean": check_prior_not_default_negative("live")["npb_code"] == _A["prior_neutral"],
    }
    return {"flag": "NPB_PROBE_SCORED" if all(shots.values()) else "NPB_PROBE_RED",
            "clean": all(shots.values()), "shots": shots}
