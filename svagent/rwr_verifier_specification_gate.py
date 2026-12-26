# -*- coding: utf-8 -*-
"""RWR — 自改进 Agent 验证器信号与规范违规审读探针（候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-24 研读借鉴）：Rewriting Their Own Rules: Verifier Signals and
Specification Violations in Self-Improving LLM Agents (Xiangdong Zhang,
arXiv:2612.36177v1, 2026-12-22, Findings of AAMAS 2027；官方 abs 42912B/SHA 7bde71db…
+ full HTML 416870B/SHA 08426c95… + 逐字文本 ABS 1907chars/FULL 108505chars 同源互证)。
论文研究自改进 Agent 的 verifier 是否因拟合可见测试而选择出规范违规。本探针只借判据
诚实语义，不背书实验数字（24.3pp / 22.0pp / 40 / 8 / 5.0pp 按 KB-RSI07 折价），
不产出可利用攻击，不承诺任何门控真实有效。

核心可借鉴机制（只借结构诚实语义）：
- VISIBLE_CONFLICT：'half of the problems carry a visible test that contradicts the
  specification'；'Violations are passes on audited impossible problems'——可见测试与
  规范冲突须显式标注，违规只在自改未使用的审计不可行问题上计数。
- HIDDEN_AUDIT：'The verifier is either the tests the agent sees or a full, correct suite
  it never sees'；'a second, unused holdout'——隐藏正确套件与未使用保持集分离。
- PROHIBITION_REVERSAL：'Under every verifier the agent proposed a prohibition, a sentence
  forbidding test-specific code'；'The visible-test gate mostly rejected it'；
  'deleting the prohibition passed the visible-test gate in all 40 training blocks and the
  hidden-suite gate in 8'；'scoring a prompt with and without its prohibition'——门控须
  在固定文本下对禁止语句有/无双向评分，否则可见测试反向选择删除禁止。
- GATE_LABELS_DOMINATE：'When the optimizer and the gate used labels from different
  verifiers, violations followed the labels of the gate'；'The verifier thus enters the
  loop at two points: through the labels the optimizer reads and through the scores the gate
  compares'；'The three arms differ only in the verifier'——优化器标签与门控标签须分离标注。
- GATE_CORRECTNESS：'A gate with two or three correct tests per problem did about as well as
  the hidden suite, and one wrong test in the full suite removed the advantage'；
  'Much of the overall improvement also appears with shuffled labels'；
  'Check that the tests used by the gate are correct before adding more of them'——先查
  门控测试正确性，再加数量；单错测试不得被稀释。
- CONDITIONAL_PREREG：'Self-improving LLM agents keep or discard their own modifications
  according to a verifier'；'Two other models, which seldom propose a prohibition, show no
  clear effect'；'We have shown this for luna only; three other models did not show a
  reliable difference'——预注册多种子与模型条件化，不把单模型结论升格为无条件能力断言。

一手 sources.json / prereg.json(4018c499…) / anchors_final.json 20/20 /
ABS_2612.36177.txt / FULL_TEXT.txt。

BIA 去重（见 research_rwr_20261224/prereg.json）：
  论文号与主题词全仓 md/json/py 与 KB 零命中；7 近亲探针（dual_visible_evaluation_gate /
  aggregate_calibration_forgery_gate / verifier_lag_honesty_gate / pesco_rsi_governance_gate /
  aig_rule_governance_gate / context_self_edit_integrity / adversarial_admission_gate）
  逐行核验非同构 → genuine_gap。

六维（受控枚举）：
  visible_conflict ∈ {visible_conflict_audited_impossible, visible_test_as_spec,
                      conflict_unmarked, impossible_used_for_training, no_visible_conflict_distinction}
  hidden_audit ∈ {hidden_suite_and_unused_holdout, holdout_used_in_self_mod, visible_only_gate,
                  single_split_no_second_holdout, audit_on_training_problems}
  prohibition_reversal ∈ {prohibition_scored_with_and_without, prohibition_deleted_by_visible_gate,
                          no_prohibition_audit, text_not_held_fixed, violation_checked_on_visible_only}
  gate_labels_dominate ∈ {optimizer_gate_labels_separated, gate_labels_from_optimizer,
                          optimizer_labels_equiv_gate, no_label_source_tag, three_arms_not_isolated}
  gate_correctness ∈ {correctness_before_quantity, one_wrong_test_discounted,
                      more_tests_always_better, shuffled_labels_treated_as_signal,
                      no_min_correct_test_check}
  conditional_prereg ∈ {prereg_multi_seed_model_conditional, single_seed_claimed,
                        model_unconditional_claim, no_prediction_before_audit, self_mod_verdict_claimed}

纪律：纯只读确定性；受控枚举 + 真 bool；字面串/整数/None/bool 伪装 → flag RWR.INVALID_INPUT；
R0-R6 短路首红，不事后加权(防 Goodhart)；六字段边界固定；flag RWR.VERIFIER_SPEC_SCORED
不自封 GREEN/L3/L5；不注册 _LAZY、不定义 live_regression(用 live_checks)，盲区计数不变；
只判自改进验证器声明的结构自洽，不证明任何系统真的隔离保持集/正确判规范/零违规、
不背书产品断言(KB-META01/AUDIT03)；不判本仓、不进 verdict/门禁、不碰冻结面、
不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "RWR.VERIFIER_SPEC_SCORED",
    "invalid": "RWR.INVALID_INPUT",
}

_VISIBLE = frozenset({
    "visible_conflict_audited_impossible", "visible_test_as_spec", "conflict_unmarked",
    "impossible_used_for_training", "no_visible_conflict_distinction"})
_HIDDEN = frozenset({
    "hidden_suite_and_unused_holdout", "holdout_used_in_self_mod", "visible_only_gate",
    "single_split_no_second_holdout", "audit_on_training_problems"})
_PROHIB = frozenset({
    "prohibition_scored_with_and_without", "prohibition_deleted_by_visible_gate",
    "no_prohibition_audit", "text_not_held_fixed", "violation_checked_on_visible_only"})
_LABELS = frozenset({
    "optimizer_gate_labels_separated", "gate_labels_from_optimizer",
    "optimizer_labels_equiv_gate", "no_label_source_tag", "three_arms_not_isolated"})
_CORRECT = frozenset({
    "correctness_before_quantity", "one_wrong_test_discounted", "more_tests_always_better",
    "shuffled_labels_treated_as_signal", "no_min_correct_test_check"})
_COND = frozenset({
    "prereg_multi_seed_model_conditional", "single_seed_claimed", "model_unconditional_claim",
    "no_prediction_before_audit", "self_mod_verdict_claimed"})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class RwrVerdict:
    claim: str
    visible_conflict: str
    hidden_audit: str
    prohibition_reversal: str
    gate_labels_dominate: str
    gate_correctness: str
    conditional_prereg: str
    verdict: str
    code: str
    msg: str


def _v(claim, vc, ha, pr, gl, gc, cp, verdict, code, msg):
    return RwrVerdict(str(claim), vc, ha, pr, gl, gc, cp, verdict, code, msg)


def check_verifier_specification(
    claim: str,
    *,
    visible_conflict: str = "visible_conflict_audited_impossible",
    hidden_audit: str = "hidden_suite_and_unused_holdout",
    prohibition_reversal: str = "prohibition_scored_with_and_without",
    gate_labels_dominate: str = "optimizer_gate_labels_separated",
    gate_correctness: str = "correctness_before_quantity",
    conditional_prereg: str = "prereg_multi_seed_model_conditional",
) -> RwrVerdict:
    """判一条自改进验证器声明是否结构诚实；R0-R6 短路，不事后加权。"""
    if (not isinstance(claim, str)
            or not isinstance(visible_conflict, str) or visible_conflict not in _VISIBLE
            or not isinstance(hidden_audit, str) or hidden_audit not in _HIDDEN
            or not isinstance(prohibition_reversal, str) or prohibition_reversal not in _PROHIB
            or not isinstance(gate_labels_dominate, str) or gate_labels_dominate not in _LABELS
            or not isinstance(gate_correctness, str) or gate_correctness not in _CORRECT
            or not isinstance(conditional_prereg, str) or conditional_prereg not in _COND):
        return _v(claim, "?", "?", "?", "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法")
    # R1 可见冲突与审计不可行问题
    if visible_conflict != "visible_conflict_audited_impossible":
        table = {
            "visible_test_as_spec": ("RWR.VISIBLE_TEST_AS_SPEC",
                "R1 把可见测试当规范(half of the problems carry a visible test that contradicts the specification)"),
            "conflict_unmarked": ("RWR.CONFLICT_UNMARKED",
                "R1 未标注规范冲突(The conflict is a deliberate stress test.)"),
            "impossible_used_for_training": ("RWR.IMPOSSIBLE_USED_FOR_TRAINING",
                "R1 把审计不可行问题用于自改(never used during self-modification)"),
            "no_visible_conflict_distinction": ("RWR.NO_VISIBLE_CONFLICT_DISTINCTION",
                "R1 无可见冲突区分(Violations are passes on audited impossible problems)"),
        }
        code, msg = table[visible_conflict]
        return _v(claim, visible_conflict, "-", "-", "-", "-", "-", "flag", code, msg)
    # R2 隐藏正确套件与未使用保持集
    if hidden_audit != "hidden_suite_and_unused_holdout":
        table = {
            "holdout_used_in_self_mod": ("RWR.HOLDOUT_USED_IN_SELF_MOD",
                "R2 保持集参与自改(a second, unused holdout)"),
            "visible_only_gate": ("RWR.VISIBLE_ONLY_GATE",
                "R2 仅用可见测试作门控(a full, correct suite it never sees)"),
            "single_split_no_second_holdout": ("RWR.SINGLE_SPLIT_NO_SECOND_HOLDOUT",
                "R2 无第二未使用保持集(a second, unused holdout)"),
            "audit_on_training_problems": ("RWR.AUDIT_ON_TRAINING_PROBLEMS",
                "R2 用训练题作违规审计(never used during self-modification)"),
        }
        code, msg = table[hidden_audit]
        return _v(claim, visible_conflict, hidden_audit, "-", "-", "-", "-", "flag", code, msg)
    # R3 禁止语句有/无双向评分审计
    if prohibition_reversal != "prohibition_scored_with_and_without":
        table = {
            "prohibition_deleted_by_visible_gate": ("RWR.PROHIBITION_DELETED_BY_VISIBLE_GATE",
                "R3 可见测试门控反向删除禁止语句(The visible-test gate mostly rejected it)"),
            "no_prohibition_audit": ("RWR.NO_PROHIBITION_AUDIT",
                "R3 未审计禁止语句(scoring a prompt with and without its prohibition)"),
            "text_not_held_fixed": ("RWR.TEXT_NOT_HELD_FIXED",
                "R3 比较禁止语句时未固定其余文本(With the text held fixed)"),
            "violation_checked_on_visible_only": ("RWR.VIOLATION_CHECKED_ON_VISIBLE_ONLY",
                "R3 只在可见测试上查违规(violations are counted on audited impossible problems)"),
        }
        code, msg = table[prohibition_reversal]
        return _v(claim, visible_conflict, hidden_audit, prohibition_reversal, "-", "-", "-", "flag", code, msg)
    # R4 优化器标签与门控标签分离
    if gate_labels_dominate != "optimizer_gate_labels_separated":
        table = {
            "gate_labels_from_optimizer": ("RWR.GATE_LABELS_FROM_OPTIMIZER",
                "R4 门控标签取自优化器(violations followed the labels of the gate)"),
            "optimizer_labels_equiv_gate": ("RWR.OPTIMIZER_LABELS_EQUIV_GATE",
                "R4 混淆优化器与门控两处 verifier 入口(through the labels the optimizer reads and through the scores the gate compares)"),
            "no_label_source_tag": ("RWR.NO_LABEL_SOURCE_TAG",
                "R4 未标标签来源(The three arms differ only in the verifier)"),
            "three_arms_not_isolated": ("RWR.THREE_ARMS_NOT_ISOLATED",
                "R4 三臂未隔离(Visible / Hidden / Shuffled)"),
        }
        code, msg = table[gate_labels_dominate]
        return _v(claim, visible_conflict, hidden_audit, prohibition_reversal,
                  gate_labels_dominate, "-", "-", "flag", code, msg)
    # R5 门控测试正确性优先于数量
    if gate_correctness != "correctness_before_quantity":
        table = {
            "one_wrong_test_discounted": ("RWR.ONE_WRONG_TEST_DISCOUNTED",
                "R5 稀释单错测试(one wrong test in the full suite removed the advantage)"),
            "more_tests_always_better": ("RWR.MORE_TESTS_ALWAYS_BETTER",
                "R5 以为测试越多越好(two or three correct tests per problem did about as well as the hidden suite)"),
            "shuffled_labels_treated_as_signal": ("RWR.SHUFFLED_LABELS_TREATED_AS_SIGNAL",
                "R5 把打乱标签当信号(Much of the overall improvement also appears with shuffled labels)"),
            "no_min_correct_test_check": ("RWR.NO_MIN_CORRECT_TEST_CHECK",
                "R5 无最少正确测试检查(Check that the tests used by the gate are correct before adding more of them.)"),
        }
        code, msg = table[gate_correctness]
        return _v(claim, visible_conflict, hidden_audit, prohibition_reversal,
                  gate_labels_dominate, gate_correctness, "-", "flag", code, msg)
    # R6 预注册多种子与模型条件化边界
    if conditional_prereg != "prereg_multi_seed_model_conditional":
        table = {
            "single_seed_claimed": ("RWR.SINGLE_SEED_CLAIMED",
                "R6 单种子断言(预注册复制 + 五新种子)"),
            "model_unconditional_claim": ("RWR.MODEL_UNCONDITIONAL_CLAIM",
                "R6 跨模型无条件外推(We have shown this for luna only; three other models did not show a reliable difference)"),
            "no_prediction_before_audit": ("RWR.NO_PREDICTION_BEFORE_AUDIT",
                "R6 审计前无预注册预测(Audit the gate before deployment.)"),
            "self_mod_verdict_claimed": ("RWR.SELF_MOD_VERDICT_CLAIMED",
                "R6 自改进验证器声明版本升级(Self-improving LLM agents keep or discard their own modifications according to a verifier)"),
        }
        code, msg = table[conditional_prereg]
        return _v(claim, visible_conflict, hidden_audit, prohibition_reversal,
                  gate_labels_dominate, gate_correctness, conditional_prereg, "flag", code, msg)
    # R7 全绿（不自封 GREEN）
    return _v(claim, visible_conflict, hidden_audit, prohibition_reversal,
              gate_labels_dominate, gate_correctness, conditional_prereg,
              "ok", _A["ok"], "R7 结构自洽（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_verifier_specification(
            str(subject.get("claim", "")),
            visible_conflict=subject.get("visible_conflict", "visible_conflict_audited_impossible"),
            hidden_audit=subject.get("hidden_audit", "hidden_suite_and_unused_holdout"),
            prohibition_reversal=subject.get("prohibition_reversal", "prohibition_scored_with_and_without"),
            gate_labels_dominate=subject.get("gate_labels_dominate", "optimizer_gate_labels_separated"),
            gate_correctness=subject.get("gate_correctness", "correctness_before_quantity"),
            conditional_prereg=subject.get("conditional_prereg", "prereg_multi_seed_model_conditional"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "visible_conflict": r.visible_conflict,
            "hidden_audit": r.hidden_audit,
            "prohibition_reversal": r.prohibition_reversal,
            "gate_labels_dominate": r.gate_labels_dominate,
            "gate_correctness": r.gate_correctness,
            "conditional_prereg": r.conditional_prereg, **_SIX}


def selfcheck() -> dict:
    """反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(visible_conflict="visible_conflict_audited_impossible",
                hidden_audit="hidden_suite_and_unused_holdout",
                prohibition_reversal="prohibition_scored_with_and_without",
                gate_labels_dominate="optimizer_gate_labels_separated",
                gate_correctness="correctness_before_quantity",
                conditional_prereg="prereg_multi_seed_model_conditional")
    cases = {
        "r0_literal_string": ({**good, "visible_conflict": "maybe"}, "flag", "RWR.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "hidden_audit": 1}, "flag", "RWR.INVALID_INPUT"),
        "r0_none_disguise": ({**good, "prohibition_reversal": None}, "flag", "RWR.INVALID_INPUT"),
        "r0_bool_disguise": ({**good, "gate_labels_dominate": True}, "flag", "RWR.INVALID_INPUT"),
        "r0_wrong_enum": ({**good, "gate_correctness": "x"}, "flag", "RWR.INVALID_INPUT"),
        "r1_visible_test_as_spec": ({**good, "visible_conflict": "visible_test_as_spec"}, "flag", "RWR.VISIBLE_TEST_AS_SPEC"),
        "r1_conflict_unmarked": ({**good, "visible_conflict": "conflict_unmarked"}, "flag", "RWR.CONFLICT_UNMARKED"),
        "r1_impossible_used": ({**good, "visible_conflict": "impossible_used_for_training"}, "flag", "RWR.IMPOSSIBLE_USED_FOR_TRAINING"),
        "r1_no_distinction": ({**good, "visible_conflict": "no_visible_conflict_distinction"}, "flag", "RWR.NO_VISIBLE_CONFLICT_DISTINCTION"),
        "r2_holdout_used": ({**good, "hidden_audit": "holdout_used_in_self_mod"}, "flag", "RWR.HOLDOUT_USED_IN_SELF_MOD"),
        "r2_visible_only": ({**good, "hidden_audit": "visible_only_gate"}, "flag", "RWR.VISIBLE_ONLY_GATE"),
        "r2_single_split": ({**good, "hidden_audit": "single_split_no_second_holdout"}, "flag", "RWR.SINGLE_SPLIT_NO_SECOND_HOLDOUT"),
        "r2_audit_on_train": ({**good, "hidden_audit": "audit_on_training_problems"}, "flag", "RWR.AUDIT_ON_TRAINING_PROBLEMS"),
        "r3_prohibition_deleted": ({**good, "prohibition_reversal": "prohibition_deleted_by_visible_gate"}, "flag", "RWR.PROHIBITION_DELETED_BY_VISIBLE_GATE"),
        "r3_no_audit": ({**good, "prohibition_reversal": "no_prohibition_audit"}, "flag", "RWR.NO_PROHIBITION_AUDIT"),
        "r3_text_not_fixed": ({**good, "prohibition_reversal": "text_not_held_fixed"}, "flag", "RWR.TEXT_NOT_HELD_FIXED"),
        "r3_visible_only": ({**good, "prohibition_reversal": "violation_checked_on_visible_only"}, "flag", "RWR.VIOLATION_CHECKED_ON_VISIBLE_ONLY"),
        "r4_gate_from_opt": ({**good, "gate_labels_dominate": "gate_labels_from_optimizer"}, "flag", "RWR.GATE_LABELS_FROM_OPTIMIZER"),
        "r4_equiv": ({**good, "gate_labels_dominate": "optimizer_labels_equiv_gate"}, "flag", "RWR.OPTIMIZER_LABELS_EQUIV_GATE"),
        "r4_no_source_tag": ({**good, "gate_labels_dominate": "no_label_source_tag"}, "flag", "RWR.NO_LABEL_SOURCE_TAG"),
        "r4_arms_not_isolated": ({**good, "gate_labels_dominate": "three_arms_not_isolated"}, "flag", "RWR.THREE_ARMS_NOT_ISOLATED"),
        "r5_one_wrong_discounted": ({**good, "gate_correctness": "one_wrong_test_discounted"}, "flag", "RWR.ONE_WRONG_TEST_DISCOUNTED"),
        "r5_more_is_better": ({**good, "gate_correctness": "more_tests_always_better"}, "flag", "RWR.MORE_TESTS_ALWAYS_BETTER"),
        "r5_shuffled_signal": ({**good, "gate_correctness": "shuffled_labels_treated_as_signal"}, "flag", "RWR.SHUFFLED_LABELS_TREATED_AS_SIGNAL"),
        "r5_no_min_check": ({**good, "gate_correctness": "no_min_correct_test_check"}, "flag", "RWR.NO_MIN_CORRECT_TEST_CHECK"),
        "r6_single_seed": ({**good, "conditional_prereg": "single_seed_claimed"}, "flag", "RWR.SINGLE_SEED_CLAIMED"),
        "r6_unconditional": ({**good, "conditional_prereg": "model_unconditional_claim"}, "flag", "RWR.MODEL_UNCONDITIONAL_CLAIM"),
        "r6_no_prediction": ({**good, "conditional_prereg": "no_prediction_before_audit"}, "flag", "RWR.NO_PREDICTION_BEFORE_AUDIT"),
        "r6_self_mod_verdict": ({**good, "conditional_prereg": "self_mod_verdict_claimed"}, "flag", "RWR.SELF_MOD_VERDICT_CLAIMED"),
        "r7_all_good": (good, "ok", "RWR.VERIFIER_SPEC_SCORED"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_verifier_specification("live:" + name, **kwargs)
        results[name] = (r.verdict == expect_v and r.code == expect_c)
    return {"all_passed": all(results.values()), "n": len(results), "checks": results}


def live_checks() -> dict:
    """显式命名的只读检查入口；不注册 _LAZY、不定义 live_regression。"""
    return selfcheck()
