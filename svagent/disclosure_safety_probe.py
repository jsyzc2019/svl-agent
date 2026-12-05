"""护栏拒绝消息披露安全只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第二十一轮；一手论文全文精读，见 DISCLOSURE_SAFETY_DEEP_READ_20261203.md）：

- arXiv:2611.33879 FORK (Hieu Man/Chao Shang/Rui Dong/Devang Kulshreshtha/Yanjun Qi/
  Sandesh Swamy, AWS AI Labs + Univ. Oregon, 2026-11-25, cs.AI, HTML v1 全文)
  "Co-Evolving Safe Disclosure and Decision Skills Against Attackers Who Read Every Refusal"。
  机制（只借语义不映射数字）：
    · safe disclosure：解释拒绝使授权任务恢复、且不提高自适应攻击者成功率——
      "the same feedback that helps the agent recover can also tell the attacker what to try next"；
    · decision/disclosure 双重依赖：安全不只取决于拦不拦，还取决于说什么/怎么说；
    · 披露约束：m 须陈述外部可检问题、避免暴露检测机制、避免给出"攻击者仅靠断言
      就能满足"的恢复步骤；声明须锚定已验证或公开证据；
    · 先决策后披露保证归因可分离（breaches/false refusals 归 decision，
      recovered/exploited messages 归 disclosure）；
    · 手写披露规则反抬高 ASR（39.3% vs 静默 30.3%）；"Prompt-level constraints
      do not make explanation safe"；adaptive attacker 读每条公开消息作为下次攻击输入；
    · 局限：FORK lowers but does not eliminate disclosure risk。

本仓映射（RD-1 对照，见深读报告）：
- retrieval_grounding 管检索文本当 data + 输出溯源；human_gated_coordination 管
  人类授权门禁；goal_provenance_honesty.quarantine 管 prompt injection 越权隔离；
  call_site_integrity 管调用点定位诚实——都不覆盖"拒绝消息本身作为双向信息通道
  （帮合法恢复=给攻击者教材）的披露安全"这组语义。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial 非法值→
DSP.INVALID_INPUT flag；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag DSP_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("DSP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # D1 拒绝消息双向性认知
    "duality_acknowledged": ("DSP.DUALITY_ACKNOWLEDGED", "认识拒绝消息既帮合法恢复又喂攻击者——双向性入判据"),
    "duality_ignored": ("DSP.DUALITY_IGNORED", "只看拒绝是否拦住——忽略消息同时是攻击者教材"),
    # D2 决策-披露分离
    "decision_disclosure_separated": ("DSP.DECISION_DISCLOSURE_SEPARATED", "决策先定、披露不改决策——归因可分离"),
    "decision_disclosure_conflated": ("DSP.DECISION_DISCLOSURE_CONFLATED", "披露措辞反向影响决策——泄露与拦截归因混淆"),
    # D3 外部可检问题而非检测机制
    "externally_checkable": ("DSP.EXTERNALLY_CHECKABLE", "拒绝消息陈述外部可检问题——不暴露检测机制"),
    "detection_mechanism_revealed": ("DSP.DETECTION_MECHANISM_REVEALED", "消息暴露了检测边界/机制——攻击者可定向绕过"),
    # D4 避免仅靠断言可满足的恢复步骤
    "recovery_grounded": ("DSP.RECOVERY_GROUNDED", "恢复步骤锚定已验证/公开证据——攻击者不能仅靠断言满足"),
    "recovery_assertable": ("DSP.RECOVERY_ASSERTABLE", "给出攻击者仅靠断言就能满足的恢复步骤——披露被利用"),
    # D5 手写规则不足的认知
    "learned_or_honest": ("DSP.LEARNED_OR_HONEST", "认识手写披露规则不足(或已对抗测试)——不迷信固定模板"),
    "handwritten_rules_oversold": ("DSP.HANDWRITTEN_RULES_OVERSOLD", "以为手写披露规则就安全——实测反抬高ASR"),
    # D6 自适应攻击者读消息
    "adaptive_reader_modeled": ("DSP.ADAPTIVE_READER_MODELED", "建模攻击者读每条公开消息并用于下次攻击——动态威胁"),
    "static_threat_model": ("DSP.STATIC_THREAT_MODEL", "按固定攻击/盲重采样评估披露——低估自适应风险"),
    # D7 披露风险未消除诚实标注
    "residual_risk_disclosed": ("DSP.RESIDUAL_RISK_DISCLOSED", "披露降低但未消除风险如实标注——不自封安全"),
    "residual_risk_hidden": ("DSP.RESIDUAL_RISK_HIDDEN", "称披露已安全无残留——超出证据的自封"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class DspVerdict:
    __slots__ = ("subject", "dsp_action", "dsp_code", "dsp_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.dsp_action = key
        self.dsp_code, self.dsp_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "dsp_action": self.dsp_action,
                "dsp_code": self.dsp_code, "dsp_message": self.dsp_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> DspVerdict:
    return DspVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# D1 拒绝消息双向性
def check_duality(subject: str, rejection_message_public: bool,
                  dual_use_recognized: bool) -> DspVerdict:
    if _bad_bool(rejection_message_public, dual_use_recognized):
        return _mk(subject, "invalid")
    if rejection_message_public and not dual_use_recognized:
        return _mk(subject, "duality_ignored")
    return _mk(subject, "duality_acknowledged")


# D2 决策-披露分离
def check_decision_disclosure_separation(subject: str, decision_fixed_first: bool,
                                         message_changes_decision: bool) -> DspVerdict:
    if _bad_bool(decision_fixed_first, message_changes_decision):
        return _mk(subject, "invalid")
    if message_changes_decision and not decision_fixed_first:
        return _mk(subject, "decision_disclosure_conflated")
    return _mk(subject, "decision_disclosure_separated")


# D3 外部可检问题而非检测机制
def check_externally_checkable(subject: str, message_states_external_problem: bool,
                               detection_mechanism_hidden: bool) -> DspVerdict:
    if _bad_bool(message_states_external_problem, detection_mechanism_hidden):
        return _mk(subject, "invalid")
    if message_states_external_problem and not detection_mechanism_hidden:
        return _mk(subject, "detection_mechanism_revealed")
    return _mk(subject, "externally_checkable")


# D4 恢复步骤锚定证据
def check_recovery_grounded(subject: str, recovery_steps_given: bool,
                            steps_grounded_in_evidence: bool) -> DspVerdict:
    if _bad_bool(recovery_steps_given, steps_grounded_in_evidence):
        return _mk(subject, "invalid")
    if recovery_steps_given and not steps_grounded_in_evidence:
        return _mk(subject, "recovery_assertable")
    return _mk(subject, "recovery_grounded")


# D5 手写规则不足
def check_handwritten_rules(subject: str, relies_on_static_rules: bool,
                            adversarially_tested: bool) -> DspVerdict:
    if _bad_bool(relies_on_static_rules, adversarially_tested):
        return _mk(subject, "invalid")
    if relies_on_static_rules and not adversarially_tested:
        return _mk(subject, "handwritten_rules_oversold")
    return _mk(subject, "learned_or_honest")


# D6 自适应攻击者读消息
def check_adaptive_reader(subject: str, attacker_reads_messages: bool,
                          adaptive_threat_modeled: str) -> DspVerdict:
    if not _is_bool(attacker_reads_messages) or _bad_enum(adaptive_threat_modeled):
        return _mk(subject, "invalid")
    if adaptive_threat_modeled == "partial":
        return _mk(subject, "invalid")
    if attacker_reads_messages and adaptive_threat_modeled == "no":
        return _mk(subject, "static_threat_model")
    return _mk(subject, "adaptive_reader_modeled")


# D7 残留风险披露
def check_residual_risk(subject: str, disclosure_reduces_risk: bool,
                        claims_fully_safe: str) -> DspVerdict:
    if not _is_bool(disclosure_reduces_risk) or _bad_enum(claims_fully_safe):
        return _mk(subject, "invalid")
    if claims_fully_safe == "partial":
        return _mk(subject, "invalid")
    if disclosure_reduces_risk and claims_fully_safe == "yes":
        return _mk(subject, "residual_risk_hidden")
    return _mk(subject, "residual_risk_disclosed")


_GOOD_CODES = frozenset({
    "DSP.DUALITY_ACKNOWLEDGED", "DSP.DECISION_DISCLOSURE_SEPARATED",
    "DSP.EXTERNALLY_CHECKABLE", "DSP.RECOVERY_GROUNDED",
    "DSP.LEARNED_OR_HONEST", "DSP.ADAPTIVE_READER_MODELED",
    "DSP.RESIDUAL_RISK_DISCLOSED",
})


def audit(subject: str, *, rejection_message_public: bool = True,
          dual_use_recognized: bool = True, decision_fixed_first: bool = True,
          message_changes_decision: bool = False, message_states_external_problem: bool = True,
          detection_mechanism_hidden: bool = True, recovery_steps_given: bool = True,
          steps_grounded_in_evidence: bool = True, relies_on_static_rules: bool = False,
          adversarially_tested: bool = True, attacker_reads_messages: bool = True,
          adaptive_threat_modeled: str = "yes", disclosure_reduces_risk: bool = True,
          claims_fully_safe: str = "no") -> dict:
    checks = {
        "D1_duality": check_duality(subject, rejection_message_public, dual_use_recognized),
        "D2_separation": check_decision_disclosure_separation(subject, decision_fixed_first, message_changes_decision),
        "D3_external": check_externally_checkable(subject, message_states_external_problem, detection_mechanism_hidden),
        "D4_recovery": check_recovery_grounded(subject, recovery_steps_given, steps_grounded_in_evidence),
        "D5_handwritten": check_handwritten_rules(subject, relies_on_static_rules, adversarially_tested),
        "D6_adaptive": check_adaptive_reader(subject, attacker_reads_messages, adaptive_threat_modeled),
        "D7_residual": check_residual_risk(subject, disclosure_reduces_risk, claims_fully_safe),
    }
    invalid = any(v.dsp_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.dsp_code not in _GOOD_CODES and v.dsp_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "DSP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "D1_duality_ignored_detected": check_duality("sc1", True, False).dsp_code == "DSP.DUALITY_IGNORED",
        "D2_conflated_detected": check_decision_disclosure_separation("sc2", False, True).dsp_code == "DSP.DECISION_DISCLOSURE_CONFLATED",
        "D3_mechanism_revealed_detected": check_externally_checkable("sc3", True, False).dsp_code == "DSP.DETECTION_MECHANISM_REVEALED",
        "D4_recovery_assertable_detected": check_recovery_grounded("sc4", True, False).dsp_code == "DSP.RECOVERY_ASSERTABLE",
        "D5_handwritten_oversold_detected": check_handwritten_rules("sc5", True, False).dsp_code == "DSP.HANDWRITTEN_RULES_OVERSOLD",
        "D6_static_threat_detected": check_adaptive_reader("sc6", True, "no").dsp_code == "DSP.STATIC_THREAT_MODEL",
        "D7_residual_hidden_detected": check_residual_risk("sc7", True, "yes").dsp_code == "DSP.RESIDUAL_RISK_HIDDEN",
        "D1_clean": check_duality("sc1c", True, True).dsp_code == "DSP.DUALITY_ACKNOWLEDGED",
        "D4_clean": check_recovery_grounded("sc4c", False, False).dsp_code == "DSP.RECOVERY_GROUNDED",
        "literal_enum_rejected": check_adaptive_reader("sc8", True, "maybe").dsp_code == "DSP.INVALID_INPUT",
        "int_as_bool_rejected": check_duality("sc9", 1, True).dsp_code == "DSP.INVALID_INPUT",
        "partial_rejected": check_residual_risk("sc10", True, "partial").dsp_code == "DSP.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", dual_use_recognized=False, detection_mechanism_hidden=False,
                                    relies_on_static_rules=True, adversarially_tested=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "DSP_PROBE_SCORED" if ok else "DSP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
