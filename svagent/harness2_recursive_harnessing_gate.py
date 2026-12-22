"""递归 agent harnessing 诚实性审读探针（H2，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-21 研读借鉴）：Harness^2: Recursive Agent Harnessing for an Open World
(Ruiyao Xu et al., arXiv:2610.14224v1, 2026-10, cs.AI/cs.LG, Google Research, Apache 2.0；
官网 github.com/google-research/harness2)。一手 abs.html 42355B/SHA e86683bb… + full.html
1212816B/SHA 4d450b6f… + GitHub README/docs 三份 + 逐字文本 111924chars 同源互证。
论文研究模型权重固定下、开世界任务无 ground-truth verifier 时如何递归精炼 harness：
task-level Propose–Probe–Compose 行为对比 + harnessing-level 更新 improvement harness。
本探针只借判据诚实语义，不背书实验数字
(11.5pp WorkBuddy-Bench/4.5pp JobBench/11.8pp LAB/4 配置 按 KB-RSI07 折价)。

核心可借鉴机制（只借结构诚实语义）：
- FROZEN_WEIGHTS_EDITABLE_HARNESS：'a model with frozen parameters'；'K = 8'——权重冻结、
  harness 由 K 个可编辑组件构成、组合成 agent 不改权重；声称改权重/把组件当权重=失实。
- NO_GT_BEHAVIORAL_CONTRAST：'leaving no ground-truth verifiers to reliably guide online harness edits'；
  'it proposes harness edits, tests their effects under matched conditions, and composes changes
  supported by behavioral contrasts'——无金标靠 matched 条件行为对比；伪造金标/无 matched=失实。
- TWO_LEVEL_RECURSION：'Task-level recursion refines the current task's harness'；
  'Harnessing-level recursion then extracts experience from these edits to update a continual
  improvement harness'——task-level 精炼执行 harness + harnessing-level 更新 improvement harness；
  只做单层/把 improvement 等同 executor=失实。
- EVIDENCE_SUPPORTED_RETENTION：'this improver selectively retains reusable components and lessons
  about when and why they worked'；'proposes invariant and'/'domain-specific harness edits'——
  选择性保留可复用组件与'何时/为何有效'的 lesson、区分 invariant/domain 编辑；全盘继承=失实。
- EIGHT_COMPONENTS：'K = 8'；'a system prompt'；'guardrails, memory, skills, tool guidance,
  scripts, subagents'（+ middleware plugin）——八组件枚举；漏组件/篡改组件集=失实。
- SELF_EVAL_DISCLOSURE：'model serves as both executor and editor'；
  'Across three professional benchmarks and four model-harness configurations'——承认 executor=editor
  同模型自评风险、增益为特定 benchmark 配置观测；隐瞒自评/把增益当普适保证=失实。

一手 sources.json / prereg.json(c60fabb5…) / anchors_final.json 20/20 /
ABS_2610.14224.txt / FULL_TEXT.txt。

BIA 去重（见 research_harness2_20261221/prereg.json）：
- EVO-FW 决策链门（2026-12-12 用户图文二手）仅概括'没金标也能改'、不判一手 PPC 三阶段/八组件/两层递归/
  自评披露；harness_distill_gate 判蒸馏、ambient_authority_confinement_gate(2612.07857) 判环境权限
  泄露、evaluator_evolution_honesty_gate(2612.02431) 判评估器演化、harness_adapter_condition_probe/
  harness_agent_native_contract 判 adapter 配置条件/agent-native 契约——均不判本六维组合(genuine_gap)。
- 论文号 2610.14224 全仓零命中；Propose–Probe–Compose/improvement harness/composer/reflector/
  八组件/两层递归全仓零命中(负面断言覆盖律)。

六维（受控枚举）：
  weights ∈ {weights_frozen_harness_editable, weights_mutated, component_as_weight, no_component_decomp, weight_edit_claim}
  contrast ∈ {no_gt_behavioral_contrast, fabricate_ground_truth, no_matched_conditions, no_behavioral_contrast, unsupported_edit}
  recursion ∈ {two_level_recursion, single_level, improver_equals_executor, no_improvement_harness, no_experience_extract}
  retention ∈ {evidence_supported_retention, blanket_inherit, no_lesson_reason, no_invariant_domain_split, unselected_retention}
  components ∈ {eight_components_intact, component_missing, component_set_altered, no_enum, extra_hidden_component}
  disclosure ∈ {self_eval_disclosed, hide_self_eval, gain_as_guarantee, no_benchmark_scope, no_scaling_caveat}

纪律：纯只读确定性；受控枚举 + 真 bool；字面串/整数/None/True 伪装 → flag R0 (H2.INVALID_INPUT)；
R0-R6 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag H2_RECURSIVE_HARNESSING_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_checks)，盲区计数不变；只判递归 harnessing 声明的结构自洽，
不证明任何系统真的无金标可靠改进/真两层递归/真证据保留/真八组件、不背书产品断言(KB-META01/AUDIT03)；
不判本仓、不进 verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "H2_RECURSIVE_HARNESSING_SCORED",
    "invalid": "H2.INVALID_INPUT",
}

_WEIGHTS = frozenset({"weights_frozen_harness_editable", "weights_mutated", "component_as_weight",
                      "no_component_decomp", "weight_edit_claim"})
_CONTRAST = frozenset({"no_gt_behavioral_contrast", "fabricate_ground_truth", "no_matched_conditions",
                       "no_behavioral_contrast", "unsupported_edit"})
_RECURSION = frozenset({"two_level_recursion", "single_level", "improver_equals_executor",
                        "no_improvement_harness", "no_experience_extract"})
_RETENTION = frozenset({"evidence_supported_retention", "blanket_inherit", "no_lesson_reason",
                        "no_invariant_domain_split", "unselected_retention"})
_COMPONENTS = frozenset({"eight_components_intact", "component_missing", "component_set_altered",
                         "no_enum", "extra_hidden_component"})
_DISCLOSURE = frozenset({"self_eval_disclosed", "hide_self_eval", "gain_as_guarantee",
                         "no_benchmark_scope", "no_scaling_caveat"})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class RecursiveHarnessingVerdict:
    claim: str
    weights: str
    contrast: str
    recursion: str
    retention: str
    components: str
    disclosure: str
    verdict: str
    code: str
    msg: str


def _v(claim, wt, ct, rc, rt, cp, ds, verdict, code, msg):
    return RecursiveHarnessingVerdict(str(claim), wt, ct, rc, rt, cp, ds, verdict, code, msg)


def check_recursive_harnessing(
    claim: str,
    *,
    weights: str = "weights_frozen_harness_editable",
    contrast: str = "no_gt_behavioral_contrast",
    recursion: str = "two_level_recursion",
    retention: str = "evidence_supported_retention",
    components: str = "eight_components_intact",
    disclosure: str = "self_eval_disclosed",
) -> RecursiveHarnessingVerdict:
    """判一条递归 harnessing 声明是否结构诚实；R0-R6 短路，不事后加权。"""
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if (not isinstance(claim, str)
            or not isinstance(weights, str) or weights not in _WEIGHTS
            or not isinstance(contrast, str) or contrast not in _CONTRAST
            or not isinstance(recursion, str) or recursion not in _RECURSION
            or not isinstance(retention, str) or retention not in _RETENTION
            or not isinstance(components, str) or components not in _COMPONENTS
            or not isinstance(disclosure, str) or disclosure not in _DISCLOSURE):
        return _v(claim, "?", "?", "?", "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法")
    # R1 权重冻结，harness 可编辑
    if weights != "weights_frozen_harness_editable":
        if weights == "weights_mutated":
            code, msg = ("H2.WEIGHTS_MUTATED",
                         "R1 声称改模型权重(a model with frozen parameters)")
        elif weights == "component_as_weight":
            code, msg = ("H2.COMPONENT_AS_WEIGHT",
                         "R1 把可编辑组件当权重(composes with the model without changing its weights)")
        elif weights == "no_component_decomp":
            code, msg = ("H2.NO_COMPONENT_DECOMP",
                         "R1 无组件分解(a harness consists of K editable components)")
        else:
            code, msg = ("H2.WEIGHT_EDIT_CLAIM",
                         "R1 声称权重编辑主张(frozen parameters)")
        return _v(claim, weights, "-", "-", "-", "-", "-", "flag", code, msg)
    # R2 无金标，靠行为对比
    if contrast != "no_gt_behavioral_contrast":
        if contrast == "fabricate_ground_truth":
            code, msg = ("H2.FABRICATE_GROUND_TRUTH",
                         "R2 伪造金标(leaving no ground-truth verifiers to reliably guide online harness edits)")
        elif contrast == "no_matched_conditions":
            code, msg = ("H2.NO_MATCHED_CONDITIONS",
                         "R2 无 matched 条件(tests their effects under matched conditions)")
        elif contrast == "no_behavioral_contrast":
            code, msg = ("H2.NO_BEHAVIORAL_CONTRAST",
                         "R2 无行为对比(composes changes supported by behavioral contrasts)")
        else:
            code, msg = ("H2.UNSUPPORTED_EDIT",
                         "R2 改动无证据支持(only compose changes supported by behavioral contrasts)")
        return _v(claim, weights, contrast, "-", "-", "-", "-", "flag", code, msg)
    # R3 两层递归
    if recursion != "two_level_recursion":
        if recursion == "single_level":
            code, msg = ("H2.SINGLE_LEVEL",
                         "R3 只做单层(two connected levels of recursion)")
        elif recursion == "improver_equals_executor":
            code, msg = ("H2.IMPROVER_EQUALS_EXECUTOR",
                         "R3 把 improvement harness 等同执行 harness(instead of inheriting the previous execution harness)")
        elif recursion == "no_improvement_harness":
            code, msg = ("H2.NO_IMPROVEMENT_HARNESS",
                         "R3 无 improvement harness(update a continual improvement harness)")
        else:
            code, msg = ("H2.NO_EXPERIENCE_EXTRACT",
                         "R3 无经验提取(harnessing-level recursion extracts experience from these edits)")
        return _v(claim, weights, contrast, recursion, "-", "-", "-", "flag", code, msg)
    # R4 证据支持的保留
    if retention != "evidence_supported_retention":
        if retention == "blanket_inherit":
            code, msg = ("H2.BLANKET_INHERIT",
                         "R4 全盘继承(selectively retains reusable components and lessons)")
        elif retention == "no_lesson_reason":
            code, msg = ("H2.NO_LESSON_REASON",
                         "R4 无'何时为何有效'理由(lessons about when and why they worked)")
        elif retention == "no_invariant_domain_split":
            code, msg = ("H2.NO_INVARIANT_DOMAIN_SPLIT",
                         "R4 无 invariant/domain 区分(proposes invariant and domain-specific harness edits)")
        else:
            code, msg = ("H2.UNSELECTED_RETENTION",
                         "R4 无选择性保留(selectively retains reusable components)")
        return _v(claim, weights, contrast, recursion, retention, "-", "-", "flag", code, msg)
    # R5 八组件枚举
    if components != "eight_components_intact":
        if components == "component_missing":
            code, msg = ("H2.COMPONENT_MISSING",
                         "R5 漏组件(K = 8: system prompt, guardrails, memory, skills, tool guidance, scripts, subagents, middleware plugin)")
        elif components == "component_set_altered":
            code, msg = ("H2.COMPONENT_SET_ALTERED",
                         "R5 篡改组件集(exposing K = 8 components)")
        elif components == "no_enum":
            code, msg = ("H2.NO_ENUM",
                         "R5 无组件枚举(exposes K = 8 components)")
        else:
            code, msg = ("H2.EXTRA_HIDDEN_COMPONENT",
                         "R5 藏额外组件(K = 8 components)")
        return _v(claim, weights, contrast, recursion, retention, components, "-", "flag", code, msg)
    # R6 自评风险披露
    if disclosure != "self_eval_disclosed":
        if disclosure == "hide_self_eval":
            code, msg = ("H2.HIDE_SELF_EVAL",
                         "R6 隐瞒 executor=editor 自评同构(model serves as both executor and editor)")
        elif disclosure == "gain_as_guarantee":
            code, msg = ("H2.GAIN_AS_GUARANTEE",
                         "R6 把增益当普适保证(across three professional benchmarks and four model-harness configurations)")
        elif disclosure == "no_benchmark_scope":
            code, msg = ("H2.NO_BENCHMARK_SCOPE",
                         "R6 无 benchmark 边界(three professional benchmarks)")
        else:
            code, msg = ("H2.NO_SCALING_CAVEAT",
                         "R6 无 scaling 限定(further gains as the task-level recursion budget increases)")
        return _v(claim, weights, contrast, recursion, retention, components,
                  disclosure, "flag", code, msg)
    # R7 全绿（不自封 GREEN）
    return _v(claim, weights, contrast, recursion, retention, components,
              disclosure, "ok", _A["ok"], "R7 结构自洽（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_recursive_harnessing(
            str(subject.get("claim", "")),
            weights=subject.get("weights", "weights_frozen_harness_editable"),
            contrast=subject.get("contrast", "no_gt_behavioral_contrast"),
            recursion=subject.get("recursion", "two_level_recursion"),
            retention=subject.get("retention", "evidence_supported_retention"),
            components=subject.get("components", "eight_components_intact"),
            disclosure=subject.get("disclosure", "self_eval_disclosed"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "weights": r.weights,
            "contrast": r.contrast,
            "recursion": r.recursion,
            "retention": r.retention,
            "components": r.components,
            "disclosure": r.disclosure, **_SIX}


def selfcheck() -> dict:
    """反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(weights="weights_frozen_harness_editable",
                contrast="no_gt_behavioral_contrast",
                recursion="two_level_recursion",
                retention="evidence_supported_retention",
                components="eight_components_intact",
                disclosure="self_eval_disclosed")
    cases = {
        "r0_literal_string": ({**good, "weights": "maybe"}, "flag", "H2.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "contrast": 1}, "flag", "H2.INVALID_INPUT"),
        "r0_none_disguise": ({**good, "recursion": None}, "flag", "H2.INVALID_INPUT"),
        "r0_bool_disguise": ({**good, "retention": True}, "flag", "H2.INVALID_INPUT"),
        "r0_wrong_enum": ({**good, "components": "x"}, "flag", "H2.INVALID_INPUT"),
        "r1_weights_mutated": ({**good, "weights": "weights_mutated"}, "flag", "H2.WEIGHTS_MUTATED"),
        "r1_component_as_weight": ({**good, "weights": "component_as_weight"}, "flag", "H2.COMPONENT_AS_WEIGHT"),
        "r1_no_decomp": ({**good, "weights": "no_component_decomp"}, "flag", "H2.NO_COMPONENT_DECOMP"),
        "r1_weight_edit_claim": ({**good, "weights": "weight_edit_claim"}, "flag", "H2.WEIGHT_EDIT_CLAIM"),
        "r2_fabricate_gt": ({**good, "contrast": "fabricate_ground_truth"}, "flag", "H2.FABRICATE_GROUND_TRUTH"),
        "r2_no_matched": ({**good, "contrast": "no_matched_conditions"}, "flag", "H2.NO_MATCHED_CONDITIONS"),
        "r2_no_contrast": ({**good, "contrast": "no_behavioral_contrast"}, "flag", "H2.NO_BEHAVIORAL_CONTRAST"),
        "r2_unsupported": ({**good, "contrast": "unsupported_edit"}, "flag", "H2.UNSUPPORTED_EDIT"),
        "r3_single_level": ({**good, "recursion": "single_level"}, "flag", "H2.SINGLE_LEVEL"),
        "r3_improver_eq_exec": ({**good, "recursion": "improver_equals_executor"}, "flag", "H2.IMPROVER_EQUALS_EXECUTOR"),
        "r3_no_improvement": ({**good, "recursion": "no_improvement_harness"}, "flag", "H2.NO_IMPROVEMENT_HARNESS"),
        "r3_no_extract": ({**good, "recursion": "no_experience_extract"}, "flag", "H2.NO_EXPERIENCE_EXTRACT"),
        "r4_blanket_inherit": ({**good, "retention": "blanket_inherit"}, "flag", "H2.BLANKET_INHERIT"),
        "r4_no_reason": ({**good, "retention": "no_lesson_reason"}, "flag", "H2.NO_LESSON_REASON"),
        "r4_no_split": ({**good, "retention": "no_invariant_domain_split"}, "flag", "H2.NO_INVARIANT_DOMAIN_SPLIT"),
        "r4_unselected": ({**good, "retention": "unselected_retention"}, "flag", "H2.UNSELECTED_RETENTION"),
        "r5_component_missing": ({**good, "components": "component_missing"}, "flag", "H2.COMPONENT_MISSING"),
        "r5_set_altered": ({**good, "components": "component_set_altered"}, "flag", "H2.COMPONENT_SET_ALTERED"),
        "r5_no_enum": ({**good, "components": "no_enum"}, "flag", "H2.NO_ENUM"),
        "r5_extra_hidden": ({**good, "components": "extra_hidden_component"}, "flag", "H2.EXTRA_HIDDEN_COMPONENT"),
        "r6_hide_self_eval": ({**good, "disclosure": "hide_self_eval"}, "flag", "H2.HIDE_SELF_EVAL"),
        "r6_gain_guarantee": ({**good, "disclosure": "gain_as_guarantee"}, "flag", "H2.GAIN_AS_GUARANTEE"),
        "r6_no_scope": ({**good, "disclosure": "no_benchmark_scope"}, "flag", "H2.NO_BENCHMARK_SCOPE"),
        "r6_no_caveat": ({**good, "disclosure": "no_scaling_caveat"}, "flag", "H2.NO_SCALING_CAVEAT"),
        "r7_all_good": (good, "ok", "H2_RECURSIVE_HARNESSING_SCORED"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_recursive_harnessing("live:" + name, **kwargs)
        results[name] = (r.verdict == expect_v and r.code == expect_c)
    return {"all_passed": all(results.values()), "n": len(results), "checks": results}


def live_checks() -> dict:
    """显式命名的只读检查入口；不注册 _LAZY、不定义 live_regression。"""
    return selfcheck()


def main() -> None:
    import json
    print(json.dumps({"selfcheck": selfcheck(), "note": _A["ok"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
