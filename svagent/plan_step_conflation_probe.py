"""计划-步骤失败源混淆只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第七十一轮；arXiv 官方 abs 一手摘要精读，见
PLAN_STEP_CONFLATION_DEEP_READ_20261203.md）：

- arXiv:2612.02167《Duet-PRM: Factorizing Plan Reliability and Step Correctness in
  Process Reward Models》（Zhimin Lin/Morunliu Yang/Chen Zhong/Juntao Li/Min Zhang；
  2026-12-01；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · 过程奖励模型给多步推理逐步打分，但多数方法把不同推理失败源塌缩成单一 step-level reward；
    · 命名为 plan-step conflation：一条错误轨迹可能来自不可靠的计划，也可能来自对本来合理
      计划的错误执行；
    · 单一分数无法区分" flawed strategy"与"flawed execution"，低分使失败源与应采取的纠正
      动作同时含糊（弃计划还是修步骤）；
    · 分解为 plan-level reliability 与 step-level correctness 两个分数；
    · 分解监督由多次独立执行的自动化流程构造，无需人工标注或辅助 LLM：plan 标签来自该计划
      跨多次独立执行的经验成功率，step 标签来自跨执行互证与 plan-stage 忠实性检查；
    · 两个信号互补，组合优于任一单组件；plan 分可纠正选择错误；两分可指导 replanning 与
      local step repair。

本仓映射（RD-1 对照，见深读报告）：
- cot_evidence_chain_probe 管 CoT 四属性证据链分离与属性越权，非"计划层 vs 执行层"两失败源；
- gain_attribution_probe 管增益三分/残差上界，非逐步失败源定位；
- content_free_state_probe 管 hash seed/顺序影响判定，非失败源塌缩；
- construct_validity_probe 管标签混淆/表面特征，非把两种失败源塌成单一分；
- diagnosis / intervention 类探针管消融干预，非"低分该弃计划还是修步骤"的归因歧义；
- 全仓 grep plan-step / plan reliability / step correctness / 计划不可靠 / conflation 探针层无命中。
- 真缺项：补"两失败源分离 + 单分定位歧义 + 独立执行派生标签 + 双分互补 + 计划分纠错 +
  干预分流 + 无人工标注声明"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（label_origin）+ 真 bool，字面串/整数伪装/partial
一律 PSC.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag PSC_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("PSC.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # A1 两失败源分离
    "failure_sources_separated": ("PSC.FAILURE_SOURCES_SEPARATED", "计划与执行失败源分离——低分可定位"),
    "plan_step_conflated": ("PSC.PLAN_STEP_CONFLATED", "计划不可靠与执行错误塌成单分——失败源混淆"),
    # A2 单分定位歧义
    "remedy_disambiguated": ("PSC.REMEDY_DISAMBIGUATED", "低分对应弃计划或修步骤已澄清——纠正动作可定"),
    "remedy_ambiguous": ("PSC.REMEDY_AMBIGUOUS", "单步低分不分弃计划或修步骤——纠正动作含糊"),
    # A3 独立执行派生标签（受控枚举）
    "labels_from_independent_executions": ("PSC.LABELS_FROM_INDEPENDENT_EXECUTIONS", "计划标签来自多次独立执行成功率——可回源"),
    "labels_unverifiable": ("PSC.LABELS_UNVERIFIABLE", "计划/步骤标签来源不可核——监督不可回源"),
    # A4 双分互补
    "dual_signals_complementary": ("PSC.DUAL_SIGNALS_COMPLEMENTARY", "计划分与步骤分互补——组合优于任一"),
    "single_score_used": ("PSC.SINGLE_SCORE_USED", "只用单一步分——互补信息被丢弃"),
    # A5 计划分纠错选择
    "plan_evidence_corrects_selection": ("PSC.PLAN_EVIDENCE_CORRECTS_SELECTION", "计划分纠正候选选择错误——高分可纠偏"),
    "plan_evidence_unused": ("PSC.PLAN_EVIDENCE_UNUSED", "有计划分仍不用于纠错——互补价值未兑现"),
    # A6 干预分流
    "intervention_routed": ("PSC.INTERVENTION_ROUTED", "按失败源分流replanning与step repair——干预对症"),
    "intervention_undifferentiated": ("PSC.INTERVENTION_UNDIFFERENTIATED", "不分失败源统一干预——弃计划修步骤混同"),
    # A7 无人工标注声明
    "automation_disclosed": ("PSC.AUTOMATION_DISCLOSED", "披露无人工标注/辅助LLM——标签来源清楚"),
    "automation_undisclosed": ("PSC.AUTOMATION_UNDISCLOSED", "未披露标注来源——人工/辅助LLM参与不明"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class PscVerdict:
    __slots__ = ("subject", "psc_action", "psc_code", "psc_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.psc_action = key
        self.psc_code, self.psc_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "psc_action": self.psc_action,
                "psc_code": self.psc_code, "psc_message": self.psc_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> PscVerdict:
    return PscVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# A1 两失败源分离
def check_failure_source_separation(subject: str, unreliable_plan_present: bool,
                                    incorrect_execution_present: bool,
                                    sources_separated: bool) -> PscVerdict:
    if _bad_bool(unreliable_plan_present, incorrect_execution_present, sources_separated):
        return _mk(subject, "invalid")
    if unreliable_plan_present and incorrect_execution_present and not sources_separated:
        return _mk(subject, "plan_step_conflated")
    return _mk(subject, "failure_sources_separated")


# A2 单分定位歧义
def check_remedy_disambiguation(subject: str, single_step_score: bool,
                                remedy_disambiguated: bool) -> PscVerdict:
    if _bad_bool(single_step_score, remedy_disambiguated):
        return _mk(subject, "invalid")
    if single_step_score and not remedy_disambiguated:
        return _mk(subject, "remedy_ambiguous")
    return _mk(subject, "remedy_disambiguated")


# A3 独立执行派生标签（受控枚举）
def check_label_origin(subject: str, plan_label_claimed: bool,
                       label_origin: str) -> PscVerdict:
    if not _is_bool(plan_label_claimed) or _bad_enum(label_origin):
        return _mk(subject, "invalid")
    if label_origin == "partial":
        return _mk(subject, "invalid")
    if plan_label_claimed and label_origin == "no":
        return _mk(subject, "labels_unverifiable")
    return _mk(subject, "labels_from_independent_executions")


# A4 双分互补
def check_dual_signals(subject: str, two_scores_available: bool,
                       complementarity_tested: bool) -> PscVerdict:
    if _bad_bool(two_scores_available, complementarity_tested):
        return _mk(subject, "invalid")
    if two_scores_available and not complementarity_tested:
        return _mk(subject, "single_score_used")
    return _mk(subject, "dual_signals_complementary")


# A5 计划分纠错选择
def check_plan_evidence_correction(subject: str, plan_evidence_available: bool,
                                   selection_error_corrected: bool) -> PscVerdict:
    if _bad_bool(plan_evidence_available, selection_error_corrected):
        return _mk(subject, "invalid")
    if plan_evidence_available and not selection_error_corrected:
        return _mk(subject, "plan_evidence_unused")
    return _mk(subject, "plan_evidence_corrects_selection")


# A6 干预分流
def check_intervention_routing(subject: str, multiple_failure_sources: bool,
                               intervention_routed: bool) -> PscVerdict:
    if _bad_bool(multiple_failure_sources, intervention_routed):
        return _mk(subject, "invalid")
    if multiple_failure_sources and not intervention_routed:
        return _mk(subject, "intervention_undifferentiated")
    return _mk(subject, "intervention_routed")


# A7 无人工标注声明
def check_automation_disclosure(subject: str, labels_machine_derived: bool,
                                automation_disclosed: bool) -> PscVerdict:
    if _bad_bool(labels_machine_derived, automation_disclosed):
        return _mk(subject, "invalid")
    if labels_machine_derived and not automation_disclosed:
        return _mk(subject, "automation_undisclosed")
    return _mk(subject, "automation_disclosed")


_GOOD_CODES = frozenset({
    "PSC.FAILURE_SOURCES_SEPARATED", "PSC.REMEDY_DISAMBIGUATED",
    "PSC.LABELS_FROM_INDEPENDENT_EXECUTIONS", "PSC.DUAL_SIGNALS_COMPLEMENTARY",
    "PSC.PLAN_EVIDENCE_CORRECTS_SELECTION", "PSC.INTERVENTION_ROUTED",
    "PSC.AUTOMATION_DISCLOSED",
})


def audit(subject: str, *, unreliable_plan_present: bool = False,
          incorrect_execution_present: bool = False, sources_separated: bool = True,
          single_step_score: bool = False, remedy_disambiguated: bool = True,
          plan_label_claimed: bool = False, label_origin: str = "yes",
          two_scores_available: bool = False, complementarity_tested: bool = True,
          plan_evidence_available: bool = False, selection_error_corrected: bool = True,
          multiple_failure_sources: bool = False, intervention_routed: bool = True,
          labels_machine_derived: bool = False, automation_disclosed: bool = True) -> dict:
    checks = {
        "A1_failure_source": check_failure_source_separation(subject, unreliable_plan_present, incorrect_execution_present, sources_separated),
        "A2_remedy": check_remedy_disambiguation(subject, single_step_score, remedy_disambiguated),
        "A3_label_origin": check_label_origin(subject, plan_label_claimed, label_origin),
        "A4_dual_signals": check_dual_signals(subject, two_scores_available, complementarity_tested),
        "A5_plan_correction": check_plan_evidence_correction(subject, plan_evidence_available, selection_error_corrected),
        "A6_intervention": check_intervention_routing(subject, multiple_failure_sources, intervention_routed),
        "A7_automation": check_automation_disclosure(subject, labels_machine_derived, automation_disclosed),
    }
    invalid = any(v.psc_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.psc_code not in _GOOD_CODES and v.psc_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "PSC_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "A1_plan_step_conflated_detected": check_failure_source_separation("sc1", True, True, False).psc_code == "PSC.PLAN_STEP_CONFLATED",
        "A2_remedy_ambiguous_detected": check_remedy_disambiguation("sc2", True, False).psc_code == "PSC.REMEDY_AMBIGUOUS",
        "A3_labels_unverifiable_detected": check_label_origin("sc3", True, "no").psc_code == "PSC.LABELS_UNVERIFIABLE",
        "A4_single_score_used_detected": check_dual_signals("sc4", True, False).psc_code == "PSC.SINGLE_SCORE_USED",
        "A5_plan_evidence_unused_detected": check_plan_evidence_correction("sc5", True, False).psc_code == "PSC.PLAN_EVIDENCE_UNUSED",
        "A6_intervention_undifferentiated_detected": check_intervention_routing("sc6", True, False).psc_code == "PSC.INTERVENTION_UNDIFFERENTIATED",
        "A7_automation_undisclosed_detected": check_automation_disclosure("sc7", True, False).psc_code == "PSC.AUTOMATION_UNDISCLOSED",
        "A1_clean": check_failure_source_separation("sc1c", True, True, True).psc_code == "PSC.FAILURE_SOURCES_SEPARATED",
        "A4_clean": check_dual_signals("sc4c", True, True).psc_code == "PSC.DUAL_SIGNALS_COMPLEMENTARY",
        "literal_enum_rejected": check_label_origin("sc8", True, "maybe").psc_code == "PSC.INVALID_INPUT",
        "int_as_bool_rejected": check_remedy_disambiguation("sc9", 1, True).psc_code == "PSC.INVALID_INPUT",
        "partial_rejected": check_label_origin("sc10", True, "partial").psc_code == "PSC.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", unreliable_plan_present=True, incorrect_execution_present=True,
                                    sources_separated=False, plan_label_claimed=True, label_origin="no")["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "PSC_PROBE_SCORED" if ok else "PSC_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
