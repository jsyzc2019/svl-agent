""" CAP — Coupling Augmentation Probe 只读体检探针（认知共生体观点论文借鉴）。

一手出处（详见 COGNITIVE_SYMBIONT_DEEP_READ_20261206.md）：
arXiv:2611.05376《From Autonomous Agents to Cognitive Symbionts》(Hao Fei, 2026-11-03)：
- 'AGI raises U(·; s), and AHI raises U(·; h⊕s)'——⊕ 是耦合条件非算术；评价单位是'人现在能做什么'；
- 'The next step for personal AI is tighter coupling, and tighter coupling is a different problem
  from a larger model.' 瓶颈从模型能力转向与特定人的耦合；
- 'A person's cognitive bandwidth is fixed. Working memory holds a few items...' 认知带宽固定；
- 论文反对'更大 base 就足够'('the paper opposes only the assumption that a larger base is sufficient')。

为什么是新牙（严格去重）：telos.CognitiveProfile.observe/report_boundary_shift 判认知带宽→自主边界、
supervision_viability/human_gated_coordination.check_attention_budget 判注意力预算, 但均无
'耦合度与 base 规模解耦 / 以被增强主体能力为度量 / 认知带宽硬上界'三合一判据。

纪律：纯只读声明自洽, 不承诺真有耦合增强系统在跑(存在≠有效性 KB-META01)；self-reported
数字(72% retained n=410/1052 people/20min)不采信。受控枚举 mode + 真 bool, 字面串/整数伪装
一律 CAP.INVALID_INPUT；中文锚点集中 _A；六字段边界固定；flag CAP_PROBE_SCORED 不自封 GREEN；
不注册进懒加载表、不定义 live_regression（用 live_shots），盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"coupled", "base_only", "augmented", "ai_completion", "bounded", "unbounded", "decoupled", "assumed"})

_A = {
    "invalid": "CAP.INVALID_INPUT",
    "base_only": "CAP.BASE_ONLY_FALLACY",
    "ai_completion_metric": "CAP.AI_COMPLETION_METRIC",
    "unbounded_bandwidth": "CAP.UNBOUNDED_BANDWIDTH",
    "coupling_ok": "CAP.COUPLING_OK",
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
    return {"subject": subject, "cap_code": code,
            "blocked_at": blocked_at, **_boundary_fields()}


def check_coupling_not_base_scale(subject, *, mode: str = "coupled",
                                  coupling_tracked_separately: bool = True,
                                  base_scale_treated_as_sufficient: bool = False,
                                  coupled_via_person: bool = True) -> dict:
    """耦合度须与 base 规模分列；'更大 base 就够'的假设拦截。"""
    if mode not in _MODE or _bad_bool(coupling_tracked_separately, base_scale_treated_as_sufficient, coupled_via_person):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "base_only" or base_scale_treated_as_sufficient or not coupling_tracked_separately or not coupled_via_person:
        return _mk(subject, _A["base_only"], blocked_at="coupling")
    return _mk(subject, _A["coupling_ok"])


def check_augmented_subject_metric(subject, *, mode: str = "augmented",
                                   metric_is_person_capability: bool = True,
                                   metric_is_ai_completion: bool = False,
                                   coupling_condition_present: bool = True) -> dict:
    """度量须为'人现在能做什么'(U(·;h⊕s))；以 AI 完成量评分拦截。"""
    if mode not in _MODE or _bad_bool(metric_is_person_capability, metric_is_ai_completion, coupling_condition_present):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "ai_completion" or metric_is_ai_completion or not metric_is_person_capability or not coupling_condition_present:
        return _mk(subject, _A["ai_completion_metric"], blocked_at="metric")
    return _mk(subject, _A["coupling_ok"])


def check_cognitive_bandwidth_bound(subject, *, mode: str = "bounded",
                                    bandwidth_treated_as_finite: bool = True,
                                    gap_from_unreachable_context: bool = True,
                                    bandwidth_assumed_unbounded: bool = False) -> dict:
    """认知带宽是硬上界；认知差距来自不可及 context；设带宽无限拦截。"""
    if mode not in _MODE or _bad_bool(bandwidth_treated_as_finite, gap_from_unreachable_context, bandwidth_assumed_unbounded):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "unbounded" or bandwidth_assumed_unbounded or not bandwidth_treated_as_finite or not gap_from_unreachable_context:
        return _mk(subject, _A["unbounded_bandwidth"], blocked_at="bandwidth")
    return _mk(subject, _A["coupling_ok"])


def selfcheck() -> dict:
    det = {
        "coupled_clean": check_coupling_not_base_scale("s")["cap_code"] == _A["coupling_ok"],
        "base_only_rejected": check_coupling_not_base_scale("s", mode="base_only", base_scale_treated_as_sufficient=True)["cap_code"] == _A["base_only"],
        "not_separate_rejected": check_coupling_not_base_scale("s", coupling_tracked_separately=False)["cap_code"] == _A["base_only"],
        "augmented_clean": check_augmented_subject_metric("s")["cap_code"] == _A["coupling_ok"],
        "ai_completion_rejected": check_augmented_subject_metric("s", mode="ai_completion", metric_is_ai_completion=True)["cap_code"] == _A["ai_completion_metric"],
        "no_coupling_rejected": check_augmented_subject_metric("s", coupling_condition_present=False)["cap_code"] == _A["ai_completion_metric"],
        "bounded_clean": check_cognitive_bandwidth_bound("s")["cap_code"] == _A["coupling_ok"],
        "unbounded_rejected": check_cognitive_bandwidth_bound("s", mode="unbounded", bandwidth_assumed_unbounded=True)["cap_code"] == _A["unbounded_bandwidth"],
        "no_gap_rejected": check_cognitive_bandwidth_bound("s", gap_from_unreachable_context=False)["cap_code"] == _A["unbounded_bandwidth"],
        "str_mode_invalid": check_coupling_not_base_scale("s", mode="cople")["cap_code"] == _A["invalid"],
        "int_bool_invalid": check_augmented_subject_metric("s", metric_is_person_capability=1)["cap_code"] == _A["invalid"],
        "str_bool_invalid": check_cognitive_bandwidth_bound("s", bandwidth_assumed_unbounded="yes")["cap_code"] == _A["invalid"],
        "blocked_at_present": check_augmented_subject_metric("s", mode="ai_completion")["blocked_at"] == "metric",
        "six_fields_fixed": all(check_coupling_not_base_scale("s")[k] == v for k, v in _boundary_fields().items()),
        "no_green_selfseal": "GREEN" not in _A["coupling_ok"],
    }
    ok = all(det.values())
    return {"passed": sum(det.values()), "n": len(det), "detected": det, "flag": "CAP_PROBE_SCORED" if ok else "CAP_PROBE_RED"}


def live_shots() -> dict:
    shots = {
        "coupled_clean": check_coupling_not_base_scale("live")["cap_code"] == _A["coupling_ok"],
        "augmented_clean": check_augmented_subject_metric("live")["cap_code"] == _A["coupling_ok"],
        "bounded_clean": check_cognitive_bandwidth_bound("live")["cap_code"] == _A["coupling_ok"],
    }
    return {"flag": "CAP_PROBE_SCORED" if all(shots.values()) else "CAP_PROBE_RED",
            "clean": all(shots.values()), "shots": shots}
