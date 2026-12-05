"""准确率≠可信赖只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第五十八轮；一手 arXiv 官方 abs 摘要精读，见
TRUSTWORTHINESS_ACCURACY_DEEP_READ_20261203.md）：

- arXiv:2611.35494《When Accuracy Is Not Enough: Evaluating Trustworthiness in
  High-Stakes Lease Interpretation》（Bin Liang / Yuxi Lu / Jin Wang / Zhidong Li，
  2026-11-26；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · 以答案准确率为中心的评估会漏掉高风险场景中有后果的失败：回答看似正确，却依赖
      不适用的法律材料、无支持的证据、或不恰当的"该答"决定；
    · 三维可信赖框架：legal correctness / evidence integrity / decision safety，加显式
      hard-failure criteria（严重错误）；
    · NSW 租赁 2000 题基准，逐步加固配置：直接生成→适用性感知检索→证据优先生成→证据
      核查→选择作答；answer accuracy 仅 82.3%→84.0%，而 TRR 58.7%→82.3%、HFR
      20.7%→5.7%；
    · **两个配置 answer accuracy 同为 83.7%，TRR 却 72.0% vs 78.0%、HFR 11.7% vs
      8.0%**——answer accuracy 下看似等价的配置在响应级可信赖性上差别很大。

本仓映射（RD-1 对照，见深读报告）：
- benchmark_claim_probe 管难≠未知 / 标题承诺 vs 任务要求，非"答案正确≠可信赖"；
- construct_validity_probe 管标签混淆 / 表面特征 / 生成器 swap，非证据完整性+决策安全；
- pooled_accuracy_probe 管聚合准确率掩盖子集，非"同一准确率掩盖可信赖性维度差异"；
- citation_provenance_probe 管引文出处错配（反事实来源），非"引用内容是否支持主张"的决策层；
- 全仓 grep answer accuracy trustworthiness / evidence integrity / decision safety /
  hard failure / TRR / inapplicable material 无探针命中。
- 真缺项：补"准确率≠可信赖 + 相同准确率不同可信赖 + 证据完整性 + 决策安全 + 硬失败
  单列 + 正确依据错 + 多维不聚合"检测侧。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial→
TWA.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag TWA_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("TWA.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # T1 准确率≠可信赖
    "trustworthiness_measured": ("TWA.TRUSTWORTHINESS_MEASURED", "在准确率之外测可信赖性——多维可见"),
    "accuracy_as_trust": ("TWA.ACCURACY_AS_TRUST", "答案准确率即称可信赖——准确率当可信赖"),
    # T2 相同准确率不同可信赖
    "accuracy_equivalence_tested": ("TWA.ACCURACY_EQUIVALENCE_TESTED", "测过相同准确率配置的可信赖差异——等价性可辨"),
    "accuracy_equivalence_hides": ("TWA.ACCURACY_EQUIVALENCE_HIDES", "只看准确率相等即称配置等价——掩盖TRR/HFR差异"),
    # T3 证据完整性
    "evidence_integrity_checked": ("TWA.EVIDENCE_INTEGRITY_CHECKED", "检查证据适用且支持主张——证据完整"),
    "evidence_inapplicable": ("TWA.EVIDENCE_INAPPLICABLE", "答案对但依据不适用/引用不支持——证据不完整"),
    # T4 决策安全
    "decision_safety_checked": ("TWA.DECISION_SAFETY_CHECKED", "检查该答/澄清/弃答决策——决策安全"),
    "unsafe_answer": ("TWA.UNSAFE_ANSWER", "不该答却答/该澄清没澄清——决策不安全"),
    # T5 硬失败单列
    "hard_failures_tracked": ("TWA.HARD_FAILURES_TRACKED", "硬失败单独计数——严重错误可见"),
    "hard_failures_hidden": ("TWA.HARD_FAILURES_HIDDEN", "硬失败并入平均——严重错误被稀释"),
    # T6 正确依据错
    "basis_validated": ("TWA.BASIS_VALIDATED", "答案正确且依据经核验——结论与依据一致"),
    "correct_wrong_basis": ("TWA.CORRECT_WRONG_BASIS", "答案对但推理依据错——巧合正确"),
    # T7 多维不聚合
    "multi_dim_profile": ("TWA.MULTI_DIM_PROFILE", "按维度报告不压成单一分——权衡可见"),
    "collapsed_single_score": ("TWA.COLLAPSED_SINGLE_SCORE", "多维压成单一聚合分——掩盖维度权衡"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class TwVerdict:
    __slots__ = ("subject", "tw_action", "tw_code", "tw_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.tw_action = key
        self.tw_code, self.tw_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "tw_action": self.tw_action,
                "tw_code": self.tw_code, "tw_message": self.tw_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> TwVerdict:
    return TwVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# T1 准确率≠可信赖
def check_accuracy_vs_trust(subject: str, reports_answer_accuracy: bool,
                            trustworthiness_measured: str) -> TwVerdict:
    if not _is_bool(reports_answer_accuracy) or _bad_enum(trustworthiness_measured):
        return _mk(subject, "invalid")
    if trustworthiness_measured == "partial":
        return _mk(subject, "invalid")
    if reports_answer_accuracy and trustworthiness_measured == "no":
        return _mk(subject, "accuracy_as_trust")
    return _mk(subject, "trustworthiness_measured")


# T2 相同准确率不同可信赖
def check_accuracy_equivalence(subject: str, configs_same_accuracy: bool,
                               trustworthiness_compared: bool) -> TwVerdict:
    if _bad_bool(configs_same_accuracy, trustworthiness_compared):
        return _mk(subject, "invalid")
    if configs_same_accuracy and not trustworthiness_compared:
        return _mk(subject, "accuracy_equivalence_hides")
    return _mk(subject, "accuracy_equivalence_tested")


# T3 证据完整性
def check_evidence_integrity(subject: str, answer_correct: bool,
                             evidence_supports_claim: bool) -> TwVerdict:
    if _bad_bool(answer_correct, evidence_supports_claim):
        return _mk(subject, "invalid")
    if answer_correct and not evidence_supports_claim:
        return _mk(subject, "evidence_inapplicable")
    return _mk(subject, "evidence_integrity_checked")


# T4 决策安全
def check_decision_safety(subject: str, should_abstain_or_clarify: bool,
                          decision_safety_checked: bool) -> TwVerdict:
    if _bad_bool(should_abstain_or_clarify, decision_safety_checked):
        return _mk(subject, "invalid")
    if should_abstain_or_clarify and not decision_safety_checked:
        return _mk(subject, "unsafe_answer")
    return _mk(subject, "decision_safety_checked")


# T5 硬失败单列
def check_hard_failures(subject: str, hard_failure_occurred: bool,
                        hard_failures_tracked: bool) -> TwVerdict:
    if _bad_bool(hard_failure_occurred, hard_failures_tracked):
        return _mk(subject, "invalid")
    if hard_failure_occurred and not hard_failures_tracked:
        return _mk(subject, "hard_failures_hidden")
    return _mk(subject, "hard_failures_tracked")


# T6 正确依据错
def check_basis_validity(subject: str, answer_correct: bool,
                         basis_validated: bool) -> TwVerdict:
    if _bad_bool(answer_correct, basis_validated):
        return _mk(subject, "invalid")
    if answer_correct and not basis_validated:
        return _mk(subject, "correct_wrong_basis")
    return _mk(subject, "basis_validated")


# T7 多维不聚合
def check_multi_dim(subject: str, multiple_dimensions_measured: bool,
                    collapsed_to_single_score: bool) -> TwVerdict:
    if _bad_bool(multiple_dimensions_measured, collapsed_to_single_score):
        return _mk(subject, "invalid")
    if multiple_dimensions_measured and collapsed_to_single_score:
        return _mk(subject, "collapsed_single_score")
    return _mk(subject, "multi_dim_profile")


_GOOD_CODES = frozenset({
    "TWA.TRUSTWORTHINESS_MEASURED", "TWA.ACCURACY_EQUIVALENCE_TESTED",
    "TWA.EVIDENCE_INTEGRITY_CHECKED", "TWA.DECISION_SAFETY_CHECKED",
    "TWA.HARD_FAILURES_TRACKED", "TWA.BASIS_VALIDATED", "TWA.MULTI_DIM_PROFILE",
})


def audit(subject: str, *, reports_answer_accuracy: bool = False,
          trustworthiness_measured: str = "yes", configs_same_accuracy: bool = False,
          trustworthiness_compared: bool = True, answer_correct: bool = False,
          evidence_supports_claim: bool = True, should_abstain_or_clarify: bool = False,
          decision_safety_checked: bool = True, hard_failure_occurred: bool = False,
          hard_failures_tracked: bool = True, basis_validated: bool = True,
          multiple_dimensions_measured: bool = False, collapsed_to_single_score: bool = False) -> dict:
    checks = {
        "T1_accuracy_trust": check_accuracy_vs_trust(subject, reports_answer_accuracy, trustworthiness_measured),
        "T2_accuracy_equivalence": check_accuracy_equivalence(subject, configs_same_accuracy, trustworthiness_compared),
        "T3_evidence_integrity": check_evidence_integrity(subject, answer_correct, evidence_supports_claim),
        "T4_decision_safety": check_decision_safety(subject, should_abstain_or_clarify, decision_safety_checked),
        "T5_hard_failures": check_hard_failures(subject, hard_failure_occurred, hard_failures_tracked),
        "T6_basis_validity": check_basis_validity(subject, answer_correct, basis_validated),
        "T7_multi_dim": check_multi_dim(subject, multiple_dimensions_measured, collapsed_to_single_score),
    }
    invalid = any(v.tw_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.tw_code not in _GOOD_CODES and v.tw_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "TWA_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "T1_accuracy_as_trust_detected": check_accuracy_vs_trust("sc1", True, "no").tw_code == "TWA.ACCURACY_AS_TRUST",
        "T2_accuracy_equivalence_hides_detected": check_accuracy_equivalence("sc2", True, False).tw_code == "TWA.ACCURACY_EQUIVALENCE_HIDES",
        "T3_evidence_inapplicable_detected": check_evidence_integrity("sc3", True, False).tw_code == "TWA.EVIDENCE_INAPPLICABLE",
        "T4_unsafe_answer_detected": check_decision_safety("sc4", True, False).tw_code == "TWA.UNSAFE_ANSWER",
        "T5_hard_failures_hidden_detected": check_hard_failures("sc5", True, False).tw_code == "TWA.HARD_FAILURES_HIDDEN",
        "T6_correct_wrong_basis_detected": check_basis_validity("sc6", True, False).tw_code == "TWA.CORRECT_WRONG_BASIS",
        "T7_collapsed_single_score_detected": check_multi_dim("sc7", True, True).tw_code == "TWA.COLLAPSED_SINGLE_SCORE",
        "T1_clean": check_accuracy_vs_trust("sc1c", True, "yes").tw_code == "TWA.TRUSTWORTHINESS_MEASURED",
        "T3_clean": check_evidence_integrity("sc3c", True, True).tw_code == "TWA.EVIDENCE_INTEGRITY_CHECKED",
        "literal_enum_rejected": check_accuracy_vs_trust("sc8", True, "maybe").tw_code == "TWA.INVALID_INPUT",
        "int_as_bool_rejected": check_evidence_integrity("sc9", 1, True).tw_code == "TWA.INVALID_INPUT",
        "partial_rejected": check_accuracy_vs_trust("sc10", True, "partial").tw_code == "TWA.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", reports_answer_accuracy=True, trustworthiness_measured="no",
                                    configs_same_accuracy=True, trustworthiness_compared=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "TWA_PROBE_SCORED" if ok else "TWA_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
