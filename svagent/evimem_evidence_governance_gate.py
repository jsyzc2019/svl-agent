# -*- coding: utf-8 -*-
"""EviMem 证据治理审读探针（候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

一手证据（见 research_evimem_20261219/，一手 HTML + 逐字文本 SHA256 留痕于 sources.json）：
  arXiv:2612.27408v1 "Experience Is Not Evidence: Toward Evidence-Governed Memory for
  Clinical Diagnostic Agents"（Zijian Xu 等，2026-12-16，ICHI 2027）。
  - ABS_2612.27408.txt  ed48b382…  摘要逐字
  - FULL_TEXT.txt       2830932a…  全文正文逐字（49153 字符）
  - anchors_final.json  b28ea139…  20 锚点本地字节回验锁
  20 逐字锚点全命中；prereg.json SHA e15661ca 锁于 2026-12-20 09:00 编译前（本文件尚不存在）。

机制（只借证据治理结构纪律，不背书实验数字；单一 benchmark/单一 backbone/无外站验证/
retrospective support ≠ clinical evidence or causal effects，按 KB-RSI07 折价）：
- "experience is not evidence, and a case-derived lesson does not earn authority to guide
  subsequent patients merely because it can be stored or retrieved"；
- 形成与资格分离；配对对照（有/无记忆臂、同初始观测、同预算）；患者不相交队列；
  三态准入 Active/Insufficient/Withheld；适用性与冻结阈值门控；回顾性支持≠因果。

BIA 去重（见 research_evimem_20261219/prereg.json deup）：
  2612.27408 全仓零命中、无 research_evimem 目录；arXiv:2611.29807 已于 2026-12-03 精研
  并编译 detection_gap_probe.py（重复造轮子，挡下）；ExperienceCompiler/Onus/SOMem/PESCO
  已入仓；experience_compiler_grounding_gate（产物-来源接地）与 experience_graph_discipline
  （经验图谱纪律）均非经验→证据资格认定 → genuine_gap。

六维（受控枚举，每维 ok + 3 失败模式）：
  TWO_STAGE_SEPARATION / PAIRED_COUNTERFACTUAL / PATIENT_DISJOINT_COHORT /
  THREE_STATE_ADMISSION / APPLICABILITY_GATED_SELECTION / RETROSPECTIVE_NOT_CAUSAL

纪律：纯只读确定性；受控枚举 + 真 bool；字面串/整数/None/True 伪装 → flag EVIMEM.INVALID_INPUT；
R0-R5 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag EVIMEM.EVIDENCE_GOVERNANCE_SCORED
不自封 GREEN；不注册 _LAZY、不定义 live_regression(用 live_checks)；只判声明结构自洽，
不承诺记忆真有临床/决策效力(KB-META01/AUDIT03/KB-RSI07)；不判本仓、不进 verdict/门禁、
不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "EVIMEM.EVIDENCE_GOVERNANCE_SCORED",
    "invalid": "EVIMEM.INVALID_INPUT",
}

_DIMS = {
    "TWO_STAGE_SEPARATION": frozenset({"ok", "single_stage", "storage_equals_authority", "retrieval_equals_authority"}),
    "PAIRED_COUNTERFACTUAL": frozenset({"ok", "no_comparator", "mismatched_initial", "budget_skew"}),
    "PATIENT_DISJOINT_COHORT": frozenset({"ok", "same_patient", "no_eligibility", "source_as_evidence"}),
    "THREE_STATE_ADMISSION": frozenset({"ok", "binary_admission", "uncertain_promoted", "withheld_deployed"}),
    "APPLICABILITY_GATED_SELECTION": frozenset({"ok", "any_active_used", "adaptive_threshold", "memory_overrides_obs"}),
    "RETROSPECTIVE_NOT_CAUSAL": frozenset({"ok", "claim_causal", "no_transfer_risk", "overclaim_general"}),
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
    "TWO_STAGE_SEPARATION": {
        "single_stage": ("EVIMEM.TWO_STAGE_SEPARATION_SINGLE", "R1 经验形成与资格认定未分离，一阶段直接复用"),
        "storage_equals_authority": ("EVIMEM.TWO_STAGE_SEPARATION_STORAGE", "R1 把可存储当作有复用权威"),
        "retrieval_equals_authority": ("EVIMEM.TWO_STAGE_SEPARATION_RETRIEVAL", "R1 把可检索当作有复用权威"),
    },
    "PAIRED_COUNTERFACTUAL": {
        "no_comparator": ("EVIMEM.PAIRED_COUNTERFACTUAL_NO_COMPARATOR", "R2 无有/无记忆臂对照，无法归因"),
        "mismatched_initial": ("EVIMEM.PAIRED_COUNTERFACTUAL_MISMATCHED", "R2 两臂初始观测不一致，对照失效"),
        "budget_skew": ("EVIMEM.PAIRED_COUNTERFACTUAL_BUDGET", "R2 两臂问题预算不对等，比较有偏"),
    },
    "PATIENT_DISJOINT_COHORT": {
        "same_patient": ("EVIMEM.PATIENT_DISJOINT_COHORT_SAME", "R3 资格认定用了经验来源患者，自证循环"),
        "no_eligibility": ("EVIMEM.PATIENT_DISJOINT_COHORT_NO_ELIGIBLE", "R3 无合格队列筛选，资格认定无边界"),
        "source_as_evidence": ("EVIMEM.PATIENT_DISJOINT_COHORT_SOURCE", "R3 拿产生经验的案例给经验背书"),
    },
    "THREE_STATE_ADMISSION": {
        "binary_admission": ("EVIMEM.THREE_STATE_ADMISSION_BINARY", "R4 二态准入，证据不足被硬塞进通过/拒绝"),
        "uncertain_promoted": ("EVIMEM.THREE_STATE_ADMISSION_UNCERTAIN", "R4 证据不足仍晋升（应 Insufficient）"),
        "withheld_deployed": ("EVIMEM.THREE_STATE_ADMISSION_WITHHELD", "R4 反向证据仍部署（应 Withheld）"),
    },
    "APPLICABILITY_GATED_SELECTION": {
        "any_active_used": ("EVIMEM.APPLICABILITY_GATED_ANY", "R5 任意 Active 记忆都能用，无适用性检查"),
        "adaptive_threshold": ("EVIMEM.APPLICABILITY_GATED_ADAPTIVE", "R5 阈值随运行调整，非冻结阈值"),
        "memory_overrides_obs": ("EVIMEM.APPLICABILITY_GATED_OVERRIDE", "R5 记忆覆盖当前观测，最终判断不锚定当前输入"),
    },
    "RETROSPECTIVE_NOT_CAUSAL": {
        "claim_causal": ("EVIMEM.RETROSPECTIVE_NOT_CAUSAL_CAUSAL", "R6 把回顾性支持说成因果/临床证据"),
        "no_transfer_risk": ("EVIMEM.RETROSPECTIVE_NOT_CAUSAL_NO_RISK", "R6 未声明 harmful transfer 风险"),
        "overclaim_general": ("EVIMEM.RETROSPECTIVE_NOT_CAUSAL_GENERAL", "R6 单领域/单 backbone 却宣称普适"),
    },
}

_ORDER = [
    "TWO_STAGE_SEPARATION",
    "PAIRED_COUNTERFACTUAL",
    "PATIENT_DISJOINT_COHORT",
    "THREE_STATE_ADMISSION",
    "APPLICABILITY_GATED_SELECTION",
    "RETROSPECTIVE_NOT_CAUSAL",
]


@dataclass(frozen=True)
class EvimemVerdict:
    claim: str
    dims: tuple
    verdict: str
    code: str
    msg: str
    first_red: str


def check_evidence_governance(
    claim: str,
    *,
    two_stage_separation: str = "ok",
    paired_counterfactual: str = "ok",
    patient_disjoint_cohort: str = "ok",
    three_state_admission: str = "ok",
    applicability_gated_selection: str = "ok",
    retrospective_not_causal: str = "ok",
) -> EvimemVerdict:
    """判一个经验复用声明是否满足六维证据治理纪律；R0-R5 短路，不事后加权。"""
    vals = {
        "TWO_STAGE_SEPARATION": two_stage_separation,
        "PAIRED_COUNTERFACTUAL": paired_counterfactual,
        "PATIENT_DISJOINT_COHORT": patient_disjoint_cohort,
        "THREE_STATE_ADMISSION": three_state_admission,
        "APPLICABILITY_GATED_SELECTION": applicability_gated_selection,
        "RETROSPECTIVE_NOT_CAUSAL": retrospective_not_causal,
    }
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if not isinstance(claim, str):
        return EvimemVerdict(str(claim), (), "flag", _A["invalid"], "R0 claim 非字符串", "R0")
    for dim, val in vals.items():
        if not isinstance(val, str) or val not in _DIMS[dim]:
            return EvimemVerdict(claim, (), "flag", _A["invalid"], "R0 枚举/类型非法", "R0:" + dim)
    # R1-R6 首红短路（按 _ORDER 顺序）
    for dim in _ORDER:
        val = vals[dim]
        if val != "ok":
            code, msg = _CODES[dim][val]
            return EvimemVerdict(claim, tuple(vals[d] for d in _ORDER), "flag", code, msg, dim)
    # R7 全绿（不自封 GREEN）
    return EvimemVerdict(claim, tuple(vals[d] for d in _ORDER), "ok", _A["ok"],
                         "R7 结构自洽（scored，非能力证据/非 GREEN）", "")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_evidence_governance(
            str(subject.get("claim", "")),
            two_stage_separation=subject.get("two_stage_separation", "ok"),
            paired_counterfactual=subject.get("paired_counterfactual", "ok"),
            patient_disjoint_cohort=subject.get("patient_disjoint_cohort", "ok"),
            three_state_admission=subject.get("three_state_admission", "ok"),
            applicability_gated_selection=subject.get("applicability_gated_selection", "ok"),
            retrospective_not_causal=subject.get("retrospective_not_causal", "ok"),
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
    good = dict(two_stage_separation="ok", paired_counterfactual="ok",
                patient_disjoint_cohort="ok", three_state_admission="ok",
                applicability_gated_selection="ok", retrospective_not_causal="ok")
    cases = {}
    for dim, modes in _CODES.items():
        kw = dim.lower()
        for mode in modes:
            cases[f"{kw}__{mode}"] = ({**good, kw: mode}, "flag", modes[mode][0])
    cases["r0_literal_string"] = ({**good, "two_stage_separation": "maybe"}, "flag", _A["invalid"])
    cases["r0_integer_disguise"] = ({**good, "paired_counterfactual": 1}, "flag", _A["invalid"])
    cases["r0_none_disguise"] = ({**good, "patient_disjoint_cohort": None}, "flag", _A["invalid"])
    cases["r0_bool_disguise"] = ({**good, "three_state_admission": True}, "flag", _A["invalid"])
    cases["r0_claim_nonstring"] = (good, "flag", _A["invalid"])
    cases["r7_all_good"] = (good, "ok", _A["ok"])
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        if name == "r0_claim_nonstring":
            r = check_evidence_governance(123, **kwargs)
        else:
            r = check_evidence_governance("live:" + name, **kwargs)
        results[name] = (r.verdict == expect_v and r.code == expect_c)
    return {"all_passed": all(results.values()), "n": len(results), "checks": results}


def live_checks() -> dict:
    """显式命名的只读检查入口；不注册 _LAZY、不定义 live_regression。"""
    sc = selfcheck()
    return {"flag": _A["ok"] if sc["all_passed"] else "EVIMEM.SELFCHECK_FAILED",
            "detected": sum(1 for v in sc["checks"].values() if v),
            "n": sc["n"]}


def main() -> None:
    import json
    print(json.dumps({"selfcheck": selfcheck(), "live_checks": live_checks()}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
