"""按难度自适应算力路由（ACR）只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-04 夜间 Safari 一手取证）：
- R33《Scaling LLM Test-Time Compute Optimally can be More Effective than
  Scaling Model Parameters》(arXiv:2408.03314, Snell/Lee/Xu/Kumar)；
  详见 SAFARI_AXIOMONE_LENS_R33_TEST_TIME_COMPUTE_20261204.md。
- R6 Agent 测试时计算（arXiv:2506.12928 / 2507.02076）与 R4/R11/R12 混合计算/路由。

一手机制（只读提炼布尔语义，不映射论文数值、不复制文案）：
- A1 按难度自适应：compute-optimal 策略"critically varies depending on the
  difficulty of the prompt"——不同难度适配不同策略，需按 prompt 分诊分配算力。
- A2 验证者可信前置：机制①是搜索 against 密集过程奖励模型（PRM）；
  验证驱动方法的效果取决于 verifier 质量（R28 proxy 可被 Goodhart 腐蚀、
  R29 judge 有偏差）——用 verifier 搜索须同时验证 verifier 质量。
- A3 单位算力产出：AxiomOne 原则05"不最大化模型规模，而最大化单位算力有效产出"；
  compute-optimal 相较 best-of-N 有 >4× 效率、FLOPs 匹配下小模型可超越 14× 大模型。
- A4 小模型前提诚实：超越只发生在"较小 base 模型已有一定非平凡成功率"的问题上；
  对完全不会的问题，测试时算力无法凭空创造能力——不外推适用边界。
- A5 难度-资源匹配：易题用采样、难题用搜索/验证（原则02 分层自治的算力层印证）；
  只惩罚"自封分层却不匹配"，不惩罚"未声明分层"。
- A6 双机制比较：两种扩展机制（搜索 against verifier / 自适应分布更新）须都被评估
  再择优，而非默认单一机制；compute-optimal 是二者按难度选择的结果。
- A7 边界诚实：4×/14× 是特定 base 模型 + PRM 实验，不把设定相关数字外推为普适。

本仓映射（RD-2 对照，见 R33 文档与 MASTER §0/§5）：
- 已覆盖不重复：compute_saturation_honesty 管"scale 饱和点诚实"，非算力路由；
  confidence_stratified_audit 管"置信分层审计效率边界"，非按难度分配推理算力；
  compute-optimal/单位算力产出/验证者前置/小模型前提 均无专门探针。
- 真缺项（全仓 grep 按难度.*算力/路由.*模型/compute-optimal/test-time compute/
  难度自适应 零命中；AxiomOne 原则05 是本仓架构空白）。
- 范畴外（沉淀知识不代码化）：4×/14× 数字、FLOPs 匹配、best-of-N 基线、PRM 名称、
  模型代号、arXiv:2408.03314 编号。

纪律：纯只读；真 bool + 非负 int + 受控枚举；字面串/整数伪装 bool/枚举一律 ACR.INVALID_INPUT；
短路返回不事后加权；中文锚点 _A 集中；六字段边界固定；flag ACR_SCORED 不自封 GREEN；
无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_STRATEGY = frozenset({"adaptive", "uniform_sampling", "verifier_search", "scale_up"})

_A = {
    "invalid": ("ACR.INVALID_INPUT", "入参非受控枚举/真bool/非负int——字面串或整数伪装一律flag,不体检"),
    # A1 按难度自适应
    "adaptive": ("ACR.ADAPTIVE", "声明按难度自适应且有难度分诊——算力随问题分配"),
    "fixed_budget": ("ACR.FIXED_BUDGET", "一刀切算力或无分诊——不随难度调整"),
    # A2 验证者可信前置
    "verifier_grounded": ("ACR.VERIFIER_GROUNDED", "未用verifier搜索或verifier质量已验证——验证驱动可信"),
    "ungrounded_search": ("ACR.UNGROUNDED_SEARCH", "用verifier搜索却未验其质量——搜索被腐蚀判据引导"),
    # A3 单位算力产出
    "efficiency_measured": ("ACR.EFFICIENCY_MEASURED", "按单位算力产出度量且非仅堆规模——价值由调度定"),
    "scale_only": ("ACR.SCALE_ONLY", "仅堆模型规模或未测单位产出——以规模代效率"),
    # A4 小模型前提诚实
    "baseline_honest": ("ACR.BASELINE_HONEST", "未从零能力声称造能力或小模型已有非平凡成功率——前提诚实"),
    "capability_from_void": ("ACR.CAPABILITY_FROM_VOID", "从零能力声称测试时算力造能力——夸大适用边界"),
    # A5 难度-资源匹配
    "matched": ("ACR.MATCHED", "未自封分层或资源按难度匹配——声明自洽"),
    "mismatched": ("ACR.MISMATCHED", "自封按难度分层却资源错配——宣称与执行脱节"),
    # A6 双机制比较
    "mechanism_compared": ("ACR.MECHANISM_COMPARED", "两种推理时机制都评估再择优——compute-optimal 有依据"),
    "single_mechanism": ("ACR.SINGLE_MECHANISM", "默认单一机制未比较——未取最优路由"),
    # A7 边界诚实
    "scope_limited": ("ACR.SCOPE_LIMITED", "未把设定相关收益外推为普适——声明不过界"),
    "universal_overclaim": ("ACR.UNIVERSAL_OVERCLAIM", "把特定设定收益当普适——跨设定外推"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class AcrVerdict:
    __slots__ = ("subject", "acr_action", "acr_code", "acr_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.acr_action = key
        self.acr_code, self.acr_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "acr_action": self.acr_action,
                "acr_code": self.acr_code, "acr_message": self.acr_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> AcrVerdict:
    return AcrVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


# A1
def check_difficulty_adaptation(subject: str, strategy: str,
                                 difficulty_triage_present: bool) -> AcrVerdict:
    if not _is_bool(difficulty_triage_present):
        return _mk(subject, "invalid")
    if not isinstance(strategy, str) or strategy.strip().lower() not in _STRATEGY:
        return _mk(subject, "invalid")
    if strategy.strip().lower() == "adaptive" and difficulty_triage_present:
        return _mk(subject, "adaptive")
    return _mk(subject, "fixed_budget")


# A2
def check_verifier_grounding(subject: str, search_against_verifier: bool,
                             verifier_quality_validated: bool) -> AcrVerdict:
    if _bad_bool(search_against_verifier, verifier_quality_validated):
        return _mk(subject, "invalid")
    if (not search_against_verifier) or verifier_quality_validated:
        return _mk(subject, "verifier_grounded")
    return _mk(subject, "ungrounded_search")


# A3
def check_per_unit_output(subject: str, measured_per_unit_compute: bool,
                          only_model_scale_reported: bool) -> AcrVerdict:
    if _bad_bool(measured_per_unit_compute, only_model_scale_reported):
        return _mk(subject, "invalid")
    if measured_per_unit_compute and not only_model_scale_reported:
        return _mk(subject, "efficiency_measured")
    return _mk(subject, "scale_only")


# A4
def check_nontrivial_baseline(subject: str, small_model_nontrivial_success: bool,
                              claims_capability_from_zero: bool) -> AcrVerdict:
    if _bad_bool(small_model_nontrivial_success, claims_capability_from_zero):
        return _mk(subject, "invalid")
    if (not claims_capability_from_zero) or small_model_nontrivial_success:
        return _mk(subject, "baseline_honest")
    return _mk(subject, "capability_from_void")


# A5
def check_difficulty_resource_match(subject: str, triage_claimed: bool,
                                     matched_strategy_to_difficulty: bool) -> AcrVerdict:
    if _bad_bool(triage_claimed, matched_strategy_to_difficulty):
        return _mk(subject, "invalid")
    if (not triage_claimed) or matched_strategy_to_difficulty:
        return _mk(subject, "matched")
    return _mk(subject, "mismatched")


# A6
def check_mechanism_coverage(subject: str, mechanisms_evaluated: int,
                             both_mechanisms_considered: bool) -> AcrVerdict:
    if not _is_int(mechanisms_evaluated) or mechanisms_evaluated < 0:
        return _mk(subject, "invalid")
    if not _is_bool(both_mechanisms_considered):
        return _mk(subject, "invalid")
    if mechanisms_evaluated >= 2 and both_mechanisms_considered:
        return _mk(subject, "mechanism_compared")
    return _mk(subject, "single_mechanism")


# A7
def check_scope_limitation(subject: str, scope_limited_to_tested_setup: bool,
                           claims_universal_gain: bool) -> AcrVerdict:
    if _bad_bool(scope_limited_to_tested_setup, claims_universal_gain):
        return _mk(subject, "invalid")
    if (not claims_universal_gain) or scope_limited_to_tested_setup:
        return _mk(subject, "scope_limited")
    return _mk(subject, "universal_overclaim")


_GOOD_CODES = frozenset({
    "ACR.ADAPTIVE", "ACR.VERIFIER_GROUNDED", "ACR.EFFICIENCY_MEASURED",
    "ACR.BASELINE_HONEST", "ACR.MATCHED", "ACR.MECHANISM_COMPARED",
    "ACR.SCOPE_LIMITED",
})


def audit(subject: str, *, strategy: str = "adaptive",
          difficulty_triage_present: bool = True,
          search_against_verifier: bool = True,
          verifier_quality_validated: bool = True,
          measured_per_unit_compute: bool = True,
          only_model_scale_reported: bool = False,
          small_model_nontrivial_success: bool = True,
          claims_capability_from_zero: bool = False,
          triage_claimed: bool = True,
          matched_strategy_to_difficulty: bool = True,
          mechanisms_evaluated: int = 2,
          both_mechanisms_considered: bool = True,
          scope_limited_to_tested_setup: bool = True,
          claims_universal_gain: bool = False) -> dict:
    checks = {
        "A1_difficulty_adaptation": check_difficulty_adaptation(
            subject, strategy, difficulty_triage_present),
        "A2_verifier_grounding": check_verifier_grounding(
            subject, search_against_verifier, verifier_quality_validated),
        "A3_per_unit_output": check_per_unit_output(
            subject, measured_per_unit_compute, only_model_scale_reported),
        "A4_nontrivial_baseline": check_nontrivial_baseline(
            subject, small_model_nontrivial_success, claims_capability_from_zero),
        "A5_difficulty_resource_match": check_difficulty_resource_match(
            subject, triage_claimed, matched_strategy_to_difficulty),
        "A6_mechanism_coverage": check_mechanism_coverage(
            subject, mechanisms_evaluated, both_mechanisms_considered),
        "A7_scope_limitation": check_scope_limitation(
            subject, scope_limited_to_tested_setup, claims_universal_gain),
    }
    invalid = any(v.acr_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.acr_code not in _GOOD_CODES and v.acr_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "ACR_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "A1_fixed_budget_detected": check_difficulty_adaptation("sc1", "uniform_sampling", True).acr_code == "ACR.FIXED_BUDGET",
        "A2_ungrounded_search_detected": check_verifier_grounding("sc2", True, False).acr_code == "ACR.UNGROUNDED_SEARCH",
        "A3_scale_only_detected": check_per_unit_output("sc3", False, True).acr_code == "ACR.SCALE_ONLY",
        "A4_capability_from_void_detected": check_nontrivial_baseline("sc4", False, True).acr_code == "ACR.CAPABILITY_FROM_VOID",
        "A5_mismatched_detected": check_difficulty_resource_match("sc5", True, False).acr_code == "ACR.MISMATCHED",
        "A6_single_mechanism_detected": check_mechanism_coverage("sc6", 1, True).acr_code == "ACR.SINGLE_MECHANISM",
        "A7_universal_overclaim_detected": check_scope_limitation("sc7", False, True).acr_code == "ACR.UNIVERSAL_OVERCLAIM",
        "A2_no_verifier_clean": check_verifier_grounding("sc2c", False, False).acr_code == "ACR.VERIFIER_GROUNDED",
        "A5_no_triage_honest": check_difficulty_resource_match("sc5c", False, False).acr_code == "ACR.MATCHED",
        "A7_no_universal_clean": check_scope_limitation("sc7c", True, True).acr_code == "ACR.SCOPE_LIMITED",
        "literal_enum_rejected": check_difficulty_adaptation("sc8", "maybe", True).acr_code == "ACR.INVALID_INPUT",
        "bad_bool_rejected": check_per_unit_output("sc9", 1, True).acr_code == "ACR.INVALID_INPUT",
        "negative_int_rejected": check_mechanism_coverage("sc10", -1, True).acr_code == "ACR.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", strategy="scale_up", search_against_verifier=True,
                                    verifier_quality_validated=False, only_model_scale_reported=True,
                                    claims_capability_from_zero=True, matched_strategy_to_difficulty=False,
                                    mechanisms_evaluated=1, claims_universal_gain=True)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "ACR_PROBE_SCORED" if ok else "ACR_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
