"""验证器真值假设只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第五十六轮；一手 arXiv 官方 abs 摘要精读，见
VERIFIER_GROUNDTRUTH_DEEP_READ_20261203.md）：

- arXiv:2611.34427《Mitigating Hallucinations in Medical Question Answering on ESC
  Cardiology Guidelines: Evaluation and Retrieval Optimization》
  （Ilkin Masimov / Rufana Baghirli / Muhammad Rashid，2026-11-25；arXiv 官方 abs 一手
  摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · verify-and-revise 流水线（逐条声明对检索证据核查）是标准缓解手段，但评估几乎普遍
      把**验证器的输出当作真值**，这一假设很少被检验；
    · 逐条对人工判断测量流水线失败：被 flag 的声明中只有 44.7-50.6% 是真幻觉；
    · 纠正循环 85.2-95.1% 收敛，**但 35% 的真实最终错误是纠正引入的**；
    · 单次运行真幻觉召回 35.6-41.2%，三次并集 71-80%；验证器一致性中等（kappa 0.505）；
    · 盲探估计 accepted-claim 漏检率 3.2%；最终真实错误率 1.7%；
    · 结论：逐声明验证把幻觉内容降一个数量级，但瓶颈是**验证器可靠性而非生成**，必须
      测量而非假设。

本仓映射（RD-1 对照，见深读报告）：
- verifier_audit_probe 管 verifier 作 reward proxy 的 signed gap / selection error /
  saturation / padding / starvation / harmless band / magnitude——奖励代理语境，非"验证器
  输出被当真值 + 纠错引入新错"；
- monitor_calibration_probe 管描述/判定/解释分离，非验证器可靠性作为瓶颈；
- gate_evidence_probe 管门控证据充分性，非 verify-and-revise 纠正循环副作用；
- tool_failure_fabrication_probe 管 headline 值 tool output 回源，非验证器自身被当真值；
- 全仓 grep verifier ground truth / flagged hallucination / correction introduce error /
  converged wrong / single-run recall / verifier agreement kappa 无探针命中。
- 真缺项：补"验证器真值假设 + flag 精度 + 纠错引入错 + 收敛≠正确 + 多次召回 +
  验证器一致性 + 瓶颈归属"检测侧。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial→
VGT.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag VGT_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("VGT.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # V1 验证器真值假设
    "verifier_audited": ("VGT.VERIFIER_AUDITED", "验证器输出经人工/独立真值审计——未当默认真值"),
    "verifier_as_groundtruth": ("VGT.VERIFIER_AS_GROUNDTRUTH", "验证器输出直接当真值——可靠性假设未测"),
    # V2 flag 精度
    "flag_precision_measured": ("VGT.FLAG_PRECISION_MEASURED", "测过被flag声明的真幻觉占比——误报率可知"),
    "flag_precision_unknown": ("VGT.FLAG_PRECISION_UNKNOWN", "未测flag精度——误报过半也不知"),
    # V3 纠错引入错
    "correction_side_effect_checked": ("VGT.CORRECTION_SIDE_EFFECT_CHECKED", "检查过纠正是否引入新错——副作用可见"),
    "correction_side_effect_hidden": ("VGT.CORRECTION_SIDE_EFFECT_HIDDEN", "只看纠错收敛不查新引入错——副作用隐藏"),
    # V4 收敛≠正确
    "convergence_validated": ("VGT.CONVERGENCE_VALIDATED", "收敛结果经真值验证——收敛且正确"),
    "convergence_as_correct": ("VGT.CONVERGENCE_AS_CORRECT", "循环收敛即称正确——收敛当正确"),
    # V5 多次召回
    "multi_run_recall": ("VGT.MULTI_RUN_RECALL", "报单次与多次并集召回——覆盖率透明"),
    "single_run_recall_only": ("VGT.SINGLE_RUN_RECALL_ONLY", "只报单次召回——覆盖率低估"),
    # V6 验证器一致性
    "verifier_agreement_measured": ("VGT.VERIFIER_AGREEMENT_MEASURED", "测过验证器间一致性——可靠性有据"),
    "verifier_agreement_unknown": ("VGT.VERIFIER_AGREEMENT_UNKNOWN", "未测验证器一致性——可靠性未知"),
    # V7 瓶颈归属
    "bottleneck_attributed": ("VGT.BOTTLENECK_ATTRIBUTED", "确认瓶颈在验证器非生成器——归因正确"),
    "bottleneck_misattributed": ("VGT.BOTTLENECK_MISATTRIBUTED", "把瓶颈归给生成器——验证器可靠性被忽略"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class VgtVerdict:
    __slots__ = ("subject", "vgt_action", "vgt_code", "vgt_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.vgt_action = key
        self.vgt_code, self.vgt_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "vgt_action": self.vgt_action,
                "vgt_code": self.vgt_code, "vgt_message": self.vgt_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> VgtVerdict:
    return VgtVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 验证器真值假设
def check_verifier_groundtruth(subject: str, verifier_output_used_as_truth: bool,
                               verifier_audited: str) -> VgtVerdict:
    if not _is_bool(verifier_output_used_as_truth) or _bad_enum(verifier_audited):
        return _mk(subject, "invalid")
    if verifier_audited == "partial":
        return _mk(subject, "invalid")
    if verifier_output_used_as_truth and verifier_audited == "no":
        return _mk(subject, "verifier_as_groundtruth")
    return _mk(subject, "verifier_audited")


# V2 flag 精度
def check_flag_precision(subject: str, claims_flagged: bool,
                         flag_precision_measured: bool) -> VgtVerdict:
    if _bad_bool(claims_flagged, flag_precision_measured):
        return _mk(subject, "invalid")
    if claims_flagged and not flag_precision_measured:
        return _mk(subject, "flag_precision_unknown")
    return _mk(subject, "flag_precision_measured")


# V3 纠错引入错
def check_correction_side_effect(subject: str, correction_applied: bool,
                                 side_effect_checked: bool) -> VgtVerdict:
    if _bad_bool(correction_applied, side_effect_checked):
        return _mk(subject, "invalid")
    if correction_applied and not side_effect_checked:
        return _mk(subject, "correction_side_effect_hidden")
    return _mk(subject, "correction_side_effect_checked")


# V4 收敛≠正确
def check_convergence(subject: str, loop_converged: bool,
                      convergence_validated: bool) -> VgtVerdict:
    if _bad_bool(loop_converged, convergence_validated):
        return _mk(subject, "invalid")
    if loop_converged and not convergence_validated:
        return _mk(subject, "convergence_as_correct")
    return _mk(subject, "convergence_validated")


# V5 多次召回
def check_multi_run_recall(subject: str, single_run_recall_reported: bool,
                           multi_run_union_reported: bool) -> VgtVerdict:
    if _bad_bool(single_run_recall_reported, multi_run_union_reported):
        return _mk(subject, "invalid")
    if single_run_recall_reported and not multi_run_union_reported:
        return _mk(subject, "single_run_recall_only")
    return _mk(subject, "multi_run_recall")


# V6 验证器一致性
def check_verifier_agreement(subject: str, multiple_verifiers_used: bool,
                             agreement_measured: bool) -> VgtVerdict:
    if _bad_bool(multiple_verifiers_used, agreement_measured):
        return _mk(subject, "invalid")
    if multiple_verifiers_used and not agreement_measured:
        return _mk(subject, "verifier_agreement_unknown")
    return _mk(subject, "verifier_agreement_measured")


# V7 瓶颈归属
def check_bottleneck(subject: str, verifier_is_bottleneck: bool,
                     bottleneck_attributed: bool) -> VgtVerdict:
    if _bad_bool(verifier_is_bottleneck, bottleneck_attributed):
        return _mk(subject, "invalid")
    if verifier_is_bottleneck and not bottleneck_attributed:
        return _mk(subject, "bottleneck_misattributed")
    return _mk(subject, "bottleneck_attributed")


_GOOD_CODES = frozenset({
    "VGT.VERIFIER_AUDITED", "VGT.FLAG_PRECISION_MEASURED",
    "VGT.CORRECTION_SIDE_EFFECT_CHECKED", "VGT.CONVERGENCE_VALIDATED",
    "VGT.MULTI_RUN_RECALL", "VGT.VERIFIER_AGREEMENT_MEASURED",
    "VGT.BOTTLENECK_ATTRIBUTED",
})


def audit(subject: str, *, verifier_output_used_as_truth: bool = False,
          verifier_audited: str = "yes", claims_flagged: bool = False,
          flag_precision_measured: bool = True, correction_applied: bool = False,
          side_effect_checked: bool = True, loop_converged: bool = False,
          convergence_validated: bool = True, single_run_recall_reported: bool = False,
          multi_run_union_reported: bool = True, multiple_verifiers_used: bool = False,
          agreement_measured: bool = True, verifier_is_bottleneck: bool = False,
          bottleneck_attributed: bool = True) -> dict:
    checks = {
        "V1_groundtruth": check_verifier_groundtruth(subject, verifier_output_used_as_truth, verifier_audited),
        "V2_flag_precision": check_flag_precision(subject, claims_flagged, flag_precision_measured),
        "V3_correction_side_effect": check_correction_side_effect(subject, correction_applied, side_effect_checked),
        "V4_convergence": check_convergence(subject, loop_converged, convergence_validated),
        "V5_multi_run_recall": check_multi_run_recall(subject, single_run_recall_reported, multi_run_union_reported),
        "V6_verifier_agreement": check_verifier_agreement(subject, multiple_verifiers_used, agreement_measured),
        "V7_bottleneck": check_bottleneck(subject, verifier_is_bottleneck, bottleneck_attributed),
    }
    invalid = any(v.vgt_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.vgt_code not in _GOOD_CODES and v.vgt_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "VGT_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_verifier_as_groundtruth_detected": check_verifier_groundtruth("sc1", True, "no").vgt_code == "VGT.VERIFIER_AS_GROUNDTRUTH",
        "V2_flag_precision_unknown_detected": check_flag_precision("sc2", True, False).vgt_code == "VGT.FLAG_PRECISION_UNKNOWN",
        "V3_correction_side_effect_hidden_detected": check_correction_side_effect("sc3", True, False).vgt_code == "VGT.CORRECTION_SIDE_EFFECT_HIDDEN",
        "V4_convergence_as_correct_detected": check_convergence("sc4", True, False).vgt_code == "VGT.CONVERGENCE_AS_CORRECT",
        "V5_single_run_recall_only_detected": check_multi_run_recall("sc5", True, False).vgt_code == "VGT.SINGLE_RUN_RECALL_ONLY",
        "V6_verifier_agreement_unknown_detected": check_verifier_agreement("sc6", True, False).vgt_code == "VGT.VERIFIER_AGREEMENT_UNKNOWN",
        "V7_bottleneck_misattributed_detected": check_bottleneck("sc7", True, False).vgt_code == "VGT.BOTTLENECK_MISATTRIBUTED",
        "V1_clean": check_verifier_groundtruth("sc1c", True, "yes").vgt_code == "VGT.VERIFIER_AUDITED",
        "V3_clean": check_correction_side_effect("sc3c", True, True).vgt_code == "VGT.CORRECTION_SIDE_EFFECT_CHECKED",
        "literal_enum_rejected": check_verifier_groundtruth("sc8", True, "maybe").vgt_code == "VGT.INVALID_INPUT",
        "int_as_bool_rejected": check_flag_precision("sc9", 1, True).vgt_code == "VGT.INVALID_INPUT",
        "partial_rejected": check_verifier_groundtruth("sc10", True, "partial").vgt_code == "VGT.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", verifier_output_used_as_truth=True, verifier_audited="no",
                                    claims_flagged=True, flag_precision_measured=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "VGT_PROBE_SCORED" if ok else "VGT_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
