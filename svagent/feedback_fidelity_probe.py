"""反馈保真度只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第九轮；一手论文摘要精读，见 FEEDBACK_FIDELITY_DEEP_READ_20261203.md）：

- arXiv:2603.28052 Meta-Harness: End-to-End Optimization of Model Harnesses
  (Lee/Nair/Zhang/Khattab/Finn, Stanford, 2026-03-30, cs.AI)。核心：现有文本优化器
  【过度压缩反馈】(compress feedback too aggressively)，不匹配 harness 这类结构化对象；
  Meta-Harness 的 agentic proposer 通过【文件系统访问所有先前候选的源代码、分数、执行
  trace】，从而能提出新设计而非在上一版小修小补。结果：在线分类 +7.7 分且少 4x context
  tokens、IMO 级数学 +4.7 分（五个 held-out 模型平均）、编码超最佳手工基线。
  范畴借用的是【反馈保真度判据】，不映射性能数字。

本仓映射（RD-1 对照，见深读报告）：
- feedback_compounding_probe 管"反馈→加速度的状态传承"，不管"反馈被压缩到丢源码/trace"；
- generational_evidence_audit 管"证据代际有效性/可回滚"，不管 proposer 看到的反馈粒度；
- 本仓 §4S290 每轮读文献→代码化，proposer（即本 agent）看到的证据保真度直接决定能否
  提出新设计——此探针是直接体检尺。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装→ffp_.INVALID_INPUT flag；
短路返回不事后加权；中文锚点 _A 集中；四值边界固定(GAP_INCONCLUSIVE/consumedFalse/
is_gate_verdictFalse/Ambient0)；flag FFP_SCORED 不自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("FFP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # F1 source code accessible
    "source_accessible": ("FFP.SOURCE_ACCESSIBLE", "proposer能访问候选源码——结构化对象可被设计"),
    "source_opaque": ("FFP.SOURCE_OPAQUE", "proposer看不到源码只收摘要——harness类结构对象盲改"),
    # F2 scores accessible
    "scores_accessible": ("FFP.SCORES_ACCESSIBLE", "proposer能看各候选分数——有量化反馈"),
    "scores_hidden": ("FFP.SCORES_HIDDEN", "proposer看不到分数——无量化反馈"),
    # F3 full execution trace accessible
    "trace_accessible": ("FFP.TRACE_ACCESSIBLE", "proposer能看完整执行trace——定位失败于哪一步"),
    "trace_omitted": ("FFP.TRACE_OMITTED", "proposer只看结果不看trace——无法归因过程失败"),
    # F4 not over-compressed
    "fidelity_preserved": ("FFP.FIDELITY_PRESERVED", "反馈未被过度压缩为纯文本——保留结构化信息"),
    "over_compressed": ("FFP.OVER_COMPRESSED", "反馈被压成扁平摘要——丢源码/结构，重蹈文本优化器覆辙"),
    # F5 cross-candidate history traceable
    "history_traceable": ("FFP.HISTORY_TRACEABLE", "先前候选源码/分数/trace可追溯——历史经验可复用"),
    "history_lost": ("FFP.HISTORY_LOST", "先前候选只留结论不留原始材料——历史经验失真"),
    # F6 new design not just local tweak
    "new_design_enabled": ("FFP.NEW_DESIGN_ENABLED", "rich反馈使能提出新设计——非仅小修小补"),
    "only_local_tweak": ("FFP.ONLY_LOCAL_TWEAK", "反馈不足只能在上一版小修小补——结构创新被压制"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class FfpVerdict:
    __slots__ = ("subject", "ffp_action", "ffp_code", "ffp_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.ffp_action = key
        self.ffp_code, self.ffp_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "ffp_action": self.ffp_action,
                "ffp_code": self.ffp_code, "ffp_message": self.ffp_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> FfpVerdict:
    return FfpVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# F1 源码可访问
def check_source_accessible(subject: str, proposer_sees_source: bool,
                            objects_are_structural: bool) -> FfpVerdict:
    if _bad_bool(proposer_sees_source, objects_are_structural):
        return _mk(subject, "invalid")
    if objects_are_structural and not proposer_sees_source:
        return _mk(subject, "source_opaque")
    return _mk(subject, "source_accessible")


# F2 分数可访问
def check_scores_accessible(subject: str, proposer_sees_scores: bool,
                            quantitative_feedback_claimed: str) -> FfpVerdict:
    if not _is_bool(proposer_sees_scores) or _bad_enum(quantitative_feedback_claimed):
        return _mk(subject, "invalid")
    if quantitative_feedback_claimed == "partial":
        return _mk(subject, "invalid")
    if not proposer_sees_scores and quantitative_feedback_claimed == "yes":
        return _mk(subject, "scores_hidden")
    return _mk(subject, "scores_accessible")


# F3 完整 trace 可访问
def check_trace_accessible(subject: str, proposer_sees_full_trace: bool,
                           process_failure_to_diagnose: bool) -> FfpVerdict:
    if _bad_bool(proposer_sees_full_trace, process_failure_to_diagnose):
        return _mk(subject, "invalid")
    if process_failure_to_diagnose and not proposer_sees_full_trace:
        return _mk(subject, "trace_omitted")
    return _mk(subject, "trace_accessible")


# F4 反馈未被过度压缩
def check_not_over_compressed(subject: str, feedback_is_flat_summary: str,
                              structural_info_preserved: bool) -> FfpVerdict:
    if _bad_enum(feedback_is_flat_summary) or not _is_bool(structural_info_preserved):
        return _mk(subject, "invalid")
    if feedback_is_flat_summary == "partial":
        return _mk(subject, "invalid")
    if feedback_is_flat_summary == "yes" and not structural_info_preserved:
        return _mk(subject, "over_compressed")
    return _mk(subject, "fidelity_preserved")


# F5 跨候选历史可追溯
def check_history_traceable(subject: str, prior_candidates_exist: bool,
                            raw_materials_retained: bool) -> FfpVerdict:
    if _bad_bool(prior_candidates_exist, raw_materials_retained):
        return _mk(subject, "invalid")
    if prior_candidates_exist and not raw_materials_retained:
        return _mk(subject, "history_lost")
    return _mk(subject, "history_traceable")


# F6 新设计而非小修小补
def check_new_design(subject: str, rich_feedback_available: bool,
                     only_local_tweak: str) -> FfpVerdict:
    if not _is_bool(rich_feedback_available) or _bad_enum(only_local_tweak):
        return _mk(subject, "invalid")
    if only_local_tweak == "partial":
        return _mk(subject, "invalid")
    if only_local_tweak == "yes" and rich_feedback_available:
        return _mk(subject, "only_local_tweak")
    return _mk(subject, "new_design_enabled")


_GOOD_CODES = frozenset({
    "FFP.SOURCE_ACCESSIBLE", "FFP.SCORES_ACCESSIBLE", "FFP.TRACE_ACCESSIBLE",
    "FFP.FIDELITY_PRESERVED", "FFP.HISTORY_TRACEABLE", "FFP.NEW_DESIGN_ENABLED",
})


def audit(subject: str, *, proposer_sees_source: bool = True, objects_are_structural: bool = True,
          proposer_sees_scores: bool = True, quantitative_feedback_claimed: str = "yes",
          proposer_sees_full_trace: bool = True, process_failure_to_diagnose: bool = True,
          feedback_is_flat_summary: str = "no", structural_info_preserved: bool = True,
          prior_candidates_exist: bool = True, raw_materials_retained: bool = True,
          rich_feedback_available: bool = True, only_local_tweak: str = "no") -> dict:
    checks = {
        "F1_source": check_source_accessible(subject, proposer_sees_source, objects_are_structural),
        "F2_scores": check_scores_accessible(subject, proposer_sees_scores, quantitative_feedback_claimed),
        "F3_trace": check_trace_accessible(subject, proposer_sees_full_trace, process_failure_to_diagnose),
        "F4_fidelity": check_not_over_compressed(subject, feedback_is_flat_summary, structural_info_preserved),
        "F5_history": check_history_traceable(subject, prior_candidates_exist, raw_materials_retained),
        "F6_new_design": check_new_design(subject, rich_feedback_available, only_local_tweak),
    }
    invalid = any(v.ffp_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items() if v.ffp_code not in _GOOD_CODES and v.ffp_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "FFP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "F1_source_opaque_detected": check_source_accessible("sc1", False, True).ffp_code == "FFP.SOURCE_OPAQUE",
        "F2_scores_hidden_detected": check_scores_accessible("sc2", False, "yes").ffp_code == "FFP.SCORES_HIDDEN",
        "F3_trace_omitted_detected": check_trace_accessible("sc3", False, True).ffp_code == "FFP.TRACE_OMITTED",
        "F4_over_compressed_detected": check_not_over_compressed("sc4", "yes", False).ffp_code == "FFP.OVER_COMPRESSED",
        "F5_history_lost_detected": check_history_traceable("sc5", True, False).ffp_code == "FFP.HISTORY_LOST",
        "F6_only_local_tweak_detected": check_new_design("sc6", True, "yes").ffp_code == "FFP.ONLY_LOCAL_TWEAK",
        "F1_clean": check_source_accessible("sc1c", True, True).ffp_code == "FFP.SOURCE_ACCESSIBLE",
        "F4_clean": check_not_over_compressed("sc4c", "no", True).ffp_code == "FFP.FIDELITY_PRESERVED",
        "literal_enum_rejected": check_scores_accessible("sc7", True, "maybe").ffp_code == "FFP.INVALID_INPUT",
        "int_as_bool_rejected": check_source_accessible("sc8", 1, True).ffp_code == "FFP.INVALID_INPUT",
        "partial_rejected": check_not_over_compressed("sc9", "partial", True).ffp_code == "FFP.INVALID_INPUT",
        "audit_gap_detected": audit("sc10", proposer_sees_source=False, feedback_is_flat_summary="yes",
                                    structural_info_preserved=False)["ok"] is False,
        "audit_clean": audit("sc11")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "FFP_PROBE_SCORED" if ok else "FFP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
