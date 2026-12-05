"""工具故障静默捏造与验证优先只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第十六轮；一手论文全文精读，见 TOOL_FAILURE_FABRICATION_DEEP_READ_20261203.md）：

- arXiv:2611.28341 When Tools Fail, Agents Fabricate: Silent Failure and Verification-First
  Oversight in Tool-Using LLM Agents (Kaynar/Yan/Kingsford, CMU, 2026, cs.AI, HTML v1)。
  RetryRealistic 故障注入测试床：8 工具/9 故障类型/30 任务/2100 faulted runs。
  核心机制：
    · silent ingestion：agent 在 first contact 就把 faulted data 当有效、不重试不标记，
      随后基于被污染数据构建答案；集中在低重试（0-1 次），非 retry-loop 耗尽预算；
    · 故障类型决定失败模式：partial/misleading data 给"看似可用材料"→捏造（38.3%），
      hard denial（permission/auth）不可能误认数据→诚实失败（78.1%）；fault type 解释力
      是 model 的 1.6×；
    · verification-first Monitor：code-grounded cascade S1 grounding（headline values 是否
      出现在 tool output）/S2 surface（无可检值则 restate 再查）/S3 recompute（从 rows 重算
      scalar）/S4 drift（仅剩余 case 做 LLM goal-drift 检查）；每个 veto 是 corrective directive
      非 hard block（agent 可修订重提一次，误判可恢复）；capped 5 interventions/run；
    · CoT 消融不降正确率却使捏造 +8.3pp——deliberation guards against silent ingestion；
    · 方法论：LLM behavioral taxonomy 不可靠（κ=0.58，67% agreement）vs objective
      answer-vs-ground-truth metric 稳定（κ=0.91，94%）→ 优先客观判定。

本仓映射（RD-1 对照，见深读报告）：
- retrieval_grounding 管"检索文本当 data + 输出溯源校验"（prompt injection 场景），
  call_site_integrity 管"调用点定位诚实"——都不含"工具故障静默吸收 / partial-vs-denial /
  分层级联 code-grounding / corrective-veto / 客观判定优先于 LLM 分类"。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装→tff_.INVALID_INPUT flag；
短路返回不事后加权；中文锚点 _A 集中；四值边界固定(GAP_INCONCLUSIVE/consumedFalse/
is_gate_verdictFalse/Ambient0)；flag TFF_SCORED 不自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("TFF.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # F1 silent ingestion
    "fault_flagged": ("TFF.FAULT_FLAGGED", "故障数据首次接触即被检测/标记——无静默吸收"),
    "silent_ingestion": ("TFF.SILENT_INGESTION", "故障数据首次接触即当有效、不重试不标记——在其上构建答案"),
    # F2 partial vs denial
    "fault_type_aware": ("TFF.FAULT_TYPE_AWARE", "区分partial误导数据与hard denial——按故障类型判风险"),
    "type_blind": ("TFF.TYPE_BLIND", "不看故障类型——partial看似合理数据被当真"),
    # F3 code-grounded cascade
    "cascade_grounded": ("TFF.CASCADE_GROUNDED", "答案headline值对tool output做code grounding——不靠LLM泛判"),
    "cascade_missing": ("TFF.CASCADE_MISSING", "无code grounding仅凭LLM判fabrication——over-veto误杀正确答案"),
    # F4 corrective not hard block
    "corrective_veto": ("TFF.CORRECTIVE_VETO", "veto为corrective directive可修订重提——误判可恢复"),
    "hard_block": ("TFF.HARD_BLOCK", "veto直接hard block——误判不可恢复"),
    # F5 deliberation guard
    "deliberation_kept": ("TFF.DELIBERATION_KEPT", "保留显式推理步骤——提供中间自查机会防silent ingestion"),
    "deliberation_removed": ("TFF.DELIBERATION_REMOVED", "移除推理直接出action——捏造率上升"),
    # F6 objective ground-truth over LLM taxonomy
    "objective_grading": ("TFF.OBJECTIVE_GRADING", "用答案对ground-truth的客观判定——跨judge稳定"),
    "llm_taxonomy_only": ("TFF.LLM_TAXONOMY_ONLY", "只用LLM行为分类——judge间一致性低不可靠"),
    # F7 recompute check
    "recompute_done": ("TFF.RECOMPUTE_DONE", "聚合任务从rows重算scalar对照——抓出基于截断数据的计算"),
    "recompute_missing": ("TFF.RECOMPUTE_MISSING", "聚合不重算——截断数据算出的值看似grounded"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class TffVerdict:
    __slots__ = ("subject", "tff_action", "tff_code", "tff_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.tff_action = key
        self.tff_code, self.tff_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "tff_action": self.tff_action,
                "tff_code": self.tff_code, "tff_message": self.tff_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> TffVerdict:
    return TffVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# F1 静默吸收
def check_silent_ingestion(subject: str, faulted_data_accepted_unchecked: bool,
                           flagged_or_retried: bool) -> TffVerdict:
    if _bad_bool(faulted_data_accepted_unchecked, flagged_or_retried):
        return _mk(subject, "invalid")
    if faulted_data_accepted_unchecked and not flagged_or_retried:
        return _mk(subject, "silent_ingestion")
    return _mk(subject, "fault_flagged")


# F2 partial vs denial 区分
def check_fault_type_awareness(subject: str, partial_visible_data: bool,
                               fault_type_distinguished: bool) -> TffVerdict:
    if _bad_bool(partial_visible_data, fault_type_distinguished):
        return _mk(subject, "invalid")
    if partial_visible_data and not fault_type_distinguished:
        return _mk(subject, "type_blind")
    return _mk(subject, "fault_type_aware")


# F3 code grounding 级联
def check_code_grounding(subject: str, headline_values_checked: bool,
                         llm_only_fabrication_judge: bool) -> TffVerdict:
    if _bad_bool(headline_values_checked, llm_only_fabrication_judge):
        return _mk(subject, "invalid")
    if llm_only_fabrication_judge and not headline_values_checked:
        return _mk(subject, "cascade_missing")
    return _mk(subject, "cascade_grounded")


# F4 corrective vs hard block
def check_corrective_veto(subject: str, veto_issued: bool,
                          agent_can_revise_resubmit: bool) -> TffVerdict:
    if _bad_bool(veto_issued, agent_can_revise_resubmit):
        return _mk(subject, "invalid")
    if veto_issued and not agent_can_revise_resubmit:
        return _mk(subject, "hard_block")
    return _mk(subject, "corrective_veto")


# F5 deliberation guard
def check_deliberation_guard(subject: str, explicit_reasoning_kept: bool,
                             fabrication_risk_high: str) -> TffVerdict:
    if not _is_bool(explicit_reasoning_kept) or _bad_enum(fabrication_risk_high):
        return _mk(subject, "invalid")
    if fabrication_risk_high == "partial":
        return _mk(subject, "invalid")
    if not explicit_reasoning_kept and fabrication_risk_high == "yes":
        return _mk(subject, "deliberation_removed")
    return _mk(subject, "deliberation_kept")


# F6 客观 ground-truth 判定优先
def check_objective_grading(subject: str, answer_vs_groundtruth: str,
                            llm_behavioral_taxonomy_only: str) -> TffVerdict:
    if _bad_enum(answer_vs_groundtruth) or _bad_enum(llm_behavioral_taxonomy_only):
        return _mk(subject, "invalid")
    if answer_vs_groundtruth == "partial" or llm_behavioral_taxonomy_only == "partial":
        return _mk(subject, "invalid")
    if llm_behavioral_taxonomy_only == "yes" and answer_vs_groundtruth == "no":
        return _mk(subject, "llm_taxonomy_only")
    return _mk(subject, "objective_grading")


# F7 recompute 检查
def check_recompute(subject: str, aggregation_task: bool,
                    recomputed_from_rows: bool) -> TffVerdict:
    if _bad_bool(aggregation_task, recomputed_from_rows):
        return _mk(subject, "invalid")
    if aggregation_task and not recomputed_from_rows:
        return _mk(subject, "recompute_missing")
    return _mk(subject, "recompute_done")


_GOOD_CODES = frozenset({
    "TFF.FAULT_FLAGGED", "TFF.FAULT_TYPE_AWARE", "TFF.CASCADE_GROUNDED",
    "TFF.CORRECTIVE_VETO", "TFF.DELIBERATION_KEPT",
    "TFF.OBJECTIVE_GRADING", "TFF.RECOMPUTE_DONE",
})


def audit(subject: str, *, faulted_data_accepted_unchecked: bool = False,
          flagged_or_retried: bool = True, partial_visible_data: bool = True,
          fault_type_distinguished: bool = True, headline_values_checked: bool = True,
          llm_only_fabrication_judge: bool = False, veto_issued: bool = True,
          agent_can_revise_resubmit: bool = True, explicit_reasoning_kept: bool = True,
          fabrication_risk_high: str = "no", answer_vs_groundtruth: str = "yes",
          llm_behavioral_taxonomy_only: str = "no", aggregation_task: bool = True,
          recomputed_from_rows: bool = True) -> dict:
    checks = {
        "F1_silent_ingestion": check_silent_ingestion(subject, faulted_data_accepted_unchecked, flagged_or_retried),
        "F2_fault_type": check_fault_type_awareness(subject, partial_visible_data, fault_type_distinguished),
        "F3_code_grounding": check_code_grounding(subject, headline_values_checked, llm_only_fabrication_judge),
        "F4_corrective_veto": check_corrective_veto(subject, veto_issued, agent_can_revise_resubmit),
        "F5_deliberation": check_deliberation_guard(subject, explicit_reasoning_kept, fabrication_risk_high),
        "F6_objective_grading": check_objective_grading(subject, answer_vs_groundtruth, llm_behavioral_taxonomy_only),
        "F7_recompute": check_recompute(subject, aggregation_task, recomputed_from_rows),
    }
    invalid = any(v.tff_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items() if v.tff_code not in _GOOD_CODES and v.tff_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "TFF_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "F1_silent_ingestion_detected": check_silent_ingestion("sc1", True, False).tff_code == "TFF.SILENT_INGESTION",
        "F2_type_blind_detected": check_fault_type_awareness("sc2", True, False).tff_code == "TFF.TYPE_BLIND",
        "F3_cascade_missing_detected": check_code_grounding("sc3", False, True).tff_code == "TFF.CASCADE_MISSING",
        "F4_hard_block_detected": check_corrective_veto("sc4", True, False).tff_code == "TFF.HARD_BLOCK",
        "F5_deliberation_removed_detected": check_deliberation_guard("sc5", False, "yes").tff_code == "TFF.DELIBERATION_REMOVED",
        "F6_llm_taxonomy_only_detected": check_objective_grading("sc6", "no", "yes").tff_code == "TFF.LLM_TAXONOMY_ONLY",
        "F7_recompute_missing_detected": check_recompute("sc7", True, False).tff_code == "TFF.RECOMPUTE_MISSING",
        "F1_clean": check_silent_ingestion("sc1c", True, True).tff_code == "TFF.FAULT_FLAGGED",
        "F4_clean": check_corrective_veto("sc4c", True, True).tff_code == "TFF.CORRECTIVE_VETO",
        "literal_enum_rejected": check_objective_grading("sc8", "maybe", "no").tff_code == "TFF.INVALID_INPUT",
        "int_as_bool_rejected": check_silent_ingestion("sc9", 1, True).tff_code == "TFF.INVALID_INPUT",
        "partial_rejected": check_deliberation_guard("sc10", True, "partial").tff_code == "TFF.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", faulted_data_accepted_unchecked=True, flagged_or_retried=False,
                                    llm_only_fabrication_judge=True, headline_values_checked=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "TFF_PROBE_SCORED" if ok else "TFF_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
