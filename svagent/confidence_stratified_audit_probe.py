"""置信分层审计与效率边界体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第一百一十九轮；arXiv 官方 abs 一手摘要精读，见
CONFIDENCE_STRATIFIED_AUDIT_DEEP_READ_20261203.md）：

- arXiv:2610.35698《From Self-Confidence to Statistical Accuracy: Scaling
  Human-in-the-Loop Evaluation with Direct and LLM-Assisted Auditing》
  （Harine Choi/Chenchen Kuai/Zihao Li/Jiwan Jiang/Yunlong Zhang/Zhiwen Fan/
  Zhengzhong Tu/Yang Zhou；2026-10-26；cs.CL；21 页 8 图；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · LLM/MLLM 自报置信度常误校准，但仍可用于高效评估；
    · LLM-as-a-judge 提供可扩展替代直接人工审计，但实益取决于校准质量与推断成本；
    · 统一统计框架覆盖两条评估路线的多种采样策略；
    · direct auditing：confidence-stratified sampling 从部分验证输出恢复 population accuracy，
      无需 calibrated confidence；刻画有限样本不确定度，分析高度不均 confidence strata 如何影响
      审计效率与标签分配；
    · judge-assisted evaluation：judge 用 sensitivity 与 false-positive rate 建模，
      得 error-corrected estimator 含 calibration uncertainty；
    · 两路线通过 human-label 与 total-cost 效率边界比较；
    · MMLU-Pro/MMMU-Pro 上误校准 self-confidence 仍支持统计有效的分层审计；
      高度不平衡 confidence 分布下 proportional allocation 相对等层分配大幅降估计误差；
      judge-assisted 只有小部分 target-verifier 对满足理想 human-label 效率条件，
      自动推断成本进一步限制潜在节省。
    · 核心：置信分层与 judge 校正是两条可比较的审计路线，效率须按 human-label 与总成本边界评估。

本仓映射（RD-1 对照，见深读报告）：
- verifier_groundtruth 管验证器输出当真值，非"confidence 分层恢复 population accuracy"；
- measurement_first_audit(MFA) 管污染主张按证据分级与 scorer 验证门，非"两路线效率边界"；
- instrument_calibration 管已知构造 foil 校准，非"sensitivity/FPR 建模的 error-corrected 估计"；
- 全仓 grep confidence-stratified / population accuracy recovery / sensitivity false-positive rate
  / efficiency boundary / proportional allocation 零命中。
- 真缺项：补"置信分层 + 无需校准即可分层 + judge sensitivity/FPR + error-corrected 含校准不确定度 +
  两路线效率边界 + proportional 分配 + 误校准仍可用"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（audit_scope）+ 真 bool，字面串/整数伪装/
partial 一律 CSA.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag CSA_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("CSA.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # V1 置信分层审计
    "confidence_stratified": ("CSA.CONFIDENCE_STRATIFIED", "按置信分层抽样——分层信息用于审计"),
    "uniform_sampling": ("CSA.UNIFORM_SAMPLING", "不分层均匀抽样——置信信号未用"),
    # V2 无需校准即可分层
    "no_calibration_needed": ("CSA.NO_CALIBRATION_NEEDED", "无需校准置信即可分层——误校准仍可用"),
    "calibration_required": ("CSA.CALIBRATION_REQUIRED", "要求校准置信——误校准即弃用分层"),
    # V3 judge sensitivity/FPR 建模（受控枚举）
    "judge_sensitivity_fpr": ("CSA.JUDGE_SENSITIVITY_FPR", "judge按sensitivity与FPR建模——校正有参数"),
    "judge_raw_score": ("CSA.JUDGE_RAW_SCORE", "judge用原始分——假阳性未校正"),
    # V4 error-corrected 含校准不确定度
    "error_corrected": ("CSA.ERROR_CORRECTED", "误差校正估计含校准不确定度——估计可信"),
    "correction_ignores_uncertainty": ("CSA.CORRECTION_IGNORES_UNCERTAINTY", "校正忽略校准不确定度——估计过自信"),
    # V5 两路线效率边界
    "efficiency_boundary": ("CSA.EFFICIENCY_BOUNDARY", "按human-label与总成本比较两路线——边界清楚"),
    "single_route": ("CSA.SINGLE_ROUTE", "只报一条路线——效率边界未知"),
    # V6 proportional 分配
    "proportional_allocation": ("CSA.PROPORTIONAL_ALLOCATION", "按confidence比例分配标签——不平衡下误差降"),
    "equal_allocation": ("CSA.EQUAL_ALLOCATION", "等层分配——不平衡下误差高"),
    # V7 误校准仍可用
    "miscalibration_usable": ("CSA.MISCALIBRATION_USABLE", "误校准置信仍用于有效分层——不外推弃用"),
    "miscalibration_discards": ("CSA.MISCALIBRATION_DISCARDS", "误校准即弃用——可用信号丢失"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class CsaVerdict:
    __slots__ = ("subject", "csa_action", "csa_code", "csa_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.csa_action = key
        self.csa_code, self.csa_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "csa_action": self.csa_action,
                "csa_code": self.csa_code, "csa_message": self.csa_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> CsaVerdict:
    return CsaVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 置信分层审计
def check_confidence_stratified(subject: str, confidence_available: bool,
                                stratified: bool) -> CsaVerdict:
    if _bad_bool(confidence_available, stratified):
        return _mk(subject, "invalid")
    if confidence_available and not stratified:
        return _mk(subject, "uniform_sampling")
    return _mk(subject, "confidence_stratified")


# V2 无需校准即可分层
def check_no_calibration(subject: str, miscalibrated: bool,
                         still_stratifiable: bool) -> CsaVerdict:
    if _bad_bool(miscalibrated, still_stratifiable):
        return _mk(subject, "invalid")
    if miscalibrated and not still_stratifiable:
        return _mk(subject, "calibration_required")
    return _mk(subject, "no_calibration_needed")


# V3 judge sensitivity/FPR 建模（受控枚举）
def check_judge_modeling(subject: str, judge_used: bool,
                         audit_scope: str) -> CsaVerdict:
    if not _is_bool(judge_used) or _bad_enum(audit_scope):
        return _mk(subject, "invalid")
    if audit_scope == "partial":
        return _mk(subject, "invalid")
    if judge_used and audit_scope == "no":
        return _mk(subject, "judge_raw_score")
    return _mk(subject, "judge_sensitivity_fpr")


# V4 error-corrected 含校准不确定度
def check_error_corrected(subject: str, corrected: bool,
                          uncertainty_included: bool) -> CsaVerdict:
    if _bad_bool(corrected, uncertainty_included):
        return _mk(subject, "invalid")
    if corrected and not uncertainty_included:
        return _mk(subject, "correction_ignores_uncertainty")
    return _mk(subject, "error_corrected")


# V5 两路线效率边界
def check_efficiency_boundary(subject: str, both_routes: bool,
                              boundary_compared: bool) -> CsaVerdict:
    if _bad_bool(both_routes, boundary_compared):
        return _mk(subject, "invalid")
    if both_routes and not boundary_compared:
        return _mk(subject, "single_route")
    return _mk(subject, "efficiency_boundary")


# V6 proportional 分配
def check_proportional(subject: str, strata_imbalanced: bool,
                       proportional: bool) -> CsaVerdict:
    if _bad_bool(strata_imbalanced, proportional):
        return _mk(subject, "invalid")
    if strata_imbalanced and not proportional:
        return _mk(subject, "equal_allocation")
    return _mk(subject, "proportional_allocation")


# V7 误校准仍可用
def check_miscalibration_usable(subject: str, miscalibrated: bool,
                                still_usable: bool) -> CsaVerdict:
    if _bad_bool(miscalibrated, still_usable):
        return _mk(subject, "invalid")
    if miscalibrated and not still_usable:
        return _mk(subject, "miscalibration_discards")
    return _mk(subject, "miscalibration_usable")


_GOOD_CODES = frozenset({
    "CSA.CONFIDENCE_STRATIFIED", "CSA.NO_CALIBRATION_NEEDED",
    "CSA.JUDGE_SENSITIVITY_FPR", "CSA.ERROR_CORRECTED",
    "CSA.EFFICIENCY_BOUNDARY", "CSA.PROPORTIONAL_ALLOCATION",
    "CSA.MISCALIBRATION_USABLE",
})


def audit(subject: str, *, confidence_available: bool = True, stratified: bool = True,
          miscalibrated: bool = True, still_stratifiable: bool = True,
          judge_used: bool = True, audit_scope: str = "yes",
          corrected: bool = True, uncertainty_included: bool = True,
          both_routes: bool = True, boundary_compared: bool = True,
          strata_imbalanced: bool = True, proportional: bool = True,
          still_usable: bool = True) -> dict:
    checks = {
        "V1_confidence_stratified": check_confidence_stratified(subject, confidence_available, stratified),
        "V2_no_calibration": check_no_calibration(subject, miscalibrated, still_stratifiable),
        "V3_judge_modeling": check_judge_modeling(subject, judge_used, audit_scope),
        "V4_error_corrected": check_error_corrected(subject, corrected, uncertainty_included),
        "V5_efficiency_boundary": check_efficiency_boundary(subject, both_routes, boundary_compared),
        "V6_proportional": check_proportional(subject, strata_imbalanced, proportional),
        "V7_miscalibration_usable": check_miscalibration_usable(subject, miscalibrated, still_usable),
    }
    invalid = any(v.csa_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.csa_code not in _GOOD_CODES and v.csa_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "CSA_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_uniform_sampling_detected": check_confidence_stratified("sc1", True, False).csa_code == "CSA.UNIFORM_SAMPLING",
        "V2_calibration_required_detected": check_no_calibration("sc2", True, False).csa_code == "CSA.CALIBRATION_REQUIRED",
        "V3_judge_raw_score_detected": check_judge_modeling("sc3", True, "no").csa_code == "CSA.JUDGE_RAW_SCORE",
        "V4_correction_ignores_uncertainty_detected": check_error_corrected("sc4", True, False).csa_code == "CSA.CORRECTION_IGNORES_UNCERTAINTY",
        "V5_single_route_detected": check_efficiency_boundary("sc5", True, False).csa_code == "CSA.SINGLE_ROUTE",
        "V6_equal_allocation_detected": check_proportional("sc6", True, False).csa_code == "CSA.EQUAL_ALLOCATION",
        "V7_miscalibration_discards_detected": check_miscalibration_usable("sc7", True, False).csa_code == "CSA.MISCALIBRATION_DISCARDS",
        "V1_clean": check_confidence_stratified("sc1c", True, True).csa_code == "CSA.CONFIDENCE_STRATIFIED",
        "V2_clean": check_no_calibration("sc2c", True, True).csa_code == "CSA.NO_CALIBRATION_NEEDED",
        "literal_enum_rejected": check_judge_modeling("sc8", True, "maybe").csa_code == "CSA.INVALID_INPUT",
        "int_as_bool_rejected": check_confidence_stratified("sc9", 1, True).csa_code == "CSA.INVALID_INPUT",
        "partial_rejected": check_judge_modeling("sc10", True, "partial").csa_code == "CSA.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", stratified=False, still_stratifiable=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "CSA_PROBE_SCORED" if ok else "CSA_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
