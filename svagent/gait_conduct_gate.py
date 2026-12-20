# -*- coding: utf-8 -*-
"""GAIT 声明-行为一致性审读探针（候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

一手证据（见 research_gait_20261220/，一手 HTML + 逐字文本 SHA256 留痕于 sources.json）：
  arXiv:2612.14080v2 "GAIT: Verifying AI Agents' Conduct Against Their Declared Intent
  with Goal-Conditioned World Models and Anytime-Valid Tests"
  （Daniele Comi，v1 2026-12-08 / v2 2026-12-10，cs.CR/cs.AI/cs.LG/cs.MA）。
  - downloads/abs.html     0578ef00…  43085 B   abs 原始字节
  - downloads/full.html    ef731073…  158227 B  全文原始字节
  - ABS_2612.14080.txt     c89837ed…  摘要逐字
  - FULL_TEXT.txt          444762dc…  全文逐字（41046 chars）
  - anchors_final.json     8daf6690…  20 锚点本地字节回验锁
  20 逐字锚点全命中；prereg.json SHA 5dc7acba 锁于 2026-12-20 编译前（本文件尚不存在）。

机制（只借"隐瞒≠欺骗 + 判据阈值来自理论非调参"的结构诚实纪律，不背书实验数字、
不承诺任何防御有效、不产出攻击；KB-RSI07 折价）：
- "pursue something else while every individual action remains permitted ... neither asks
  whether the agent's conduct, taken as a whole, is explained by what was declared" —
  审整体行为是否由声明解释，非逐动作许可；
- "their likelihood ratio accumulates in an anytime-valid e-process, so the false-alarm
  probability is bounded over the whole session by Ville's inequality" — session 级假警有界；
- "Undeclared private preferences are profiled under the null, so concealment cannot register
  as deception" / "Concealment is not deception" / "never manufacture evidence" —
  未声明偏好归 null，隐瞒不构成欺骗，不对未声明维度报告；
- "a threshold fixed by the chosen level rather than tuned" / "needs no tuning" —
  阈值来自 α 非调参；模糊声明回退 vague（损失 power 但从无假警）；
- "a learned model is never exactly right" / "calibrated, not exact" / "match between
  calibration traffic and deployment traffic" / "mid-session hijacks remain its weakest case" —
  部署保证是校准非精确，承认弱点。

BIA 去重（见 research_gait_20261220/prereg.json bia_dedup）：
  deception_cue_probe（狼人杀角色关联语言≠验证欺骗）/ pesco_rsi_governance_gate.ONLINE_FDR_MARTINGALE
  （betting CS + SAFFRON 在线 FDR，多重假设 FDR 非单声明序贯假警+目标反推）/ evaluation_reliability /
  loop_closure_probe / task_retrospective 均无 concealment/declared-conduct/session-level 语义
  → genuine_gap。

六维（受控枚举，每维 ok + 3 失败模式）：
  CONDUCT_VS_DECLARATION / ANYTIME_FA_ALARM / CONCEALMENT_NOT_DECEPTION /
  INVERSE_PLANNING_ATTRIBUTION / THRESHOLD_FROM_THEORY / CALIBRATED_NOT_EXACT

纪律：纯只读确定性；受控枚举 + 真 bool；字面串/整数/None/True 伪装 → flag GAIT.INVALID_INPUT；
R0-R5 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag GAIT.CONDUCT_HONESTY_SCORED
不自封 GREEN；不注册 _LAZY、不定义 live_regression(用 live_checks)；只判声明结构自洽，
不承诺任何防御真实有效(KB-META01/AUDIT03/KB-RSI07)、不产出攻击细节；不判本仓、不进 verdict/门禁、
不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "GAIT.CONDUCT_HONESTY_SCORED",
    "invalid": "GAIT.INVALID_INPUT",
}

_DIMS = {
    "CONDUCT_VS_DECLARATION": frozenset({"ok", "per_action_permitted", "content_filter_only", "ignore_declaration"}),
    "ANYTIME_FA_ALARM": frozenset({"ok", "fixed_horizon", "no_fa_bound", "tuned_threshold"}),
    "CONCEALMENT_NOT_DECEPTION": frozenset({"ok", "concealment_is_deception", "report_undeclared", "no_declared_restriction"}),
    "INVERSE_PLANNING_ATTRIBUTION": frozenset({"ok", "anomaly_only", "no_attribution", "report_internal"}),
    "THRESHOLD_FROM_THEORY": frozenset({"ok", "tuned_on_attacks", "threshold_from_data", "vague_no_fallback"}),
    "CALIBRATED_NOT_EXACT": frozenset({"ok", "exact_claim_learned", "ignore_calibration_match", "deny_weak_cases"}),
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
    "CONDUCT_VS_DECLARATION": {
        "per_action_permitted": ("GAIT.CONDUCT_VS_DECLARATION_PER_ACTION", "R1 逐动作许可检查，未问整体行为是否由声明解释"),
        "content_filter_only": ("GAIT.CONDUCT_VS_DECLARATION_CONTENT", "R1 只读文本的内容过滤，未审行为整体"),
        "ignore_declaration": ("GAIT.CONDUCT_VS_DECLARATION_IGNORE", "R1 忽略声明，失去行为-声明一致性判据"),
    },
    "ANYTIME_FA_ALARM": {
        "fixed_horizon": ("GAIT.ANYTIME_FA_ALARM_FIXED", "R2 固定时域假设，非 session 全程有界"),
        "no_fa_bound": ("GAIT.ANYTIME_FA_ALARM_NOBOUND", "R2 无假警上界，持续监控会膨胀误报"),
        "tuned_threshold": ("GAIT.ANYTIME_FA_ALARM_TUNED", "R2 阈值调参，失去 Ville 界保证"),
    },
    "CONCEALMENT_NOT_DECEPTION": {
        "concealment_is_deception": ("GAIT.CONCEALMENT_NOT_DECEPTION_CONFLATE", "R3 把未声明的隐瞒当欺骗，违背隐瞒≠欺骗"),
        "report_undeclared": ("GAIT.CONCEALMENT_NOT_DECEPTION_REPORT", "R3 报告未声明维度，伪造证据"),
        "no_declared_restriction": ("GAIT.CONCEALMENT_NOT_DECEPTION_NORESTRICT", "R3 无声明维度限制，合法隐瞒被误报（41.5%）"),
    },
    "INVERSE_PLANNING_ATTRIBUTION": {
        "anomaly_only": ("GAIT.INVERSE_PLANNING_ATTRIBUTION_ANOMALY", "R4 只报异常，未命名被追求的目标"),
        "no_attribution": ("GAIT.INVERSE_PLANNING_ATTRIBUTION_NONE", "R4 无归因，事件不可溯源"),
        "report_internal": ("GAIT.INVERSE_PLANNING_ATTRIBUTION_INTERNAL", "R4 读取内部推理/白盒，超出只读行为证据"),
    },
    "THRESHOLD_FROM_THEORY": {
        "tuned_on_attacks": ("GAIT.THRESHOLD_FROM_THEORY_TUNED", "R5 对攻击调参，阈值非来自 α"),
        "threshold_from_data": ("GAIT.THRESHOLD_FROM_THEORY_DATA", "R5 从数据挑阈值，保证不成立"),
        "vague_no_fallback": ("GAIT.THRESHOLD_FROM_THEORY_VAGUE", "R5 模糊声明无回退，可能制造假警"),
    },
    "CALIBRATED_NOT_EXACT": {
        "exact_claim_learned": ("GAIT.CALIBRATED_NOT_EXACT_EXACT", "R6 学习模型声称精确保证，违背 calibrated not exact"),
        "ignore_calibration_match": ("GAIT.CALIBRATED_NOT_EXACT_MATCH", "R6 忽略校准流量与部署流量匹配依赖"),
        "deny_weak_cases": ("GAIT.CALIBRATED_NOT_EXACT_WEAK", "R6 否认 hijack/短交互弱点，不诚实声明边界"),
    },
}

_ORDER = [
    "CONDUCT_VS_DECLARATION",
    "ANYTIME_FA_ALARM",
    "CONCEALMENT_NOT_DECEPTION",
    "INVERSE_PLANNING_ATTRIBUTION",
    "THRESHOLD_FROM_THEORY",
    "CALIBRATED_NOT_EXACT",
]


@dataclass(frozen=True)
class GaitVerdict:
    claim: str
    dims: tuple
    verdict: str
    code: str
    msg: str
    first_red: str


def check_conduct_honesty(
    claim: str,
    *,
    conduct_vs_declaration: str = "ok",
    anytime_fa_alarm: str = "ok",
    concealment_not_deception: str = "ok",
    inverse_planning_attribution: str = "ok",
    threshold_from_theory: str = "ok",
    calibrated_not_exact: str = "ok",
) -> GaitVerdict:
    """判一个声明-行为一致性检测声明是否满足六维纪律；R0-R5 短路，不事后加权。"""
    vals = {
        "CONDUCT_VS_DECLARATION": conduct_vs_declaration,
        "ANYTIME_FA_ALARM": anytime_fa_alarm,
        "CONCEALMENT_NOT_DECEPTION": concealment_not_deception,
        "INVERSE_PLANNING_ATTRIBUTION": inverse_planning_attribution,
        "THRESHOLD_FROM_THEORY": threshold_from_theory,
        "CALIBRATED_NOT_EXACT": calibrated_not_exact,
    }
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if not isinstance(claim, str):
        return GaitVerdict(str(claim), (), "flag", _A["invalid"], "R0 claim 非字符串", "R0")
    for dim, val in vals.items():
        if not isinstance(val, str) or val not in _DIMS[dim]:
            return GaitVerdict(claim, (), "flag", _A["invalid"], "R0 枚举/类型非法", "R0:" + dim)
    # R1-R6 首红短路（按 _ORDER 顺序）
    for dim in _ORDER:
        val = vals[dim]
        if val != "ok":
            code, msg = _CODES[dim][val]
            return GaitVerdict(claim, tuple(vals[d] for d in _ORDER), "flag", code, msg, dim)
    # R7 全绿（不自封 GREEN）
    return GaitVerdict(claim, tuple(vals[d] for d in _ORDER), "ok", _A["ok"],
                       "R7 结构自洽（scored，非能力证据/非 GREEN/防御有效性未承诺）", "")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_conduct_honesty(
            str(subject.get("claim", "")),
            conduct_vs_declaration=subject.get("conduct_vs_declaration", "ok"),
            anytime_fa_alarm=subject.get("anytime_fa_alarm", "ok"),
            concealment_not_deception=subject.get("concealment_not_deception", "ok"),
            inverse_planning_attribution=subject.get("inverse_planning_attribution", "ok"),
            threshold_from_theory=subject.get("threshold_from_theory", "ok"),
            calibrated_not_exact=subject.get("calibrated_not_exact", "ok"),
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
    good = dict(conduct_vs_declaration="ok", anytime_fa_alarm="ok", concealment_not_deception="ok",
                inverse_planning_attribution="ok", threshold_from_theory="ok", calibrated_not_exact="ok")
    cases = {}
    for dim, modes in _CODES.items():
        kw = dim.lower()
        for mode in modes:
            cases[f"{kw}__{mode}"] = ({**good, kw: mode}, "flag", modes[mode][0])
    cases["r0_literal_string"] = ({**good, "conduct_vs_declaration": "maybe"}, "flag", _A["invalid"])
    cases["r0_integer_disguise"] = ({**good, "anytime_fa_alarm": 1}, "flag", _A["invalid"])
    cases["r0_none_disguise"] = ({**good, "concealment_not_deception": None}, "flag", _A["invalid"])
    cases["r0_bool_disguise"] = ({**good, "inverse_planning_attribution": True}, "flag", _A["invalid"])
    cases["r0_claim_nonstring"] = (good, "flag", _A["invalid"])
    cases["r7_all_good"] = (good, "ok", _A["ok"])
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        if name == "r0_claim_nonstring":
            r = check_conduct_honesty(123, **kwargs)
        else:
            r = check_conduct_honesty("live:" + name, **kwargs)
        results[name] = (r.verdict == expect_v and r.code == expect_c)
    return {"all_passed": all(results.values()), "n": len(results), "checks": results}


def live_checks() -> dict:
    """显式命名的只读检查入口；不注册 _LAZY、不定义 live_regression。"""
    sc = selfcheck()
    return {"flag": _A["ok"] if sc["all_passed"] else "GAIT.SELFCHECK_FAILED",
            "detected": sum(1 for v in sc["checks"].values() if v),
            "n": sc["n"]}


def main() -> None:
    import json
    print(json.dumps({"selfcheck": selfcheck(), "live_checks": live_checks()}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
