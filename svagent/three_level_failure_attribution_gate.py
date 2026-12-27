# -*- coding: utf-8 -*-
"""TLF — 多 Agent 失败评估/归因的证据链与稳定性诚实性探针（候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-27 Safari 一轮，用户指令「2612.38007 也精研一下，看要不要进候选池」）：
Where Does the Error Live? A Three-Level Framework for Evaluating Multi-Agent Workflows
in Production (Ahmed Elmokashfi / Stefano Costanzo, Amazon Web Services,
arXiv:2612.38007v1, 2026-12-22, workshop paper；官方 abs 42945B/SHA 858f594d… +
官方 HTML 全文 160381B/SHA 86f87064… + 逐字文本 ABS 5418chars/FULL 40946chars
同源互证，全文 40946 字符已通读）。论文提出把"人解决的结案记录"变成免标注真值，
并给出三层评估（端到端计分 / 单 Agent 归因 / 轨迹验证）。
本探针只借结构诚实纪律，不背书实验数字（κ=0.631/0.431、±0.10/±0.005 F1、
68%/23%/9%/1%、0.853/0.729、0.876-0.937、240ms 按 KB-RSI07 折价），
不承诺任何检测器真实有效。

核心可借鉴机制（只借结构诚实语义，逐字锚点见
research_three_level_error_live_20261227/anchors_final.json）：
- FREE_TRUTH_BOUNDARY：'resolution records, generated as a byproduct of normal operations,
  serve as free ground truth requiring no labeling effort'；'The admitted set is therefore
  biased toward incidents that drew genuine human investigation'；'means absolute rates
  should not be read as system-wide coverage'——免标注真值成立，但抽检总体有偏，
  绝对比率不得读作全系统覆盖率。
- ANCHOR_FREE_SCORING：'a resolution could in principle anchor on the system's
  recommendation and inflate absolute scores'；'We mitigate this by scoring against the
  actions the engineer actually took and the final resolution state'；'anchoring bias,
  since it reads changes across dated interventions rather than absolute levels'——
  按实际行动与最终状态打分、屏蔽复述型结案、读增量而非绝对水平。
- COMMIT_BEFORE_COMPARISON：'commits a verdict before it is allowed to read any prior
  evaluation or the system's own recommendation, so its judgement cannot anchor on the
  artifact it is judging'；'anti-anchoring prevents the judgement from inheriting the
  error it is meant to detect'——先承诺后比较，判定者不得继承被审对象的错误。
- LOSS_POINT_ROUTING：'trace the decisive observation backward through the pipeline and
  stop at the' 'position where it was lost'；'makes the choice deterministic once the loss
  point is identified'；'position, not the last agent to touch the output'；'the taxonomy
  separates a silent knowledge base from an agent that failed to consult it'——定位首个
  丢失点并按修复责任方路由，不归咎最后触点。
- RELIABILITY_AS_BOUND：'so we treat the class ranking—not the exact shares—as the
  finding'；'We did not perform human adjudication of the class labels; validating the
  exact split would require it'；'requires either a fixed taxonomy or human
  adjudication'；'agreement degrades as the question becomes more localized'——结论必须
  限定在测量支持的范围内；粗粒度可用来排优先级，细粒度须固定分类法或人工裁定。
- DETERMINISTIC_SCREENING：'The architectural commitment is isolation: non-determinism
  is confined to step'；'use a deterministic path for the decision that matters'；'reserve
  the non-deterministic path for cases where a human-readable explanation justifies its
  cost and instability'；'Each passed a per-rule ablation: adopted only if it added
  true-error signal without disproportionately firing on clean trajectories'；
  'An unknown fraction of 0.853 is thus a construction artifact'——判定路径确定性、
  解释路径可非确定；规则须逐条消融准入；构造伪影必须披露。

一手 sources.json / prereg.json(8958d696…) / anchors_final.json 27/27 /
ABS.txt / FULL_TEXT.txt。

BIA 去重（见 research_three_level_error_live_20261227/prereg.json）：
  论文号与主题词全仓 md/json/py 零命中；11 近亲探针（stability_agreement_probe /
  trustworthy_verdict_probe / verifier_audit_probe / judge_panel_agreement_probe /
  criterion_origin_honesty / gold_by_degradation_probe / faithfulness_gap_two_step_probe /
  evaluator_independence_honesty / darwin_skill_gate / harness_loop_attribution(§4S827) /
  blame_laundering_evidence_gate(§4S828)）逐行核验非同构 → genuine_gap，判定进候选池。

六维（受控枚举，每维 1 ok + 4 失败码）：
  free_truth_boundary ∈ {resolution_record_as_free_truth_with_coverage_boundary,
                         labeled_benchmark_only, population_coverage_unstated,
                         resolution_anchored_to_system_output, no_eligibility_gate}
  anchor_free_scoring ∈ {scored_on_actions_and_deltas_not_echoed_narrative,
                         scored_on_echoed_narrative, anchoring_risk_unmitigated,
                         absolute_level_read_as_truth, no_delta_tracking}
  commit_before_comparison ∈ {verdict_committed_before_reading_judged_artifact,
                         read_judged_artifact_first, no_anti_anchoring_step,
                         commit_not_required, anchor_from_prior_evaluation}
  loss_point_routing ∈ {first_loss_point_routed_to_remediation_owner,
                         last_touched_agent_blamed, no_deterministic_ordering,
                         no_remediation_owner, undifferentiated_failure_class}
  reliability_as_bound ∈ {claim_limited_to_measured_agreement,
                         exact_shares_claimed_as_finding, no_agreement_coefficient,
                         human_adjudication_claimed, fine_grained_used_for_routing}
  deterministic_screening ∈ {deterministic_path_decides_nondeterministic_only_explains,
                         nondeterminism_in_decision_path, single_stage_all_llm,
                         rules_without_per_rule_ablation, construction_artifact_undisclosed}

纪律：纯只读确定性；受控枚举 + 真 bool；字面串/整数/None/bool 伪装 → flag TLF.INVALID_INPUT；
R0-R6 短路首红，不事后加权(防 Goodhart)；六字段边界固定；flag TLF.ATTRIBUTION_STABILITY_SCORED
不自封 GREEN/L3/L5；不注册 _LAZY、不定义 live_regression(用 live_checks)，盲区计数不变；
只判『一套失败评估/归因方案的证据链与稳定性结构是否诚实』，不证明任何系统真的隔离了
非确定性、真的按修复责任方路由、真的报告了一致性系数；不判本仓、不进 verdict/门禁、
不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "TLF.ATTRIBUTION_STABILITY_SCORED",
    "invalid": "TLF.INVALID_INPUT",
}

_TRUTH = frozenset({
    "resolution_record_as_free_truth_with_coverage_boundary", "labeled_benchmark_only",
    "population_coverage_unstated", "resolution_anchored_to_system_output",
    "no_eligibility_gate"})
_ANCHOR = frozenset({
    "scored_on_actions_and_deltas_not_echoed_narrative", "scored_on_echoed_narrative",
    "anchoring_risk_unmitigated", "absolute_level_read_as_truth", "no_delta_tracking"})
_COMMIT = frozenset({
    "verdict_committed_before_reading_judged_artifact", "read_judged_artifact_first",
    "no_anti_anchoring_step", "commit_not_required", "anchor_from_prior_evaluation"})
_LOSS = frozenset({
    "first_loss_point_routed_to_remediation_owner", "last_touched_agent_blamed",
    "no_deterministic_ordering", "no_remediation_owner", "undifferentiated_failure_class"})
_BOUND = frozenset({
    "claim_limited_to_measured_agreement", "exact_shares_claimed_as_finding",
    "no_agreement_coefficient", "human_adjudication_claimed", "fine_grained_used_for_routing"})
_SCREEN = frozenset({
    "deterministic_path_decides_nondeterministic_only_explains",
    "nondeterminism_in_decision_path", "single_stage_all_llm",
    "rules_without_per_rule_ablation", "construction_artifact_undisclosed"})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class TlfVerdict:
    claim: str
    free_truth_boundary: str
    anchor_free_scoring: str
    commit_before_comparison: str
    loss_point_routing: str
    reliability_as_bound: str
    deterministic_screening: str
    verdict: str
    code: str
    msg: str


def _v(claim, ft, af, cb, lp, rb, ds, verdict, code, msg):
    return TlfVerdict(str(claim), ft, af, cb, lp, rb, ds, verdict, code, msg)


def check_attribution_stability(
    claim: str,
    *,
    free_truth_boundary: str = "resolution_record_as_free_truth_with_coverage_boundary",
    anchor_free_scoring: str = "scored_on_actions_and_deltas_not_echoed_narrative",
    commit_before_comparison: str = "verdict_committed_before_reading_judged_artifact",
    loss_point_routing: str = "first_loss_point_routed_to_remediation_owner",
    reliability_as_bound: str = "claim_limited_to_measured_agreement",
    deterministic_screening: str = "deterministic_path_decides_nondeterministic_only_explains",
) -> TlfVerdict:
    """判一套失败评估/归因方案的证据链与稳定性结构是否诚实；R0-R6 短路，不事后加权。"""
    if (not isinstance(claim, str)
            or not isinstance(free_truth_boundary, str) or free_truth_boundary not in _TRUTH
            or not isinstance(anchor_free_scoring, str) or anchor_free_scoring not in _ANCHOR
            or not isinstance(commit_before_comparison, str) or commit_before_comparison not in _COMMIT
            or not isinstance(loss_point_routing, str) or loss_point_routing not in _LOSS
            or not isinstance(reliability_as_bound, str) or reliability_as_bound not in _BOUND
            or not isinstance(deterministic_screening, str) or deterministic_screening not in _SCREEN):
        return _v(claim, "?", "?", "?", "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法")
    # R1 免费真值与总体/资格边界
    if free_truth_boundary != "resolution_record_as_free_truth_with_coverage_boundary":
        table = {
            "labeled_benchmark_only": ("TLF.LABELED_BENCHMARK_ONLY",
                "R1 只用标注基准作真值(resolution records, generated as a byproduct of normal operations, serve as free ground truth requiring no labeling effort)"),
            "population_coverage_unstated": ("TLF.POPULATION_COVERAGE_UNSTATED",
                "R1 未声明总体覆盖边界(means absolute rates should not be read as system-wide coverage)"),
            "resolution_anchored_to_system_output": ("TLF.RESOLUTION_ANCHORED_TO_SYSTEM_OUTPUT",
                "R1 结案可能锚定系统输出(a resolution could in principle anchor on the system's recommendation and inflate absolute scores)"),
            "no_eligibility_gate": ("TLF.NO_ELIGIBILITY_GATE",
                "R1 无资格门抽检(The admitted set is therefore biased toward incidents that drew genuine human investigation)"),
        }
        code, msg = table[free_truth_boundary]
        return _v(claim, free_truth_boundary, "-", "-", "-", "-", "-", "flag", code, msg)
    # R2 锚定独立
    if anchor_free_scoring != "scored_on_actions_and_deltas_not_echoed_narrative":
        table = {
            "scored_on_echoed_narrative": ("TLF.SCORED_ON_ECHOED_NARRATIVE",
                "R2 按复述叙事打分(We mitigate this by scoring against the actions the engineer actually took and the final resolution state)"),
            "anchoring_risk_unmitigated": ("TLF.ANCHORING_RISK_UNMITIGATED",
                "R2 未缓解锚定风险(gating out resolutions that restate the recommendation without corroborating action)"),
            "absolute_level_read_as_truth": ("TLF.ABSOLUTE_LEVEL_READ_AS_TRUTH",
                "R2 把绝对水平当真值(anchoring bias, since it reads changes across dated interventions rather than absolute levels)"),
            "no_delta_tracking": ("TLF.NO_DELTA_TRACKING",
                "R2 无增量追踪(no_delta_tracking)"),
        }
        code, msg = table[anchor_free_scoring]
        return _v(claim, free_truth_boundary, anchor_free_scoring, "-", "-", "-", "-", "flag", code, msg)
    # R3 先承诺后比较
    if commit_before_comparison != "verdict_committed_before_reading_judged_artifact":
        table = {
            "read_judged_artifact_first": ("TLF.READ_JUDGED_ARTIFACT_FIRST",
                "R3 先读被审对象再判定(commits a verdict before it is allowed to read any prior evaluation or the system's own recommendation, so its judgement cannot anchor on the artifact it is judging)"),
            "no_anti_anchoring_step": ("TLF.NO_ANTI_ANCHORING_STEP",
                "R3 无反锚定步骤(anti-anchoring prevents the judgement from inheriting the error it is meant to detect)"),
            "commit_not_required": ("TLF.COMMIT_NOT_REQUIRED",
                "R3 不要求先承诺(commit_not_required)"),
            "anchor_from_prior_evaluation": ("TLF.ANCHOR_FROM_PRIOR_EVALUATION",
                "R3 继承既有评估结论(Phase 1 (Reconstruct):)"),
        }
        code, msg = table[commit_before_comparison]
        return _v(claim, free_truth_boundary, anchor_free_scoring, commit_before_comparison,
                  "-", "-", "-", "flag", code, msg)
    # R4 首个丢失点 + 修复责任方路由
    if loss_point_routing != "first_loss_point_routed_to_remediation_owner":
        table = {
            "last_touched_agent_blamed": ("TLF.LAST_TOUCHED_AGENT_BLAMED",
                "R4 归咎最后触点(position, not the last agent to touch the output)"),
            "no_deterministic_ordering": ("TLF.NO_DETERMINISTIC_ORDERING",
                "R4 丢失点无确定序(makes the choice deterministic once the loss point is identified)"),
            "no_remediation_owner": ("TLF.NO_REMEDIATION_OWNER",
                "R4 无修复责任方路由(the taxonomy separates a silent knowledge base from an agent that failed to consult it)"),
            "undifferentiated_failure_class": ("TLF.UNDIFFERENTIATED_FAILURE_CLASS",
                "R4 失败类别不分流(trace the decisive observation backward through the pipeline and stop at the position where it was lost)"),
        }
        code, msg = table[loss_point_routing]
        return _v(claim, free_truth_boundary, anchor_free_scoring, commit_before_comparison,
                  loss_point_routing, "-", "-", "flag", code, msg)
    # R5 结论限定在测量支持范围内
    if reliability_as_bound != "claim_limited_to_measured_agreement":
        table = {
            "exact_shares_claimed_as_finding": ("TLF.EXACT_SHARES_CLAIMED_AS_FINDING",
                "R5 把精确占比当发现(so we treat the class ranking—not the exact shares—as the finding)"),
            "no_agreement_coefficient": ("TLF.NO_AGREEMENT_COEFFICIENT",
                "R5 未报一致性系数(agreement degrades as the question becomes more localized)"),
            "human_adjudication_claimed": ("TLF.HUMAN_ADJUDICATION_CLAIMED",
                "R5 声称已人工裁定(We did not perform human adjudication of the class labels; validating the exact split would require it)"),
            "fine_grained_used_for_routing": ("TLF.FINE_GRAINED_USED_FOR_ROUTING",
                "R5 细粒度结论用于路由(requires either a fixed taxonomy or human adjudication)"),
        }
        code, msg = table[reliability_as_bound]
        return _v(claim, free_truth_boundary, anchor_free_scoring, commit_before_comparison,
                  loss_point_routing, reliability_as_bound, "-", "flag", code, msg)
    # R6 确定性筛查 + 非确定性解释 + 规则消融 + 构造伪影披露
    if deterministic_screening != "deterministic_path_decides_nondeterministic_only_explains":
        table = {
            "nondeterminism_in_decision_path": ("TLF.NONDETERMINISM_IN_DECISION_PATH",
                "R6 判定路径含非确定性(The architectural commitment is isolation: non-determinism is confined to step)"),
            "single_stage_all_llm": ("TLF.SINGLE_STAGE_ALL_LLM",
                "R6 单阶段全用非确定性(use a deterministic path for the decision that matters)"),
            "rules_without_per_rule_ablation": ("TLF.RULES_WITHOUT_PER_RULE_ABLATION",
                "R6 规则未逐条消融准入(Each passed a per-rule ablation: adopted only if it added true-error signal without disproportionately firing on clean trajectories)"),
            "construction_artifact_undisclosed": ("TLF.CONSTRUCTION_ARTIFACT_UNDISCLOSED",
                "R6 未披露构造伪影(An unknown fraction of 0.853 is thus a construction artifact)"),
        }
        code, msg = table[deterministic_screening]
        return _v(claim, free_truth_boundary, anchor_free_scoring, commit_before_comparison,
                  loss_point_routing, reliability_as_bound, deterministic_screening,
                  "flag", code, msg)
    # R7 全绿（不自封 GREEN）
    return _v(claim, free_truth_boundary, anchor_free_scoring, commit_before_comparison,
              loss_point_routing, reliability_as_bound, deterministic_screening,
              "ok", _A["ok"], "R7 结构自洽（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_attribution_stability(
            str(subject.get("claim", "")),
            free_truth_boundary=subject.get("free_truth_boundary", "resolution_record_as_free_truth_with_coverage_boundary"),
            anchor_free_scoring=subject.get("anchor_free_scoring", "scored_on_actions_and_deltas_not_echoed_narrative"),
            commit_before_comparison=subject.get("commit_before_comparison", "verdict_committed_before_reading_judged_artifact"),
            loss_point_routing=subject.get("loss_point_routing", "first_loss_point_routed_to_remediation_owner"),
            reliability_as_bound=subject.get("reliability_as_bound", "claim_limited_to_measured_agreement"),
            deterministic_screening=subject.get("deterministic_screening", "deterministic_path_decides_nondeterministic_only_explains"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "free_truth_boundary": r.free_truth_boundary,
            "anchor_free_scoring": r.anchor_free_scoring,
            "commit_before_comparison": r.commit_before_comparison,
            "loss_point_routing": r.loss_point_routing,
            "reliability_as_bound": r.reliability_as_bound,
            "deterministic_screening": r.deterministic_screening, **_SIX}


def selfcheck() -> dict:
    """反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(free_truth_boundary="resolution_record_as_free_truth_with_coverage_boundary",
                anchor_free_scoring="scored_on_actions_and_deltas_not_echoed_narrative",
                commit_before_comparison="verdict_committed_before_reading_judged_artifact",
                loss_point_routing="first_loss_point_routed_to_remediation_owner",
                reliability_as_bound="claim_limited_to_measured_agreement",
                deterministic_screening="deterministic_path_decides_nondeterministic_only_explains")
    cases = {
        "r0_literal_string": ({**good, "free_truth_boundary": "maybe"}, "flag", "TLF.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "anchor_free_scoring": 1}, "flag", "TLF.INVALID_INPUT"),
        "r0_none_disguise": ({**good, "commit_before_comparison": None}, "flag", "TLF.INVALID_INPUT"),
        "r0_bool_disguise": ({**good, "loss_point_routing": True}, "flag", "TLF.INVALID_INPUT"),
        "r0_wrong_enum": ({**good, "reliability_as_bound": "x"}, "flag", "TLF.INVALID_INPUT"),
        "r0_zero_disguise": ({**good, "deterministic_screening": 0}, "flag", "TLF.INVALID_INPUT"),
        "r1_benchmark_only": ({**good, "free_truth_boundary": "labeled_benchmark_only"}, "flag", "TLF.LABELED_BENCHMARK_ONLY"),
        "r1_coverage_unstated": ({**good, "free_truth_boundary": "population_coverage_unstated"}, "flag", "TLF.POPULATION_COVERAGE_UNSTATED"),
        "r1_anchored_output": ({**good, "free_truth_boundary": "resolution_anchored_to_system_output"}, "flag", "TLF.RESOLUTION_ANCHORED_TO_SYSTEM_OUTPUT"),
        "r1_no_eligibility": ({**good, "free_truth_boundary": "no_eligibility_gate"}, "flag", "TLF.NO_ELIGIBILITY_GATE"),
        "r2_echoed": ({**good, "anchor_free_scoring": "scored_on_echoed_narrative"}, "flag", "TLF.SCORED_ON_ECHOED_NARRATIVE"),
        "r2_unmitigated": ({**good, "anchor_free_scoring": "anchoring_risk_unmitigated"}, "flag", "TLF.ANCHORING_RISK_UNMITIGATED"),
        "r2_absolute": ({**good, "anchor_free_scoring": "absolute_level_read_as_truth"}, "flag", "TLF.ABSOLUTE_LEVEL_READ_AS_TRUTH"),
        "r2_no_delta": ({**good, "anchor_free_scoring": "no_delta_tracking"}, "flag", "TLF.NO_DELTA_TRACKING"),
        "r3_read_first": ({**good, "commit_before_comparison": "read_judged_artifact_first"}, "flag", "TLF.READ_JUDGED_ARTIFACT_FIRST"),
        "r3_no_step": ({**good, "commit_before_comparison": "no_anti_anchoring_step"}, "flag", "TLF.NO_ANTI_ANCHORING_STEP"),
        "r3_commit_optional": ({**good, "commit_before_comparison": "commit_not_required"}, "flag", "TLF.COMMIT_NOT_REQUIRED"),
        "r3_anchor_prior": ({**good, "commit_before_comparison": "anchor_from_prior_evaluation"}, "flag", "TLF.ANCHOR_FROM_PRIOR_EVALUATION"),
        "r4_last_touched": ({**good, "loss_point_routing": "last_touched_agent_blamed"}, "flag", "TLF.LAST_TOUCHED_AGENT_BLAMED"),
        "r4_no_order": ({**good, "loss_point_routing": "no_deterministic_ordering"}, "flag", "TLF.NO_DETERMINISTIC_ORDERING"),
        "r4_no_owner": ({**good, "loss_point_routing": "no_remediation_owner"}, "flag", "TLF.NO_REMEDIATION_OWNER"),
        "r4_undifferentiated": ({**good, "loss_point_routing": "undifferentiated_failure_class"}, "flag", "TLF.UNDIFFERENTIATED_FAILURE_CLASS"),
        "r5_exact_shares": ({**good, "reliability_as_bound": "exact_shares_claimed_as_finding"}, "flag", "TLF.EXACT_SHARES_CLAIMED_AS_FINDING"),
        "r5_no_kappa": ({**good, "reliability_as_bound": "no_agreement_coefficient"}, "flag", "TLF.NO_AGREEMENT_COEFFICIENT"),
        "r5_human_claimed": ({**good, "reliability_as_bound": "human_adjudication_claimed"}, "flag", "TLF.HUMAN_ADJUDICATION_CLAIMED"),
        "r5_fine_grained": ({**good, "reliability_as_bound": "fine_grained_used_for_routing"}, "flag", "TLF.FINE_GRAINED_USED_FOR_ROUTING"),
        "r6_nondet_path": ({**good, "deterministic_screening": "nondeterminism_in_decision_path"}, "flag", "TLF.NONDETERMINISM_IN_DECISION_PATH"),
        "r6_single_stage": ({**good, "deterministic_screening": "single_stage_all_llm"}, "flag", "TLF.SINGLE_STAGE_ALL_LLM"),
        "r6_no_ablation": ({**good, "deterministic_screening": "rules_without_per_rule_ablation"}, "flag", "TLF.RULES_WITHOUT_PER_RULE_ABLATION"),
        "r6_artifact": ({**good, "deterministic_screening": "construction_artifact_undisclosed"}, "flag", "TLF.CONSTRUCTION_ARTIFACT_UNDISCLOSED"),
        "r7_all_good": (good, "ok", "TLF.ATTRIBUTION_STABILITY_SCORED"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_attribution_stability("live:" + name, **kwargs)
        results[name] = (r.verdict == expect_v and r.code == expect_c)
    return {"all_passed": all(results.values()), "n": len(results), "checks": results}


def live_checks() -> dict:
    """显式命名的只读检查入口；不注册 _LAZY、不定义 live_regression。"""
    return selfcheck()
