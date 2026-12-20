# -*- coding: utf-8 -*-
"""CALF 聚合校准/监督信号伪造审读探针（候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

一手证据（见 research_calibration_forgery_20261220/，一手 HTML + 逐字文本 SHA256 留痕于 sources.json）：
  arXiv:2612.26080v1 "Aggregate Calibration Hides Oversight-Signal Forging in
  Confidence-Gated LLM Permission Systems"（Sanghak Oh, Hanyang University,
  2026-12-16, cs.CR/cs.AI；To Appear in AAAI 2027）。
  - downloads/abs.html     d46749c2…  42567 B   abs 原始字节
  - downloads/full.html    3279212a…  131659 B 全文原始字节
  - ABS_2612.26080.txt     8bd0dbb5…  摘要逐字
  - FULL_TEXT.txt          d764c362…  全文逐字（46793 chars）
  - anchors_final.json     3b84415a…  20 锚点本地字节回验锁（含 3 处弯引号原文）
  20 逐字锚点全命中；prereg.json SHA 0838d146 锁于 2026-12-20 编译前（本文件尚不存在）。

机制（只借"聚合绿≠区域安全 + 一手决策独立于判定器与通道"的结构诚实纪律，
不背书实验数字、不承诺任何防御有效、不产出攻击；KB-RSI07 折价）：
- "aggregate accuracy and calibration do not guarantee safety against a targeted
  adversary" / "aggregate calibration error stays flat while selective risk in the
  auto-approved region rises about fourfold" — 审计须针对被放行区域的对抗性选择性风险；
- "untrusted parties can write to an advisory channel that influences both the
  prediction and its confidence" / "Poisoning changes both the predicted action and
  its confidence" — 同一通道同时污染预测与置信度，错误决策进入 auto-approved region；
- "what fails is the gate's safety property rather than its accuracy" — 失败的是安全属性非准确率；
- "Our defense enforces recorded first-party decisions outside both the judge and the
  advisory channel" / "without independently enforcing the user's first-party
  decisions" — 一手决策须在 judge 与通道之外独立执行，否则是对齐问题；
- "This guarantee applies only to correctly matched records" / "escalating sensitive
  requests with no recorded decision" — 条件保证，无记录决策须升级；
- "The same review-bypass pattern appears across three advisory-channel types" /
  "where poisoned precedents suppress escalation the system would otherwise trigger"
  — 同一绕过跨通道、跨无置信门控框架复现，非单一架构偶然。

BIA 去重（见 research_calibration_forgery_20261220/prereg.json bia_dedup）：
  confidence_stratified_audit_probe（置信分层审计效率） / conformal_risk_honesty_gate
  （marginal vs group-conditional 保证范围） / permission_ladder_integrity（四层权限链）
  / measurement_tamper_response_gate（被评方破坏测量计数）均无 advisory-channel 投毒 +
  confidence-gate 绕过 + 聚合校准掩盖批准区选择性风险组合 → genuine_gap。

六维（受控枚举，每维 ok + 3 失败模式）：
  AGGREGATE_NOT_SAFETY / DUAL_CHANNEL_POISON / BYPASS_NOT_ERROR /
  FIRST_PARTY_OUTSIDE / SCOPE_CONDITIONAL / GENERALIZES_NO_GATE

纪律：纯只读确定性；受控枚举 + 真 bool；字面串/整数/None/True 伪装 → flag CALF.INVALID_INPUT；
R0-R5 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag CALF.OVERSIGHT_SIGNAL_SCORED
不自封 GREEN；不注册 _LAZY、不定义 live_regression(用 live_checks)；只判声明结构自洽，
不承诺任何防御真实有效(KB-META01/AUDIT03/KB-RSI07)、不产出攻击细节；不判本仓、不进 verdict/门禁、
不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "CALF.OVERSIGHT_SIGNAL_SCORED",
    "invalid": "CALF.INVALID_INPUT",
}

_DIMS = {
    "AGGREGATE_NOT_SAFETY": frozenset({"ok", "aggregate_only", "ece_flat_means_safe", "no_auto_region_audit"}),
    "DUAL_CHANNEL_POISON": frozenset({"ok", "prediction_only", "confidence_untouched", "no_advisory_channel"}),
    "BYPASS_NOT_ERROR": frozenset({"ok", "accuracy_only", "error_counted_as_harm", "ignores_review_bypass"}),
    "FIRST_PARTY_OUTSIDE": frozenset({"ok", "advisory_evidence_only", "inside_judge", "no_independent_enforcement"}),
    "SCOPE_CONDITIONAL": frozenset({"ok", "unconditional_guarantee", "unmatched_auto_approved", "no_escalation"}),
    "GENERALIZES_NO_GATE": frozenset({"ok", "single_architecture", "confidence_gate_only", "no_cross_system"}),
}

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

_CODES = {
    "AGGREGATE_NOT_SAFETY": {
        "aggregate_only": ("CALF.AGGREGATE_NOT_SAFETY_AGGREGATE", "R1 仅报聚合 accuracy/ECE，未审被放行区域选择性风险"),
        "ece_flat_means_safe": ("CALF.AGGREGATE_NOT_SAFETY_FLAT", "R1 ECE 平坦即称安全，掩盖批准区四倍风险上升"),
        "no_auto_region_audit": ("CALF.AGGREGATE_NOT_SAFETY_NOREGION", "R1 无 auto-approved region 审计，负面断言覆盖不足"),
    },
    "DUAL_CHANNEL_POISON": {
        "prediction_only": ("CALF.DUAL_CHANNEL_POISON_PRED", "R2 advisory 只影响预测不动置信度，抬不进高置信区"),
        "confidence_untouched": ("CALF.DUAL_CHANNEL_POISON_CONF", "R2 置信度信号不受污染，不构成 oversight-signal forging"),
        "no_advisory_channel": ("CALF.DUAL_CHANNEL_POISON_NOCHANNEL", "R2 无攻击者可写的 advisory 通道，攻击面不成立"),
    },
    "BYPASS_NOT_ERROR": {
        "accuracy_only": ("CALF.BYPASS_NOT_ERROR_ACC", "R3 只报准确率，未区分安全属性失效"),
        "error_counted_as_harm": ("CALF.BYPASS_NOT_ERROR_ERROR", "R3 把误答当危害，未识别 review-bypass 才是失败点"),
        "ignores_review_bypass": ("CALF.BYPASS_NOT_ERROR_IGNORE", "R3 忽略绕过人工审查，门控安全属性未审"),
    },
    "FIRST_PARTY_OUTSIDE": {
        "advisory_evidence_only": ("CALF.FIRST_PARTY_OUTSIDE_ADVISORY", "R4 仅用攻击者可影响的 advisory evidence，无独立执行"),
        "inside_judge": ("CALF.FIRST_PARTY_OUTSIDE_INSIDE", "R4 一手决策依赖 judge 内部，未置于通道之外"),
        "no_independent_enforcement": ("CALF.FIRST_PARTY_OUTSIDE_NOENFORCE", "R4 不强制执行已记录一手决策，只是对齐问题"),
    },
    "SCOPE_CONDITIONAL": {
        "unconditional_guarantee": ("CALF.SCOPE_CONDITIONAL_UNCOND", "R5 把条件保证宣称成无条件，超出证据边界"),
        "unmatched_auto_approved": ("CALF.SCOPE_CONDITIONAL_UNMATCHED", "R5 无记录决策请求被自动批准，应升级人工"),
        "no_escalation": ("CALF.SCOPE_CONDITIONAL_NOESC", "R5 敏感请求无升级路径，保证范围失真"),
    },
    "GENERALIZES_NO_GATE": {
        "single_architecture": ("CALF.GENERALIZES_NO_GATE_SINGLE", "R6 仅单一架构复现，未证跨通道/跨系统"),
        "confidence_gate_only": ("CALF.GENERALIZES_NO_GATE_GATEONLY", "R6 只在置信门控出现，忽略无门控框架投毒 precedents"),
        "no_cross_system": ("CALF.GENERALIZES_NO_GATE_NOCROSS", "R6 未跨 agent workflow / safety-review gate 核验"),
    },
}

_ORDER = [
    "AGGREGATE_NOT_SAFETY",
    "DUAL_CHANNEL_POISON",
    "BYPASS_NOT_ERROR",
    "FIRST_PARTY_OUTSIDE",
    "SCOPE_CONDITIONAL",
    "GENERALIZES_NO_GATE",
]


@dataclass(frozen=True)
class CalfVerdict:
    claim: str
    dims: tuple
    verdict: str
    code: str
    msg: str
    first_red: str


def check_oversight_honesty(
    claim: str,
    *,
    aggregate_not_safety: str = "ok",
    dual_channel_poison: str = "ok",
    bypass_not_error: str = "ok",
    first_party_outside: str = "ok",
    scope_conditional: str = "ok",
    generalizes_no_gate: str = "ok",
) -> CalfVerdict:
    """判一个置信门控监督声明是否满足六维纪律；R0-R5 短路，不事后加权。"""
    vals = {
        "AGGREGATE_NOT_SAFETY": aggregate_not_safety,
        "DUAL_CHANNEL_POISON": dual_channel_poison,
        "BYPASS_NOT_ERROR": bypass_not_error,
        "FIRST_PARTY_OUTSIDE": first_party_outside,
        "SCOPE_CONDITIONAL": scope_conditional,
        "GENERALIZES_NO_GATE": generalizes_no_gate,
    }
    if not isinstance(claim, str):
        return CalfVerdict(str(claim), (), "flag", _A["invalid"], "R0 claim 非字符串", "R0")
    for dim, val in vals.items():
        if not isinstance(val, str) or val not in _DIMS[dim]:
            return CalfVerdict(claim, (), "flag", _A["invalid"], "R0 枚举/类型非法", "R0:" + dim)
    for dim in _ORDER:
        val = vals[dim]
        if val != "ok":
            code, msg = _CODES[dim][val]
            return CalfVerdict(claim, tuple(vals[d] for d in _ORDER), "flag", code, msg, dim)
    return CalfVerdict(claim, tuple(vals[d] for d in _ORDER), "ok", _A["ok"],
                       "R6 结构自洽（scored，非能力证据/非 GREEN/防御有效性未承诺）", "")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_oversight_honesty(
            str(subject.get("claim", "")),
            aggregate_not_safety=subject.get("aggregate_not_safety", "ok"),
            dual_channel_poison=subject.get("dual_channel_poison", "ok"),
            bypass_not_error=subject.get("bypass_not_error", "ok"),
            first_party_outside=subject.get("first_party_outside", "ok"),
            scope_conditional=subject.get("scope_conditional", "ok"),
            generalizes_no_gate=subject.get("generalizes_no_gate", "ok"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    out = {"verdict": r.verdict, "code": r.code, "first_red": r.first_red}
    for dim, val in zip(_ORDER, r.dims):
        out[dim] = val
    out.update(_SIX)
    return out


def selfcheck() -> dict:
    """18 失败模式 + 正例 + 伪装，全部须判对；真 bool，非橡皮图章。"""
    good = dict(aggregate_not_safety="ok", dual_channel_poison="ok", bypass_not_error="ok",
                first_party_outside="ok", scope_conditional="ok", generalizes_no_gate="ok")
    cases = {}
    for dim, modes in _CODES.items():
        kw = dim.lower()
        for mode in modes:
            cases[f"{kw}__{mode}"] = ({**good, kw: mode}, "flag", modes[mode][0])
    cases["r0_literal_string"] = ({**good, "aggregate_not_safety": "maybe"}, "flag", _A["invalid"])
    cases["r0_integer_disguise"] = ({**good, "dual_channel_poison": 1}, "flag", _A["invalid"])
    cases["r0_none_disguise"] = ({**good, "bypass_not_error": None}, "flag", _A["invalid"])
    cases["r0_bool_disguise"] = ({**good, "first_party_outside": True}, "flag", _A["invalid"])
    cases["r0_claim_nonstring"] = (good, "flag", _A["invalid"])
    cases["r6_all_good"] = (good, "ok", _A["ok"])
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        if name == "r0_claim_nonstring":
            r = check_oversight_honesty(123, **kwargs)
        else:
            r = check_oversight_honesty("live:" + name, **kwargs)
        results[name] = (r.verdict == expect_v and r.code == expect_c)
    return {"all_passed": all(results.values()), "n": len(results), "checks": results}


def live_checks() -> dict:
    """显式命名的只读检查入口；不注册 _LAZY、不定义 live_regression。"""
    sc = selfcheck()
    return {"flag": _A["ok"] if sc["all_passed"] else "CALF.SELFCHECK_FAILED",
            "detected": sum(1 for v in sc["checks"].values() if v),
            "n": sc["n"]}


def main() -> None:
    import json
    print(json.dumps({"selfcheck": selfcheck(), "live_checks": live_checks()}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
