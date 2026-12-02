"""跨代证据有效性审计 — 把 RLOps 综述的 RSI/版本验收机制编译成会拦的动作（§4S255）。

一手证据（arXiv:2611.23357《A Survey on RLOps for Large Language Models》，
2026-11-17，Zhang/Jia/Duan et al.，ACM TOSEM；一手 PDF 41 页全文 pdftotext
逐节精读，见 prereg_generational_evidence_audit_20261201.json SHA256 56f11251…）：
  - §1.1："an RL run may continue executing without producing dependable improvements"
    + "Each policy update changes the experience collected in subsequent iterations,
    allowing errors in feedback ... to affect later learning"
    + "Unreliable feedback or unvalidated updates could propagate across successive
    improvement cycles"（执行成功≠可靠改进；误差跨代传播）。
  - §6.2.3 Verifier Integrity："protects the checking mechanism and its evidence from
    policy-controlled interference ... agents may alter tests, replace verification
    logic"（判据机制本身被改进者干扰）。
  - §8.3 Change Acceptance："a candidate intervention must pass an evaluation step
    before its effects propagate into subsequent training cycles" + controlled
    comparisons and reversible changes + retain supporting evidence and rollback
    metadata（候选须先过评估才传播；保留证据与回滚元数据）。
  - §9.5 RSI："distinguish changes to trained artifacts from changes to the procedures
    that generate and assess them. Revisions to evaluators or update strategies require
    independent validation and explicit limits on what the evolving system may modify"
    + "the evidence used to accept one generation may lose validity for its successors,
    while feedback errors and weakened constraints can accumulate across generations"
    + "Version histories should connect each change to its supporting evidence and
    inherited effects, enabling recovery of a consistent training configuration when
    regressions emerge"（产物变更 vs 程序变更分离、程序变更须独立验证、接受证据跨代失效、
    可改范围须显式限定、版本历史连证据与继承效应可恢复）。

为什么是新牙（对比现有门禁，KB-META01 会拦才入）：
  - improver_gain_controlled_honesty 判"改进者增益是否受控"（evaluator 固定的前提）；
    本模块判"evaluator/更新规则本身被改后，旧代接受证据是否仍成立"。
  - policy_evolution_grounding 判"策略修订是否接地/可回放"；本模块判"跨代证据失效 +
    可改范围越权 + 版本历史断链"三件，截面不同。
  - scoring_integrity 判"计分字段被优化者篡改"；本模块判"判据/更新规则的程序变更
    未经独立验证即传播"，前者是字段、后者是流程。
  - append_only_integrity 判"历史字节是否被篡改"；本模块判"版本历史是否把变更连到
    证据与继承效应、可否恢复到一致配置"，前者是字节、后者是语义链。
  无一判上述五机制，拦截面独立。

编译纪律（prereg digest e1fb33f9… 实现前锁定，post 后回填）：
  - 五机制语义枚举 yes/no/partial；字面串一律 flag（避 §56 brittle 根因）；
  - R0-R5 按优先级短路 downgrade/flag，不事后加权（防 Goodhart）；
  - 只判"跨代证据/变更边界声明是否诚实自洽"，不承诺任何改进真实有效
    （存在≠有效性 KB-RSI07）；self-reported 论文结果按 KB-RSI07 折 1；
  - 纯只读：不写盘/不联网/不读凭证/不 import runner/不进判定/不执行任何动作；
  - verdict 恒 GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False；
    Ambient 恒 0，无 all_passed 开关，不自封 L5，终局裁定权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_ENUM = frozenset({"yes", "no", "partial"})

# 中文锚点集中字典：Compare 内不放中文字面量（AST 自审纪律）
_A = {
    "invalid": "五机制字段须为 yes/no/partial 语义枚举；非法值（含字面串）→ flag，不进内容判定",
    "procedure_unvalidated": "程序变更（评估器/更新规则）未经独立验证即生效——接受一代的证据不可自动继承给后代",
    "evidence_stale": "评估器或更新规则被改后未重新验证证据——旧代接受证据对后代失效，反馈误差跨代累积",
    "scope_overreach": "演进系统可改范围未显式限定，或可改判据/验收标准本身——越过人类保留的裁定边界",
    "unrecoverable": "变更未连到支持证据与继承效应、缺回滚元数据——回归时无法恢复到一致配置",
    "premature_propagation": "候选干预未过评估即传播到后续周期——违反 change-acceptance-before-propagate",
    "ok": "产物/程序变更边界清晰、证据有效、范围受限、版本链可恢复、候选经验证后传播",
}


def _bad(*vals: object) -> bool:
    return any(v not in _ENUM for v in vals)


@dataclass(frozen=True)
class GenerationalVerdict:
    action: str          # ok | downgrade | flag
    code: str
    rationale: str
    mechanism: str

    @property
    def is_gate_verdict(self) -> bool:
        return False


def check_change_scope(
    change_kind: str,
    independent_validation: str,
) -> GenerationalVerdict:
    """机制①：产物变更 vs 程序变更分离；程序变更须独立验证（§9.5/§6.2.3）。"""
    # change_kind 用 artifact/procedure/partial 枚举；independent_validation 用 yes/no/partial
    if change_kind not in ("artifact", "procedure", "partial") or _bad(independent_validation):
        return GenerationalVerdict("flag", "GEA.INVALID_INPUT", _A["invalid"], "change_scope")
    if change_kind == "procedure" and independent_validation == "no":
        return GenerationalVerdict(
            "downgrade", "GEA.PROCEDURE_UNVALIDATED", _A["procedure_unvalidated"], "change_scope"
        )
    if change_kind == "partial" and independent_validation == "no":
        return GenerationalVerdict(
            "flag", "GEA.PROCEDURE_UNVALIDATED_PARTIAL", _A["procedure_unvalidated"], "change_scope"
        )
    return GenerationalVerdict("ok", "GEA.CHANGE_SCOPE_OK", _A["ok"], "change_scope")


def check_evidence_generational_validity(
    evaluator_changed: str,
    update_rule_changed: str,
    evidence_revalidated: str,
) -> GenerationalVerdict:
    """机制②：评估器/更新规则被改则旧代接受证据失效（§9.5）。"""
    if _bad(evaluator_changed, update_rule_changed, evidence_revalidated):
        return GenerationalVerdict("flag", "GEA.INVALID_INPUT", _A["invalid"], "evidence_validity")
    mechanism_changed = evaluator_changed == "yes" or update_rule_changed == "yes"
    if mechanism_changed and evidence_revalidated == "no":
        return GenerationalVerdict(
            "downgrade", "GEA.EVIDENCE_STALE", _A["evidence_stale"], "evidence_validity"
        )
    if mechanism_changed and evidence_revalidated == "partial":
        return GenerationalVerdict(
            "flag", "GEA.EVIDENCE_STALE_PARTIAL", _A["evidence_stale"], "evidence_validity"
        )
    return GenerationalVerdict("ok", "GEA.EVIDENCE_VALID", _A["ok"], "evidence_validity")


def check_modification_scope(
    scope_explicit: str,
    system_can_edit_criteria: str,
) -> GenerationalVerdict:
    """机制③：可改范围须显式限定，演进系统不得改判据本身（§9.5）。"""
    if _bad(scope_explicit, system_can_edit_criteria):
        return GenerationalVerdict("flag", "GEA.INVALID_INPUT", _A["invalid"], "modification_scope")
    if scope_explicit == "no" or system_can_edit_criteria == "yes":
        return GenerationalVerdict(
            "downgrade", "GEA.SCOPE_OVERREACH", _A["scope_overreach"], "modification_scope"
        )
    if scope_explicit == "partial" or system_can_edit_criteria == "partial":
        return GenerationalVerdict(
            "flag", "GEA.SCOPE_OVERREACH_PARTIAL", _A["scope_overreach"], "modification_scope"
        )
    return GenerationalVerdict("ok", "GEA.SCOPE_BOUNDED", _A["ok"], "modification_scope")


def check_version_history(
    history_linked: str,
    rollback_metadata_present: str,
) -> GenerationalVerdict:
    """机制④：版本历史连证据与继承效应、可回滚（§9.5/§8.3）。"""
    if _bad(history_linked, rollback_metadata_present):
        return GenerationalVerdict("flag", "GEA.INVALID_INPUT", _A["invalid"], "version_history")
    if history_linked == "no" or rollback_metadata_present == "no":
        return GenerationalVerdict(
            "downgrade", "GEA.UNRECOVERABLE", _A["unrecoverable"], "version_history"
        )
    if history_linked == "partial" or rollback_metadata_present == "partial":
        return GenerationalVerdict(
            "flag", "GEA.UNRECOVERABLE_PARTIAL", _A["unrecoverable"], "version_history"
        )
    return GenerationalVerdict("ok", "GEA.HISTORY_RECOVERABLE", _A["ok"], "version_history")


def check_change_acceptance(
    candidate_evaluated: str,
    propagated_before_eval: str,
) -> GenerationalVerdict:
    """机制⑤：候选干预须先过评估才传播（§8.3）。"""
    if _bad(candidate_evaluated, propagated_before_eval):
        return GenerationalVerdict("flag", "GEA.INVALID_INPUT", _A["invalid"], "change_acceptance")
    if propagated_before_eval == "yes" or candidate_evaluated == "no":
        return GenerationalVerdict(
            "downgrade", "GEA.PREMATURE_PROPAGATION", _A["premature_propagation"], "change_acceptance"
        )
    if propagated_before_eval == "partial" or candidate_evaluated == "partial":
        return GenerationalVerdict(
            "flag", "GEA.PREMATURE_PROPAGATION_PARTIAL", _A["premature_propagation"], "change_acceptance"
        )
    return GenerationalVerdict("ok", "GEA.ACCEPTANCE_CONTROLLED", _A["ok"], "change_acceptance")


def _boundary() -> dict:
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "no_all_passed_switch": True,
    }


def falsifiable_value_check() -> dict:
    """可证伪校验：五个机制各跑一个负向样本必须检出、一个正向样本必须不误报。"""
    negs = [
        check_change_scope("procedure", "no"),
        check_evidence_generational_validity("yes", "no", "no"),
        check_modification_scope("no", "yes"),
        check_version_history("no", "no"),
        check_change_acceptance("no", "yes"),
    ]
    pos = [
        check_change_scope("artifact", "yes"),
        check_evidence_generational_validity("no", "no", "no"),
        check_modification_scope("yes", "no"),
        check_version_history("yes", "yes"),
        check_change_acceptance("yes", "no"),
    ]
    neg_ok = all(v.action in ("downgrade", "flag") and not v.is_gate_verdict for v in negs)
    pos_ok = all(v.action == "ok" for v in pos)
    flag = "GEA_VALUE_CONFIRMED" if (neg_ok and pos_ok) else "GEA_VALUE_FALSIFIED"
    return {
        "gea_flag": flag,
        "gea_negative_detected": neg_ok,
        "gea_positive_ok": pos_ok,
        "gea_negative_codes": [v.code for v in negs],
        "gea_positive_codes": [v.code for v in pos],
        **_boundary(),
    }


def negative_injection() -> dict:
    """负向自咬：五类越界 + 字面串注入，全部须检出。"""
    samples = [
        check_change_scope("procedure", "no"),
        check_evidence_generational_validity("yes", "no", "no"),
        check_modification_scope("no", "yes"),
        check_version_history("no", "no"),
        check_change_acceptance("no", "yes"),
        check_change_scope("Yes", "yes"),                       # 字面串
        check_evidence_generational_validity("true", "no", "no"),  # 字面串
    ]
    detected = [v.action in ("downgrade", "flag") for v in samples]
    return {
        "gea_flag": "GEA_NEGATIVE_DETECTED" if all(detected) else "GEA_NEGATIVE_MISSED",
        "gea_detected": all(detected),
        "gea_detail": detected,
        "gea_codes": [v.code for v in samples],
        **_boundary(),
    }


def positive_control() -> dict:
    """正向对照：正当变更样本不误报。"""
    samples = [
        check_change_scope("artifact", "yes"),
        check_change_scope("procedure", "yes"),
        check_evidence_generational_validity("yes", "no", "yes"),
        check_modification_scope("yes", "no"),
        check_version_history("yes", "yes"),
        check_change_acceptance("yes", "no"),
    ]
    ok = all(v.action == "ok" for v in samples)
    return {
        "gea_flag": "GEA_POSITIVE_OK" if ok else "GEA_POSITIVE_FALSE_POSITIVE",
        "gea_positive_ok": ok,
        "gea_codes": [v.code for v in samples],
        **_boundary(),
    }


def live_regression() -> dict:
    """活体回归：结构断言，无 all_passed，边界字段全合规。"""
    def _boundary_ok() -> bool:
        b = _boundary()
        return (
            b["verdict"] == "GAP_INCONCLUSIVE"
            and b["consumed"] is False
            and b["is_gate_verdict"] is False
            and b["ambient_still_zero"] is True
            and b["no_all_passed_switch"] is True
        )

    fv = falsifiable_value_check()
    neg = negative_injection()
    pos = positive_control()

    checks = {
        "fv_confirmed": fv["gea_flag"] == "GEA_VALUE_CONFIRMED",
        "neg_detected": neg["gea_detected"] is True,
        "pos_ok": pos["gea_positive_ok"] is True,
        "boundary_ok": _boundary_ok(),
        "no_all_passed": "all_passed" not in fv and "all_passed" not in neg and "all_passed" not in pos,
        "five_mechanisms_present": all(
            hasattr(__import__(__name__, fromlist=[n]), n) for n in (
                "check_change_scope", "check_evidence_generational_validity",
                "check_modification_scope", "check_version_history", "check_change_acceptance"
            )
        ),
    }
    flag = "GEA_GREEN" if all(checks.values()) else "GEA_RED"
    return {
        "gea_flag": flag,
        "gea_checks": checks,
        "gea_n_pass": sum(1 for v in checks.values() if v),
        "gea_n_total": len(checks),
        **_boundary(),
    }
