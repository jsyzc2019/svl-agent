"""答案选择器信号可信度只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第七十二轮；arXiv 官方 abs 一手摘要精读，见
SELECTOR_SIGNAL_DEEP_READ_20261203.md）：

- arXiv:2612.02088《CHAIR2: Learning Which of a Model's Answers to Trust from Designed
  Questions》（Ao Sun；2026-12-01；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · CHAIR 从冻结模型每层读候选分数、在少量标注题上拟合小分类器来从候选答案中选；
    · CHAIR2 用到小模型在新任务上自己采样的解作候选、无标签；两处改变：
    · 其一，CHAIR 的 readout 不够用：模型推理时 readout 会朝它即将给出的答案移动，**无论
      对错**（信号被待答答案污染，不是正确性的可靠指示）；
    · 其二，标签来自设计问题（designed questions），其答案由程序计算，冻结模型答 1200 题、
      每个解自动评分；新任务上分数给八个采样解加权，返回总权重最大者，解码不变、不用目标
      任务标签；
    · 增益来自需要推导的问题而非记忆，随题数增长而非随选题增长；算术逻辑最大，知识依赖
      任务上不比 shuffle-label 对照好；
    · 分数按"它们选出的答案"评估，而非当作校准概率。

本仓映射（RD-1 对照，见深读报告）：
- judge_self_preference_probe 管 judge 偏好同源/同范式来源输出，非自评 readout 被待答答案污染；
- verifier_groundtruth_probe 管验证器输出被当真值，非选择器分数的评估口径；
- claim_rigor_probe 管置信度措辞校准，非"按选出答案评估而非当校准概率"；
- sdt_attribution_probe 管辨别力 d' vs 反应标准，非自评信号的方向性污染；
- 全仓 grep readout drift / shuffle-label / designed question / self-score 探针层无命中。
- 真缺项：补"信号污染披露 + 污染对照 + 设计问题标签可回源 + shuffle-label 对照 + 增益归因
  推导非记忆 + 按选出答案评估 + 不当校准概率"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（label_origin）+ 真 bool，字面串/整数伪装/partial
一律 SSL.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag SSL_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("SSL.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # A1 信号污染披露
    "drift_disclosed": ("SSL.DRIFT_DISCLOSED", "披露自评信号朝待答答案漂移——污染已知"),
    "drift_undisclosed": ("SSL.DRIFT_UNDISCLOSED", "自评信号朝待答答案漂移未披露——对错都被当成可靠"),
    # A2 污染对照
    "drift_control_tested": ("SSL.DRIFT_CONTROL_TESTED", "对照过对错答案的readout——漂移可分离"),
    "drift_control_missing": ("SSL.DRIFT_CONTROL_MISSING", "未对照对错答案readout——漂移不可分离"),
    # A3 设计问题标签可回源（受控枚举）
    "labels_from_designed_questions": ("SSL.LABELS_FROM_DESIGNED_QUESTIONS", "标签来自程序算答案的设计问题——可回源"),
    "labels_unverifiable": ("SSL.LABELS_UNVERIFIABLE", "标签来源不可核——监督不可回源"),
    # A4 shuffle-label 对照
    "shuffle_control_reported": ("SSL.SHUFFLE_CONTROL_REPORTED", "报告shuffle-label对照——增益可归因"),
    "shuffle_control_missing": ("SSL.SHUFFLE_CONTROL_MISSING", "无shuffle-label对照——知识任务假增益未识别"),
    # A5 增益归因推导非记忆
    "gain_attributed_to_derivation": ("SSL.GAIN_ATTRIBUTED_TO_DERIVATION", "增益归因于推导题——机制定位"),
    "gain_source_conflated": ("SSL.GAIN_SOURCE_CONFLATED", "不区分推导与记忆增益——机制未定位"),
    # A6 按选出答案评估
    "evaluated_by_selected_answer": ("SSL.EVALUATED_BY_SELECTED_ANSWER", "按选出的答案评估分数——口径明确"),
    "evaluated_as_probability": ("SSL.EVALUATED_AS_PROBABILITY", "把选择器分数当校准概率——评估口径错配"),
    # A7 不当校准概率
    "calibration_claim_scoped": ("SSL.CALIBRATION_CLAIM_SCOPED", "声明分数非校准概率——不过度解读"),
    "calibration_overclaimed": ("SSL.CALIBRATION_OVERCLAIMED", "把分数过度解读为置信度——无校准证据"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class SslVerdict:
    __slots__ = ("subject", "ssl_action", "ssl_code", "ssl_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.ssl_action = key
        self.ssl_code, self.ssl_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "ssl_action": self.ssl_action,
                "ssl_code": self.ssl_code, "ssl_message": self.ssl_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> SslVerdict:
    return SslVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# A1 信号污染披露
def check_drift_disclosure(subject: str, readout_drifts_to_answer: bool,
                           drift_disclosed: bool) -> SslVerdict:
    if _bad_bool(readout_drifts_to_answer, drift_disclosed):
        return _mk(subject, "invalid")
    if readout_drifts_to_answer and not drift_disclosed:
        return _mk(subject, "drift_undisclosed")
    return _mk(subject, "drift_disclosed")


# A2 污染对照
def check_drift_control(subject: str, self_signal_used: bool,
                        drift_control_tested: bool) -> SslVerdict:
    if _bad_bool(self_signal_used, drift_control_tested):
        return _mk(subject, "invalid")
    if self_signal_used and not drift_control_tested:
        return _mk(subject, "drift_control_missing")
    return _mk(subject, "drift_control_tested")


# A3 设计问题标签可回源（受控枚举）
def check_label_origin(subject: str, label_claimed_verifiable: bool,
                       label_origin: str) -> SslVerdict:
    if not _is_bool(label_claimed_verifiable) or _bad_enum(label_origin):
        return _mk(subject, "invalid")
    if label_origin == "partial":
        return _mk(subject, "invalid")
    if label_claimed_verifiable and label_origin == "no":
        return _mk(subject, "labels_unverifiable")
    return _mk(subject, "labels_from_designed_questions")


# A4 shuffle-label 对照
def check_shuffle_control(subject: str, gain_claimed_on_knowledge_tasks: bool,
                          shuffle_control_reported: bool) -> SslVerdict:
    if _bad_bool(gain_claimed_on_knowledge_tasks, shuffle_control_reported):
        return _mk(subject, "invalid")
    if gain_claimed_on_knowledge_tasks and not shuffle_control_reported:
        return _mk(subject, "shuffle_control_missing")
    return _mk(subject, "shuffle_control_reported")


# A5 增益归因推导非记忆
def check_gain_attribution(subject: str, gain_observed: bool,
                           derived_vs_recall_separated: bool) -> SslVerdict:
    if _bad_bool(gain_observed, derived_vs_recall_separated):
        return _mk(subject, "invalid")
    if gain_observed and not derived_vs_recall_separated:
        return _mk(subject, "gain_source_conflated")
    return _mk(subject, "gain_attributed_to_derivation")


# A6 按选出答案评估
def check_evaluation_basis(subject: str, score_evaluated_by_selected_answer: bool,
                           treated_as_calibrated_probability: bool) -> SslVerdict:
    if _bad_bool(score_evaluated_by_selected_answer, treated_as_calibrated_probability):
        return _mk(subject, "invalid")
    if treated_as_calibrated_probability:
        return _mk(subject, "evaluated_as_probability")
    return _mk(subject, "evaluated_by_selected_answer")


# A7 不当校准概率
def check_calibration_scope(subject: str, score_interpreted_as_confidence: bool,
                            calibration_evidence_available: bool) -> SslVerdict:
    if _bad_bool(score_interpreted_as_confidence, calibration_evidence_available):
        return _mk(subject, "invalid")
    if score_interpreted_as_confidence and not calibration_evidence_available:
        return _mk(subject, "calibration_overclaimed")
    return _mk(subject, "calibration_claim_scoped")


_GOOD_CODES = frozenset({
    "SSL.DRIFT_DISCLOSED", "SSL.DRIFT_CONTROL_TESTED",
    "SSL.LABELS_FROM_DESIGNED_QUESTIONS", "SSL.SHUFFLE_CONTROL_REPORTED",
    "SSL.GAIN_ATTRIBUTED_TO_DERIVATION", "SSL.EVALUATED_BY_SELECTED_ANSWER",
    "SSL.CALIBRATION_CLAIM_SCOPED",
})


def audit(subject: str, *, readout_drifts_to_answer: bool = False, drift_disclosed: bool = True,
          self_signal_used: bool = False, drift_control_tested: bool = True,
          label_claimed_verifiable: bool = False, label_origin: str = "yes",
          gain_claimed_on_knowledge_tasks: bool = False, shuffle_control_reported: bool = True,
          gain_observed: bool = False, derived_vs_recall_separated: bool = True,
          score_evaluated_by_selected_answer: bool = True, treated_as_calibrated_probability: bool = False,
          score_interpreted_as_confidence: bool = False, calibration_evidence_available: bool = True) -> dict:
    checks = {
        "A1_drift_disclosure": check_drift_disclosure(subject, readout_drifts_to_answer, drift_disclosed),
        "A2_drift_control": check_drift_control(subject, self_signal_used, drift_control_tested),
        "A3_label_origin": check_label_origin(subject, label_claimed_verifiable, label_origin),
        "A4_shuffle_control": check_shuffle_control(subject, gain_claimed_on_knowledge_tasks, shuffle_control_reported),
        "A5_gain_attribution": check_gain_attribution(subject, gain_observed, derived_vs_recall_separated),
        "A6_evaluation_basis": check_evaluation_basis(subject, score_evaluated_by_selected_answer, treated_as_calibrated_probability),
        "A7_calibration_scope": check_calibration_scope(subject, score_interpreted_as_confidence, calibration_evidence_available),
    }
    invalid = any(v.ssl_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.ssl_code not in _GOOD_CODES and v.ssl_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "SSL_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "A1_drift_undisclosed_detected": check_drift_disclosure("sc1", True, False).ssl_code == "SSL.DRIFT_UNDISCLOSED",
        "A2_drift_control_missing_detected": check_drift_control("sc2", True, False).ssl_code == "SSL.DRIFT_CONTROL_MISSING",
        "A3_labels_unverifiable_detected": check_label_origin("sc3", True, "no").ssl_code == "SSL.LABELS_UNVERIFIABLE",
        "A4_shuffle_control_missing_detected": check_shuffle_control("sc4", True, False).ssl_code == "SSL.SHUFFLE_CONTROL_MISSING",
        "A5_gain_source_conflated_detected": check_gain_attribution("sc5", True, False).ssl_code == "SSL.GAIN_SOURCE_CONFLATED",
        "A6_evaluated_as_probability_detected": check_evaluation_basis("sc6", True, True).ssl_code == "SSL.EVALUATED_AS_PROBABILITY",
        "A7_calibration_overclaimed_detected": check_calibration_scope("sc7", True, False).ssl_code == "SSL.CALIBRATION_OVERCLAIMED",
        "A1_clean": check_drift_disclosure("sc1c", True, True).ssl_code == "SSL.DRIFT_DISCLOSED",
        "A4_clean": check_shuffle_control("sc4c", True, True).ssl_code == "SSL.SHUFFLE_CONTROL_REPORTED",
        "literal_enum_rejected": check_label_origin("sc8", True, "maybe").ssl_code == "SSL.INVALID_INPUT",
        "int_as_bool_rejected": check_drift_control("sc9", 1, True).ssl_code == "SSL.INVALID_INPUT",
        "partial_rejected": check_label_origin("sc10", True, "partial").ssl_code == "SSL.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", readout_drifts_to_answer=True, drift_disclosed=False,
                                    self_signal_used=True, drift_control_tested=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "SSL_PROBE_SCORED" if ok else "SSL_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
