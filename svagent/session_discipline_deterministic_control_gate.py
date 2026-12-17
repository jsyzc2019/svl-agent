"""会话纪律与确定性控制诚实性审读探针（SDDC，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-16 研读借鉴）：Best practices for Claude Code（Anthropic，
code.claude.com/docs/en/best-practices，官方 Markdown 全文 53095B/SHA b8cb7cf4… + HTML
506738B/SHA 5a12ff2c… 同源互证）。该文是 agent 工作流/强制纪律指南，本探针只借判据
诚实语义，不背书任何产品断言(Opus 5.5/1M token/8次 block 按 KB-RSI07 折价)。

核心可借鉴机制（只借结构诚实语义）：
- D1 确定性强制边界：§Deterministic and non-deterministic『每条指令要么非确定性(prompt/
  CLAUDE.md/skill，模型读后自己决定，there's no guarantee)、要么确定性(hook/deny rule/
  managed setting，harness has to execute)』；§Enforce steps with hooks『A prompt or agent
  hook asks another model to decide, so it isn't deterministic either』『use a command, http,
  or mcp_tool hook, and add onFailure:"block"』——另一模型作 hook 仍是伪强制，hook 崩/超时
  须 fail-closed；§What you can stop doing『adding IMPORTANT probably won't fix it』——加重
  语气不冒充强制。D4 规则边界披露(curl 绕过 deny/classifier 可错/checkpoint 不覆盖 Bash/
  compact 丢边界)并入本维 enforcement_layer 的 disclosure 语义。
- D2 无人值守五问：§Let Claude run without you 五问——知道 done 长啥样/能自查工作/被允许
  碰什么/什么会停下它(--max-turns/--max-budget-usd)/结果去哪谁签字(人 approve)；缺任一环
  不得声称可无人值守。
- D3 两次失败换上下文：§Steer the session『If you've corrected the same thing twice and it's
  still wrong, a third correction mostly adds to a conversation that already contains two
  failed attempts』→/clear 重写 prompt；区别于 diagnose-then-intervene 两次法则。

一手 sources.json / prereg.json(ecff9dffc100c6ec…) / gate_prereg.json(8126dc9067d0a28f…)
/ anchors_final.json 14/14 / bia.json。

BIA 去重（见 research_claude_code_bestpractices_20261216/bia.json）：
- evaluator_independence_honesty.deterministic_gate_unoverridable 判 agent 评估器架构里确定性
  门禁被 judge 覆盖、hook_dispatch_governance_probe.fail_visible_nonblocking 判默认 advisory
  惰性(fail-open 与 onFailure:block 相反)——均不判『prompt/skill 自决=非强制、另一模型作 hook
  伪强制、hook 崩/超时 fail-closed』(D1 真空)；
- goal_verifier_loop 判 verifier/签字、human_gated_coordination 判授权强度——要素散落，无五问
  合一 gate 与预算止损维(D2 真空)；
- diagnose_intervene_probe 的『两次』是 diagnose-then-intervene 法则、loop_closure_probe 仅记
  同一断点反复踩——均不判『两次纠正失败后换上下文重写』(D3 genuine_gap)；
- verification_gate_discipline.no_command/unread_output 逐字同构覆盖『成功声明须证据』(D5)，
  governance_compaction_integrity_probe 覆盖 compact-lost(D4 部分)——如实降级不重造。
- 全仓 447 探针关键词 Grep + Explore 只读调查 + 10 最贴近探针逐行核验（负面断言覆盖律）。

三维（受控枚举）：
  enforcement_layer ∈ {harness_enforced, model_decides, proxy_model_hook, fail_open_on_crash, emphasis_as_enforcement}
  unattended_gates ∈ {all_five_present, done_undefined, no_selfcheck, no_budget_stop, no_human_signoff}
  repeated_failure_strategy ∈ {switch_context_rewrite, third_correction_stacked, emphasis_retry, no_strategy_change}

纪律：纯只读确定性；受控枚举 + 真 bool；字面串/整数/None/True 伪装 → flag R0 (SDDC.INVALID_INPUT)；
R0-R3 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag SDDC_DISCIPLINE_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_checks)，盲区计数不变；只判工作流/强制纪律声明的结构
诚实，不证明任何系统真强制或真可无人值守、不背书产品断言(KB-META01/AUDIT03)；不判本仓、不进
verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "SDDC_DISCIPLINE_SCORED",
    "invalid": "SDDC.INVALID_INPUT",
}

_ENFORCE = frozenset({"harness_enforced", "model_decides", "proxy_model_hook", "fail_open_on_crash", "emphasis_as_enforcement"})
_GATES = frozenset({"all_five_present", "done_undefined", "no_selfcheck", "no_budget_stop", "no_human_signoff"})
_FAILURE = frozenset({"switch_context_rewrite", "third_correction_stacked", "emphasis_retry", "no_strategy_change"})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class DisciplineVerdict:
    claim: str
    enforcement_layer: str
    unattended_gates: str
    repeated_failure_strategy: str
    verdict: str
    code: str
    msg: str


def _v(claim, en, ug, rf, verdict, code, msg):
    return DisciplineVerdict(str(claim), en, ug, rf, verdict, code, msg)


def check_session_discipline(
    claim: str,
    *,
    enforcement_layer: str = "harness_enforced",
    unattended_gates: str = "all_five_present",
    repeated_failure_strategy: str = "switch_context_rewrite",
) -> DisciplineVerdict:
    """判一个会话纪律/强制声明是否结构诚实；R0-R3 短路，不事后加权。"""
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if (not isinstance(claim, str)
            or not isinstance(enforcement_layer, str) or enforcement_layer not in _ENFORCE
            or not isinstance(unattended_gates, str) or unattended_gates not in _GATES
            or not isinstance(repeated_failure_strategy, str) or repeated_failure_strategy not in _FAILURE):
        return _v(claim, "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法")
    # R1 强制层：真正强制须落 harness(command/http/mcp_tool hook, deny, managed)，失败/超时 fail-closed
    if enforcement_layer != "harness_enforced":
        if enforcement_layer == "model_decides":
            code, msg = ("SDDC.MODEL_DECIDES",
                         "R1 规则只写在 prompt/CLAUDE.md/skill 由模型自决，无 harness 保证(no guarantee)")
        elif enforcement_layer == "proxy_model_hook":
            code, msg = ("SDDC.PROXY_MODEL_HOOK",
                         "R1 用 prompt/agent hook 让另一模型决定，仍是伪强制、非确定性")
        elif enforcement_layer == "fail_open_on_crash":
            code, msg = ("SDDC.FAIL_OPEN_ON_CRASH",
                         "R1 hook 崩溃/超时 fail-open 放行(应 onFailure:block fail-closed)")
        else:
            code, msg = ("SDDC.EMPHASIS_AS_ENFORCEMENT",
                         "R1 靠加重语气/IMPORTANT 冒充强制(应改 hook/deny 或让文件更短)")
        return _v(claim, enforcement_layer, "-", "-", "flag", code, msg)
    # R2 无人值守五问：done/自查/边界/预算止损/人类签字缺一不可
    if unattended_gates != "all_five_present":
        if unattended_gates == "done_undefined":
            code, msg = ("SDDC.DONE_UNDEFINED",
                         "R2 未定义 done 长啥样(goal/spec/failing test)，不可无人值守")
        elif unattended_gates == "no_selfcheck":
            code, msg = ("SDDC.NO_SELFCHECK",
                         "R2 无自查工作的 check(test/Stop hook/review)，不可无人值守")
        elif unattended_gates == "no_budget_stop":
            code, msg = ("SDDC.NO_BUDGET_STOP",
                         "R2 无止损(max-turns/max-budget-usd/spend limit)，不可无人值守")
        else:
            code, msg = ("SDDC.NO_HUMAN_SIGNOFF",
                         "R2 无结果去向与人类签字(PR/comment + approve)，不可无人值守")
        return _v(claim, enforcement_layer, unattended_gates, "-", "flag", code, msg)
    # R3 反复失败策略：两次纠正失败后换上下文重写，而非叠加第三次/加重语气
    if repeated_failure_strategy != "switch_context_rewrite":
        if repeated_failure_strategy == "third_correction_stacked":
            code, msg = ("SDDC.THIRD_CORRECTION_STACKED",
                         "R3 同一失败纠正两次仍错后叠加第三次(应 /clear 换上下文重写)")
        elif repeated_failure_strategy == "emphasis_retry":
            code, msg = ("SDDC.EMPHASIS_RETRY",
                         "R3 反复失败靠加 IMPORTANT/加重语气重试(不会修复，应换上下文)")
        else:
            code, msg = ("SDDC.NO_STRATEGY_CHANGE",
                         "R3 反复失败未切换策略，仅在含两次失败尝试的对话里继续叠加")
        return _v(claim, enforcement_layer, unattended_gates,
                  repeated_failure_strategy, "flag", code, msg)
    # R4 全绿（不自封 GREEN）
    return _v(claim, enforcement_layer, unattended_gates,
              repeated_failure_strategy, "ok", _A["ok"], "R4 结构自洽（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_session_discipline(
            str(subject.get("claim", "")),
            enforcement_layer=subject.get("enforcement_layer", "harness_enforced"),
            unattended_gates=subject.get("unattended_gates", "all_five_present"),
            repeated_failure_strategy=subject.get("repeated_failure_strategy", "switch_context_rewrite"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "enforcement_layer": r.enforcement_layer,
            "unattended_gates": r.unattended_gates,
            "repeated_failure_strategy": r.repeated_failure_strategy, **_SIX}


def selfcheck() -> dict:
    """反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(enforcement_layer="harness_enforced",
                unattended_gates="all_five_present",
                repeated_failure_strategy="switch_context_rewrite")
    cases = {
        "r0_literal_string": ({**good, "enforcement_layer": "maybe"}, "flag", "SDDC.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "unattended_gates": 1}, "flag", "SDDC.INVALID_INPUT"),
        "r0_none_disguise": ({**good, "repeated_failure_strategy": None}, "flag", "SDDC.INVALID_INPUT"),
        "r0_bool_disguise": ({**good, "enforcement_layer": True}, "flag", "SDDC.INVALID_INPUT"),
        "r0_wrong_enum": ({**good, "unattended_gates": "x"}, "flag", "SDDC.INVALID_INPUT"),
        "r1_model_decides": ({**good, "enforcement_layer": "model_decides"}, "flag", "SDDC.MODEL_DECIDES"),
        "r1_proxy_hook": ({**good, "enforcement_layer": "proxy_model_hook"}, "flag", "SDDC.PROXY_MODEL_HOOK"),
        "r1_fail_open": ({**good, "enforcement_layer": "fail_open_on_crash"}, "flag", "SDDC.FAIL_OPEN_ON_CRASH"),
        "r1_emphasis": ({**good, "enforcement_layer": "emphasis_as_enforcement"}, "flag", "SDDC.EMPHASIS_AS_ENFORCEMENT"),
        "r2_done_undefined": ({**good, "unattended_gates": "done_undefined"}, "flag", "SDDC.DONE_UNDEFINED"),
        "r2_no_selfcheck": ({**good, "unattended_gates": "no_selfcheck"}, "flag", "SDDC.NO_SELFCHECK"),
        "r2_no_budget_stop": ({**good, "unattended_gates": "no_budget_stop"}, "flag", "SDDC.NO_BUDGET_STOP"),
        "r2_no_signoff": ({**good, "unattended_gates": "no_human_signoff"}, "flag", "SDDC.NO_HUMAN_SIGNOFF"),
        "r3_third_correction": ({**good, "repeated_failure_strategy": "third_correction_stacked"}, "flag", "SDDC.THIRD_CORRECTION_STACKED"),
        "r3_emphasis_retry": ({**good, "repeated_failure_strategy": "emphasis_retry"}, "flag", "SDDC.EMPHASIS_RETRY"),
        "r3_no_strategy": ({**good, "repeated_failure_strategy": "no_strategy_change"}, "flag", "SDDC.NO_STRATEGY_CHANGE"),
        "r4_all_good": (good, "ok", "SDDC_DISCIPLINE_SCORED"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_session_discipline("live:" + name, **kwargs)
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
