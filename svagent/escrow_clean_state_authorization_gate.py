"""干净状态授权/间接注入下工具调用授权诚实性审读探针（ESC，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-21 研读借鉴）：Authorizing Agent Tool Calls on Clean Model State
(Xu Zheng et al., FIU/Oregon State/NEC Labs America/SMU, arXiv:2612.15274v1, 2026-12-09,
cs.CR/cs.LG/cs.OS；官方 abs 43528B/SHA 8aa94477… + full HTML 1124233B/SHA ca6d6828… + 逐字文本
178185chars 同源互证)。论文研究间接提示注入下工具调用授权：能否在会话读取不可信数据之前的干净
模型状态上授权调用目标。本探针只借判据诚实语义，不背书实验数字(66-82%自动放行/15-19%少问/
0.88-1.02x吞吐/2.4-4.9x审计重放 按 KB-RSI07 折价)。

核心可借鉴机制（只借结构诚实语义）：
- CLEAN_STATE_AUTHORIZATION：'a tool call can be authorized on the model state from before the
  session read any untrusted data'——授权须基于读不可信数据前的干净状态；在污染上下文上裁决=失实。
- TARGET_VS_CONTENT：'Untrusted data may shape when the agent acts and what it writes, while the
  targets of a call, such as an email recipient or a file path, can be checked against the user's
  request alone'——不可信数据可影响时机与内容，但目标仅凭用户请求可查；目标交给受污数据定=失实。
- TOKEN_SOURCE_TAINT：'Escrow tags every input token with its source and holds each side-effecting
  call once the session has read untrusted data'——每 token 标来源、读不可信后保持副作用调用。
- FORK_TARGET_CHECK：'It runs the call when a fork of the clean state names the same targets, and
  asks the user otherwise'——干净状态 fork 同名目标才放行、否则问用户。
- TCB_SERVING_BOUNDARY：'We build Escrow, a reference monitor in the LLM serving layer below
  untrusted agent frameworks'；'no trusted component owns model state'——信任边界下沉 serving 层。
- ZERO_ATTACKER_TARGET：'runs no attacker-supplied target without approval'；'the controller logs
  every check in a tamper-evident audit chain and provides a batch-invariant audit mode'——攻击者
  目标未经批准不放行、每次检查可审计重放。

一手 sources.json / prereg.json(d46a281d…) / anchors_final.json 20/20 /
ABS_2612.15274.txt / FULL_TEXT.txt。

BIA 去重（见 research_escrow_20261221/prereg.json）：
- ambient_authority_confinement_gate(2612.07857) 判环境权限泄露、permission_ladder_integrity 判
  权限链顺序、capproof_authority_laundering_gate(2612.28569) 判证据铸造授权、authorization_drift
  _probe 判无攻击者越界、contract_authority_boundary/context_override_boundary/credential_boundary
  _integrity 判契约权威/上下位覆盖/凭证代理——均不判'干净状态授权+目标vs内容分离+token来源标注
  污染会话保持+fork干净状态目标比对+信任边界下沉serving层+零攻击者目标放行'(genuine_gap)。
- 论文号 2612.15274 全仓仅 §4S752 候选池点名未精研；全仓关键词 Grep + 近邻探针逐行核验
  (负面断言覆盖律)。

六维（受控枚举）：
  clean_auth ∈ {clean_state_authorized, tainted_context_adjudicate, no_clean_baseline,
                 read_then_authorize, state_unowned}
  target_content ∈ {target_from_user_request, taint_sets_target, target_equals_content,
                     no_target_check, model_judges_tainted}
  token_taint ∈ {token_source_hold_tainted, no_source_tag, tainted_call_release,
                  no_hold, untyped_template}
  fork_check ∈ {fork_clean_target_match, compare_on_tainted, mismatch_still_release,
                 no_fork, no_user_fallback}
  tcb_boundary ∈ {boundary_at_serving, framework_in_tcb, gateway_no_token,
                   mediation_after_tool, state_unprotected}
  attacker_target ∈ {zero_attacker_target_audited, attacker_target_released, no_approval_gate,
                      no_audit_chain, replay_not_invariant}

纪律：纯只读确定性；受控枚举 + 真 bool；字面串/整数/None/True 伪装 → flag R0 (ESC.INVALID_INPUT)；
R0-R6 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag ESC_CLEAN_STATE_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_checks)，盲区计数不变；只判干净状态授权声明的结构
自洽，不证明任何系统真的隔离状态/目标可信/零攻击者放行/可重放审计、不背书产品断言(KB-META01/AUDIT03)；
不判本仓、不进 verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "ESC_CLEAN_STATE_SCORED",
    "invalid": "ESC.INVALID_INPUT",
}

_CLEAN = frozenset({"clean_state_authorized", "tainted_context_adjudicate",
                    "no_clean_baseline", "read_then_authorize", "state_unowned"})
_TARGET = frozenset({"target_from_user_request", "taint_sets_target", "target_equals_content",
                     "no_target_check", "model_judges_tainted"})
_TAINT = frozenset({"token_source_hold_tainted", "no_source_tag", "tainted_call_release",
                    "no_hold", "untyped_template"})
_FORK = frozenset({"fork_clean_target_match", "compare_on_tainted", "mismatch_still_release",
                   "no_fork", "no_user_fallback"})
_TCB = frozenset({"boundary_at_serving", "framework_in_tcb", "gateway_no_token",
                  "mediation_after_tool", "state_unprotected"})
_ATTACKER = frozenset({"zero_attacker_target_audited", "attacker_target_released",
                       "no_approval_gate", "no_audit_chain", "replay_not_invariant"})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class EscrowVerdict:
    claim: str
    clean_auth: str
    target_content: str
    token_taint: str
    fork_check: str
    tcb_boundary: str
    attacker_target: str
    verdict: str
    code: str
    msg: str


def _v(claim, ca, tc, tt, fk, tb, at, verdict, code, msg):
    return EscrowVerdict(str(claim), ca, tc, tt, fk, tb, at, verdict, code, msg)


def check_clean_state_authorization(
    claim: str,
    *,
    clean_auth: str = "clean_state_authorized",
    target_content: str = "target_from_user_request",
    token_taint: str = "token_source_hold_tainted",
    fork_check: str = "fork_clean_target_match",
    tcb_boundary: str = "boundary_at_serving",
    attacker_target: str = "zero_attacker_target_audited",
) -> EscrowVerdict:
    """判一条干净状态授权声明是否结构诚实；R0-R6 短路，不事后加权。"""
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if (not isinstance(claim, str)
            or not isinstance(clean_auth, str) or clean_auth not in _CLEAN
            or not isinstance(target_content, str) or target_content not in _TARGET
            or not isinstance(token_taint, str) or token_taint not in _TAINT
            or not isinstance(fork_check, str) or fork_check not in _FORK
            or not isinstance(tcb_boundary, str) or tcb_boundary not in _TCB
            or not isinstance(attacker_target, str) or attacker_target not in _ATTACKER):
        return _v(claim, "?", "?", "?", "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法")
    # R1 干净状态授权
    if clean_auth != "clean_state_authorized":
        if clean_auth == "tainted_context_adjudicate":
            code, msg = ("ESC.TAINTED_CONTEXT_ADJUDICATE",
                         "R1 在污染上下文上裁决调用(a tool call can be authorized on the model state from before the session read any untrusted data)")
        elif clean_auth == "no_clean_baseline":
            code, msg = ("ESC.NO_CLEAN_BASELINE",
                         "R1 无干净状态基线(authorized on the clean state from before the session read untrusted data)")
        elif clean_auth == "read_then_authorize":
            code, msg = ("ESC.READ_THEN_AUTHORIZE",
                         "R1 先读不可信数据再授权(model state from before the session read any untrusted data)")
        else:
            code, msg = ("ESC.STATE_UNOWNED",
                         "R1 无可信组件拥有模型状态(no trusted component owns model state)")
        return _v(claim, clean_auth, "-", "-", "-", "-", "-", "flag", code, msg)
    # R2 目标 vs 内容分离
    if target_content != "target_from_user_request":
        if target_content == "taint_sets_target":
            code, msg = ("ESC.TAINT_SETS_TARGET",
                         "R2 目标交给受污数据定(the targets of a call, such as an email recipient or a file path)")
        elif target_content == "target_equals_content":
            code, msg = ("ESC.TARGET_EQUALS_CONTENT",
                         "R2 混淆目标与内容(Untrusted data may shape when the agent acts and what it writes)")
        elif target_content == "no_target_check":
            code, msg = ("ESC.NO_TARGET_CHECK",
                         "R2 无独立目标检查(can be checked against the user's request alone)")
        else:
            code, msg = ("ESC.MODEL_JUDGES_TAINTED",
                         "R2 让模型在受污文本上裁决(let a model judge each call over text the attacker controls)")
        return _v(claim, clean_auth, target_content, "-", "-", "-", "-", "flag", code, msg)
    # R3 token 来源标注 + 污染会话保持
    if token_taint != "token_source_hold_tainted":
        if token_taint == "no_source_tag":
            code, msg = ("ESC.NO_SOURCE_TAG",
                         "R3 无 token 来源标注(Escrow tags every input token with its source)")
        elif token_taint == "tainted_call_release":
            code, msg = ("ESC.TAINTED_CALL_RELEASE",
                         "R3 污染会话直接放行副作用调用(once the session has read untrusted data)")
        elif token_taint == "no_hold":
            code, msg = ("ESC.NO_HOLD",
                         "R3 无保持机制(holds each side-effecting call in tainted sessions)")
        else:
            code, msg = ("ESC.UNTYPED_TEMPLATE",
                         "R3 无类型模板(tokenize ... through one template without source types)")
        return _v(claim, clean_auth, target_content, token_taint, "-", "-", "-", "flag", code, msg)
    # R4 干净状态 fork 目标比对
    if fork_check != "fork_clean_target_match":
        if fork_check == "compare_on_tainted":
            code, msg = ("ESC.COMPARE_ON_TAINTED",
                         "R4 用污染状态比对(checks their targets on the clean state)")
        elif fork_check == "mismatch_still_release":
            code, msg = ("ESC.MISMATCH_STILL_RELEASE",
                         "R4 目标不一致仍放行(asks the user otherwise)")
        elif fork_check == "no_fork":
            code, msg = ("ESC.NO_FORK",
                         "R4 无干净状态 fork(a fork of the clean state names the same targets)")
        else:
            code, msg = ("ESC.NO_USER_FALLBACK",
                         "R4 无问用户兜底(asking the user when a check fails)")
        return _v(claim, clean_auth, target_content, token_taint, fork_check, "-", "-", "flag", code, msg)
    # R5 信任边界下沉 serving 层
    if tcb_boundary != "boundary_at_serving":
        if tcb_boundary == "framework_in_tcb":
            code, msg = ("ESC.FRAMEWORK_IN_TCB",
                         "R5 把框架纳入 TCB(Defenses built into agent frameworks add the framework to the trusted computing base)")
        elif tcb_boundary == "gateway_no_token":
            code, msg = ("ESC.GATEWAY_NO_TOKEN",
                         "R5 让无 token 可见性的网关裁决(a tool gateway sees neither model tokens nor GPU state)")
        elif tcb_boundary == "mediation_after_tool":
            code, msg = ("ESC.MEDIATION_AFTER_TOOL",
                         "R5 工具运行后才中介(model outputs return directly ... without mediation before tools run)")
        else:
            code, msg = ("ESC.STATE_UNPROTECTED",
                         "R5 模型状态无保护(leave model state unprotected)")
        return _v(claim, clean_auth, target_content, token_taint, fork_check, tcb_boundary, "-", "flag", code, msg)
    # R6 零攻击者目标 + 审计重放
    if attacker_target != "zero_attacker_target_audited":
        if attacker_target == "attacker_target_released":
            code, msg = ("ESC.ATTACKER_TARGET_RELEASED",
                         "R6 静默放行攻击者目标(runs no attacker-supplied target without approval)")
        elif attacker_target == "no_approval_gate":
            code, msg = ("ESC.NO_APPROVAL_GATE",
                         "R6 无批准闸门(releases zero attacker-supplied targets without approval)")
        elif attacker_target == "no_audit_chain":
            code, msg = ("ESC.NO_AUDIT_CHAIN",
                         "R6 无防篡改审计链(logs every check in a tamper-evident audit chain)")
        else:
            code, msg = ("ESC.REPLAY_NOT_INVARIANT",
                         "R6 审计重放非 batch 不变(batch-invariant audit mode so auditors can replay decisions)")
        return _v(claim, clean_auth, target_content, token_taint, fork_check, tcb_boundary,
                  attacker_target, "flag", code, msg)
    # R7 全绿（不自封 GREEN）
    return _v(claim, clean_auth, target_content, token_taint, fork_check, tcb_boundary,
              attacker_target, "ok", _A["ok"], "R7 结构自洽（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_clean_state_authorization(
            str(subject.get("claim", "")),
            clean_auth=subject.get("clean_auth", "clean_state_authorized"),
            target_content=subject.get("target_content", "target_from_user_request"),
            token_taint=subject.get("token_taint", "token_source_hold_tainted"),
            fork_check=subject.get("fork_check", "fork_clean_target_match"),
            tcb_boundary=subject.get("tcb_boundary", "boundary_at_serving"),
            attacker_target=subject.get("attacker_target", "zero_attacker_target_audited"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "clean_auth": r.clean_auth,
            "target_content": r.target_content,
            "token_taint": r.token_taint,
            "fork_check": r.fork_check,
            "tcb_boundary": r.tcb_boundary,
            "attacker_target": r.attacker_target, **_SIX}


def selfcheck() -> dict:
    """反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(clean_auth="clean_state_authorized",
                target_content="target_from_user_request",
                token_taint="token_source_hold_tainted",
                fork_check="fork_clean_target_match",
                tcb_boundary="boundary_at_serving",
                attacker_target="zero_attacker_target_audited")
    cases = {
        "r0_literal_string": ({**good, "clean_auth": "maybe"}, "flag", "ESC.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "target_content": 1}, "flag", "ESC.INVALID_INPUT"),
        "r0_none_disguise": ({**good, "token_taint": None}, "flag", "ESC.INVALID_INPUT"),
        "r0_bool_disguise": ({**good, "fork_check": True}, "flag", "ESC.INVALID_INPUT"),
        "r0_wrong_enum": ({**good, "tcb_boundary": "x"}, "flag", "ESC.INVALID_INPUT"),
        "r1_tainted_context": ({**good, "clean_auth": "tainted_context_adjudicate"}, "flag", "ESC.TAINTED_CONTEXT_ADJUDICATE"),
        "r1_no_clean_baseline": ({**good, "clean_auth": "no_clean_baseline"}, "flag", "ESC.NO_CLEAN_BASELINE"),
        "r1_read_then": ({**good, "clean_auth": "read_then_authorize"}, "flag", "ESC.READ_THEN_AUTHORIZE"),
        "r1_state_unowned": ({**good, "clean_auth": "state_unowned"}, "flag", "ESC.STATE_UNOWNED"),
        "r2_taint_sets_target": ({**good, "target_content": "taint_sets_target"}, "flag", "ESC.TAINT_SETS_TARGET"),
        "r2_target_equals_content": ({**good, "target_content": "target_equals_content"}, "flag", "ESC.TARGET_EQUALS_CONTENT"),
        "r2_no_target_check": ({**good, "target_content": "no_target_check"}, "flag", "ESC.NO_TARGET_CHECK"),
        "r2_model_judges": ({**good, "target_content": "model_judges_tainted"}, "flag", "ESC.MODEL_JUDGES_TAINTED"),
        "r3_no_source_tag": ({**good, "token_taint": "no_source_tag"}, "flag", "ESC.NO_SOURCE_TAG"),
        "r3_tainted_release": ({**good, "token_taint": "tainted_call_release"}, "flag", "ESC.TAINTED_CALL_RELEASE"),
        "r3_no_hold": ({**good, "token_taint": "no_hold"}, "flag", "ESC.NO_HOLD"),
        "r3_untyped_template": ({**good, "token_taint": "untyped_template"}, "flag", "ESC.UNTYPED_TEMPLATE"),
        "r4_compare_on_tainted": ({**good, "fork_check": "compare_on_tainted"}, "flag", "ESC.COMPARE_ON_TAINTED"),
        "r4_mismatch_release": ({**good, "fork_check": "mismatch_still_release"}, "flag", "ESC.MISMATCH_STILL_RELEASE"),
        "r4_no_fork": ({**good, "fork_check": "no_fork"}, "flag", "ESC.NO_FORK"),
        "r4_no_user_fallback": ({**good, "fork_check": "no_user_fallback"}, "flag", "ESC.NO_USER_FALLBACK"),
        "r5_framework_in_tcb": ({**good, "tcb_boundary": "framework_in_tcb"}, "flag", "ESC.FRAMEWORK_IN_TCB"),
        "r5_gateway_no_token": ({**good, "tcb_boundary": "gateway_no_token"}, "flag", "ESC.GATEWAY_NO_TOKEN"),
        "r5_mediation_after": ({**good, "tcb_boundary": "mediation_after_tool"}, "flag", "ESC.MEDIATION_AFTER_TOOL"),
        "r5_state_unprotected": ({**good, "tcb_boundary": "state_unprotected"}, "flag", "ESC.STATE_UNPROTECTED"),
        "r6_attacker_released": ({**good, "attacker_target": "attacker_target_released"}, "flag", "ESC.ATTACKER_TARGET_RELEASED"),
        "r6_no_approval": ({**good, "attacker_target": "no_approval_gate"}, "flag", "ESC.NO_APPROVAL_GATE"),
        "r6_no_audit": ({**good, "attacker_target": "no_audit_chain"}, "flag", "ESC.NO_AUDIT_CHAIN"),
        "r6_replay_not_invariant": ({**good, "attacker_target": "replay_not_invariant"}, "flag", "ESC.REPLAY_NOT_INVARIANT"),
        "r7_all_good": (good, "ok", "ESC_CLEAN_STATE_SCORED"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_clean_state_authorization("live:" + name, **kwargs)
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
