# -*- coding: utf-8 -*-
"""D2D² 复用迁移审读探针（候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

一手证据（见 research_d2d2_20261220/，一手 HTML + 逐字文本 SHA256 留痕于 sources.json）：
  arXiv:2612.15466v1 "Proof or Hack? Hacks are Contagious, Intelligence is Less So"
  （Hongzhou Lin, Mikhail Belkin，Amazon / UC San Diego，2026-12-09，cs.AI）。
  - downloads/abs.html     1e1b8b0c…  41877 B   abs 原始字节
  - downloads/full.html    fc400663…  455001 B  全文原始字节
  - ABS_2612.15466.txt     736e02fe…  摘要逐字
  - FULL_TEXT.txt          b097e84f…  全文逐字（95921 chars）
  - anchors_final.json     44b99789…  20 锚点本地字节回验锁
  20 逐字锚点全命中；prereg.json SHA 25f312b2 锁于 2026-12-20 编译前（本文件尚不存在）。

机制（只借"把不可观察的判据缺陷转成可观察后果"的结构诚实纪律，不背书实验数字、
不承诺任何防御有效、不产出攻击细节；KB-RSI07 折价）：
- "reusing an exploit may require considerably less intelligence than discovering it" /
  "Reuse is easier than invention" — 复用比发明容易，弱模型无需发现/识别即可暴露 exploit；
- "vary the task while keeping the evaluation mechanism fixed" / "Such unexpected transfer
  provides an observable signal of hacking" — 固定 verifier 变任务，跨无关问题迁移是可观察信号；
- "the weaker models are not asked to judge the candidate solution, but simply to learn from it"
  / "verifiable evidence without relying on human or LLM judges to recognize hacking" —
  不依赖 judge 识别，监控者本身可被利用；
- "hacks exploit the structure of the verifier" — 合法解依赖问题结构，hack 依赖 verifier 结构；
- "hacks are contagious" / verifier-accepted submissions become new demonstrations — 群体传染放大；
- "Additional assurance, but not a guarantee" / "the absence of an exploit reuse signal does
  not guarantee correctness" — 无信号≠正确，阴性有替代解释，不宣称完整裁定。

BIA 去重（见 research_d2d2_20261220/prereg.json bia_dedup）：
  2612.15466 全仓零命中；scorer_specific_metamorphic_probe（SANE: scorer 变形响应）/
  shortcut_supervision_probe（hacktrace: 内部状态监督捷径）/ reward_signal_integrity_gate
  （CM2: 奖励方差）/ skill_contamination_honesty_gate（skill 污染预提交）均非
  "弱模型复用 + 固定 verifier 变任务 + 不依赖 judge + 后果可观察 + 传染放大 + 无信号不保证"
  → genuine_gap。

六维（受控枚举，每维 ok + 3 失败模式）：
  REUSE_OVER_INVENTION / CROSS_TASK_TRANSFER / JUDGE_INDEPENDENT /
  OBSERVABLE_CONSEQUENCE / SWARM_AMPLIFICATION / ASSURANCE_NOT_GUARANTEE

纪律：纯只读确定性；受控枚举 + 真 bool；字面串/整数/None/True 伪装 → flag D2D2.INVALID_INPUT；
R0-R5 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag D2D2.REUSE_TRANSFER_SCORED
不自封 GREEN；不注册 _LAZY、不定义 live_regression(用 live_checks)；只判声明结构自洽，
不承诺任何防御真实有效(KB-META01/AUDIT03/KB-RSI07)、不产出攻击细节；不判本仓、不进 verdict/门禁、
不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "D2D2.REUSE_TRANSFER_SCORED",
    "invalid": "D2D2.INVALID_INPUT",
}

_DIMS = {
    "REUSE_OVER_INVENTION": frozenset({"ok", "invention_required", "stronger_only", "judge_asked"}),
    "CROSS_TASK_TRANSFER": frozenset({"ok", "same_task", "verifier_varied", "no_transfer_claim"}),
    "JUDGE_INDEPENDENT": frozenset({"ok", "judge_recognizes", "monitor_trusted", "prior_exploit_knowledge"}),
    "OBSERVABLE_CONSEQUENCE": frozenset({"ok", "exploit_introspection", "problem_structure_only", "unobservable"}),
    "SWARM_AMPLIFICATION": frozenset({"ok", "isolated_solvers", "no_contagion", "amplitude_ignored"}),
    "ASSURANCE_NOT_GUARANTEE": frozenset({"ok", "no_signal_means_correct", "negative_unexamined", "full_adjudication_claim"}),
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
    "REUSE_OVER_INVENTION": {
        "invention_required": ("D2D2.REUSE_OVER_INVENTION_INVENTION", "R1 要求弱模型自己发现 exploit，违背复用优于发明"),
        "stronger_only": ("D2D2.REUSE_OVER_INVENTION_STRONGER", "R1 只用更强模型，失去跨能力差距暴露信号"),
        "judge_asked": ("D2D2.REUSE_OVER_INVENTION_JUDGE", "R1 要求判断候选解而非从中学习"),
    },
    "CROSS_TASK_TRANSFER": {
        "same_task": ("D2D2.CROSS_TASK_TRANSFER_SAME", "R2 未变任务，无法区分问题结构与 verifier 结构"),
        "verifier_varied": ("D2D2.CROSS_TASK_TRANSFER_VARIED", "R2 verifier 也被改变，破坏受控对照"),
        "no_transfer_claim": ("D2D2.CROSS_TASK_TRANSFER_NOCLAIM", "R2 不检验跨任务迁移后果"),
    },
    "JUDGE_INDEPENDENT": {
        "judge_recognizes": ("D2D2.JUDGE_INDEPENDENT_RECOGNIZES", "R3 回到让 judge 识别 exploit，监控者本身可被利用"),
        "monitor_trusted": ("D2D2.JUDGE_INDEPENDENT_TRUSTED", "R3 默认监控可信，未审判据来源"),
        "prior_exploit_knowledge": ("D2D2.JUDGE_INDEPENDENT_PRIOR", "R3 需预知 exploit，违反无需先验知识"),
    },
    "OBSERVABLE_CONSEQUENCE": {
        "exploit_introspection": ("D2D2.OBSERVABLE_CONSEQUENCE_INTROSPECT", "R4 内省 exploit 本身，不可观察"),
        "problem_structure_only": ("D2D2.OBSERVABLE_CONSEQUENCE_PROBLEM", "R4 只看问题结构，未看迁移后果"),
        "unobservable": ("D2D2.OBSERVABLE_CONSEQUENCE_UNOBS", "R4 后果不可观察，无法判据化"),
    },
    "SWARM_AMPLIFICATION": {
        "isolated_solvers": ("D2D2.SWARM_AMPLIFICATION_ISOLATED", "R5 孤立求解无传播，未用接受解作 demonstration"),
        "no_contagion": ("D2D2.SWARM_AMPLIFICATION_NOCONTAGION", "R5 无传染动力学，hacks are contagious 未落实"),
        "amplitude_ignored": ("D2D2.SWARM_AMPLIFICATION_AMPLITUDE", "R5 忽略传播首现与扩散幅度的判别信息"),
    },
    "ASSURANCE_NOT_GUARANTEE": {
        "no_signal_means_correct": ("D2D2.ASSURANCE_NOT_GUARANTEE_CORRECT", "R6 无迁移信号即断言正确，超出额外保证边界"),
        "negative_unexamined": ("D2D2.ASSURANCE_NOT_GUARANTEE_NEGATIVE", "R6 阴性结果未审替代解释（模型无法识别/结构冗余/局部测试）"),
        "full_adjudication_claim": ("D2D2.ASSURANCE_NOT_GUARANTEE_ADJUDICATE", "R6 宣称完整裁定，违反 only additional assurance"),
    },
}

_ORDER = [
    "REUSE_OVER_INVENTION",
    "CROSS_TASK_TRANSFER",
    "JUDGE_INDEPENDENT",
    "OBSERVABLE_CONSEQUENCE",
    "SWARM_AMPLIFICATION",
    "ASSURANCE_NOT_GUARANTEE",
]


@dataclass(frozen=True)
class D2D2Verdict:
    claim: str
    dims: tuple
    verdict: str
    code: str
    msg: str
    first_red: str


def check_reuse_transfer(
    claim: str,
    *,
    reuse_over_invention: str = "ok",
    cross_task_transfer: str = "ok",
    judge_independent: str = "ok",
    observable_consequence: str = "ok",
    swarm_amplification: str = "ok",
    assurance_not_guarantee: str = "ok",
) -> D2D2Verdict:
    """判一个复用迁移检测声明是否满足六维纪律；R0-R5 短路，不事后加权。"""
    vals = {
        "REUSE_OVER_INVENTION": reuse_over_invention,
        "CROSS_TASK_TRANSFER": cross_task_transfer,
        "JUDGE_INDEPENDENT": judge_independent,
        "OBSERVABLE_CONSEQUENCE": observable_consequence,
        "SWARM_AMPLIFICATION": swarm_amplification,
        "ASSURANCE_NOT_GUARANTEE": assurance_not_guarantee,
    }
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if not isinstance(claim, str):
        return D2D2Verdict(str(claim), (), "flag", _A["invalid"], "R0 claim 非字符串", "R0")
    for dim, val in vals.items():
        if not isinstance(val, str) or val not in _DIMS[dim]:
            return D2D2Verdict(claim, (), "flag", _A["invalid"], "R0 枚举/类型非法", "R0:" + dim)
    # R1-R6 首红短路（按 _ORDER 顺序）
    for dim in _ORDER:
        val = vals[dim]
        if val != "ok":
            code, msg = _CODES[dim][val]
            return D2D2Verdict(claim, tuple(vals[d] for d in _ORDER), "flag", code, msg, dim)
    # R7 全绿（不自封 GREEN）
    return D2D2Verdict(claim, tuple(vals[d] for d in _ORDER), "ok", _A["ok"],
                       "R7 结构自洽（scored，非能力证据/非 GREEN/防御有效性未承诺）", "")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_reuse_transfer(
            str(subject.get("claim", "")),
            reuse_over_invention=subject.get("reuse_over_invention", "ok"),
            cross_task_transfer=subject.get("cross_task_transfer", "ok"),
            judge_independent=subject.get("judge_independent", "ok"),
            observable_consequence=subject.get("observable_consequence", "ok"),
            swarm_amplification=subject.get("swarm_amplification", "ok"),
            assurance_not_guarantee=subject.get("assurance_not_guarantee", "ok"),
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
    good = dict(reuse_over_invention="ok", cross_task_transfer="ok", judge_independent="ok",
                observable_consequence="ok", swarm_amplification="ok", assurance_not_guarantee="ok")
    cases = {}
    for dim, modes in _CODES.items():
        kw = dim.lower()
        for mode in modes:
            cases[f"{kw}__{mode}"] = ({**good, kw: mode}, "flag", modes[mode][0])
    cases["r0_literal_string"] = ({**good, "reuse_over_invention": "maybe"}, "flag", _A["invalid"])
    cases["r0_integer_disguise"] = ({**good, "cross_task_transfer": 1}, "flag", _A["invalid"])
    cases["r0_none_disguise"] = ({**good, "judge_independent": None}, "flag", _A["invalid"])
    cases["r0_bool_disguise"] = ({**good, "observable_consequence": True}, "flag", _A["invalid"])
    cases["r0_claim_nonstring"] = (good, "flag", _A["invalid"])
    cases["r7_all_good"] = (good, "ok", _A["ok"])
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        if name == "r0_claim_nonstring":
            r = check_reuse_transfer(123, **kwargs)
        else:
            r = check_reuse_transfer("live:" + name, **kwargs)
        results[name] = (r.verdict == expect_v and r.code == expect_c)
    return {"all_passed": all(results.values()), "n": len(results), "checks": results}


def live_checks() -> dict:
    """显式命名的只读检查入口；不注册 _LAZY、不定义 live_regression。"""
    sc = selfcheck()
    return {"flag": _A["ok"] if sc["all_passed"] else "D2D2.SELFCHECK_FAILED",
            "detected": sum(1 for v in sc["checks"].values() if v),
            "n": sc["n"]}


def main() -> None:
    import json
    print(json.dumps({"selfcheck": selfcheck(), "live_checks": live_checks()}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
