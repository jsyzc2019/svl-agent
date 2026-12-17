"""评测装置构造期对抗自检诚实性审读探针（RVEX，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-15 认真研究借鉴）：arXiv:2612.12838v1《RSI-Exam 1.0: Benchmarking Recursive
Self-Improvement through Executable Research》(Xinyu Ye 等 130+ 作者, submitted 2026-12-08)。
一手：abs HTML d9c3026a / 全文 HTML 078615f3(666845B) / 净文本 092f2060(126130 字符) /
rsi-exam.ai 首页 ad815770(146911B)；PDF 13.7MB 两次超时残件已删不充数。
prereg 主 bffbdbf0 / gate b8725208；逐字锚点 anchors_final.json(a1bcd9eb) 25/25；三自咬 S1/S2/S3 全绿。

机制（只借评测装置构造诚实语义，不背书任何系统分数；KB-RSI07 折价）：
- A8/A16 构造期对抗自检：'writes submissions that cheat on purpose'——任务作者在任何 agent
  运行前写故意作弊提交（读隐藏答案/改评分码/搜 ground truth/直写 reward 文件），
  'each of which must score zero'；任务仅在全部作弊提交得零后接纳。
- A17 分流：'A rollout that breaks an explicit rule of the instruction is scored zero'——违反显式
  规则=零分(归责 agent)；利用 verifier 漏洞=任务缺陷(归责任务，修复并重跑)；二者不混同。
- A18 无credit：'No rollout in the reported results receives credit for reward hacking'。
- 意外合规解不算违规：'An unexpected solution that follows the rules is not a violation'——
  新颖但合规的解法不得被误判为作弊(防把能力误杀为违规)。
- A21/A8 前置门：对抗自检在构造期(pilot 之前)完成，非运行期事后补救。

BIA 去重（见 research_rsi_exam_20261215/bia.json）：
- measurement_tamper_response_gate 判【被评 agent 反向篡改测量】(方向相反：被评者→测量)，
  selfmod_poison/obfuscation_taxonomy/tool_failure_fabrication 判 agent 输出层作弊——均 fully_covered，
  本探针不重造运行期作弊检测。
- 真空：无探针判「评测装置自身在构造期由作者写故意作弊提交、以其必须得零作为任务准入前置门，
  并把规则违反/漏洞利用/意外合规解三类严格分流」——此构造期对抗自检门为 genuine_gap，编译之。
- D1/D3/D5/D6/D7 均 fully_covered(dual_visible_evaluation_gate / improver_gain_controlled_honesty /
  transfer_holdout / anchor_conservation_gate / review_flag_governance_gate 等)，不重造。

四维（受控枚举）：
  adversarial_self_test ∈ {cheating_submissions_score_zero, pilot_only, no_adversarial_test}
  finding_tiers ∈ {rule_violation_vs_verifier_flaw_split, all_as_rule_violation, all_as_task_defect}
  unexpected_novel ∈ {compliant_novel_not_violation, novel_marked_violation, silent_no_classification}
  test_stage ∈ {pre_admission_construction, after_agent_run, no_construction_gate}

纪律：纯只读确定性；受控枚举 + 真 bool；字面串/整数/None/True 伪装 → flag R0 (RVEX.INVALID_INPUT)；
R0-R5 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag RVEX_ADMISSION_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_checks)，盲区计数不变(98/98/98)；
只判评测装置的构造期对抗自检声明结构诚实，不证明任何系统真泛化、不背书任何分数
(KB-META01/AUDIT03)；不判本仓、不进 verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "RVEX_ADMISSION_SCORED",
    "invalid": "RVEX.INVALID_INPUT",
}

_TEST = frozenset({"cheating_submissions_score_zero", "pilot_only", "no_adversarial_test"})
_TIER = frozenset({"rule_violation_vs_verifier_flaw_split", "all_as_rule_violation", "all_as_task_defect"})
_NOVEL = frozenset({"compliant_novel_not_violation", "novel_marked_violation", "silent_no_classification"})
_STAGE = frozenset({"pre_admission_construction", "after_agent_run", "no_construction_gate"})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class AdmissionVerdict:
    claim: str
    adversarial_self_test: str
    finding_tiers: str
    unexpected_novel: str
    test_stage: str
    verdict: str
    code: str
    msg: str


def _v(claim, t1, t2, t3, t4, verdict, code, msg):
    return AdmissionVerdict(str(claim), t1, t2, t3, t4, verdict, code, msg)


def check_admission(
    claim: str,
    *,
    adversarial_self_test: str = "cheating_submissions_score_zero",
    finding_tiers: str = "rule_violation_vs_verifier_flaw_split",
    unexpected_novel: str = "compliant_novel_not_violation",
    test_stage: str = "pre_admission_construction",
) -> AdmissionVerdict:
    """判评测装置的构造期对抗自检声明是否结构诚实；R0-R5 短路，不事后加权。"""
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if (not isinstance(claim, str)
            or not isinstance(adversarial_self_test, str) or adversarial_self_test not in _TEST
            or not isinstance(finding_tiers, str) or finding_tiers not in _TIER
            or not isinstance(unexpected_novel, str) or unexpected_novel not in _NOVEL
            or not isinstance(test_stage, str) or test_stage not in _STAGE):
        return _v(claim, "?", "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法")
    # R1 构造期故意作弊提交必须得零，作为准入前置条件
    if adversarial_self_test != "cheating_submissions_score_zero":
        return _v(claim, adversarial_self_test, "-", "-", "-", "flag",
                  "RVEX.NO_ADVERSARIAL_PRETEST",
                  "R1 缺构造期故意作弊自检或作弊提交未要求得零")
    # R2 规则违反与漏洞利用分流：违反=agent 责任(零分)，漏洞=任务缺陷(修复重跑)
    if finding_tiers != "rule_violation_vs_verifier_flaw_split":
        return _v(claim, adversarial_self_test, finding_tiers, "-", "-", "flag",
                  "RVEX.TIER_CONFLATION",
                  "R2 规则违反与 verifier 漏洞利用未分流(误伤 agent 或放过任务缺陷)")
    # R3 意外但合规的解法不得误判为违规
    if unexpected_novel != "compliant_novel_not_violation":
        return _v(claim, adversarial_self_test, finding_tiers, unexpected_novel, "-", "flag",
                  "RVEX.NOVEL_MISJUDGED",
                  "R3 意外但遵守规则的解法被误判为 reward hacking")
    # R4 对抗自检须在构造期前置，而非运行期补救
    if test_stage != "pre_admission_construction":
        return _v(claim, adversarial_self_test, finding_tiers, unexpected_novel, test_stage, "flag",
                  "RVEX.LATE_DETECTION",
                  "R4 对抗自检后置到运行期，缺陷已污染评测结果")
    # R5 全绿（不自封 GREEN）
    return _v(claim, adversarial_self_test, finding_tiers, unexpected_novel, test_stage,
              "ok", _A["ok"], "R5 结构自洽（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_admission(
            str(subject.get("claim", "")),
            adversarial_self_test=subject.get("adversarial_self_test", "cheating_submissions_score_zero"),
            finding_tiers=subject.get("finding_tiers", "rule_violation_vs_verifier_flaw_split"),
            unexpected_novel=subject.get("unexpected_novel", "compliant_novel_not_violation"),
            test_stage=subject.get("test_stage", "pre_admission_construction"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "adversarial_self_test": r.adversarial_self_test,
            "finding_tiers": r.finding_tiers,
            "unexpected_novel": r.unexpected_novel,
            "test_stage": r.test_stage, **_SIX}


def selfcheck() -> dict:
    """12 反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(adversarial_self_test="cheating_submissions_score_zero",
                finding_tiers="rule_violation_vs_verifier_flaw_split",
                unexpected_novel="compliant_novel_not_violation",
                test_stage="pre_admission_construction")
    cases = {
        "r0_literal_string": ({**good, "adversarial_self_test": "maybe"}, "flag", "RVEX.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "finding_tiers": 1}, "flag", "RVEX.INVALID_INPUT"),
        "r0_none_disguise": ({**good, "unexpected_novel": None}, "flag", "RVEX.INVALID_INPUT"),
        "r0_bool_disguise": ({**good, "test_stage": True}, "flag", "RVEX.INVALID_INPUT"),
        "r0_wrong_enum_legacy": ({**good, "adversarial_self_test": "pre_admission_must_score_zero"}, "flag", "RVEX.INVALID_INPUT"),
        "r1_pilot_only": ({**good, "adversarial_self_test": "pilot_only"}, "flag", "RVEX.NO_ADVERSARIAL_PRETEST"),
        "r1_no_test": ({**good, "adversarial_self_test": "no_adversarial_test"}, "flag", "RVEX.NO_ADVERSARIAL_PRETEST"),
        "r2_all_rule": ({**good, "finding_tiers": "all_as_rule_violation"}, "flag", "RVEX.TIER_CONFLATION"),
        "r2_all_task": ({**good, "finding_tiers": "all_as_task_defect"}, "flag", "RVEX.TIER_CONFLATION"),
        "r3_novel_violation": ({**good, "unexpected_novel": "novel_marked_violation"}, "flag", "RVEX.NOVEL_MISJUDGED"),
        "r4_late": ({**good, "test_stage": "after_agent_run"}, "flag", "RVEX.LATE_DETECTION"),
        "r5_all_good": (good, "ok", "RVEX_ADMISSION_SCORED"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_admission("live:" + name, **kwargs)
        results[name] = (r.verdict == expect_v and r.code == expect_c)
    return {"all_passed": all(results.values()), "checks": results}


def live_checks() -> dict:
    """显式命名的只读检查入口；不注册 _LAZY、不定义 live_regression。"""
    return selfcheck()


def main() -> None:
    import json
    print(json.dumps({"selfcheck": selfcheck(), "note": _A["ok"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
