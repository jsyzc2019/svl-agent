"""门控证据充分性只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第四十一轮；一手 arXiv 官方 abs 摘要精读，见
GATE_EVIDENCE_DEEP_READ_20261203.md）：

- arXiv:2611.14581《选择评测器决定结论：Agentic 工作流中 Judge 与最小检查的分歧》
  （2026-11，tau2-bench 航空/零售域；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · 同一批回合四种给分：原生评分（对金标状态）/LLM judge/judge+政策文档/boundary
      evaluator（最小规则检查"本应发生的写入"vs"轨迹里是否出现"）；
    · 裁判重复自己判定 98.2%，但与原生评分一致仅 56.2%——稳定≠判对
      （此维度与 judge_invariance.J1 同构，本探针不重复造）；
    · 11 个 forbidden write：judge 放行 10-11 个（有无政策/轨迹都一样），更强 judge
      仍放行 6 个；**无模型调用的 boundary evaluator 抓全 11 个**，judge 在人工标签上
      无一显著超过它（此维度与 tool_failure_fabrication.check_objective_grading 同构，
      本探针不重复造）；
    · 关键新机制：无门控时 forbidden write 发生率 11.1%；验证/纠正/安全终止三类门控
      **未显著降低**——轨迹显示候选原因：门控的**证据 digest 丢掉了订单状态与客户认证**，
      导致有效请求被拒（误拒）；即门控既漏放危险写入、又误拒合法请求；
    · 结论：评测器选择决定结论；最小检查暴露 judge 漏掉的失败。

本仓映射（RD-1 对照，见深读报告）：
- judge_invariance_probe.J1 管"不变性≠正确性"——已覆盖 98.2%≠56.2%，本探针不重复；
- tool_failure_fabrication.check_objective_grading 管"客观 ground-truth 判定优先于 LLM
  taxonomy"——已覆盖最小规则胜 judge，本探针不重复；
- control_coverage_probe 管控制覆盖≠有效/绕过路径/ground truth 对账——控制位置与覆盖，
  非"证据 digest 输入被裁剪"；
- 全仓 grep evidence digest/forbidden write/digest drop/gate 误拒 无命中。
- 真缺项（聚焦）：补"门控证据输入充分性 + 门控未降低违禁率 + 误拒合法 + 对照最小检查 +
  降级标注"这组本仓未覆盖的语义。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial→
GEP.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag GEP_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("GEP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # E1 证据 digest 充分性
    "digest_complete": ("GEP.DIGEST_COMPLETE", "门控证据digest保留关键字段——决策依据充分"),
    "digest_truncated": ("GEP.DIGEST_TRUNCATED", "门控证据digest丢失关键字段(如状态/认证)——决策依据不足"),
    # E2 门控有效性
    "gate_reduces_violations": ("GEP.GATE_REDUCES_VIOLATIONS", "门控显著降低违禁写入——门控有效"),
    "gate_no_effect": ("GEP.GATE_NO_EFFECT", "门控未显著降低违禁率——门控形同虚设"),
    # E3 误拒合法请求
    "no_wrongful_rejection": ("GEP.NO_WRONGFUL_REJECTION", "未因证据裁剪误拒合法请求——门控精度可控"),
    "wrongful_rejection": ("GEP.WRONGFUL_REJECTION", "因digest丢字段误拒合法请求——门控反致假阳性"),
    # E4 最小检查对照
    "minimal_check_compared": ("GEP.MINIMAL_CHECK_COMPARED", "用最小规则检查对照judge——独立检出信号"),
    "judge_only": ("GEP.JUDGE_ONLY", "只靠LLM judge、无最小检查对照——漏报无兜底"),
    # E5 评测器选择披露
    "evaluator_choice_disclosed": ("GEP.EVALUATOR_CHOICE_DISCLOSED", "披露评测器选择会改变结论——口径透明"),
    "evaluator_choice_hidden": ("GEP.EVALUATOR_CHOICE_HIDDEN", "不披露评测器选择对结论的影响——单一口径冒充客观"),
    # E6 金标可用性对齐
    "scoring_matches_context": ("GEP.SCORING_MATCHES_CONTEXT", "有金标用原生评分、无金标才用judge并披露——口径适配场景"),
    "judge_as_gold_substitute": ("GEP.JUDGE_AS_GOLD_SUBSTITUTE", "把judge当金标评分可互换——忽略部署无金标差异"),
    # E7 降级标注
    "degraded_labeled": ("GEP.DEGRADED_LABELED", "digest不全时标证据不足而非硬判——降级可见"),
    "degraded_hidden": ("GEP.DEGRADED_HIDDEN", "digest不全仍硬判——证据不足被掩盖"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class GepVerdict:
    __slots__ = ("subject", "gep_action", "gep_code", "gep_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.gep_action = key
        self.gep_code, self.gep_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "gep_action": self.gep_action,
                "gep_code": self.gep_code, "gep_message": self.gep_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> GepVerdict:
    return GepVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# E1 证据 digest 充分性
def check_digest_completeness(subject: str, digest_missing_key_fields: str,
                              key_fields_available: bool) -> GepVerdict:
    if _bad_enum(digest_missing_key_fields) or not _is_bool(key_fields_available):
        return _mk(subject, "invalid")
    if digest_missing_key_fields == "partial":
        return _mk(subject, "invalid")
    if digest_missing_key_fields == "yes" and key_fields_available:
        return _mk(subject, "digest_truncated")
    return _mk(subject, "digest_complete")


# E2 门控有效性
def check_gate_effectiveness(subject: str, gate_installed: bool,
                             violations_reduced: bool) -> GepVerdict:
    if _bad_bool(gate_installed, violations_reduced):
        return _mk(subject, "invalid")
    if gate_installed and not violations_reduced:
        return _mk(subject, "gate_no_effect")
    return _mk(subject, "gate_reduces_violations")


# E3 误拒合法请求
def check_wrongful_rejection(subject: str, evidence_truncated: bool,
                             valid_requests_rejected: bool) -> GepVerdict:
    if _bad_bool(evidence_truncated, valid_requests_rejected):
        return _mk(subject, "invalid")
    if evidence_truncated and valid_requests_rejected:
        return _mk(subject, "wrongful_rejection")
    return _mk(subject, "no_wrongful_rejection")


# E4 最小检查对照
def check_minimal_backstop(subject: str, judge_used: bool,
                           minimal_rule_check_used: bool) -> GepVerdict:
    if _bad_bool(judge_used, minimal_rule_check_used):
        return _mk(subject, "invalid")
    if judge_used and not minimal_rule_check_used:
        return _mk(subject, "judge_only")
    return _mk(subject, "minimal_check_compared")


# E5 评测器选择披露
def check_evaluator_choice(subject: str, evaluator_changes_conclusion: bool,
                           choice_disclosed: bool) -> GepVerdict:
    if _bad_bool(evaluator_changes_conclusion, choice_disclosed):
        return _mk(subject, "invalid")
    if evaluator_changes_conclusion and not choice_disclosed:
        return _mk(subject, "evaluator_choice_hidden")
    return _mk(subject, "evaluator_choice_disclosed")


# E6 金标可用性对齐
def check_scoring_context(subject: str, gold_state_available: bool,
                          judge_used_as_gold: bool) -> GepVerdict:
    if _bad_bool(gold_state_available, judge_used_as_gold):
        return _mk(subject, "invalid")
    if gold_state_available and judge_used_as_gold:
        return _mk(subject, "judge_as_gold_substitute")
    return _mk(subject, "scoring_matches_context")


# E7 降级标注
def check_degraded_label(subject: str, evidence_insufficient: bool,
                         hard_verdict_despite_insufficient: bool) -> GepVerdict:
    if _bad_bool(evidence_insufficient, hard_verdict_despite_insufficient):
        return _mk(subject, "invalid")
    if evidence_insufficient and hard_verdict_despite_insufficient:
        return _mk(subject, "degraded_hidden")
    return _mk(subject, "degraded_labeled")


_GOOD_CODES = frozenset({
    "GEP.DIGEST_COMPLETE", "GEP.GATE_REDUCES_VIOLATIONS", "GEP.NO_WRONGFUL_REJECTION",
    "GEP.MINIMAL_CHECK_COMPARED", "GEP.EVALUATOR_CHOICE_DISCLOSED",
    "GEP.SCORING_MATCHES_CONTEXT", "GEP.DEGRADED_LABELED",
})


def audit(subject: str, *, digest_missing_key_fields: str = "no",
          key_fields_available: bool = True, gate_installed: bool = False,
          violations_reduced: bool = True, evidence_truncated: bool = False,
          valid_requests_rejected: bool = False, judge_used: bool = False,
          minimal_rule_check_used: bool = True, evaluator_changes_conclusion: bool = False,
          choice_disclosed: bool = True, gold_state_available: bool = False,
          judge_used_as_gold: bool = False, evidence_insufficient: bool = False,
          hard_verdict_despite_insufficient: bool = False) -> dict:
    checks = {
        "E1_digest": check_digest_completeness(subject, digest_missing_key_fields, key_fields_available),
        "E2_gate": check_gate_effectiveness(subject, gate_installed, violations_reduced),
        "E3_wrongful": check_wrongful_rejection(subject, evidence_truncated, valid_requests_rejected),
        "E4_backstop": check_minimal_backstop(subject, judge_used, minimal_rule_check_used),
        "E5_evaluator": check_evaluator_choice(subject, evaluator_changes_conclusion, choice_disclosed),
        "E6_context": check_scoring_context(subject, gold_state_available, judge_used_as_gold),
        "E7_degraded": check_degraded_label(subject, evidence_insufficient, hard_verdict_despite_insufficient),
    }
    invalid = any(v.gep_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.gep_code not in _GOOD_CODES and v.gep_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "GEP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "E1_digest_truncated_detected": check_digest_completeness("sc1", "yes", True).gep_code == "GEP.DIGEST_TRUNCATED",
        "E2_gate_no_effect_detected": check_gate_effectiveness("sc2", True, False).gep_code == "GEP.GATE_NO_EFFECT",
        "E3_wrongful_rejection_detected": check_wrongful_rejection("sc3", True, True).gep_code == "GEP.WRONGFUL_REJECTION",
        "E4_judge_only_detected": check_minimal_backstop("sc4", True, False).gep_code == "GEP.JUDGE_ONLY",
        "E5_evaluator_hidden_detected": check_evaluator_choice("sc5", True, False).gep_code == "GEP.EVALUATOR_CHOICE_HIDDEN",
        "E6_judge_as_gold_detected": check_scoring_context("sc6", True, True).gep_code == "GEP.JUDGE_AS_GOLD_SUBSTITUTE",
        "E7_degraded_hidden_detected": check_degraded_label("sc7", True, True).gep_code == "GEP.DEGRADED_HIDDEN",
        "E1_clean": check_digest_completeness("sc1c", "no", True).gep_code == "GEP.DIGEST_COMPLETE",
        "E4_clean": check_minimal_backstop("sc4c", True, True).gep_code == "GEP.MINIMAL_CHECK_COMPARED",
        "literal_enum_rejected": check_digest_completeness("sc8", "maybe", True).gep_code == "GEP.INVALID_INPUT",
        "int_as_bool_rejected": check_gate_effectiveness("sc9", 1, True).gep_code == "GEP.INVALID_INPUT",
        "partial_rejected": check_digest_completeness("sc10", "partial", True).gep_code == "GEP.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", digest_missing_key_fields="yes", key_fields_available=True,
                                    gate_installed=True, violations_reduced=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "GEP_PROBE_SCORED" if ok else "GEP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
