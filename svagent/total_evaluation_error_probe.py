"""总评估误差 TEE 体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第一百一十八轮；arXiv 官方 abs 一手摘要精读，见
TOTAL_EVALUATION_ERROR_DEEP_READ_20261203.md）：

- arXiv:2604.11581《Hidden Measurement Error in LLM Pipelines Distorts Annotation,
  Evaluation, and Benchmarking》（Solomon Messing；2026-04-13v1/11-16v8；cs.CL；
  14 页 7 图；NeurIPS 2026；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · LLM 评估驱动部署/安全标准/研究结论，但常用方式估计 autorater(LLM-as-judge)噪声时
      忽略 judge model choice 与 prompt phrasing 等因素的变异，导致低估误差且随数据增多恶化；
    · 这种未测方差足以反转结论；不平均该变异的 judge pipeline 更易被 benchmark hacking；
    · TEE(total evaluation error)分解 LLM pipeline 不确定性并用 design-study projections 降总误差；
    · 安全与意识形态应用中 naive SE 比 TEE 校正 SE 小 53-70%；
    · Chatbot Arena 数据上 naive 95% CI 覆盖率随 n 增长下降，TEE 校正覆盖率保持 95%；
    · TEE 引导 pipeline 把 benchmark gaming 可能范围缩约 43%；
    · 小 pilot 可估计 proper CI 并投影哪些设计改变最能提精度；
    · 同预算下用投影分配 API 调用使 MMLU 估计误差对答案键减半，
      Chatbot Arena 每场与人类投票一致 +5.5 点。
    · 核心：测量设置本身是不确定性来源，更多数据不能消除固定设置的方差，须分解并校正总误差。

本仓映射（RD-1 对照，见深读报告）：
- winners_curse(WCP) 管选择复用通胀与点估计主张，非"测量设置方差随 n 增大使 CI 失真"；
- reasoning_stability_noise(RSN) 管分数分布 Global/Run Noise，非"judge choice/prompt phrasing 作方差分量"；
- evaluation_rigor 管评测严谨度，非"naive SE 低估与 CI 覆盖率随 n 下降"；
- 全仓 grep total evaluation error / hidden measurement error / variance component /
  CI coverage drops with n / design-study projection 零命中。
- 真缺项：补"测量设置方差入误差 + SE 校正 + CI 覆盖率监测 + 随 n 下降识别 + 方差分量分解 +
  design-study 投影 + gaming 范围约束"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（error_scope）+ 真 bool，字面串/整数伪装/
partial 一律 TEE.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag TEE_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("TEE.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # V1 测量设置方差入误差
    "setup_variance_included": ("TEE.SETUP_VARIANCE_INCLUDED", "judge选择/prompt措辞方差计入——设置不确定性可见"),
    "item_only_error": ("TEE.ITEM_ONLY_ERROR", "只算item抽样误差——设置方差被隐藏"),
    # V2 SE 校正
    "se_corrected": ("TEE.SE_CORRECTED", "用校正SE——naive低估被修正"),
    "se_naive": ("TEE.SE_NAIVE", "用naive SE——低估53-70%"),
    # V3 CI 覆盖率监测
    "coverage_monitored": ("TEE.COVERAGE_MONITORED", "监测CI实际覆盖率——标称与实测可对照"),
    "coverage_assumed": ("TEE.COVERAGE_ASSUMED", "假设CI覆盖率=标称——失覆盖不被发现"),
    # V4 随 n 增长覆盖率下降识别（受控枚举）
    "coverage_drop_detected": ("TEE.COVERAGE_DROP_DETECTED", "识别覆盖率随n下降——更多数据不修复设置方差"),
    "more_data_assumed_fix": ("TEE.MORE_DATA_ASSUMED_FIX", "以为加数据修复CI——反直觉失效被掩盖"),
    # V5 方差分量分解
    "variance_decomposed": ("TEE.VARIANCE_DECOMPOSED", "分解judge/prompt/temperature方差分量——误差来源可定位"),
    "variance_pooled": ("TEE.VARIANCE_POOLED", "方差混算——来源不可定位"),
    # V6 design-study 投影
    "design_projection": ("TEE.DESIGN_PROJECTION", "design-study投影设计改变——提精度路径有据"),
    "design_unprojected": ("TEE.DESIGN_UNPROJECTED", "无设计投影——API预算分配无依据"),
    # V7 gaming 范围约束
    "gaming_range_bounded": ("TEE.GAMING_RANGE_BOUNDED", "约束benchmark gaming范围——未测方差不被利用"),
    "gaming_range_unbounded": ("TEE.GAMING_RANGE_UNBOUNDED", "不约束gaming范围——固定设置可被利用"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class TeeVerdict:
    __slots__ = ("subject", "tee_action", "tee_code", "tee_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.tee_action = key
        self.tee_code, self.tee_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "tee_action": self.tee_action,
                "tee_code": self.tee_code, "tee_message": self.tee_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> TeeVerdict:
    return TeeVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 测量设置方差入误差
def check_setup_variance(subject: str, setup_varies: bool,
                         included: bool) -> TeeVerdict:
    if _bad_bool(setup_varies, included):
        return _mk(subject, "invalid")
    if setup_varies and not included:
        return _mk(subject, "item_only_error")
    return _mk(subject, "setup_variance_included")


# V2 SE 校正
def check_se_correction(subject: str, naive_se_used: bool,
                        corrected: bool) -> TeeVerdict:
    if _bad_bool(naive_se_used, corrected):
        return _mk(subject, "invalid")
    if naive_se_used and not corrected:
        return _mk(subject, "se_naive")
    return _mk(subject, "se_corrected")


# V3 CI 覆盖率监测
def check_coverage(subject: str, ci_reported: bool,
                   monitored: bool) -> TeeVerdict:
    if _bad_bool(ci_reported, monitored):
        return _mk(subject, "invalid")
    if ci_reported and not monitored:
        return _mk(subject, "coverage_assumed")
    return _mk(subject, "coverage_monitored")


# V4 随 n 增长覆盖率下降识别（受控枚举）
def check_coverage_drop(subject: str, n_grows: bool,
                        error_scope: str) -> TeeVerdict:
    if not _is_bool(n_grows) or _bad_enum(error_scope):
        return _mk(subject, "invalid")
    if error_scope == "partial":
        return _mk(subject, "invalid")
    if n_grows and error_scope == "no":
        return _mk(subject, "more_data_assumed_fix")
    return _mk(subject, "coverage_drop_detected")


# V5 方差分量分解
def check_variance_decomposition(subject: str, multiple_sources: bool,
                                 decomposed: bool) -> TeeVerdict:
    if _bad_bool(multiple_sources, decomposed):
        return _mk(subject, "invalid")
    if multiple_sources and not decomposed:
        return _mk(subject, "variance_pooled")
    return _mk(subject, "variance_decomposed")


# V6 design-study 投影
def check_design_projection(subject: str, budget_limited: bool,
                            projected: bool) -> TeeVerdict:
    if _bad_bool(budget_limited, projected):
        return _mk(subject, "invalid")
    if budget_limited and not projected:
        return _mk(subject, "design_unprojected")
    return _mk(subject, "design_projection")


# V7 gaming 范围约束
def check_gaming_range(subject: str, gaming_risk: bool,
                       bounded: bool) -> TeeVerdict:
    if _bad_bool(gaming_risk, bounded):
        return _mk(subject, "invalid")
    if gaming_risk and not bounded:
        return _mk(subject, "gaming_range_unbounded")
    return _mk(subject, "gaming_range_bounded")


_GOOD_CODES = frozenset({
    "TEE.SETUP_VARIANCE_INCLUDED", "TEE.SE_CORRECTED",
    "TEE.COVERAGE_MONITORED", "TEE.COVERAGE_DROP_DETECTED",
    "TEE.VARIANCE_DECOMPOSED", "TEE.DESIGN_PROJECTION",
    "TEE.GAMING_RANGE_BOUNDED",
})


def audit(subject: str, *, setup_varies: bool = True, included: bool = True,
          naive_se_used: bool = True, corrected: bool = True,
          ci_reported: bool = True, monitored: bool = True,
          n_grows: bool = True, error_scope: str = "yes",
          multiple_sources: bool = True, decomposed: bool = True,
          budget_limited: bool = True, projected: bool = True,
          gaming_risk: bool = True, bounded: bool = True) -> dict:
    checks = {
        "V1_setup_variance": check_setup_variance(subject, setup_varies, included),
        "V2_se_correction": check_se_correction(subject, naive_se_used, corrected),
        "V3_coverage": check_coverage(subject, ci_reported, monitored),
        "V4_coverage_drop": check_coverage_drop(subject, n_grows, error_scope),
        "V5_variance_decomposition": check_variance_decomposition(subject, multiple_sources, decomposed),
        "V6_design_projection": check_design_projection(subject, budget_limited, projected),
        "V7_gaming_range": check_gaming_range(subject, gaming_risk, bounded),
    }
    invalid = any(v.tee_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.tee_code not in _GOOD_CODES and v.tee_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "TEE_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_item_only_error_detected": check_setup_variance("sc1", True, False).tee_code == "TEE.ITEM_ONLY_ERROR",
        "V2_se_naive_detected": check_se_correction("sc2", True, False).tee_code == "TEE.SE_NAIVE",
        "V3_coverage_assumed_detected": check_coverage("sc3", True, False).tee_code == "TEE.COVERAGE_ASSUMED",
        "V4_more_data_assumed_fix_detected": check_coverage_drop("sc4", True, "no").tee_code == "TEE.MORE_DATA_ASSUMED_FIX",
        "V5_variance_pooled_detected": check_variance_decomposition("sc5", True, False).tee_code == "TEE.VARIANCE_POOLED",
        "V6_design_unprojected_detected": check_design_projection("sc6", True, False).tee_code == "TEE.DESIGN_UNPROJECTED",
        "V7_gaming_range_unbounded_detected": check_gaming_range("sc7", True, False).tee_code == "TEE.GAMING_RANGE_UNBOUNDED",
        "V1_clean": check_setup_variance("sc1c", True, True).tee_code == "TEE.SETUP_VARIANCE_INCLUDED",
        "V2_clean": check_se_correction("sc2c", True, True).tee_code == "TEE.SE_CORRECTED",
        "literal_enum_rejected": check_coverage_drop("sc8", True, "maybe").tee_code == "TEE.INVALID_INPUT",
        "int_as_bool_rejected": check_setup_variance("sc9", 1, True).tee_code == "TEE.INVALID_INPUT",
        "partial_rejected": check_coverage_drop("sc10", True, "partial").tee_code == "TEE.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", included=False, corrected=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "TEE_PROBE_SCORED" if ok else "TEE_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
