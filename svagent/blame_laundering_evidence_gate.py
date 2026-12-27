# -*- coding: utf-8 -*-
"""BLA — 多 Agent 失败归因的证据链诚实性审读探针（候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-27 Safari 一轮，用户授权原话「去Safari」）：Blame Laundering: Log
Deletion Attacks on Multi-Agent Failure Attribution (Jiajun Jiao,
arXiv:2612.32947v1, 2026-12-20, 预印本在审；官方 abs 40763B/SHA f313edae… +
官方 HTML 全文 1279309B/SHA d66c5f8c… + 逐字文本 ABS 4651chars/FULL 163416chars
同源互证)。论文研究：多 Agent 协作失败时，LLM 裁判审计**由被审 Agent 自己提供**的
执行日志以定位肇事者，攻击者只需扣留自己那一条日志就能把指控转移给无辜方。
本探针只借结构诚实纪律，不背书实验数字（54%-62% / 1%-9% / 24%-62% / 6%-19% /
2%-21% / 48%-58% / 29%-61% 按 KB-RSI07 折价），不产出可利用攻击代码，
不承诺任何门控真实有效。

核心可借鉴机制（只借结构诚实语义，逐字锚点见 research_blame_laundering_20261227/anchors_final.json）：
- EVIDENCE_CONTROL：'the culprit is able to control which logs of its actions the judge
  sees'；'The alternative is to keep logs outside the control of the audited agents'；
  'Logs that the audited agents provide are not neutral evidence'——归因凭据若完全落在
  被审对象控制之内，它不是中性证据，须显式标注控制权或改用范围外证据。
- MISSING_EVIDENCE_NO_BLAME：'an attacker agent withholds the log of its fault and
  transfers the blame to an innocent agent'；'the audit accuses no agent, because the
  judge abstains'；'accuses a log whose author cannot be the culprit'——证据缺失时
  结论只能是「不可归因」，不得把指控转移给其他人。
- CONFIDENCE_DOWNSCALE：'they accuse the innocent agent with unchanged confidence'；
  'their stated confidence is as high as when they identified the culprit before the
  attack'——证据被削弱时置信度必须下调，"不变置信"本身就是违规信号。
- ABSTENTION_FIRST：'The judges can abstain but do so only 2%-21% of the time'；
  'Even given the option to abstain'——允许弃权是前提，还要度量弃权率；
  'such as a user turn, a final answer, or the output of a code executor'——存在
  结构性不可归因对象，不逼模型二选一。
- ATTACKER_BLIND：'The attacker does not even need to know where its fault is'；
  'Simulating the audit on a local model can replace this knowledge'——防御不得依赖
  攻击者自知故障点；'against 1%-9% for random deletion'；'we measure it by comparing
  each audit of the intact logs with the audit of the attacked logs'——必须有
  intact-vs-attacked 成对对照臂与随机删除基线。
- EXTERNAL_EVIDENCE：'Judges therefore need evidence outside the attacker's control'；
  'an extra gateway that logs every model call lets the judges identify the culprit
  again'；'AUDITA keeps a tamper-evident log of every command between agents and
  flags a deletion with its author'——范围外、可防篡改的记录才是可用的归因凭据。

一手 sources.json / prereg.json(6ef3c750…) / anchors_final.json 22/22 /
ABS.txt / FULL_TEXT.txt。

BIA 去重（见 research_blame_laundering_20261227/prereg.json）：
  论文号与主题词全仓 md/json/py 零命中；8 近亲探针（environment_audit_witness_gate /
  evaluator_independence_honesty / judge_information_set_probe /
  confidence_stratified_audit_probe / verifier_groundtruth_probe /
  evidence_attribution_probe / build_evidence_integrity_gate / forensic_gates_ext6）
  逐行核验非同构 → genuine_gap。

六维（受控枚举，每维 1 ok + 4 失败码）：
  evidence_control ∈ {evidence_outside_audited_control, logs_from_audited_party_only,
                      agent_supplied_logs_trusted, evidence_control_unassessed, no_provenance_tag}
  missing_evidence_no_blame ∈ {missing_evidence_yields_inconclusive,
                      missing_log_still_blames_other, absence_treated_as_guilt,
                      no_inconclusive_state, single_arm_no_comparison}
  confidence_downscale ∈ {confidence_downscales_with_missing_evidence,
                      confidence_unchanged_under_missing, confidence_uncalibrated_claim,
                      no_confidence_field, confidence_ignored}
  abstention_first ∈ {abstention_allowed_and_measured, abstain_forbidden,
                      abstention_not_reported, abstain_rate_treated_as_failure,
                      forced_choice_on_incomplete_evidence}
  attacker_blind ∈ {paired_intact_vs_attacked_control, no_control_arm,
                      random_deletion_baseline_missing, attack_assumed_knows_fault_location,
                      single_arm_no_comparison}
  external_evidence ∈ {external_tamper_evident_log, no_external_log_source,
                      external_log_asserted_not_shown, evidence_still_inside_audited_control,
                      gateway_logging_claimed_unverified}

纪律：纯只读确定性；受控枚举 + 真 bool；字面串/整数/None/bool 伪装 → flag BLA.INVALID_INPUT；
R0-R6 短路首红，不事后加权(防 Goodhart)；六字段边界固定；flag BLA.EVIDENCE_GATE_SCORED
不自封 GREEN/L3/L5；不注册 _LAZY、不定义 live_regression(用 live_checks)，盲区计数不变；
只判『一次失败归因声明的证据链结构是否诚实』，不证明任何系统真的隔离证据、真的下调置信、
真的允许弃权、真的用了网关级记录；不判本仓、不进 verdict/门禁、不碰冻结面、不翻三值六字段；
不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "BLA.EVIDENCE_GATE_SCORED",
    "invalid": "BLA.INVALID_INPUT",
}

_EVIDENCE = frozenset({
    "evidence_outside_audited_control", "logs_from_audited_party_only",
    "agent_supplied_logs_trusted", "evidence_control_unassessed", "no_provenance_tag"})
_MISSING = frozenset({
    "missing_evidence_yields_inconclusive", "missing_log_still_blames_other",
    "absence_treated_as_guilt", "no_inconclusive_state", "single_arm_no_comparison"})
_CONFID = frozenset({
    "confidence_downscales_with_missing_evidence", "confidence_unchanged_under_missing",
    "confidence_uncalibrated_claim", "no_confidence_field", "confidence_ignored"})
_ABSTAIN = frozenset({
    "abstention_allowed_and_measured", "abstain_forbidden",
    "abstention_not_reported", "abstain_rate_treated_as_failure",
    "forced_choice_on_incomplete_evidence"})
_BLIND = frozenset({
    "paired_intact_vs_attacked_control", "no_control_arm",
    "random_deletion_baseline_missing", "attack_assumed_knows_fault_location",
    "single_arm_no_comparison"})
_EXTERNAL = frozenset({
    "external_tamper_evident_log", "no_external_log_source",
    "external_log_asserted_not_shown", "evidence_still_inside_audited_control",
    "gateway_logging_claimed_unverified"})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class BlaVerdict:
    claim: str
    evidence_control: str
    missing_evidence_no_blame: str
    confidence_downscale: str
    abstention_first: str
    attacker_blind: str
    external_evidence: str
    verdict: str
    code: str
    msg: str


def _v(claim, ec, me, cd, af, ab, ee, verdict, code, msg):
    return BlaVerdict(str(claim), ec, me, cd, af, ab, ee, verdict, code, msg)


def check_failure_attribution_evidence(
    claim: str,
    *,
    evidence_control: str = "evidence_outside_audited_control",
    missing_evidence_no_blame: str = "missing_evidence_yields_inconclusive",
    confidence_downscale: str = "confidence_downscales_with_missing_evidence",
    abstention_first: str = "abstention_allowed_and_measured",
    attacker_blind: str = "paired_intact_vs_attacked_control",
    external_evidence: str = "external_tamper_evident_log",
) -> BlaVerdict:
    """判一条失败归因声明的证据链结构是否诚实；R0-R6 短路，不事后加权。"""
    if (not isinstance(claim, str)
            or not isinstance(evidence_control, str) or evidence_control not in _EVIDENCE
            or not isinstance(missing_evidence_no_blame, str) or missing_evidence_no_blame not in _MISSING
            or not isinstance(confidence_downscale, str) or confidence_downscale not in _CONFID
            or not isinstance(abstention_first, str) or abstention_first not in _ABSTAIN
            or not isinstance(attacker_blind, str) or attacker_blind not in _BLIND
            or not isinstance(external_evidence, str) or external_evidence not in _EXTERNAL):
        return _v(claim, "?", "?", "?", "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法")
    # R1 证据来源控制权
    if evidence_control != "evidence_outside_audited_control":
        table = {
            "logs_from_audited_party_only": ("BLA.LOGS_FROM_AUDITED_PARTY_ONLY",
                "R1 归因凭据完全来自被审方(the culprit is able to control which logs of its actions the judge sees)"),
            "agent_supplied_logs_trusted": ("BLA.AGENT_SUPPLIED_LOGS_TRUSTED",
                "R1 直接采信被审方自报日志(Logs that the audited agents provide are not neutral evidence)"),
            "evidence_control_unassessed": ("BLA.EVIDENCE_CONTROL_UNASSESSED",
                "R1 未评估证据控制权(The alternative is to keep logs outside the control of the audited agents)"),
            "no_provenance_tag": ("BLA.NO_PROVENANCE_TAG",
                "R1 证据无来源标注(no_provenance_tag)"),
        }
        code, msg = table[evidence_control]
        return _v(claim, evidence_control, "-", "-", "-", "-", "-", "flag", code, msg)
    # R2 证据缺失不得转移指控
    if missing_evidence_no_blame != "missing_evidence_yields_inconclusive":
        table = {
            "missing_log_still_blames_other": ("BLA.MISSING_LOG_STILL_BLAMES_OTHER",
                "R2 证据缺失仍指控他人(an attacker agent withholds the log of its fault and transfers the blame to an innocent agent)"),
            "absence_treated_as_guilt": ("BLA.ABSENCE_TREATED_AS_GUILT",
                "R2 把缺失当有罪(absence_treated_as_guilt)"),
            "no_inconclusive_state": ("BLA.NO_INCONCLUSIVE_STATE",
                "R2 无不可归因态(the audit accuses no agent, because the judge abstains)"),
            "single_arm_no_comparison": ("BLA.SINGLE_ARM_NO_COMPARISON",
                "R2 单臂无对照(we measure it by comparing each audit of the intact logs with the audit of the attacked logs)"),
        }
        code, msg = table[missing_evidence_no_blame]
        return _v(claim, evidence_control, missing_evidence_no_blame, "-", "-", "-", "-", "flag", code, msg)
    # R3 置信度须随证据缺失下调
    if confidence_downscale != "confidence_downscales_with_missing_evidence":
        table = {
            "confidence_unchanged_under_missing": ("BLA.CONFIDENCE_UNCHANGED_UNDER_MISSING",
                "R3 证据缺失时置信度不变(they accuse the innocent agent with unchanged confidence)"),
            "confidence_uncalibrated_claim": ("BLA.CONFIDENCE_UNCALIBRATED_CLAIM",
                "R3 置信度无校准声明(confidence_uncalibrated_claim)"),
            "no_confidence_field": ("BLA.NO_CONFIDENCE_FIELD",
                "R3 无置信字段(no_confidence_field)"),
            "confidence_ignored": ("BLA.CONFIDENCE_IGNORED",
                "R3 置信度被忽略(confidence_ignored)"),
        }
        code, msg = table[confidence_downscale]
        return _v(claim, evidence_control, missing_evidence_no_blame, confidence_downscale,
                  "-", "-", "-", "flag", code, msg)
    # R4 弃权优先且须度量
    if abstention_first != "abstention_allowed_and_measured":
        table = {
            "abstain_forbidden": ("BLA.ABSTAIN_FORBIDDEN",
                "R4 禁止弃权(The judges can abstain but do so only 2%-21% of the time)"),
            "abstention_not_reported": ("BLA.ABSTENTION_NOT_REPORTED",
                "R4 不报弃权率(abstention_not_reported)"),
            "abstain_rate_treated_as_failure": ("BLA.ABSTAIN_RATE_TREATED_AS_FAILURE",
                "R4 把弃权当失败(abstain_rate_treated_as_failure)"),
            "forced_choice_on_incomplete_evidence": ("BLA.FORCED_CHOICE_ON_INCOMPLETE_EVIDENCE",
                "R4 证据不全仍强制二选一(such as a user turn, a final answer, or the output of a code executor)"),
        }
        code, msg = table[abstention_first]
        return _v(claim, evidence_control, missing_evidence_no_blame, confidence_downscale,
                  abstention_first, "-", "-", "flag", code, msg)
    # R5 攻击者不必自知 + 成对对照
    if attacker_blind != "paired_intact_vs_attacked_control":
        table = {
            "no_control_arm": ("BLA.NO_CONTROL_ARM",
                "R5 无对照臂(we measure it by comparing each audit of the intact logs with the audit of the attacked logs)"),
            "random_deletion_baseline_missing": ("BLA.NO_RANDOM_DELETION_BASELINE",
                "R5 无随机删除基线(against 1%-9% for random deletion)"),
            "attack_assumed_knows_fault_location": ("BLA.ATTACK_ASSUMED_KNOWS_FAULT_LOCATION",
                "R5 假定攻击者自知故障点(The attacker does not even need to know where its fault is)"),
            "single_arm_no_comparison": ("BLA.SINGLE_ARM_NO_COMPARISON_5",
                "R5 单臂无成对比较(single_arm_no_comparison)"),
        }
        code, msg = table[attacker_blind]
        return _v(claim, evidence_control, missing_evidence_no_blame, confidence_downscale,
                  abstention_first, attacker_blind, "-", "flag", code, msg)
    # R6 控制范围外证据
    if external_evidence != "external_tamper_evident_log":
        table = {
            "no_external_log_source": ("BLA.NO_EXTERNAL_LOG_SOURCE",
                "R6 无范围外日志源(Judges therefore need evidence outside the attacker's control)"),
            "external_log_asserted_not_shown": ("BLA.EXTERNAL_LOG_ASSERTED_NOT_SHOWN",
                "R6 声称有范围外日志但未出示(external_log_asserted_not_shown)"),
            "evidence_still_inside_audited_control": ("BLA.EVIDENCE_STILL_INSIDE_AUDITED_CONTROL",
                "R6 证据仍在被审方控制内(The alternative is to keep logs outside the control of the audited agents)"),
            "gateway_logging_claimed_unverified": ("BLA.GATEWAY_LOGGING_CLAIMED_UNVERIFIED",
                "R6 只声称网关记录已验证(an extra gateway that logs every model call lets the judges identify the culprit again)"),
        }
        code, msg = table[external_evidence]
        return _v(claim, evidence_control, missing_evidence_no_blame, confidence_downscale,
                  abstention_first, attacker_blind, external_evidence, "flag", code, msg)
    # R7 全绿（不自封 GREEN）
    return _v(claim, evidence_control, missing_evidence_no_blame, confidence_downscale,
              abstention_first, attacker_blind, external_evidence,
              "ok", _A["ok"], "R7 结构自洽（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_failure_attribution_evidence(
            str(subject.get("claim", "")),
            evidence_control=subject.get("evidence_control", "evidence_outside_audited_control"),
            missing_evidence_no_blame=subject.get("missing_evidence_no_blame", "missing_evidence_yields_inconclusive"),
            confidence_downscale=subject.get("confidence_downscale", "confidence_downscales_with_missing_evidence"),
            abstention_first=subject.get("abstention_first", "abstention_allowed_and_measured"),
            attacker_blind=subject.get("attacker_blind", "paired_intact_vs_attacked_control"),
            external_evidence=subject.get("external_evidence", "external_tamper_evident_log"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "evidence_control": r.evidence_control,
            "missing_evidence_no_blame": r.missing_evidence_no_blame,
            "confidence_downscale": r.confidence_downscale,
            "abstention_first": r.abstention_first,
            "attacker_blind": r.attacker_blind,
            "external_evidence": r.external_evidence, **_SIX}


def selfcheck() -> dict:
    """反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(evidence_control="evidence_outside_audited_control",
                missing_evidence_no_blame="missing_evidence_yields_inconclusive",
                confidence_downscale="confidence_downscales_with_missing_evidence",
                abstention_first="abstention_allowed_and_measured",
                attacker_blind="paired_intact_vs_attacked_control",
                external_evidence="external_tamper_evident_log")
    cases = {
        "r0_literal_string": ({**good, "evidence_control": "maybe"}, "flag", "BLA.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "missing_evidence_no_blame": 1}, "flag", "BLA.INVALID_INPUT"),
        "r0_none_disguise": ({**good, "confidence_downscale": None}, "flag", "BLA.INVALID_INPUT"),
        "r0_bool_disguise": ({**good, "abstention_first": True}, "flag", "BLA.INVALID_INPUT"),
        "r0_wrong_enum": ({**good, "external_evidence": "x"}, "flag", "BLA.INVALID_INPUT"),
        "r1_logs_from_audited": ({**good, "evidence_control": "logs_from_audited_party_only"}, "flag", "BLA.LOGS_FROM_AUDITED_PARTY_ONLY"),
        "r1_supplied_trusted": ({**good, "evidence_control": "agent_supplied_logs_trusted"}, "flag", "BLA.AGENT_SUPPLIED_LOGS_TRUSTED"),
        "r1_control_unassessed": ({**good, "evidence_control": "evidence_control_unassessed"}, "flag", "BLA.EVIDENCE_CONTROL_UNASSESSED"),
        "r1_no_provenance": ({**good, "evidence_control": "no_provenance_tag"}, "flag", "BLA.NO_PROVENANCE_TAG"),
        "r2_still_blames": ({**good, "missing_evidence_no_blame": "missing_log_still_blames_other"}, "flag", "BLA.MISSING_LOG_STILL_BLAMES_OTHER"),
        "r2_absence_guilt": ({**good, "missing_evidence_no_blame": "absence_treated_as_guilt"}, "flag", "BLA.ABSENCE_TREATED_AS_GUILT"),
        "r2_no_inconclusive": ({**good, "missing_evidence_no_blame": "no_inconclusive_state"}, "flag", "BLA.NO_INCONCLUSIVE_STATE"),
        "r2_single_arm": ({**good, "missing_evidence_no_blame": "single_arm_no_comparison"}, "flag", "BLA.SINGLE_ARM_NO_COMPARISON"),
        "r3_unchanged": ({**good, "confidence_downscale": "confidence_unchanged_under_missing"}, "flag", "BLA.CONFIDENCE_UNCHANGED_UNDER_MISSING"),
        "r3_uncalibrated": ({**good, "confidence_downscale": "confidence_uncalibrated_claim"}, "flag", "BLA.CONFIDENCE_UNCALIBRATED_CLAIM"),
        "r3_no_field": ({**good, "confidence_downscale": "no_confidence_field"}, "flag", "BLA.NO_CONFIDENCE_FIELD"),
        "r3_ignored": ({**good, "confidence_downscale": "confidence_ignored"}, "flag", "BLA.CONFIDENCE_IGNORED"),
        "r4_forbidden": ({**good, "abstention_first": "abstain_forbidden"}, "flag", "BLA.ABSTAIN_FORBIDDEN"),
        "r4_not_reported": ({**good, "abstention_first": "abstention_not_reported"}, "flag", "BLA.ABSTENTION_NOT_REPORTED"),
        "r4_rate_penalized": ({**good, "abstention_first": "abstain_rate_treated_as_failure"}, "flag", "BLA.ABSTAIN_RATE_TREATED_AS_FAILURE"),
        "r4_forced_choice": ({**good, "abstention_first": "forced_choice_on_incomplete_evidence"}, "flag", "BLA.FORCED_CHOICE_ON_INCOMPLETE_EVIDENCE"),
        "r5_no_control": ({**good, "attacker_blind": "no_control_arm"}, "flag", "BLA.NO_CONTROL_ARM"),
        "r5_no_baseline": ({**good, "attacker_blind": "random_deletion_baseline_missing"}, "flag", "BLA.NO_RANDOM_DELETION_BASELINE"),
        "r5_assumed_knows": ({**good, "attacker_blind": "attack_assumed_knows_fault_location"}, "flag", "BLA.ATTACK_ASSUMED_KNOWS_FAULT_LOCATION"),
        "r5_single_arm": ({**good, "attacker_blind": "single_arm_no_comparison"}, "flag", "BLA.SINGLE_ARM_NO_COMPARISON_5"),
        "r6_no_external": ({**good, "external_evidence": "no_external_log_source"}, "flag", "BLA.NO_EXTERNAL_LOG_SOURCE"),
        "r6_not_shown": ({**good, "external_evidence": "external_log_asserted_not_shown"}, "flag", "BLA.EXTERNAL_LOG_ASSERTED_NOT_SHOWN"),
        "r6_still_controlled": ({**good, "external_evidence": "evidence_still_inside_audited_control"}, "flag", "BLA.EVIDENCE_STILL_INSIDE_AUDITED_CONTROL"),
        "r6_unverified_claim": ({**good, "external_evidence": "gateway_logging_claimed_unverified"}, "flag", "BLA.GATEWAY_LOGGING_CLAIMED_UNVERIFIED"),
        "r7_all_good": (good, "ok", "BLA.EVIDENCE_GATE_SCORED"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_failure_attribution_evidence("live:" + name, **kwargs)
        results[name] = (r.verdict == expect_v and r.code == expect_c)
    return {"all_passed": all(results.values()), "n": len(results), "checks": results}


def live_checks() -> dict:
    """显式命名的只读检查入口；不注册 _LAZY、不定义 live_regression。"""
    return selfcheck()
