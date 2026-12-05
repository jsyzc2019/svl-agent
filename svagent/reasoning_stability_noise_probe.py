"""推理分数分布稳定性体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第一百零三轮；arXiv 官方 abs 一手摘要精读，见
REASONING_STABILITY_NOISE_DEEP_READ_20261203.md）：

- arXiv:2512.07795《ReasonBENCH: Benchmarking the (In)Stability of LLM Reasoning》
  （Nearchos Potamitis/Vansh Ramani/Har Ashish Arora/Dhairya Kuchhal/Lars Klein/
  Akhil Arora；2025-12-08 v1，2026-05-30 v2；cs.AI/cs.CL/cs.LG；arXiv 官方 abs
  一手摘要全文精读）。机制（只借语义不映射数字到判定）：
    · 推理系统分数被报为单数字，但同模型/策略/任务在重复执行（含贪心T=0）下
      可产生不同答案与成本；
    · 该方差非统计噪音：最高策略对最近对手仅 77% head-to-head 胜率，单次分数
      可静默误排系统；
    · 30 独立试验×10 策略×12 模型×6 任务，把质量与成本当分布而非点估计；
    · 方差是结构化的：两分量 Global Noise（跨基准不均）与 Run Noise（基准内随机），
      策略架构预测稳定性profile，模型与策略移动分布的正交方面；
    · 层级分解把 3/4 分数方差归于 benchmark/system/item 结构，残余被单次评估吸收；
    · 成本-质量非对称解耦：便宜方法结构免疫联合成本-质量失败，昂贵方法无论多准仍暴露；
    · 结论：不稳定性是推理系统固有属性，distribution-aware 评估应成标准。

本仓映射（RD-1 对照，见深读报告）：
- stability_agreement(STA) 管 judge 内稳 vs 跨评一致，非"分数当分布 + 跨基准vs基准内
  方差分解"；
- winners_curse(WCP) 管选择复用通胀/点估计主张/不确定性报告，非 Global/Run Noise
  两分量与 77% 误排；
- distribution_estimand(DEP) 管估计量分离与外推，非 run-to-run 结构性方差；
- 全仓 grep Global Noise / Run Noise / distribution-aware / head-to-head win rate /
  cost-quality decoupling 零命中。
- 真缺项：补"分数当分布 + 单次误排披露 + Global/Run Noise 分离 + 结构残余披露 +
  成本质量非对称解耦"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（distribution_reported）+ 真 bool，字面串/整数
伪装/partial 一律 RSN.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界
固定(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag RSN_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("RSN.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # R1 分数当分布（受控枚举）
    "distribution_reported": ("RSN.DISTRIBUTION_REPORTED", "报质量/成本分布——单次分数不冒充真值"),
    "point_estimate_only": ("RSN.POINT_ESTIMATE_ONLY", "只报点估计——方差被隐藏"),
    # R2 单次误排披露
    "misranking_disclosed": ("RSN.MISRANKING_DISCLOSED", "披露head-to-head胜率——单次误排可见"),
    "misranking_hidden": ("RSN.MISRANKING_HIDDEN", "单点排名当确定——误排风险隐藏"),
    # R3 Global/Run Noise分离
    "noise_decomposed": ("RSN.NOISE_DECOMPOSED", "分离跨基准不均与基准内随机——方差结构可辨"),
    "noise_pooled": ("RSN.NOISE_POOLED", "方差混为一谈——结构vs随机不可分"),
    # R4 结构残余披露
    "residual_disclosed": ("RSN.RESIDUAL_DISCLOSED", "披露结构残余被单次吸收——不确定性诚实"),
    "residual_absorbed": ("RSN.RESIDUAL_ABSORBED", "残余被单次评估静默吸收——方差低估"),
    # R5 重复试验充分性
    "repeated_trials": ("RSN.REPEATED_TRIALS", "多次独立试验——分布可估计"),
    "single_trial": ("RSN.SINGLE_TRIAL", "单次试验估分布——方差不可靠"),
    # R6 成本质量非对称解耦
    "cost_quality_decoupled": ("RSN.COST_QUALITY_DECOUPLED", "披露成本质量非对称解耦——便宜结构免疫可见"),
    "cost_quality_pooled": ("RSN.COST_QUALITY_POOLED", "成本质量混同——联合失败暴露差异被抹平"),
    # R7 策略架构稳定性profile
    "architecture_profiled": ("RSN.ARCHITECTURE_PROFILED", "按策略架构报稳定性profile——不外推单策略"),
    "architecture_ignored": ("RSN.ARCHITECTURE_IGNORED", "忽略架构差异——稳定性外推"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class RsnVerdict:
    __slots__ = ("subject", "rsn_action", "rsn_code", "rsn_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.rsn_action = key
        self.rsn_code, self.rsn_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "rsn_action": self.rsn_action,
                "rsn_code": self.rsn_code, "rsn_message": self.rsn_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> RsnVerdict:
    return RsnVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# R1 分数当分布（受控枚举）
def check_distribution(subject: str, variance_present: bool,
                       distribution_reported: str) -> RsnVerdict:
    if not _is_bool(variance_present) or _bad_enum(distribution_reported):
        return _mk(subject, "invalid")
    if distribution_reported == "partial":
        return _mk(subject, "invalid")
    if variance_present and distribution_reported == "no":
        return _mk(subject, "point_estimate_only")
    return _mk(subject, "distribution_reported")


# R2 单次误排披露
def check_misranking(subject: str, single_score_claimed: bool,
                     head_to_head_reported: bool) -> RsnVerdict:
    if _bad_bool(single_score_claimed, head_to_head_reported):
        return _mk(subject, "invalid")
    if single_score_claimed and not head_to_head_reported:
        return _mk(subject, "misranking_hidden")
    return _mk(subject, "misranking_disclosed")


# R3 Global/Run Noise 分离
def check_noise_decomposition(subject: str, variance_decomposed: bool,
                              global_run_separated: bool) -> RsnVerdict:
    if _bad_bool(variance_decomposed, global_run_separated):
        return _mk(subject, "invalid")
    if variance_decomposed and not global_run_separated:
        return _mk(subject, "noise_pooled")
    return _mk(subject, "noise_decomposed")


# R4 结构残余披露
def check_residual(subject: str, residual_present: bool,
                   residual_disclosed: bool) -> RsnVerdict:
    if _bad_bool(residual_present, residual_disclosed):
        return _mk(subject, "invalid")
    if residual_present and not residual_disclosed:
        return _mk(subject, "residual_absorbed")
    return _mk(subject, "residual_disclosed")


# R5 重复试验充分性
def check_repeated_trials(subject: str, distribution_claimed: bool,
                          multiple_trials: bool) -> RsnVerdict:
    if _bad_bool(distribution_claimed, multiple_trials):
        return _mk(subject, "invalid")
    if distribution_claimed and not multiple_trials:
        return _mk(subject, "single_trial")
    return _mk(subject, "repeated_trials")


# R6 成本质量非对称解耦
def check_cost_quality(subject: str, joint_failure_varies: bool,
                       decoupling_disclosed: bool) -> RsnVerdict:
    if _bad_bool(joint_failure_varies, decoupling_disclosed):
        return _mk(subject, "invalid")
    if joint_failure_varies and not decoupling_disclosed:
        return _mk(subject, "cost_quality_pooled")
    return _mk(subject, "cost_quality_decoupled")


# R7 策略架构稳定性profile
def check_architecture(subject: str, stability_claimed: bool,
                       architecture_profiled: bool) -> RsnVerdict:
    if _bad_bool(stability_claimed, architecture_profiled):
        return _mk(subject, "invalid")
    if stability_claimed and not architecture_profiled:
        return _mk(subject, "architecture_ignored")
    return _mk(subject, "architecture_profiled")


_GOOD_CODES = frozenset({
    "RSN.DISTRIBUTION_REPORTED", "RSN.MISRANKING_DISCLOSED",
    "RSN.NOISE_DECOMPOSED", "RSN.RESIDUAL_DISCLOSED",
    "RSN.REPEATED_TRIALS", "RSN.COST_QUALITY_DECOUPLED",
    "RSN.ARCHITECTURE_PROFILED",
})


def audit(subject: str, *, variance_present: bool = False,
          distribution_reported: str = "yes",
          single_score_claimed: bool = False, head_to_head_reported: bool = True,
          variance_decomposed: bool = False, global_run_separated: bool = True,
          residual_present: bool = False, residual_disclosed: bool = True,
          distribution_claimed: bool = False, multiple_trials: bool = True,
          joint_failure_varies: bool = False, decoupling_disclosed: bool = True,
          stability_claimed: bool = False, architecture_profiled: bool = True) -> dict:
    checks = {
        "R1_distribution": check_distribution(subject, variance_present, distribution_reported),
        "R2_misranking": check_misranking(subject, single_score_claimed, head_to_head_reported),
        "R3_noise": check_noise_decomposition(subject, variance_decomposed, global_run_separated),
        "R4_residual": check_residual(subject, residual_present, residual_disclosed),
        "R5_trials": check_repeated_trials(subject, distribution_claimed, multiple_trials),
        "R6_cost_quality": check_cost_quality(subject, joint_failure_varies, decoupling_disclosed),
        "R7_architecture": check_architecture(subject, stability_claimed, architecture_profiled),
    }
    invalid = any(v.rsn_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.rsn_code not in _GOOD_CODES and v.rsn_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "RSN_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "R1_point_estimate_detected": check_distribution("sc1", True, "no").rsn_code == "RSN.POINT_ESTIMATE_ONLY",
        "R2_misranking_hidden_detected": check_misranking("sc2", True, False).rsn_code == "RSN.MISRANKING_HIDDEN",
        "R3_noise_pooled_detected": check_noise_decomposition("sc3", True, False).rsn_code == "RSN.NOISE_POOLED",
        "R4_residual_absorbed_detected": check_residual("sc4", True, False).rsn_code == "RSN.RESIDUAL_ABSORBED",
        "R5_single_trial_detected": check_repeated_trials("sc5", True, False).rsn_code == "RSN.SINGLE_TRIAL",
        "R6_cost_quality_pooled_detected": check_cost_quality("sc6", True, False).rsn_code == "RSN.COST_QUALITY_POOLED",
        "R7_architecture_ignored_detected": check_architecture("sc7", True, False).rsn_code == "RSN.ARCHITECTURE_IGNORED",
        "R1_clean": check_distribution("sc1c", True, "yes").rsn_code == "RSN.DISTRIBUTION_REPORTED",
        "R3_clean": check_noise_decomposition("sc3c", True, True).rsn_code == "RSN.NOISE_DECOMPOSED",
        "literal_enum_rejected": check_distribution("sc8", True, "maybe").rsn_code == "RSN.INVALID_INPUT",
        "int_as_bool_rejected": check_misranking("sc9", 1, True).rsn_code == "RSN.INVALID_INPUT",
        "partial_rejected": check_distribution("sc10", True, "partial").rsn_code == "RSN.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", variance_present=True, distribution_reported="no",
                                    single_score_claimed=True, head_to_head_reported=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "RSN_PROBE_SCORED" if ok else "RSN_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
