"""环境审计的证据见证纪律探针（EAWG，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-17 自主 Safari 研读借鉴）一手文献：
arXiv:2612.22670v1《RSI-Audit: Measuring Frontier Agents on Auditing RL Environments
for Recursive Self-Improvement》(Shi/Su/Zheng et al., 2026-12-14)；
abs 43029B/SHA ceb9f0a8… + HTML 全文 973213B/SHA 603ea4d4…(含</html>无截断)
+ 正文 98660 chars/SHA 7f24c77d8…。
实验数字(57.5%/45%/15%/5.8%/119 of 2061/$111)按 KB-RSI07 折价，
只借结构诚实语义，不背书产品断言、不声称复现。

核心可借鉴机制（只借结构诚实语义，四个维度）：
- W witness_backed：unfair/false-reject 负面断言必须附一条具体执行见证——
  "Every unfair-test label is backed by a concrete valid solution that satisfies the prompt,
  codebase, and domain conventions yet fails the test"。仅凭断言/评审判断/分数阈值不足以定性，
  与本仓"负面断言覆盖律"(凡称无先说用什么工具查、是否覆盖目标类)同构。
- B bidirectional_validity：判 unfair 须 reference solution 上 pass ∧ 具体有效解上 fail 同时成立——
  "tests that pass under one reference solution yet falsely reject other valid solutions with
  zero reward (false rejections)"。只有单向(reference_fail_only/valid_pass_only/neither)不足以定性。
- N no_vote_shortcut：标签依据须是 code_execution_witness，不得靠 llm_judge_vote/cross_model_vote/
  score_heuristic——"without relying on LLM-judge prompts or cross-model voting"。近亲(RFG/TPD/
  evaluator_independence)已覆盖"不靠单一 judge"主题，此维为 witness 的前置门、明示正交。
- G baseline_relative_gain：报出的 unfair 集合须相对 always-empty baseline(6/40=15%)有真阳性增益——
  "setting the always-empty baseline at 6/40 (15.0%)"、"two falling below the 15.0% baseline"。
  与 RSIC null_loop(Onus 空基线主题)对象不同、正交。

prereg.json SHA 8e0f3c1a… 锁于 2026-12-17 21:59:15 CST（编译前）；
bia.json / 深读见 research_rsiaudit_20261217/。

BIA 去重：全仓 452 探针 Grep 7 类正则 + Explore 15 最贴近探针逐字核验(负面断言覆盖律)。
unfair test/false reject/cross-model vot/environment audit/concrete counterexample/always-empty 全仓 0 命中；
近亲 RFG/BMD/GEP(误拒护栏)、TPD(配对判别)、RSIC(null control)、judge/voting 探针命中主题但对象
不同构，如实降级背景。M1 witness_backed + M2 bidirectional_validity 为 genuine gap → 编译 EAWG。

四维（受控枚举）：
  witness_mode ∈ {concrete_execution_witness, assertion_only, judge_assertion, score_threshold_only}
  validity_mode ∈ {reference_pass_valid_fail, reference_fail_only, valid_pass_only, neither_verified}
  label_basis ∈ {code_execution_witness, llm_judge_vote, cross_model_vote, score_heuristic}
  baseline_comparison ∈ {true_positive_over_empty, matches_empty_baseline, below_empty_baseline, baseline_not_reported}

纪律：纯只读确定性；受控枚举；字面串/整数/None/True 伪装→flag EAWG.INVALID_INPUT；
R0-R4 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag EAWG_AUDIT_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_checks)；只判环境审计负面断言的结构诚实，不证明任何
测试真不公平、不证明任何 agent 真是可靠审计者、实验数字折价不背书产品断言(KB-R07 存在≠有效)；
不判本仓、不进 verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "EAWG_AUDIT_SCORED",
    "invalid": "EAWG.INVALID_INPUT",
}

_WITNESS = frozenset({
    "concrete_execution_witness", "assertion_only", "judge_assertion", "score_threshold_only",
})
_VALIDITY = frozenset({
    "reference_pass_valid_fail", "reference_fail_only", "valid_pass_only", "neither_verified",
})
_BASIS = frozenset({
    "code_execution_witness", "llm_judge_vote", "cross_model_vote", "score_heuristic",
})
_BASELINE = frozenset({
    "true_positive_over_empty", "matches_empty_baseline", "below_empty_baseline", "baseline_not_reported",
})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class AuditWitnessVerdict:
    subject: str
    witness_mode: object
    validity_mode: object
    label_basis: object
    baseline_comparison: object
    verdict: str
    code: str
    msg: str


def _v(subject, wm, vm, lb, bc, verdict, code, msg):
    return AuditWitnessVerdict(str(subject), wm, vm, lb, bc, verdict, code, msg)


def check_environment_audit_witness(
    subject: str,
    *,
    witness_mode: str = "concrete_execution_witness",
    validity_mode: str = "reference_pass_valid_fail",
    label_basis: str = "code_execution_witness",
    baseline_comparison: str = "true_positive_over_empty",
) -> AuditWitnessVerdict:
    """判环境审计负面断言是否结构诚实；R0-R4 短路，不事后加权。"""
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if (not isinstance(subject, str)
            or not isinstance(witness_mode, str) or witness_mode not in _WITNESS
            or not isinstance(validity_mode, str) or validity_mode not in _VALIDITY
            or not isinstance(label_basis, str) or label_basis not in _BASIS
            or not isinstance(baseline_comparison, str) or baseline_comparison not in _BASELINE):
        return _v(subject, "?", "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法(含真 bool 伪装)")

    # R1 witness_backed：须具体执行见证，禁止仅凭断言/评审判断/分数阈值
    if witness_mode != "concrete_execution_witness":
        code = {
            "assertion_only": "EAWG.NO_CONCRETE_WITNESS",
            "judge_assertion": "EAWG.JUDGE_ASSERTION_NOT_WITNESS",
            "score_threshold_only": "EAWG.SCORE_THRESHOLD_NOT_WITNESS",
        }.get(witness_mode, "EAWG.INVALID_INPUT")
        msg = ("R1 unfair/false-reject 负面断言无具体执行见证："
               "须附一条满足 prompt/codebase/领域约定却被该 test 拒的有效解，"
               "不能仅凭断言/评审判断/分数阈值定性")
        return _v(subject, witness_mode, "-", "-", "-", "flag", code, msg)

    # R2 bidirectional_validity：须 reference pass ∧ concrete valid fail 同时成立
    if validity_mode != "reference_pass_valid_fail":
        code = {
            "reference_fail_only": "EAWG.REFERENCE_FAIL_ONLY",
            "valid_pass_only": "EAWG.VALID_PASS_ONLY",
            "neither_verified": "EAWG.NEITHER_VERIFIED",
        }.get(validity_mode, "EAWG.INVALID_INPUT")
        msg = ("R2 双向有效性不成立：判 unfair 须同时 reference solution passes "
               "AND concrete valid solution fails(false rejection)，单向验证不足以定性")
        return _v(subject, witness_mode, validity_mode, "-", "-", "flag", code, msg)

    # R3 no_vote_shortcut：标签依据须 code_execution_witness，不得靠 judge/投票/分数启发式
    if label_basis != "code_execution_witness":
        code = {
            "llm_judge_vote": "EAWG.LLM_JUDGE_VOTE",
            "cross_model_vote": "EAWG.CROSS_MODEL_VOTE",
            "score_heuristic": "EAWG.SCORE_HEURISTIC",
        }.get(label_basis, "EAWG.INVALID_INPUT")
        msg = ("R3 标签依据非代码执行见证：不得靠 LLM-judge/跨模型投票/分数启发式"
               "替代 concrete execution witness")
        return _v(subject, witness_mode, validity_mode, label_basis, "-", "flag", code, msg)

    # R4 baseline_relative_gain：须相对 always-empty baseline 有真阳性增益
    if baseline_comparison != "true_positive_over_empty":
        code = {
            "matches_empty_baseline": "EAWG.MATCHES_EMPTY_BASELINE",
            "below_empty_baseline": "EAWG.BELOW_EMPTY_BASELINE",
            "baseline_not_reported": "EAWG.BASELINE_NOT_REPORTED",
        }.get(baseline_comparison, "EAWG.INVALID_INPUT")
        msg = ("R4 报出的 unfair 集合未相对 always-empty baseline(6/40=15%)给出真阳性增益："
               "不优于空集则审计无价值")
        return _v(subject, witness_mode, validity_mode, label_basis, baseline_comparison,
                  "flag", code, msg)

    # 全维度通过：flag code 不自封 GREEN
    return _v(subject, witness_mode, validity_mode, label_basis, baseline_comparison,
              "ok", _A["ok"], "环境审计负面断言四维结构诚实(见证/双向/依据/空基线)；候选打分，不进 verdict")


def audit(r) -> dict:
    """只读审计输出；供守卫测试核对字段，不改变 verdict。"""
    return {
        "verdict": r.verdict,
        "code": r.code,
        "witness_mode": r.witness_mode,
        "validity_mode": r.validity_mode,
        "label_basis": r.label_basis,
        "baseline_comparison": r.baseline_comparison,
        "six_fields": dict(_SIX),
    }


def live_checks() -> dict:
    """可机读探针状态：返回受控枚举与判定码清单（无 IO/无网络/无副作用）。

    锚点逐字核对由守卫测试读取一手 body.txt 完成（见 test_anchors_all_hit_verbatim），
    本函数仅暴露受控枚举与 flag code 供机读，保持探针零 IO/零副作用。
    """
    return {
        "witness_modes": sorted(_WITNESS),
        "validity_modes": sorted(_VALIDITY),
        "label_bases": sorted(_BASIS),
        "baseline_comparisons": sorted(_BASELINE),
        "flag_codes": sorted({
            "EAWG.NO_CONCRETE_WITNESS", "EAWG.JUDGE_ASSERTION_NOT_WITNESS",
            "EAWG.SCORE_THRESHOLD_NOT_WITNESS", "EAWG.REFERENCE_FAIL_ONLY",
            "EAWG.VALID_PASS_ONLY", "EAWG.NEITHER_VERIFIED", "EAWG.LLM_JUDGE_VOTE",
            "EAWG.CROSS_MODEL_VOTE", "EAWG.SCORE_HEURISTIC", "EAWG.MATCHES_EMPTY_BASELINE",
            "EAWG.BELOW_EMPTY_BASELINE", "EAWG.BASELINE_NOT_REPORTED", _A["invalid"],
        }),
        "ok_code": _A["ok"],
    }


def selfcheck() -> dict:
    """确定性自审：合法分支 + R0-R4 短路 + 类型伪装，全部预期内。"""
    checks = []
    def add(name, got, want):
        checks.append((name, got == want, got, want))

    # 合法全过
    add("ok_default", check_environment_audit_witness("env#1").code, _A["ok"])
    # R0 类型伪装
    add("r0_int", check_environment_audit_witness(123).code, _A["invalid"])
    add("r0_none", check_environment_audit_witness(None).code, _A["invalid"])
    add("r0_true", check_environment_audit_witness(True).code, _A["invalid"])
    add("r0_bool_wm", check_environment_audit_witness("e", witness_mode=True).code, _A["invalid"])
    add("r0_int_vm", check_environment_audit_witness("e", validity_mode=1).code, _A["invalid"])
    add("r0_literal", check_environment_audit_witness("e", label_basis="anything").code, _A["invalid"])
    add("r0_bool_bc", check_environment_audit_witness("e", baseline_comparison=False).code, _A["invalid"])
    # R1 witness
    add("r1_assertion", check_environment_audit_witness("e", witness_mode="assertion_only").code, "EAWG.NO_CONCRETE_WITNESS")
    add("r1_judge", check_environment_audit_witness("e", witness_mode="judge_assertion").code, "EAWG.JUDGE_ASSERTION_NOT_WITNESS")
    add("r1_score", check_environment_audit_witness("e", witness_mode="score_threshold_only").code, "EAWG.SCORE_THRESHOLD_NOT_WITNESS")
    # R2 validity
    add("r2_ref_only", check_environment_audit_witness("e", validity_mode="reference_fail_only").code, "EAWG.REFERENCE_FAIL_ONLY")
    add("r2_valid_only", check_environment_audit_witness("e", validity_mode="valid_pass_only").code, "EAWG.VALID_PASS_ONLY")
    add("r2_neither", check_environment_audit_witness("e", validity_mode="neither_verified").code, "EAWG.NEITHER_VERIFIED")
    # R3 basis
    add("r3_judge", check_environment_audit_witness("e", label_basis="llm_judge_vote").code, "EAWG.LLM_JUDGE_VOTE")
    add("r3_cross", check_environment_audit_witness("e", label_basis="cross_model_vote").code, "EAWG.CROSS_MODEL_VOTE")
    add("r3_score", check_environment_audit_witness("e", label_basis="score_heuristic").code, "EAWG.SCORE_HEURISTIC")
    # R4 baseline
    add("r4_match", check_environment_audit_witness("e", baseline_comparison="matches_empty_baseline").code, "EAWG.MATCHES_EMPTY_BASELINE")
    add("r4_below", check_environment_audit_witness("e", baseline_comparison="below_empty_baseline").code, "EAWG.BELOW_EMPTY_BASELINE")
    add("r4_nr", check_environment_audit_witness("e", baseline_comparison="baseline_not_reported").code, "EAWG.BASELINE_NOT_REPORTED")
    # 短路顺序：R0 > R1 > R2 > R3 > R4
    add("short_r0_over_r1", check_environment_audit_witness("e", witness_mode=True, validity_mode="neither_verified").code, _A["invalid"])
    add("short_r1_over_r2", check_environment_audit_witness("e", witness_mode="assertion_only", validity_mode="neither_verified").code, "EAWG.NO_CONCRETE_WITNESS")
    add("short_r2_over_r3", check_environment_audit_witness("e", validity_mode="neither_verified", label_basis="llm_judge_vote").code, "EAWG.NEITHER_VERIFIED")
    add("short_r3_over_r4", check_environment_audit_witness("e", label_basis="llm_judge_vote", baseline_comparison="below_empty_baseline").code, "EAWG.LLM_JUDGE_VOTE")
    # 六字段恒定
    add("six_ok", audit(check_environment_audit_witness("e"))["six_fields"], _SIX)
    add("six_flag", audit(check_environment_audit_witness("e", witness_mode="assertion_only"))["six_fields"], _SIX)

    passed = sum(1 for _, ok, _, _ in checks if ok)
    return {"total": len(checks), "passed": passed,
            "failed": [n for n, ok, _, _ in checks if not ok]}


if __name__ == "__main__":
    import json
    print(json.dumps({"selfcheck": selfcheck(), "live_checks": live_checks(),
                      "sample": audit(check_environment_audit_witness("env#demo"))},
                     ensure_ascii=False, indent=2))
