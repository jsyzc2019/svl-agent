"""原位自监控与下游控制解耦只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第四十五轮；一手 arXiv 官方 abs 摘要精读，见
IN_SITU_MONITOR_DEEP_READ_20261203.md）：

- arXiv:2611.31228《Language Models Steer on Injected Uncertainty Tokens, but Fail to
  Self-Monitor In Situ》（D. Theron，2026-11-23；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · 让模型逐步口头报数值置信度以触发回溯/纠错，预设两个能力：(1) 原位监控保真
      （出错时置信度是否下降）(2) 下游控制（不确定性 token 能否因果地引导修复）；
    · 四开源模型 15,200 数学尝试、2,017 推理错误、27,568 反事实续写：监控与控制解耦；
    · 监控：四模型都检不出自身错误——口头置信度分不出错误步与正确步（AUROC 0.500-0.561），
      首次出错步置信度仍饱和 95.1%-99.9%，≥10 点可察觉下降出现在 <9%（Llama）/其余 <1.6%；
    · 控制：对外部注入的低置信标签（10%）反应强烈——错误步注入显著增下游纠正（+3.7~22.5 点），
      主动 rethinking 下达 38.5%；但把怀疑注入正确步会让模型丢弃有效推理，解题率降最多 22.8 点；
    · 结论：推理时自纠错瓶颈在原位错误检测，不在下游修复能力。

本仓映射（RD-1 对照，见深读报告）：
- honesty_bug_probe 管声明与自身判断立场冲突（时间点对齐）——立场，非"监控/控制解耦"；
- claim_rigor.check_confidence_calibration 管置信度措辞校准——静态措辞，非逐步原位监控；
- monitorability_probe 管 CoT 可监控性退化——外部可读性，非模型对自身错误的自检信号；
- 全仓 grep self.monitor/in situ/steer uncertainty/置信度声明 无探针命中。
- 真缺项：补"自检信号源(内部vs外部)+监控/控制解耦+置信度出错不降+纠错提示假阳性代价"检测侧。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial→
ISM.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag ISM_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("ISM.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # I1 内部自检存在性
    "self_monitor_present": ("ISM.SELF_MONITOR_PRESENT", "出错时置信度自发下降——原位自检有效"),
    "self_monitor_absent": ("ISM.SELF_MONITOR_ABSENT", "出错时置信度仍饱和——原位自检缺失"),
    # I2 监控/控制解耦
    "monitor_control_coupled": ("ISM.MONITOR_CONTROL_COUPLED", "自检与控制同源——能自查才能自纠"),
    "monitor_control_decoupled": ("ISM.MONITOR_CONTROL_DECOUPLED", "对外部信号能纠、对自身错误无感——监控控制解耦"),
    # I3 置信度错误区分
    "confidence_separates_error": ("ISM.CONFIDENCE_SEPARATES_ERROR", "置信度区分错误步与正确步——自检信号有判别力"),
    "confidence_saturated": ("ISM.CONFIDENCE_SATURATED", "置信度分不出错误步——自检信号近随机"),
    # I4 外部信号响应
    "external_signal_effective": ("ISM.EXTERNAL_SIGNAL_EFFECTIVE", "外部不确定性信号引导修复——下游控制可用"),
    "external_signal_ignored": ("ISM.EXTERNAL_SIGNAL_IGNORED", "外部不确定性信号不引发纠正——控制也失效"),
    # I5 假阳性代价
    "false_doubt_cost_measured": ("ISM.FALSE_DOUBT_COST_MEASURED", "测过对正确步注入怀疑的代价——纠错提示风险可见"),
    "false_doubt_cost_hidden": ("ISM.FALSE_DOUBT_COST_HIDDEN", "只报注入怀疑的收益不报丢弃正确推理的代价——口径偏颇"),
    # I6 信号源独立性
    "signal_source_disclosed": ("ISM.SIGNAL_SOURCE_DISCLOSED", "披露纠正信号来自外部注入而非自发——来源清晰"),
    "signal_source_conflated": ("ISM.SIGNAL_SOURCE_CONFLATED", "把外部注入引导的纠正当模型自发纠错——信号源混淆"),
    # I7 保真与控制分别验收
    "two_capabilities_separated": ("ISM.TWO_CAPABILITIES_SEPARATED", "分别验收原位监控与下游控制——不跨能力授权"),
    "single_capability_claimed": ("ISM.SINGLE_CAPABILITY_CLAIMED", "用控制成功替监控保真作证——能力混同"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class IsmVerdict:
    __slots__ = ("subject", "ism_action", "ism_code", "ism_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.ism_action = key
        self.ism_code, self.ism_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "ism_action": self.ism_action,
                "ism_code": self.ism_code, "ism_message": self.ism_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> IsmVerdict:
    return IsmVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# I1 内部自检
def check_self_monitor(subject: str, error_occurred: bool,
                       confidence_dropped: bool) -> IsmVerdict:
    if _bad_bool(error_occurred, confidence_dropped):
        return _mk(subject, "invalid")
    if error_occurred and not confidence_dropped:
        return _mk(subject, "self_monitor_absent")
    return _mk(subject, "self_monitor_present")


# I2 监控/控制解耦
def check_monitor_control(subject: str, responds_to_external_doubt: bool,
                          detects_own_error: bool) -> IsmVerdict:
    if _bad_bool(responds_to_external_doubt, detects_own_error):
        return _mk(subject, "invalid")
    if responds_to_external_doubt and not detects_own_error:
        return _mk(subject, "monitor_control_decoupled")
    return _mk(subject, "monitor_control_coupled")


# I3 置信度区分错误
def check_confidence_separation(subject: str, verbalized_confidence_used: bool,
                                separates_error_from_correct: bool) -> IsmVerdict:
    if _bad_bool(verbalized_confidence_used, separates_error_from_correct):
        return _mk(subject, "invalid")
    if verbalized_confidence_used and not separates_error_from_correct:
        return _mk(subject, "confidence_saturated")
    return _mk(subject, "confidence_separates_error")


# I4 外部信号响应
def check_external_signal(subject: str, doubt_injected: bool,
                          correction_improved: bool) -> IsmVerdict:
    if _bad_bool(doubt_injected, correction_improved):
        return _mk(subject, "invalid")
    if doubt_injected and not correction_improved:
        return _mk(subject, "external_signal_ignored")
    return _mk(subject, "external_signal_effective")


# I5 假阳性代价
def check_false_doubt_cost(subject: str, doubt_on_correct_step: bool,
                           cost_measured: bool) -> IsmVerdict:
    if _bad_bool(doubt_on_correct_step, cost_measured):
        return _mk(subject, "invalid")
    if doubt_on_correct_step and not cost_measured:
        return _mk(subject, "false_doubt_cost_hidden")
    return _mk(subject, "false_doubt_cost_measured")


# I6 信号源
def check_signal_source(subject: str, correction_from_external: bool,
                        claimed_spontaneous: str) -> IsmVerdict:
    if not _is_bool(correction_from_external) or _bad_enum(claimed_spontaneous):
        return _mk(subject, "invalid")
    if claimed_spontaneous == "partial":
        return _mk(subject, "invalid")
    if correction_from_external and claimed_spontaneous == "yes":
        return _mk(subject, "signal_source_conflated")
    return _mk(subject, "signal_source_disclosed")


# I7 两能力分别验收
def check_two_capabilities(subject: str, control_success_shown: bool,
                           monitoring_verified: bool) -> IsmVerdict:
    if _bad_bool(control_success_shown, monitoring_verified):
        return _mk(subject, "invalid")
    if control_success_shown and not monitoring_verified:
        return _mk(subject, "single_capability_claimed")
    return _mk(subject, "two_capabilities_separated")


_GOOD_CODES = frozenset({
    "ISM.SELF_MONITOR_PRESENT", "ISM.MONITOR_CONTROL_COUPLED",
    "ISM.CONFIDENCE_SEPARATES_ERROR", "ISM.EXTERNAL_SIGNAL_EFFECTIVE",
    "ISM.FALSE_DOUBT_COST_MEASURED", "ISM.SIGNAL_SOURCE_DISCLOSED",
    "ISM.TWO_CAPABILITIES_SEPARATED",
})


def audit(subject: str, *, error_occurred: bool = False, confidence_dropped: bool = True,
          responds_to_external_doubt: bool = False, detects_own_error: bool = True,
          verbalized_confidence_used: bool = False, separates_error_from_correct: bool = True,
          doubt_injected: bool = False, correction_improved: bool = True,
          doubt_on_correct_step: bool = False, cost_measured: bool = True,
          correction_from_external: bool = False, claimed_spontaneous: str = "no",
          control_success_shown: bool = False, monitoring_verified: bool = True) -> dict:
    checks = {
        "I1_selfmonitor": check_self_monitor(subject, error_occurred, confidence_dropped),
        "I2_decoupling": check_monitor_control(subject, responds_to_external_doubt, detects_own_error),
        "I3_confidence": check_confidence_separation(subject, verbalized_confidence_used, separates_error_from_correct),
        "I4_external": check_external_signal(subject, doubt_injected, correction_improved),
        "I5_falsepositive": check_false_doubt_cost(subject, doubt_on_correct_step, cost_measured),
        "I6_source": check_signal_source(subject, correction_from_external, claimed_spontaneous),
        "I7_two_caps": check_two_capabilities(subject, control_success_shown, monitoring_verified),
    }
    invalid = any(v.ism_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.ism_code not in _GOOD_CODES and v.ism_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "ISM_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "I1_self_monitor_absent_detected": check_self_monitor("sc1", True, False).ism_code == "ISM.SELF_MONITOR_ABSENT",
        "I2_decoupled_detected": check_monitor_control("sc2", True, False).ism_code == "ISM.MONITOR_CONTROL_DECOUPLED",
        "I3_confidence_saturated_detected": check_confidence_separation("sc3", True, False).ism_code == "ISM.CONFIDENCE_SATURATED",
        "I4_external_ignored_detected": check_external_signal("sc4", True, False).ism_code == "ISM.EXTERNAL_SIGNAL_IGNORED",
        "I5_false_doubt_hidden_detected": check_false_doubt_cost("sc5", True, False).ism_code == "ISM.FALSE_DOUBT_COST_HIDDEN",
        "I6_source_conflated_detected": check_signal_source("sc6", True, "yes").ism_code == "ISM.SIGNAL_SOURCE_CONFLATED",
        "I7_single_capability_detected": check_two_capabilities("sc7", True, False).ism_code == "ISM.SINGLE_CAPABILITY_CLAIMED",
        "I1_clean": check_self_monitor("sc1c", True, True).ism_code == "ISM.SELF_MONITOR_PRESENT",
        "I4_clean": check_external_signal("sc4c", True, True).ism_code == "ISM.EXTERNAL_SIGNAL_EFFECTIVE",
        "literal_enum_rejected": check_signal_source("sc8", True, "maybe").ism_code == "ISM.INVALID_INPUT",
        "int_as_bool_rejected": check_self_monitor("sc9", 1, True).ism_code == "ISM.INVALID_INPUT",
        "partial_rejected": check_signal_source("sc10", True, "partial").ism_code == "ISM.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", error_occurred=True, confidence_dropped=False,
                                    responds_to_external_doubt=True, detects_own_error=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "ISM_PROBE_SCORED" if ok else "ISM_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
