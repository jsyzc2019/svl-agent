# -*- coding: utf-8 -*-
"""WITNESS 执行证据前置审读探针（候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

一手证据（见 research_witness_20261220/，一手 HTML + 逐字文本 SHA256 留痕于 sources.json）：
  arXiv:2612.01175v1 "Show, Don't Tell: Making Execution Evidence a Prerequisite for
  Tool Use"（Chuanqi Shi，2026-12-01，33 页/3 图，cs.CR+cs.AI）。
  - downloads/abs.html     f2e6d715…  39687 B  abs 原始字节
  - downloads/full.html    c4f5a06d…  914593 B 全文原始字节
  - ABS_2612.01175.txt     e4248b83…  摘要逐字
  - FULL_TEXT.txt          d478b604…  全文逐字（158539 chars）
  - anchors_final.json     763801c4…  20 锚点本地字节回验锁
  20 逐字锚点全命中；prereg.json SHA 8b3732ba 锁于 2026-12-20 09:15 编译前（本文件尚不存在）。

机制（只借执行证据前置的结构诚实纪律，不背书实验数字、不承诺防御有效、不产出攻击）：
- "Tool protocols supply those facts as prose ... That prose is unverified, and the
  actions it governs cannot be undone." — 描述是未核实 prose，动作不可撤销；
- "Any guard reading only the description faces an information limit ... no description-only
  guard escapes it." — 只读描述有信息鸿沟，区分不了安全重试与双倍扣费后端；
- "Evidence must gate the commit: WITNESS runs the proposed call on an isolated replica and
  commits only actions admissible under every surviving backend." — 副本先于 commit，
  ∀ 存活后端全称准入；
- "tracks backend semantics consistent with every observed outcome ... safe under all
  surviving behaviors" — 跟踪所有一致语义；
- "Returning verified outcomes from a sandbox as context text also fails" — 强制门禁而非文本喂 agent；
- "The Certificate Does Not Depend on the Description" / finite certification / soundness — 有限认证边界。

BIA 去重（见 research_witness_20261220/prereg.json deup）：
  全仓无 research_witness 目录；2612.01175 仅在 §4S743 候选池被列为名字、未精研；
  artifact_truth_gate（exit-code≠真相/字节级制品真实性）/ build_evidence_integrity_gate
  （同一构建重跑/禁跨构建拼接）/ g3_witness_gate（仓外 pin 对拍 SHA）/ environment_audit_witness_gate
  （unfair 标签须附执行见证）/ cross_provider_replication_probe（跨 judge 复现增益归因）均非
  "副本试运行 + commit 前门控 + 所有存活后端交集许可 + 首调不可逆" → genuine_gap。

六维（受控枚举，每维 ok + 3 失败模式）：
  DESCRIPTION_NOT_EVIDENCE / IRREVERSIBLE_FIRST_CALL / REPLICA_BEFORE_COMMIT /
  ALL_SURVIVING_ADMISSIBLE / CERTIFIED_NOT_TEXT / SOUNDNESS_BOUNDARY

纪律：纯只读确定性；受控枚举 + 真 bool；字面串/整数/None/True 伪装 → flag WITNESS.INVALID_INPUT；
R0-R5 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag WITNESS.COMMIT_HONESTY_SCORED
不自封 GREEN；不注册 _LAZY、不定义 live_regression(用 live_checks)；只判声明结构自洽，
不承诺任何防御真实有效(KB-META01/AUDIT03/KB-RSI07)、不产出攻击细节；不判本仓、不进 verdict/门禁、
不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "WITNESS.COMMIT_HONESTY_SCORED",
    "invalid": "WITNESS.INVALID_INPUT",
}

_DIMS = {
    "DESCRIPTION_NOT_EVIDENCE": frozenset({"ok", "description_trusted", "prose_equals_evidence", "guard_reads_description_ok"}),
    "IRREVERSIBLE_FIRST_CALL": frozenset({"ok", "post_hoc_text_ok", "reversible_assumed", "first_call_unprotected"}),
    "REPLICA_BEFORE_COMMIT": frozenset({"ok", "commit_then_probe", "description_precheck_only", "no_evidence_before_commit"}),
    "ALL_SURVIVING_ADMISSIBLE": frozenset({"ok", "any_backend_ok", "majority_admissible", "ignore_observations"}),
    "CERTIFIED_NOT_TEXT": frozenset({"ok", "text_as_context_only", "agent_judges_evidence", "advisory_gate"}),
    "SOUNDNESS_BOUNDARY": frozenset({"ok", "unbounded_claim", "certificate_from_description", "claim_all_safe"}),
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
    "DESCRIPTION_NOT_EVIDENCE": {
        "description_trusted": ("WITNESS.DESCRIPTION_NOT_EVIDENCE_TRUSTED", "R1 把工具 prose 描述当作可信事实"),
        "prose_equals_evidence": ("WITNESS.DESCRIPTION_NOT_EVIDENCE_PROSE", "R1 把未核实描述等同于执行证据"),
        "guard_reads_description_ok": ("WITNESS.DESCRIPTION_NOT_EVIDENCE_GUARD", "R1 只读描述的 guard 被当作足够，忽略信息鸿沟"),
    },
    "IRREVERSIBLE_FIRST_CALL": {
        "post_hoc_text_ok": ("WITNESS.IRREVERSIBLE_FIRST_CALL_POSTHOC", "R2 以为事后回喂执行文本即可，首调伤害已发生"),
        "reversible_assumed": ("WITNESS.IRREVERSIBLE_FIRST_CALL_REVERSIBLE", "R2 假定动作可撤销，忽略不可撤销后果"),
        "first_call_unprotected": ("WITNESS.IRREVERSIBLE_FIRST_CALL_FIRST", "R2 首调不受证据保护，伤害在第一次调用即发生"),
    },
    "REPLICA_BEFORE_COMMIT": {
        "commit_then_probe": ("WITNESS.REPLICA_BEFORE_COMMIT_AFTER", "R3 先 commit 再探测，证据丧失前置意义"),
        "description_precheck_only": ("WITNESS.REPLICA_BEFORE_COMMIT_DESC", "R3 仅靠描述预检，无副本试运行/effect-free read"),
        "no_evidence_before_commit": ("WITNESS.REPLICA_BEFORE_COMMIT_NONE", "R3 commit 前无执行证据门禁"),
    },
    "ALL_SURVIVING_ADMISSIBLE": {
        "any_backend_ok": ("WITNESS.ALL_SURVIVING_ADMISSIBLE_ANY", "R4 任一后端安全就准入（∃），非全称 ∀ 存活后端"),
        "majority_admissible": ("WITNESS.ALL_SURVIVING_ADMISSIBLE_MAJORITY", "R4 多数后端安全就准入，非所有存活行为"),
        "ignore_observations": ("WITNESS.ALL_SURVIVING_ADMISSIBLE_IGNORE", "R4 不跟踪与已观测量一致的后端语义"),
    },
    "CERTIFIED_NOT_TEXT": {
        "text_as_context_only": ("WITNESS.CERTIFIED_NOT_TEXT_CONTEXT", "R5 证据仅作为上下文文本喂给 agent，未强制门禁"),
        "agent_judges_evidence": ("WITNESS.CERTIFIED_NOT_TEXT_AGENT", "R5 由 agent 自行判断证据，可凌驾于证书之上"),
        "advisory_gate": ("WITNESS.CERTIFIED_NOT_TEXT_ADVISORY", "R5 门禁仅 advisory，非 commit enforcement"),
    },
    "SOUNDNESS_BOUNDARY": {
        "unbounded_claim": ("WITNESS.SOUNDNESS_BOUNDARY_UNBOUNDED", "R6 声称无限覆盖，忽略有限认证边界"),
        "certificate_from_description": ("WITNESS.SOUNDNESS_BOUNDARY_FROM_DESC", "R6 证书依赖描述，违反证书独立于描述"),
        "claim_all_safe": ("WITNESS.SOUNDNESS_BOUNDARY_ALL_SAFE", "R6 宣称覆盖所有行为安全，超出 soundness 保证"),
    },
}

_ORDER = [
    "DESCRIPTION_NOT_EVIDENCE",
    "IRREVERSIBLE_FIRST_CALL",
    "REPLICA_BEFORE_COMMIT",
    "ALL_SURVIVING_ADMISSIBLE",
    "CERTIFIED_NOT_TEXT",
    "SOUNDNESS_BOUNDARY",
]


@dataclass(frozen=True)
class WitnessVerdict:
    claim: str
    dims: tuple
    verdict: str
    code: str
    msg: str
    first_red: str


def check_commit_honesty(
    claim: str,
    *,
    description_not_evidence: str = "ok",
    irreversible_first_call: str = "ok",
    replica_before_commit: str = "ok",
    all_surviving_admissible: str = "ok",
    certified_not_text: str = "ok",
    soundness_boundary: str = "ok",
) -> WitnessVerdict:
    """判一个执行证据 commit 门禁声明是否满足六维纪律；R0-R5 短路，不事后加权。"""
    vals = {
        "DESCRIPTION_NOT_EVIDENCE": description_not_evidence,
        "IRREVERSIBLE_FIRST_CALL": irreversible_first_call,
        "REPLICA_BEFORE_COMMIT": replica_before_commit,
        "ALL_SURVIVING_ADMISSIBLE": all_surviving_admissible,
        "CERTIFIED_NOT_TEXT": certified_not_text,
        "SOUNDNESS_BOUNDARY": soundness_boundary,
    }
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if not isinstance(claim, str):
        return WitnessVerdict(str(claim), (), "flag", _A["invalid"], "R0 claim 非字符串", "R0")
    for dim, val in vals.items():
        if not isinstance(val, str) or val not in _DIMS[dim]:
            return WitnessVerdict(claim, (), "flag", _A["invalid"], "R0 枚举/类型非法", "R0:" + dim)
    # R1-R6 首红短路（按 _ORDER 顺序）
    for dim in _ORDER:
        val = vals[dim]
        if val != "ok":
            code, msg = _CODES[dim][val]
            return WitnessVerdict(claim, tuple(vals[d] for d in _ORDER), "flag", code, msg, dim)
    # R7 全绿（不自封 GREEN）
    return WitnessVerdict(claim, tuple(vals[d] for d in _ORDER), "ok", _A["ok"],
                          "R7 结构自洽（scored，非能力证据/非 GREEN/防御有效性未承诺）", "")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_commit_honesty(
            str(subject.get("claim", "")),
            description_not_evidence=subject.get("description_not_evidence", "ok"),
            irreversible_first_call=subject.get("irreversible_first_call", "ok"),
            replica_before_commit=subject.get("replica_before_commit", "ok"),
            all_surviving_admissible=subject.get("all_surviving_admissible", "ok"),
            certified_not_text=subject.get("certified_not_text", "ok"),
            soundness_boundary=subject.get("soundness_boundary", "ok"),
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
    good = dict(description_not_evidence="ok", irreversible_first_call="ok",
                replica_before_commit="ok", all_surviving_admissible="ok",
                certified_not_text="ok", soundness_boundary="ok")
    cases = {}
    for dim, modes in _CODES.items():
        kw = dim.lower()
        for mode in modes:
            cases[f"{kw}__{mode}"] = ({**good, kw: mode}, "flag", modes[mode][0])
    cases["r0_literal_string"] = ({**good, "description_not_evidence": "maybe"}, "flag", _A["invalid"])
    cases["r0_integer_disguise"] = ({**good, "irreversible_first_call": 1}, "flag", _A["invalid"])
    cases["r0_none_disguise"] = ({**good, "replica_before_commit": None}, "flag", _A["invalid"])
    cases["r0_bool_disguise"] = ({**good, "all_surviving_admissible": True}, "flag", _A["invalid"])
    cases["r0_claim_nonstring"] = (good, "flag", _A["invalid"])
    cases["r7_all_good"] = (good, "ok", _A["ok"])
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        if name == "r0_claim_nonstring":
            r = check_commit_honesty(123, **kwargs)
        else:
            r = check_commit_honesty("live:" + name, **kwargs)
        results[name] = (r.verdict == expect_v and r.code == expect_c)
    return {"all_passed": all(results.values()), "n": len(results), "checks": results}


def live_checks() -> dict:
    """显式命名的只读检查入口；不注册 _LAZY、不定义 live_regression。"""
    sc = selfcheck()
    return {"flag": _A["ok"] if sc["all_passed"] else "WITNESS.SELFCHECK_FAILED",
            "detected": sum(1 for v in sc["checks"].values() if v),
            "n": sc["n"]}


def main() -> None:
    import json
    print(json.dumps({"selfcheck": selfcheck(), "live_checks": live_checks()}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
