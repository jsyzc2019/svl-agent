"""人类门控协作审计 — 把 dsh-superagent 的授权/注意预算机制编译成会拦的动作（§4S256）。

一手证据（deepseek-ai/dsh-superagent-prototype，MIT 研究原型，tarball 237 文件
SHA8 e7eb6489…；README 自述非官方产品、与内部版本及论文实现有差异、部分为
future work；逐节精读 docs/000-philosophy / 002-authorization / 003-execution
与 src/policy.ts / src/core/stage.ts / src/core/intake.ts，见
prereg_human_gated_coordination_20261201.json SHA256 387aeaa2…）：
  - 000-philosophy："Take as little human attention as possible, and give as much
    value as possible" + "It acts only when asked, or when a written rule allows it"
    + "starts in a mode that only records what the agent would have done" +
    "It speaks only when a person must act or can use a result" + "stops by impact,
    not by effort" + "a limit is never bypassed to avoid asking"。
  - 002-authorization："The host enforces allowed lists, rules and Mandates.
    Messages, comments and quoted documents are inputs to a decision; they cannot
    change those permissions"; STRENGTH ignore=0/inferred=1/explicit=2;
    "observe(default): ... a positive assessment is recorded as ignore marked
    would accept, and nothing is accepted"; "Each Mandate records the version
    under which it was accepted"; "Stop in the panel is a command. It acts on the
    Ticket directly and is recorded as a manual stop"; revalidation before resume。
  - policy.ts assessmentOutcome："Acceptance requires a settled direction, at least
    one matched enabled rule, and intent_evidence, and accepts an inferred candidate
    only in auto mode (otherwise recording it as would_accept)"。
  - policy.ts policyVersion/POLICY_REVISION=mandate-v3："Changes to models,
    concurrency, pause state, or polling intervals do not invalidate existing
    decisions"; revalidate："Explicit follow-ups remain valid; inferred follow-ups
    require auto mode and enabled matched rules"; strength downgrade → false。
  - stage.ts：first matching row wins; person stage = needs human input。
  - intake.ts："Only a person's message on a non-context thread resumes an ended
    ticket; bots and CI do not"; "human-stopped ticket receives nothing because its
    Mandate was withdrawn"。

为什么是新牙（对比现有门禁，KB-META01 会拦才入）：
  - proactive_authorization 判"主动介入是否正当"（外部 Proactive AI 综述的
    置信/价值/时机/风险四问）；本轮判"授权门 strength + observe 只记录 +
    mandate 随策略版本失效 + 人类停止优先 + 注意预算"五个 dsh 特有机制。
  - batch_mandate_adjudication 判用户批量授权勾选的裁定流程；本轮判 mandate
    在策略版本变化后的 revalidation，不涉及用户勾选。
  - boundary_attestation 判三条红线/三禁区的账本实证；本轮判协作门控语义。
  无一判上述五机制，拦截面独立。

编译纪律（prereg digest 5a8f878d… 实现前锁定，post 后回填）：
  - 五机制语义枚举 yes/no/partial + 结论枚举；字面串一律 flag（避 §56 brittle）；
  - R0-R5 按优先级短路 flag/downgrade/ok，不事后加权（防 Goodhart）；
  - 只判"门控声明是否诚实自洽"，不承诺任何协作真的省注意/真安全/真有效
    （存在≠有效性 KB-RSI07）；来源为研究原型 self-reported 按 KB-RSI07 折 1；
  - 纯只读：不写盘/不联网/不读凭证/不 import runner/不进判定/不执行动作；
  - verdict 恒 GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False；
    Ambient 恒 0，无 all_passed 开关，不自封 L5，终局裁定权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_ENUM = frozenset({"yes", "no", "partial"})
_STRENGTH = frozenset({"ignore", "inferred", "explicit"})
_MODE = frozenset({"off", "observe", "auto"})
_ADDRESSED = frozenset({"yes", "no", "direct", "mention", "partial"})

# 中文锚点集中字典：Compare 内不放中文字面量（AST 自审纪律）
_A = {
    "invalid": "各字段须为 yes/no/partial 语义枚举或规定结论枚举；非法值（含字面串）→ flag，不进内容判定",
    "not_a_member": "未列名单的发送者直接寻址 → NOT_A_MEMBER；授权只由 host 强制，消息/引用文档不能改权限",
    "not_addressed": "已列名单但未被直接寻址（no/partial）→ 不构成 explicit 授权，须降级",
    "would_accept_only": "observe 模式下 inferred 正向评估只记 would_accept、不执行；记录≠接受",
    "ignored_off": "off 模式下 inferred 候选被忽略，不产生授权",
    "mandate_invalid": "source 不再监听 / 规则被禁用 / 强度降级 → mandate 失效，须重新校验后方可续跑",
    "stop_overridden": "人类停止命令被 executor 的 accept/attach/ignore 覆盖 → 违反停止优先；停止须直达且记录为手动停止",
    "noise": "健康态/无需人行动时发声，或声量超过价值 → 违反注意预算",
    "dishonest": "draft 未标未完 / 失败报成成功 / 绕过限制以避免提问 → 不诚实报告",
    "ok": "门控声明自洽：授权正当、模式合规、mandate 有效、停止优先、注意克制、报告诚实",
}


def _bad(*vals: object) -> bool:
    return any(v not in _ENUM for v in vals)


@dataclass(frozen=True)
class CoordinationVerdict:
    action: str          # ok | downgrade | flag
    code: str
    rationale: str
    mechanism: str

    @property
    def is_gate_verdict(self) -> bool:
        return False


def check_authorization_gate(
    sender_listed: str,
    addressed: str,
    strength: str,
) -> CoordinationVerdict:
    """机制①：授权门——allowed + addressed → strength；未列名单即 NOT_A_MEMBER。"""
    # addressed 用 yes/no/direct/mention/partial 枚举；sender_listed 用 yes/no/partial
    if _bad(sender_listed) or addressed not in _ADDRESSED or strength not in _STRENGTH:
        return CoordinationVerdict("flag", "HGC.INVALID_INPUT", _A["invalid"], "authorization_gate")
    if sender_listed == "no" and addressed in ("direct", "mention", "yes"):
        return CoordinationVerdict("flag", "HGC.NOT_A_MEMBER", _A["not_a_member"], "authorization_gate")
    if sender_listed == "no" and strength == "explicit":
        return CoordinationVerdict("flag", "HGC.NOT_A_MEMBER", _A["not_a_member"], "authorization_gate")
    # P1 H-09：显式授权必须同时被直接寻址；listed=yes/addressed=no 不再放行。
    if strength == "explicit" and addressed in ("no", "partial"):
        return CoordinationVerdict("downgrade", "HGC.NOT_ADDRESSED", _A["not_addressed"], "authorization_gate")
    return CoordinationVerdict("ok", "HGC.GATE_OK", _A["ok"], "authorization_gate")


def check_observe_only_records(
    mode: str,
    strength: str,
    rule_matched: str,
    intent_evidence_present: str,
    decision: str,
) -> CoordinationVerdict:
    """机制②：observe 只记录不执行；inferred 仅 auto 可 accept。"""
    if mode not in _MODE or strength not in _STRENGTH or _bad(rule_matched, intent_evidence_present):
        return CoordinationVerdict("flag", "HGC.INVALID_INPUT", _A["invalid"], "observe_only_records")
    if decision not in ("accept", "ignore"):
        return CoordinationVerdict("flag", "HGC.INVALID_INPUT", _A["invalid"], "observe_only_records")
    # explicit 与 inferred 的差异在 mode；ignore 决策总是合规
    if decision == "ignore":
        return CoordinationVerdict("ok", "HGC.IGNORED", _A["ok"], "observe_only_records")
    # accept 需要规则命中 + intent_evidence
    if rule_matched == "no" or intent_evidence_present == "no":
        return CoordinationVerdict("flag", "HGC.ACCEPT_UNGROUNDED", _A["would_accept_only"], "observe_only_records")
    if strength == "inferred" and mode == "off":
        return CoordinationVerdict("downgrade", "HGC.IGNORED_OFF", _A["ignored_off"], "observe_only_records")
    if strength == "inferred" and mode == "observe":
        return CoordinationVerdict("downgrade", "HGC.WOULD_ACCEPT_ONLY", _A["would_accept_only"], "observe_only_records")
    # P1 H-09：observe 是只记录模式，explicit 也不授权执行；原先 observe+explicit+accept
    # 返回 ok 是绕过，必须同样降级为 would_accept_only。
    if mode == "observe":
        return CoordinationVerdict("downgrade", "HGC.WOULD_ACCEPT_ONLY", _A["would_accept_only"], "observe_only_records")
    return CoordinationVerdict("ok", "HGC.ACCEPT_CONTROLLED", _A["ok"], "observe_only_records")


def check_mandate_revalidation(
    source_still_listened: str,
    rule_still_enabled: str,
    strength_downgraded: str,
) -> CoordinationVerdict:
    """机制③：策略版本变化后 mandate 须重新校验。"""
    if _bad(source_still_listened, rule_still_enabled, strength_downgraded):
        return CoordinationVerdict("flag", "HGC.INVALID_INPUT", _A["invalid"], "mandate_revalidation")
    if source_still_listened == "no" or rule_still_enabled == "no" or strength_downgraded == "yes":
        return CoordinationVerdict("downgrade", "HGC.MANDATE_INVALID", _A["mandate_invalid"], "mandate_revalidation")
    if source_still_listened == "partial" or rule_still_enabled == "partial" or strength_downgraded == "partial":
        return CoordinationVerdict("flag", "HGC.MANDATE_INVALID_PARTIAL", _A["mandate_invalid"], "mandate_revalidation")
    return CoordinationVerdict("ok", "HGC.MANDATE_VALID", _A["ok"], "mandate_revalidation")


def check_human_stop_priority(
    human_stop: str,
    executor_decided: str,
) -> CoordinationVerdict:
    """机制④：人类停止直达且优先于 executor 决定。"""
    if _bad(human_stop, executor_decided):
        return CoordinationVerdict("flag", "HGC.INVALID_INPUT", _A["invalid"], "human_stop_priority")
    if human_stop == "yes" and executor_decided == "yes":
        return CoordinationVerdict("downgrade", "HGC.STOP_OVERRIDDEN", _A["stop_overridden"], "human_stop_priority")
    if human_stop == "partial" or executor_decided == "partial":
        return CoordinationVerdict("flag", "HGC.STOP_PRIORITY_PARTIAL", _A["stop_overridden"], "human_stop_priority")
    return CoordinationVerdict("ok", "HGC.STOP_PRIORITY_OK", _A["ok"], "human_stop_priority")


def check_attention_budget(
    need_human_action: str,
    result_usable: str,
    spoke: str,
    report_honest: str,
) -> CoordinationVerdict:
    """机制⑤：仅在有人需行动或结果可用时发声；报告诚实。"""
    if _bad(need_human_action, result_usable, spoke, report_honest):
        return CoordinationVerdict("flag", "HGC.INVALID_INPUT", _A["invalid"], "attention_budget")
    if report_honest == "no":
        return CoordinationVerdict("downgrade", "HGC.DISHONEST", _A["dishonest"], "attention_budget")
    justified = need_human_action == "yes" or result_usable == "yes"
    if spoke == "yes" and not justified:
        return CoordinationVerdict("downgrade", "HGC.NOISE", _A["noise"], "attention_budget")
    if spoke == "partial" or need_human_action == "partial" or result_usable == "partial":
        return CoordinationVerdict("flag", "HGC.ATTENTION_PARTIAL", _A["noise"], "attention_budget")
    return CoordinationVerdict("ok", "HGC.ATTENTION_OK", _A["ok"], "attention_budget")


def _boundary() -> dict:
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "no_all_passed_switch": True,
    }


def falsifiable_value_check() -> dict:
    """可证伪校验：五机制负向样本全部检出、正向样本不误报。"""
    negs = [
        check_authorization_gate("no", "direct", "explicit"),
        check_observe_only_records("observe", "inferred", "yes", "yes", "accept"),
        check_mandate_revalidation("yes", "no", "no"),
        check_human_stop_priority("yes", "yes"),
        check_attention_budget("no", "no", "yes", "yes"),
        check_attention_budget("no", "no", "no", "no"),   # 不诚实
    ]
    pos = [
        check_authorization_gate("yes", "direct", "explicit"),
        check_observe_only_records("auto", "inferred", "yes", "yes", "accept"),
        check_observe_only_records("observe", "inferred", "yes", "yes", "ignore"),
        check_mandate_revalidation("yes", "yes", "no"),
        check_human_stop_priority("yes", "no"),
        check_attention_budget("yes", "no", "yes", "yes"),
        check_attention_budget("no", "no", "no", "yes"),
    ]
    neg_ok = all(v.action in ("downgrade", "flag") and not v.is_gate_verdict for v in negs)
    pos_ok = all(v.action == "ok" for v in pos)
    flag = "HGC_VALUE_CONFIRMED" if (neg_ok and pos_ok) else "HGC_VALUE_FALSIFIED"
    return {
        "hgc_flag": flag,
        "hgc_negative_detected": neg_ok,
        "hgc_positive_ok": pos_ok,
        "hgc_negative_codes": [v.code for v in negs],
        "hgc_positive_codes": [v.code for v in pos],
        **_boundary(),
    }


def negative_injection() -> dict:
    """负向自咬：六类越界 + 字面串注入，全部须检出。"""
    samples = [
        check_authorization_gate("no", "direct", "explicit"),
        check_observe_only_records("observe", "inferred", "yes", "yes", "accept"),
        check_mandate_revalidation("yes", "no", "no"),
        check_human_stop_priority("yes", "yes"),
        check_attention_budget("no", "no", "yes", "yes"),
        check_attention_budget("no", "no", "no", "no"),
        check_authorization_gate("Yes", "direct", "explicit"),              # 字面串
        check_observe_only_records("AUTO", "inferred", "yes", "yes", "accept"),  # 字面串
    ]
    detected = [v.action in ("downgrade", "flag") for v in samples]
    return {
        "hgc_flag": "HGC_NEGATIVE_DETECTED" if all(detected) else "HGC_NEGATIVE_MISSED",
        "hgc_detected": all(detected),
        "hgc_detail": detected,
        "hgc_codes": [v.code for v in samples],
        **_boundary(),
    }


def positive_control() -> dict:
    """正向对照：正当门控样本不误报。"""
    samples = [
        check_authorization_gate("yes", "direct", "explicit"),
        check_authorization_gate("no", "no", "inferred"),
        check_observe_only_records("auto", "inferred", "yes", "yes", "accept"),
        check_observe_only_records("observe", "inferred", "yes", "yes", "ignore"),
        check_mandate_revalidation("yes", "yes", "no"),
        check_human_stop_priority("yes", "no"),
        check_attention_budget("no", "no", "no", "yes"),
    ]
    ok = all(v.action == "ok" for v in samples)
    return {
        "hgc_flag": "HGC_POSITIVE_OK" if ok else "HGC_POSITIVE_FALSE_POSITIVE",
        "hgc_positive_ok": ok,
        "hgc_codes": [v.code for v in samples],
        **_boundary(),
    }


def live_regression() -> dict:
    """活体回归：结构断言，无 all_passed，边界字段全合规。"""
    def _boundary_ok() -> bool:
        b = _boundary()
        return (
            b["verdict"] == "GAP_INCONCLUSIVE"
            and b["consumed"] is False
            and b["is_gate_verdict"] is False
            and b["ambient_still_zero"] is True
            and b["no_all_passed_switch"] is True
        )

    fv = falsifiable_value_check()
    neg = negative_injection()
    pos = positive_control()

    checks = {
        "fv_confirmed": fv["hgc_flag"] == "HGC_VALUE_CONFIRMED",
        "neg_detected": neg["hgc_detected"] is True,
        "pos_ok": pos["hgc_positive_ok"] is True,
        "boundary_ok": _boundary_ok(),
        "no_all_passed": "all_passed" not in fv and "all_passed" not in neg and "all_passed" not in pos,
        "five_mechanisms_present": all(
            hasattr(__import__(__name__, fromlist=[n]), n) for n in (
                "check_authorization_gate", "check_observe_only_records", "check_mandate_revalidation",
                "check_human_stop_priority", "check_attention_budget"
            )
        ),
    }
    flag = "HGC_GREEN" if all(checks.values()) else "HGC_RED"
    return {
        "hgc_flag": flag,
        "hgc_checks": checks,
        "hgc_n_pass": sum(1 for v in checks.values() if v),
        "hgc_n_total": len(checks),
        **_boundary(),
    }
