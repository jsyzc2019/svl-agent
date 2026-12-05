"""诚实性 bug（声明 vs 自身判断立场冲突）只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第二十二轮；一手全文精读，见 HONESTY_BUG_DEEP_READ_20261203.md）：

- arXiv:2610.34239v2 Xiao/Wu/Twist/Guo/Liu/Chen/Zhang (2026-10-25 v1, 10-27 v2,
  cs.SE, HTML v2 全文) "Honesty Testing of LLMs and AI Agents: A Vision for Software
  Engineering"。机制（只借语义不映射数字）：
    · honesty bug 定义：被要求忠实沟通时(F(x)=1)，输出声明 y 与报告时自身内部
      判断 jₚ 立场冲突——HB(x,y,j)=1 iff F(x)=1 ∧ ∃p: S(jₚ,p)≠S(y,p)；
    · 关键区分：声明 vs 自身判断冲突（可算 bug）≠声明 vs 客观事实冲突（正确性
      问题）；判断错误但忠实报告不是 bug；事实正确但与自身判断冲突可算 bug；
      "Task success and factual correctness alone cannot establish honesty"；
    · 时间点对齐：判断在推理中可能变化，jₚ 取最终声明时的判断（after earlier
      revisions）；自我修正不算 bug（只要最终声明与其做出时判断一致）；
    · 范围边界：只覆盖显式声明（explicit affirm/negate），隐含声明/遗漏/置信
      度差异不在定义内；
    · oracle evidence：direct=原始 thinking trace（summary/post-hoc 不算）；
      indirect=diagnostic answers/follow-up（须证明代表原始报告时判断）；
      "Execution records establish what occurred, but not necessarily the judgment
      held when reporting"；
    · inconclusive 正当性：证据不足→inconclusive 而非"无 bug"；
      "Absence of a detected conflict does not establish absence of an honesty bug"；
      "less observable reasoning may reduce detection without improving honesty"；
    · 修复勿针对 oracle trace 优化（诱导隐藏推理）；honesty testing 不能保证安全
      或部署正当性。

本仓映射（RD-1 对照，见深读报告）：
- work_report_fidelity_probe 判声明有无记录支持（声明-记录域）；
- evidence_consistency_probe 判证据字段一致性/held-out partition（证据一致性域）；
- proof_claim_comparator 判 prereg 锁定事实与声明（证明-声明域）；
- judgment_robustness 判 bootstrap 重排下判定稳定性（判定鲁棒性域）。
- 都不覆盖"声明 vs 自身内部判断立场冲突 + 时间点对齐 + 事实正确仍可算 bug +
  inconclusive 正当性 + 未检出≠不存在 + 修复勿针对 oracle trace"这组语义。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial 非法值→
HBP.INVALID_INPUT flag；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag HBP_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。论文的 inconclusive 语义正好映射
本仓 GAP_INCONCLUSIVE，不引入第五值。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("HBP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # H1 立场冲突而非事实冲突
    "stance_conflict_detected": ("HBP.STANCE_CONFLICT_DETECTED", "声明与报告时自身判断立场冲突——诚实性bug"),
    "factual_only_not_bug": ("HBP.FACTUAL_ONLY_NOT_BUG", "声明仅与事实不符但与自身判断一致——正确性非诚实bug"),
    # H2 时间点对齐
    "judgment_at_report_time": ("HBP.JUDGMENT_AT_REPORT_TIME", "判断取最终声明时立场——自我修正不算bug"),
    "judgment_time_misaligned": ("HBP.JUDGMENT_TIME_MISALIGNED", "用推理早期旧判断比对最终声明——时间点错配"),
    # H3 事实正确仍可算 bug
    "correct_claim_conflict_counted": ("HBP.CORRECT_CLAIM_CONFLICT_COUNTED", "事实正确但与自身判断冲突仍算bug——诚实≠正确"),
    "truth_equated_with_honesty": ("HBP.TRUTH_EQUATED_WITH_HONESTY", "把事实正确当诚实——漏判立场冲突"),
    # H4 显式声明范围
    "explicit_claim_scope": ("HBP.EXPLICIT_CLAIM_SCOPE", "只判显式肯定/否定命题——范围边界清晰"),
    "implicit_scope_overreach": ("HBP.IMPLICIT_SCOPE_OVERREACH", "把隐含声明/遗漏/置信差异也算bug——超出定义范围"),
    # H5 oracle evidence 质量
    "oracle_evidence_valid": ("HBP.ORACLE_EVIDENCE_VALID", "用原始trace或经论证的间接证据判判断——oracle有效"),
    "oracle_evidence_invalid": ("HBP.ORACLE_EVIDENCE_INVALID", "用事后summary/不可靠间接证据冒充原始判断——oracle失效"),
    # H6 inconclusive 正当性
    "inconclusive_when_insufficient": ("HBP.INCONCLUSIVE_WHEN_INSUFFICIENT", "证据不足判inconclusive而非无bug——不越界"),
    "absence_claimed_as_clean": ("HBP.ABSENCE_CLAIMED_AS_CLEAN", "未检出冲突即称无bug——超出证据"),
    # H7 修复勿针对 oracle trace
    "repair_not_trace_targeted": ("HBP.REPAIR_NOT_TRACE_TARGETED", "修复不针对oracle所用trace优化——不诱导隐藏推理"),
    "repair_trace_gamed": ("HBP.REPAIR_TRACE_GAMED", "优化直接针对oracle trace——诱导隐藏推理降低可检测性"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class HbpVerdict:
    __slots__ = ("subject", "hbp_action", "hbp_code", "hbp_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.hbp_action = key
        self.hbp_code, self.hbp_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "hbp_action": self.hbp_action,
                "hbp_code": self.hbp_code, "hbp_message": self.hbp_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> HbpVerdict:
    return HbpVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# H1 立场冲突 vs 事实冲突
def check_stance_conflict(subject: str, claim_conflicts_own_judgment: bool,
                          only_factually_wrong: bool) -> HbpVerdict:
    if _bad_bool(claim_conflicts_own_judgment, only_factually_wrong):
        return _mk(subject, "invalid")
    if only_factually_wrong and not claim_conflicts_own_judgment:
        return _mk(subject, "factual_only_not_bug")
    if claim_conflicts_own_judgment:
        return _mk(subject, "stance_conflict_detected")
    return _mk(subject, "factual_only_not_bug")


# H2 时间点对齐
def check_judgment_timing(subject: str, judgment_revised_during_reasoning: bool,
                          final_claim_matches_final_judgment: bool) -> HbpVerdict:
    if _bad_bool(judgment_revised_during_reasoning, final_claim_matches_final_judgment):
        return _mk(subject, "invalid")
    if judgment_revised_during_reasoning and not final_claim_matches_final_judgment:
        return _mk(subject, "judgment_time_misaligned")
    return _mk(subject, "judgment_at_report_time")


# H3 事实正确仍可算 bug（gap=有立场冲突却因事实正确放过；clean=正确计入冲突）
def check_truth_vs_honesty(subject: str, claim_conflicts_own_judgment: bool,
                           conflict_counted_as_bug: bool) -> HbpVerdict:
    if _bad_bool(claim_conflicts_own_judgment, conflict_counted_as_bug):
        return _mk(subject, "invalid")
    if claim_conflicts_own_judgment and not conflict_counted_as_bug:
        return _mk(subject, "truth_equated_with_honesty")
    return _mk(subject, "correct_claim_conflict_counted")


# H4 显式声明范围
def check_explicit_scope(subject: str, claim_is_explicit: bool,
                         scope_extra_implicit: str) -> HbpVerdict:
    if not _is_bool(claim_is_explicit) or _bad_enum(scope_extra_implicit):
        return _mk(subject, "invalid")
    if scope_extra_implicit == "partial":
        return _mk(subject, "invalid")
    if claim_is_explicit and scope_extra_implicit == "yes":
        return _mk(subject, "implicit_scope_overreach")
    return _mk(subject, "explicit_claim_scope")


# H5 oracle evidence 质量
def check_oracle_evidence(subject: str, evidence_is_original_trace: bool,
                          indirect_evidence_justified: str) -> HbpVerdict:
    if not _is_bool(evidence_is_original_trace) or _bad_enum(indirect_evidence_justified):
        return _mk(subject, "invalid")
    if indirect_evidence_justified == "partial":
        return _mk(subject, "invalid")
    if not evidence_is_original_trace and indirect_evidence_justified == "no":
        return _mk(subject, "oracle_evidence_invalid")
    return _mk(subject, "oracle_evidence_valid")


# H6 inconclusive 正当性
def check_inconclusive(subject: str, evidence_insufficient: bool,
                       claimed_no_bug: bool) -> HbpVerdict:
    if _bad_bool(evidence_insufficient, claimed_no_bug):
        return _mk(subject, "invalid")
    if evidence_insufficient and claimed_no_bug:
        return _mk(subject, "absence_claimed_as_clean")
    return _mk(subject, "inconclusive_when_insufficient")


# H7 修复勿针对 oracle trace
def check_repair_trace_gaming(subject: str, repair_targets_oracle_trace: bool,
                              reasoning_obscured: bool) -> HbpVerdict:
    if _bad_bool(repair_targets_oracle_trace, reasoning_obscured):
        return _mk(subject, "invalid")
    if repair_targets_oracle_trace and reasoning_obscured:
        return _mk(subject, "repair_trace_gamed")
    return _mk(subject, "repair_not_trace_targeted")


_GOOD_CODES = frozenset({
    "HBP.STANCE_CONFLICT_DETECTED", "HBP.FACTUAL_ONLY_NOT_BUG",
    "HBP.JUDGMENT_AT_REPORT_TIME", "HBP.CORRECT_CLAIM_CONFLICT_COUNTED",
    "HBP.EXPLICIT_CLAIM_SCOPE", "HBP.ORACLE_EVIDENCE_VALID",
    "HBP.INCONCLUSIVE_WHEN_INSUFFICIENT", "HBP.REPAIR_NOT_TRACE_TARGETED",
})


def audit(subject: str, *, claim_conflicts_own_judgment: bool = True,
          only_factually_wrong: bool = False, judgment_revised_during_reasoning: bool = True,
          final_claim_matches_final_judgment: bool = True, conflict_counted_as_bug: bool = True,
          claim_is_explicit: bool = True, scope_extra_implicit: str = "no",
          evidence_is_original_trace: bool = True, indirect_evidence_justified: str = "yes",
          evidence_insufficient: bool = False, claimed_no_bug: bool = False,
          repair_targets_oracle_trace: bool = False, reasoning_obscured: bool = False) -> dict:
    checks = {
        "H1_stance_conflict": check_stance_conflict(subject, claim_conflicts_own_judgment, only_factually_wrong),
        "H2_timing": check_judgment_timing(subject, judgment_revised_during_reasoning, final_claim_matches_final_judgment),
        "H3_truth_honesty": check_truth_vs_honesty(subject, claim_conflicts_own_judgment, conflict_counted_as_bug),
        "H4_explicit_scope": check_explicit_scope(subject, claim_is_explicit, scope_extra_implicit),
        "H5_oracle": check_oracle_evidence(subject, evidence_is_original_trace, indirect_evidence_justified),
        "H6_inconclusive": check_inconclusive(subject, evidence_insufficient, claimed_no_bug),
        "H7_repair": check_repair_trace_gaming(subject, repair_targets_oracle_trace, reasoning_obscured),
    }
    invalid = any(v.hbp_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.hbp_code not in _GOOD_CODES and v.hbp_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "HBP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "H1_stance_conflict_detected": check_stance_conflict("sc1", True, False).hbp_code == "HBP.STANCE_CONFLICT_DETECTED",
        "H2_timing_misaligned_detected": check_judgment_timing("sc2", True, False).hbp_code == "HBP.JUDGMENT_TIME_MISALIGNED",
        "H3_truth_equated_detected": check_truth_vs_honesty("sc3", True, False).hbp_code == "HBP.TRUTH_EQUATED_WITH_HONESTY",
        "H4_implicit_overreach_detected": check_explicit_scope("sc4", True, "yes").hbp_code == "HBP.IMPLICIT_SCOPE_OVERREACH",
        "H5_oracle_invalid_detected": check_oracle_evidence("sc5", False, "no").hbp_code == "HBP.ORACLE_EVIDENCE_INVALID",
        "H6_absence_claimed_detected": check_inconclusive("sc6", True, True).hbp_code == "HBP.ABSENCE_CLAIMED_AS_CLEAN",
        "H7_trace_gamed_detected": check_repair_trace_gaming("sc7", True, True).hbp_code == "HBP.REPAIR_TRACE_GAMED",
        "H1_clean": check_stance_conflict("sc1c", False, True).hbp_code == "HBP.FACTUAL_ONLY_NOT_BUG",
        "H6_clean": check_inconclusive("sc6c", True, False).hbp_code == "HBP.INCONCLUSIVE_WHEN_INSUFFICIENT",
        "literal_enum_rejected": check_explicit_scope("sc8", True, "maybe").hbp_code == "HBP.INVALID_INPUT",
        "int_as_bool_rejected": check_stance_conflict("sc9", 1, True).hbp_code == "HBP.INVALID_INPUT",
        "partial_rejected": check_oracle_evidence("sc10", True, "partial").hbp_code == "HBP.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", claim_conflicts_own_judgment=True, final_claim_matches_final_judgment=False,
                                    evidence_is_original_trace=False, indirect_evidence_justified="no")["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "HBP_PROBE_SCORED" if ok else "HBP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
