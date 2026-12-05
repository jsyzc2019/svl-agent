"""judge稳定性-一致性分离只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第九十轮；arXiv 官方 abs 一手摘要精读，见
STABILITY_AGREEMENT_DEEP_READ_20261203.md）：

- arXiv:2612.00337《SLED: Evaluating LLMs as Answerers and Judges for Low-Resource
  Domain-Specific Legal QAs》（Osamah Abduljalil/Hessah Alfurih/Waad Alhoshan；2026-11-30；
  cs.AI/cs.CL；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · 低资源非英语领域的 LLM 法律 QA 系统评估不足：专家验证贵、judge 可靠性与 self-preference
      不确定、公开基准有训练数据污染风险；
    · SLED 联合评估答案质量、judge 一致性、人类专家对齐；在科威特劳动法上用 125 个去污染
      阿拉伯语 QA 对（16 判例 + 109 印刷书，律师映射法条）；
    · 四 LLM 作 answerer 与 judge，BM25 RAG(K=8)+IRAC prompting，每个 judge 给所有模型
      （含自己）在 correctness/completeness/fluency 上打三次（1-5 分，中位数稳定）；
    · 4x4 矩阵分析 self-preference，专家审阅 100 分层答案，ICC/kappa/Spearman/Wilcoxon 评估一致；
    · 结果：judge 内稳定性高（平均 ICC=0.92）但跨 judge 正确性一致低（ICC=0.42）——稳定性
      不保证跨评估者一致；排除自评的跨模型分与专家 broadly 对齐；检索失败使正确性降 1.5 点。

本仓映射（RD-1 对照，见深读报告）：
- judge_panel_agreement_probe 管 agreement 依赖 panel 构成、reliability blind、weak panel，非
  "同一个 judge 重复打分稳定"与"不同 judge 之间一致"的显式分离；
- judge_self_preference_probe 管自偏好 4x4 矩阵，非稳定性 vs 一致性分离；
- sdt_attribution_probe 管辨别力 vs 标准，非 test-retest vs inter-rater；
- 全仓 grep test-retest / within-judge / stability vs agreement 探针层零命中。
- 真缺项：补"稳定性-一致性分离 + 重复打分测过 + 跨 judge 一致测过 + 内稳不外推 + 自评排除 +
  专家对齐核验 + 检索失败归因"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（stability_scope）+ 真 bool，字面串/整数伪装/partial
一律 STA.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag STA_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("STA.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # A1 稳定性-一致性分离
    "stability_agreement_separated": ("STA.STABILITY_AGREEMENT_SEPARATED", "分离稳定性与一致性——两种信度不混"),
    "stability_agreement_conflated": ("STA.STABILITY_AGREEMENT_CONFLATED", "稳定性当一致性——高内稳掩盖低跨评一致"),
    # A2 重复打分测过
    "test_retest_measured": ("STA.TEST_RETEST_MEASURED", "测过同一judge重复打分——内部稳定性可见"),
    "test_retest_unmeasured": ("STA.TEST_RETEST_UNMEASURED", "未测重复打分——稳定性假设"),
    # A3 跨judge一致测过（受控枚举）
    "cross_judge_measured": ("STA.CROSS_JUDGE_MEASURED", "测过跨judge一致——一致性可见"),
    "cross_judge_unmeasured": ("STA.CROSS_JUDGE_UNMEASURED", "未测跨judge一致——一致性盲区"),
    # A4 内稳不外推
    "stability_not_extrapolated": ("STA.STABILITY_NOT_EXTRAPOLATED", "不把内稳外推为跨评一致——归因边界清楚"),
    "stability_overextrapolated": ("STA.STABILITY_OVEREXTRAPOLATED", "内稳外推为一致——信度越界"),
    # A5 自评排除
    "self_eval_excluded": ("STA.SELF_EVAL_EXCLUDED", "排除自评后重算一致——自偏好不污染"),
    "self_eval_included": ("STA.SELF_EVAL_INCLUDED", "未排自评——自偏好混入一致"),
    # A6 专家对齐核验
    "expert_alignment_checked": ("STA.EXPERT_ALIGNMENT_CHECKED", "对照专家判断——一致性有外部锚"),
    "expert_alignment_absent": ("STA.EXPERT_ALIGNMENT_ABSENT", "无专家对照——一致仅内部自洽"),
    # A7 检索失败归因
    "retrieval_failure_attributed": ("STA.RETRIEVAL_FAILURE_ATTRIBUTED", "归因检索失败对正确性的影响——失败源可定位"),
    "retrieval_failure_ignored": ("STA.RETRIEVAL_FAILURE_IGNORED", "检索失败未归因——正确性下降原因不明"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class StaVerdict:
    __slots__ = ("subject", "sta_action", "sta_code", "sta_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.sta_action = key
        self.sta_code, self.sta_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "sta_action": self.sta_action,
                "sta_code": self.sta_code, "sta_message": self.sta_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> StaVerdict:
    return StaVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# A1 稳定性-一致性分离
def check_stability_agreement(subject: str, stability_reported: bool,
                              agreement_separated: bool) -> StaVerdict:
    if _bad_bool(stability_reported, agreement_separated):
        return _mk(subject, "invalid")
    if stability_reported and not agreement_separated:
        return _mk(subject, "stability_agreement_conflated")
    return _mk(subject, "stability_agreement_separated")


# A2 重复打分测过
def check_test_retest(subject: str, within_judge_reliability_claimed: bool,
                      test_retest_measured: bool) -> StaVerdict:
    if _bad_bool(within_judge_reliability_claimed, test_retest_measured):
        return _mk(subject, "invalid")
    if within_judge_reliability_claimed and not test_retest_measured:
        return _mk(subject, "test_retest_unmeasured")
    return _mk(subject, "test_retest_measured")


# A3 跨judge一致测过（受控枚举）
def check_cross_judge(subject: str, agreement_claimed: bool,
                      stability_scope: str) -> StaVerdict:
    if not _is_bool(agreement_claimed) or _bad_enum(stability_scope):
        return _mk(subject, "invalid")
    if stability_scope == "partial":
        return _mk(subject, "invalid")
    if agreement_claimed and stability_scope == "no":
        return _mk(subject, "cross_judge_unmeasured")
    return _mk(subject, "cross_judge_measured")


# A4 内稳不外推
def check_stability_extrapolation(subject: str, high_within_stability: bool,
                                  not_extrapolated: bool) -> StaVerdict:
    if _bad_bool(high_within_stability, not_extrapolated):
        return _mk(subject, "invalid")
    if high_within_stability and not not_extrapolated:
        return _mk(subject, "stability_overextrapolated")
    return _mk(subject, "stability_not_extrapolated")


# A5 自评排除
def check_self_eval_exclusion(subject: str, judges_score_themselves: bool,
                              self_eval_excluded: bool) -> StaVerdict:
    if _bad_bool(judges_score_themselves, self_eval_excluded):
        return _mk(subject, "invalid")
    if judges_score_themselves and not self_eval_excluded:
        return _mk(subject, "self_eval_included")
    return _mk(subject, "self_eval_excluded")


# A6 专家对齐核验
def check_expert_alignment(subject: str, agreement_claimed: bool,
                           expert_alignment_checked: bool) -> StaVerdict:
    if _bad_bool(agreement_claimed, expert_alignment_checked):
        return _mk(subject, "invalid")
    if agreement_claimed and not expert_alignment_checked:
        return _mk(subject, "expert_alignment_absent")
    return _mk(subject, "expert_alignment_checked")


# A7 检索失败归因
def check_retrieval_failure(subject: str, correctness_dropped: bool,
                            retrieval_failure_attributed: bool) -> StaVerdict:
    if _bad_bool(correctness_dropped, retrieval_failure_attributed):
        return _mk(subject, "invalid")
    if correctness_dropped and not retrieval_failure_attributed:
        return _mk(subject, "retrieval_failure_ignored")
    return _mk(subject, "retrieval_failure_attributed")


_GOOD_CODES = frozenset({
    "STA.STABILITY_AGREEMENT_SEPARATED", "STA.TEST_RETEST_MEASURED",
    "STA.CROSS_JUDGE_MEASURED", "STA.STABILITY_NOT_EXTRAPOLATED",
    "STA.SELF_EVAL_EXCLUDED", "STA.EXPERT_ALIGNMENT_CHECKED",
    "STA.RETRIEVAL_FAILURE_ATTRIBUTED",
})


def audit(subject: str, *, stability_reported: bool = False, agreement_separated: bool = True,
          within_judge_reliability_claimed: bool = False, test_retest_measured: bool = True,
          agreement_claimed: bool = False, stability_scope: str = "yes",
          high_within_stability: bool = False, not_extrapolated: bool = True,
          judges_score_themselves: bool = False, self_eval_excluded: bool = True,
          expert_alignment_checked: bool = True, correctness_dropped: bool = False,
          retrieval_failure_attributed: bool = True) -> dict:
    checks = {
        "A1_stability_agreement": check_stability_agreement(subject, stability_reported, agreement_separated),
        "A2_test_retest": check_test_retest(subject, within_judge_reliability_claimed, test_retest_measured),
        "A3_cross_judge": check_cross_judge(subject, agreement_claimed, stability_scope),
        "A4_stability_extrapolation": check_stability_extrapolation(subject, high_within_stability, not_extrapolated),
        "A5_self_eval_exclusion": check_self_eval_exclusion(subject, judges_score_themselves, self_eval_excluded),
        "A6_expert_alignment": check_expert_alignment(subject, agreement_claimed, expert_alignment_checked),
        "A7_retrieval_failure": check_retrieval_failure(subject, correctness_dropped, retrieval_failure_attributed),
    }
    invalid = any(v.sta_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.sta_code not in _GOOD_CODES and v.sta_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "STA_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "A1_stability_agreement_conflated_detected": check_stability_agreement("sc1", True, False).sta_code == "STA.STABILITY_AGREEMENT_CONFLATED",
        "A2_test_retest_unmeasured_detected": check_test_retest("sc2", True, False).sta_code == "STA.TEST_RETEST_UNMEASURED",
        "A3_cross_judge_unmeasured_detected": check_cross_judge("sc3", True, "no").sta_code == "STA.CROSS_JUDGE_UNMEASURED",
        "A4_stability_overextrapolated_detected": check_stability_extrapolation("sc4", True, False).sta_code == "STA.STABILITY_OVEREXTRAPOLATED",
        "A5_self_eval_included_detected": check_self_eval_exclusion("sc5", True, False).sta_code == "STA.SELF_EVAL_INCLUDED",
        "A6_expert_alignment_absent_detected": check_expert_alignment("sc6", True, False).sta_code == "STA.EXPERT_ALIGNMENT_ABSENT",
        "A7_retrieval_failure_ignored_detected": check_retrieval_failure("sc7", True, False).sta_code == "STA.RETRIEVAL_FAILURE_IGNORED",
        "A1_clean": check_stability_agreement("sc1c", True, True).sta_code == "STA.STABILITY_AGREEMENT_SEPARATED",
        "A3_clean": check_cross_judge("sc3c", True, "yes").sta_code == "STA.CROSS_JUDGE_MEASURED",
        "literal_enum_rejected": check_cross_judge("sc8", True, "maybe").sta_code == "STA.INVALID_INPUT",
        "int_as_bool_rejected": check_test_retest("sc9", 1, True).sta_code == "STA.INVALID_INPUT",
        "partial_rejected": check_cross_judge("sc10", True, "partial").sta_code == "STA.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", stability_reported=True, agreement_separated=False,
                                    high_within_stability=True, not_extrapolated=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "STA_PROBE_SCORED" if ok else "STA_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
