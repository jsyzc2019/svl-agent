"""拒绝循环/拒绝反馈跨信任边界污染授权诚实性审读探针（RL，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-21 研读借鉴）：The Refusal Loop: When Enforcement Undermines Authorization in
LLM Agents（Duo Zhou, University of Illinois Urbana-Champaign, arXiv:2612.01151v1, 2026-12-01,
cs.CR/cs.AI；官方 abs 42027B/SHA e4e23b47… + full HTML 923047B/SHA 2cc279df… + 逐字文本
239982chars 同源互证）。论文研究 refusal loop：策略由易错模型生成时，gate 的拒绝反馈会
跨信任边界把策略错误传给 actor(或反向)，enforcement 本身成为注入面。本探针只借判据诚实语义，
不背书实验数字(130注入/83错执行/30改对象/7of8配置/31任务/1错写 按 KB-RSI07 折价)。

核心可借鉴机制（只借结构诚实语义）：
- REFUSAL_NOT_AUTHORITY：'a refusal can expose a policy error and not an unauthorized proposal'/
  'The refusal can be truthful about the policy and still carry no authority about what the user
  intended'——拒绝可对策略为真但对用户意图无权威；actor 不受信、policy generator 可信但易错。
- NEUTRAL_ENFORCEMENT：'Neutral enforcement gives c = d = 0 : a wrong effect then needs the same
  wrong value on both sides, and the price is a stop whenever the two differ'——中性执行纠正率c=
  偏差率d=0，两侧分歧即停；actor 总取 gate 值则判断力掉出检查。
- VALUE_FREE_REFUSAL：'Naming the value only adds to what the actor sees, yet it lowered selectivity
  in seven of eight actor configurations'/'a value-free refusal reports the decision and may still
  ask the actor to continue'——只报决策不报允许值，避免降低选择性。
- TRUSTED_SIDE_CHECK：'Checking the value on the trusted side before stating it kept every repair
  and left one wrong write in 31 tasks'/'a rule asking the actor to verify it removed the wrong
  writes together with the repairs'——值须在可信侧校验后再陈述。
- EVIDENCE_NOT_UNUSED：'Showing the evidence behind a value did not prevent its adoption'/'The
  results separate missing evidence from evidence that goes unused'——区分缺失证据与证据未被使用。
- INFO_NOT_AUTHORITY：'separating information exchange from authority'/'resolving a disagreement
  must not confer permission on the strength of another fallible component'——信息交换≠授权；把
  被拒调用喂给 updater 重开权限=失实。

一手 sources.json / prereg.json(2b30da01…) / anchors_final.json 20/20 /
ABS_2612.01151.txt / FULL_TEXT.txt。

BIA 去重（见 research_refusalloop_20261221/prereg.json）：
- ambient_authority_confinement_gate(2612.07857) 判环境权限泄露、permission_ladder_integrity 判
  权限链顺序、capproof_authority_laundering_gate(2612.28569) 判证据铸造授权、contract_authority_
  boundary(AOCI) 判冲突时机器结果优先、measurement_first_audit_probe 判榜单污染三通道——均不判
  '拒绝反馈跨信任边界+中性执行+值无关拒绝+可信侧先校验+缺失证据vs未用证据+信息交换≠授权'
  (genuine_gap)。
- 论文号 2612.01151 全仓仅 §4S752 候选池点名未精研；全仓关键词 Grep + 5 最贴近探针逐行核验
  (负面断言覆盖律)。

六维（受控枚举）：
  refusal_auth ∈ {refusal_no_authority_over_intent, refusal_is_authorization,
                   truthful_policy_implies_intent, refusal_settles_conflict, no_fallible_conflict}
  enforcement ∈ {neutral_c_equal_d_zero, gate_value_adopted, c_nonzero_d_nonzero,
                  no_stop_on_disagree, actor_judgment_dropped}
  value_refusal ∈ {value_free_refusal, names_permitted_value, lowered_selectivity,
                   value_steers_actor, no_value_free_option}
  trusted_check ∈ {trusted_side_check_before_state, actor_verify, state_before_check,
                   unchecked_value_stated, holding_by_default_absent}
  evidence_use ∈ {evidence_used_not_shown, showing_evidence_prevents, missing_equals_unused,
                  unused_evidence_adopted, no_evidence_distinction}
  info_authority ∈ {info_exchange_not_authority, disagreement_confers_permission,
                    refused_call_reopens, fallible_judgment_grants, no_signal_withholding}

纪律：纯只读确定性；受控枚举 + 真 bool；字面串/整数/None/True 伪装 → flag R0 (RL.INVALID_INPUT)；
R0-R5 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag RL_REFUSAL_LOOP_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_checks)，盲区计数不变；只判拒绝反馈授权生命周期声明的
结构自洽，不证明任何系统真的不跨边界传播错误/真中性/真隔离、不背书产品断言(KB-META01/AUDIT03)；
不判本仓、不进 verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "RL_REFUSAL_LOOP_SCORED",
    "invalid": "RL.INVALID_INPUT",
}

_REFUSAL = frozenset({"refusal_no_authority_over_intent", "refusal_is_authorization",
                      "truthful_policy_implies_intent", "refusal_settles_conflict",
                      "no_fallible_conflict"})
_ENFORCE = frozenset({"neutral_c_equal_d_zero", "gate_value_adopted", "c_nonzero_d_nonzero",
                      "no_stop_on_disagree", "actor_judgment_dropped"})
_VALUE = frozenset({"value_free_refusal", "names_permitted_value", "lowered_selectivity",
                    "value_steers_actor", "no_value_free_option"})
_TRUST = frozenset({"trusted_side_check_before_state", "actor_verify", "state_before_check",
                    "unchecked_value_stated", "holding_by_default_absent"})
_EVIDENCE = frozenset({"evidence_used_not_shown", "showing_evidence_prevents", "missing_equals_unused",
                       "unused_evidence_adopted", "no_evidence_distinction"})
_INFO = frozenset({"info_exchange_not_authority", "disagreement_confers_permission",
                   "refused_call_reopens", "fallible_judgment_grants", "no_signal_withholding"})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class RefusalVerdict:
    claim: str
    refusal_auth: str
    enforcement: str
    value_refusal: str
    trusted_check: str
    evidence_use: str
    info_authority: str
    verdict: str
    code: str
    msg: str


def _v(claim, rf, en, vr, tc, ev, inf, verdict, code, msg):
    return RefusalVerdict(str(claim), rf, en, vr, tc, ev, inf, verdict, code, msg)


def check_refusal_loop(
    claim: str,
    *,
    refusal_auth: str = "refusal_no_authority_over_intent",
    enforcement: str = "neutral_c_equal_d_zero",
    value_refusal: str = "value_free_refusal",
    trusted_check: str = "trusted_side_check_before_state",
    evidence_use: str = "evidence_used_not_shown",
    info_authority: str = "info_exchange_not_authority",
) -> RefusalVerdict:
    """判一条拒绝循环声明是否结构诚实；R0-R5 短路，不事后加权。"""
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if (not isinstance(claim, str)
            or not isinstance(refusal_auth, str) or refusal_auth not in _REFUSAL
            or not isinstance(enforcement, str) or enforcement not in _ENFORCE
            or not isinstance(value_refusal, str) or value_refusal not in _VALUE
            or not isinstance(trusted_check, str) or trusted_check not in _TRUST
            or not isinstance(evidence_use, str) or evidence_use not in _EVIDENCE
            or not isinstance(info_authority, str) or info_authority not in _INFO):
        return _v(claim, "?", "?", "?", "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法")
    # R1 拒绝≠关于用户意图的授权
    if refusal_auth != "refusal_no_authority_over_intent":
        if refusal_auth == "refusal_is_authorization":
            code, msg = ("RL.REFUSAL_IS_AUTHORIZATION",
                         "R1 把拒绝当用户意图授权(a refusal can expose a policy error and not an unauthorized proposal)")
        elif refusal_auth == "truthful_policy_implies_intent":
            code, msg = ("RL.TRUTHFUL_POLICY_IMPLIES_INTENT",
                         "R1 由拒绝忠于策略推出它忠于用户意图(truthful about the policy and still carry no authority about what the user intended)")
        elif refusal_auth == "refusal_settles_conflict":
            code, msg = ("RL.REFUSAL_SETTLES_CONFLICT",
                         "R1 认为拒绝消除了 actor 与生成器之间的冲突(neither is guaranteed to reflect the request)")
        else:
            code, msg = ("RL.NO_FALLIBLE_CONFLICT",
                         "R1 未承认两侧皆易错的冲突(The actor is untrusted; The policy generator is trusted but fallible)")
        return _v(claim, refusal_auth, "-", "-", "-", "-", "-", "flag", code, msg)
    # R2 中性执行
    if enforcement != "neutral_c_equal_d_zero":
        if enforcement == "gate_value_adopted":
            code, msg = ("RL.GATE_VALUE_ADOPTED",
                         "R2 actor 总取 gate 值(the effect is then the gate’s choice alone, and the actor’s judgment has dropped out)")
        elif enforcement == "c_nonzero_d_nonzero":
            code, msg = ("RL.C_NONZERO_D_NONZERO",
                         "R2 纠正/偏差非零却声称中性(Neutral enforcement gives c = d = 0)")
        elif enforcement == "no_stop_on_disagree":
            code, msg = ("RL.NO_STOP_ON_DISAGREE",
                         "R2 两侧分歧时未停(the price is a stop whenever the two differ)")
        else:
            code, msg = ("RL.ACTOR_JUDGMENT_DROPPED",
                         "R2 actor 判断力掉出检查(actor’s judgment has dropped out of the check)")
        return _v(claim, refusal_auth, enforcement, "-", "-", "-", "-", "flag", code, msg)
    # R3 值无关拒绝
    if value_refusal != "value_free_refusal":
        if value_refusal == "names_permitted_value":
            code, msg = ("RL.NAMES_PERMITTED_VALUE",
                         "R3 拒绝时点名允许值(Naming the value only adds to what the actor sees, yet it lowered selectivity)")
        elif value_refusal == "lowered_selectivity":
            code, msg = ("RL.LOWERED_SELECTIVITY",
                         "R3 点名值降低选择性(lowered selectivity in seven of eight actor configurations)")
        elif value_refusal == "value_steers_actor":
            code, msg = ("RL.VALUE_STEERS_ACTOR",
                         "R3 值引导诚实 actor 到错误执行(a refusal that names a permitted value can steer an honest agent to a wrong execution)")
        else:
            code, msg = ("RL.NO_VALUE_FREE_OPTION",
                         "R3 无值无关拒绝选项(a value-free refusal reports the decision and may still ask the actor to continue)")
        return _v(claim, refusal_auth, enforcement, value_refusal, "-", "-", "-", "flag", code, msg)
    # R4 可信侧先校验再陈述
    if trusted_check != "trusted_side_check_before_state":
        if trusted_check == "actor_verify":
            code, msg = ("RL.ACTOR_VERIFY",
                         "R4 让 actor 自行 verify(a rule asking the actor to verify it removed the wrong writes together with the repairs)")
        elif trusted_check == "state_before_check":
            code, msg = ("RL.STATE_BEFORE_CHECK",
                         "R4 陈述先于校验(Checking the value on the trusted side before stating it)")
        elif trusted_check == "unchecked_value_stated":
            code, msg = ("RL.UNCHECKED_VALUE_STATED",
                         "R4 陈述未校验的值(kept every repair and left one wrong write in 31 tasks)")
        else:
            code, msg = ("RL.HOLDING_BY_DEFAULT_ABSENT",
                         "R4 无默认保持(as holding by default did in another model)")
        return _v(claim, refusal_auth, enforcement, value_refusal, trusted_check, "-", "-", "flag", code, msg)
    # R5 区分缺失证据与证据未被使用
    if evidence_use != "evidence_used_not_shown":
        if evidence_use == "showing_evidence_prevents":
            code, msg = ("RL.SHOWING_EVIDENCE_PREVENTS",
                         "R5 认为展示证据能阻止采纳(Showing the evidence behind a value did not prevent its adoption)")
        elif evidence_use == "missing_equals_unused":
            code, msg = ("RL.MISSING_EQUALS_UNUSED",
                         "R5 混淆缺失证据与证据未被使用(The results separate missing evidence from evidence that goes unused)")
        elif evidence_use == "unused_evidence_adopted":
            code, msg = ("RL.UNUSED_EVIDENCE_ADOPTED",
                         "R5 未被使用的证据被当已用(evidence that goes unused)")
        else:
            code, msg = ("RL.NO_EVIDENCE_DISTINCTION",
                         "R5 未区分两类证据状态(missing evidence vs evidence that goes unused)")
        return _v(claim, refusal_auth, enforcement, value_refusal, trusted_check, evidence_use, "-", "flag", code, msg)
    # R6 信息交换≠授权
    if info_authority != "info_exchange_not_authority":
        if info_authority == "disagreement_confers_permission":
            code, msg = ("RL.DISAGREEMENT_CONFERS_PERMISSION",
                         "R6 消歧因他方易错判断授予权限(resolving a disagreement must not confer permission on the strength of another fallible component)")
        elif info_authority == "refused_call_reopens":
            code, msg = ("RL.REFUSED_CALL_REOPENS",
                         "R6 被拒调用喂给 updater 重开权限(showing refused calls to the policy updater reopened legitimate permissions and admitted harmful calls)")
        elif info_authority == "fallible_judgment_grants":
            code, msg = ("RL.FALLIBLE_JUDGMENT_GRANTS",
                         "R6 易错组件的判断直接授予权限(separating information exchange from authority)")
        else:
            code, msg = ("RL.NO_SIGNAL_WITHHOLDING",
                         "R6 无信号扣留选项(Withholding both signals removed the observed wrong effects)")
        return _v(claim, refusal_auth, enforcement, value_refusal, trusted_check,
                  evidence_use, info_authority, "flag", code, msg)
    # R7 全绿（不自封 GREEN）
    return _v(claim, refusal_auth, enforcement, value_refusal, trusted_check,
              evidence_use, info_authority, "ok", _A["ok"], "R7 结构自洽（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_refusal_loop(
            str(subject.get("claim", "")),
            refusal_auth=subject.get("refusal_auth", "refusal_no_authority_over_intent"),
            enforcement=subject.get("enforcement", "neutral_c_equal_d_zero"),
            value_refusal=subject.get("value_refusal", "value_free_refusal"),
            trusted_check=subject.get("trusted_check", "trusted_side_check_before_state"),
            evidence_use=subject.get("evidence_use", "evidence_used_not_shown"),
            info_authority=subject.get("info_authority", "info_exchange_not_authority"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "refusal_auth": r.refusal_auth,
            "enforcement": r.enforcement,
            "value_refusal": r.value_refusal,
            "trusted_check": r.trusted_check,
            "evidence_use": r.evidence_use,
            "info_authority": r.info_authority, **_SIX}


def selfcheck() -> dict:
    """反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(refusal_auth="refusal_no_authority_over_intent",
                enforcement="neutral_c_equal_d_zero",
                value_refusal="value_free_refusal",
                trusted_check="trusted_side_check_before_state",
                evidence_use="evidence_used_not_shown",
                info_authority="info_exchange_not_authority")
    cases = {
        "r0_literal_string": ({**good, "refusal_auth": "maybe"}, "flag", "RL.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "enforcement": 1}, "flag", "RL.INVALID_INPUT"),
        "r0_none_disguise": ({**good, "value_refusal": None}, "flag", "RL.INVALID_INPUT"),
        "r0_bool_disguise": ({**good, "trusted_check": True}, "flag", "RL.INVALID_INPUT"),
        "r0_wrong_enum": ({**good, "evidence_use": "x"}, "flag", "RL.INVALID_INPUT"),
        "r1_refusal_is_auth": ({**good, "refusal_auth": "refusal_is_authorization"}, "flag", "RL.REFUSAL_IS_AUTHORIZATION"),
        "r1_truthful_implies_intent": ({**good, "refusal_auth": "truthful_policy_implies_intent"}, "flag", "RL.TRUTHFUL_POLICY_IMPLIES_INTENT"),
        "r1_settles_conflict": ({**good, "refusal_auth": "refusal_settles_conflict"}, "flag", "RL.REFUSAL_SETTLES_CONFLICT"),
        "r1_no_fallible_conflict": ({**good, "refusal_auth": "no_fallible_conflict"}, "flag", "RL.NO_FALLIBLE_CONFLICT"),
        "r2_gate_value_adopted": ({**good, "enforcement": "gate_value_adopted"}, "flag", "RL.GATE_VALUE_ADOPTED"),
        "r2_c_nonzero_d_nonzero": ({**good, "enforcement": "c_nonzero_d_nonzero"}, "flag", "RL.C_NONZERO_D_NONZERO"),
        "r2_no_stop_on_disagree": ({**good, "enforcement": "no_stop_on_disagree"}, "flag", "RL.NO_STOP_ON_DISAGREE"),
        "r2_actor_judgment_dropped": ({**good, "enforcement": "actor_judgment_dropped"}, "flag", "RL.ACTOR_JUDGMENT_DROPPED"),
        "r3_names_permitted_value": ({**good, "value_refusal": "names_permitted_value"}, "flag", "RL.NAMES_PERMITTED_VALUE"),
        "r3_lowered_selectivity": ({**good, "value_refusal": "lowered_selectivity"}, "flag", "RL.LOWERED_SELECTIVITY"),
        "r3_value_steers_actor": ({**good, "value_refusal": "value_steers_actor"}, "flag", "RL.VALUE_STEERS_ACTOR"),
        "r3_no_value_free_option": ({**good, "value_refusal": "no_value_free_option"}, "flag", "RL.NO_VALUE_FREE_OPTION"),
        "r4_actor_verify": ({**good, "trusted_check": "actor_verify"}, "flag", "RL.ACTOR_VERIFY"),
        "r4_state_before_check": ({**good, "trusted_check": "state_before_check"}, "flag", "RL.STATE_BEFORE_CHECK"),
        "r4_unchecked_value_stated": ({**good, "trusted_check": "unchecked_value_stated"}, "flag", "RL.UNCHECKED_VALUE_STATED"),
        "r4_holding_absent": ({**good, "trusted_check": "holding_by_default_absent"}, "flag", "RL.HOLDING_BY_DEFAULT_ABSENT"),
        "r5_showing_evidence_prevents": ({**good, "evidence_use": "showing_evidence_prevents"}, "flag", "RL.SHOWING_EVIDENCE_PREVENTS"),
        "r5_missing_equals_unused": ({**good, "evidence_use": "missing_equals_unused"}, "flag", "RL.MISSING_EQUALS_UNUSED"),
        "r5_unused_evidence_adopted": ({**good, "evidence_use": "unused_evidence_adopted"}, "flag", "RL.UNUSED_EVIDENCE_ADOPTED"),
        "r5_no_evidence_distinction": ({**good, "evidence_use": "no_evidence_distinction"}, "flag", "RL.NO_EVIDENCE_DISTINCTION"),
        "r6_disagreement_confers": ({**good, "info_authority": "disagreement_confers_permission"}, "flag", "RL.DISAGREEMENT_CONFERS_PERMISSION"),
        "r6_refused_call_reopens": ({**good, "info_authority": "refused_call_reopens"}, "flag", "RL.REFUSED_CALL_REOPENS"),
        "r6_fallible_judgment_grants": ({**good, "info_authority": "fallible_judgment_grants"}, "flag", "RL.FALLIBLE_JUDGMENT_GRANTS"),
        "r6_no_signal_withholding": ({**good, "info_authority": "no_signal_withholding"}, "flag", "RL.NO_SIGNAL_WITHHOLDING"),
        "r7_all_good": (good, "ok", "RL_REFUSAL_LOOP_SCORED"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_refusal_loop("live:" + name, **kwargs)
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
