""" assumption-lineage / scoped-validity 只读体检探针（arXiv:2612.13350v2 借鉴）。

机制出处（详见 SAFARI_ASSUMPTION_LINEAGE_20261212.md + audit_assumption_lineage_20261212/）：
《The Hegel Machine: Epistemic Recursive Self-Improvement Where the History of
Assumptions Is the Theory Itself》(arXiv:2612.13350v2)，一手取证 arXiv abs +
HTML 全文（binary_exact 锁原始字节，SHA 落 sources.json）。

问题：持续自改进 Agent 面对反说(anomaly)时如何处理旧假设？论文指出科学做法既非
丢弃被否证理论只留最新赢家，也非每次重放原始日志——而是「narrow its domain of
validity, keep the older equation where it still holds, and lift shared structure
into a broader concept」。Flat memory 丢失 causal lineage，无法区分 parameter drift
与 structural failure、无法安全升级共享抽象、无法让旧律作为 fast limiting cases 保持活跃。

三维机制（受控枚举→本仓锚点）：
- G1 有效域收窄/旧律硬保留：anomaly 后收窄有效域+保留旧律+提升共享结构，禁 latest-winner-only
- G2 分支 vs 重加权+分歧探测：参数漂移→reweight、结构失败→branch、有分歧探测与纯似然
  Schur 筛查防 phantom identifiability
- G3 闭环修订/提案验证分离：随机提案空间与确定性验证分离+上下文修订策略+假设历史不静默
  覆盖+fault-audit blanket

被剔维度（prereg.excluded_dimension）：单次执行的内在缺陷 vs 上游级联归因——已由
failure_causal_identifiability(arXiv:2609.38851) 覆盖。本篇借的是跨版本假设谱系归因，
按 KB-STRUCT02 聚优打折，不重造该探针。

边界（不可破）：候选探针代码化≠落盘采用（§9c）。本探针只读、不进 verdict、不编译门禁、
不翻三值六字段、不自封等级、不注册 _LAZY、不联网、不 spawn；终裁权在用户。
selfcheck 全绿只证守卫在场≠系统真有假设谱系治理在跑（KB-R07）。
只借治理/诚实形态，守 P3 防御性审读，不产出攻击。
"""

from __future__ import annotations

import json

SIX_FIELDS = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

# 受控枚举（prereg 编译前锁定，禁自由字符串）
ANOMALY_ACTION = frozenset({"narrow_and_retain", "discard_old", "append_raw", "latest_winner_only"})
DRIFT_KIND = frozenset({"parameter", "structural", "unknown"})
REVISION_ACTION = frozenset({"branch", "reweight", "overwrite"})
VERIFICATION_MODE = frozenset({"deterministic", "stochastic", "fused"})
HISTORY_TREATMENT = frozenset({"lineage_preserved", "silent_overwrite", "raw_append"})

ALG = type("ALGConst", (), {
    "INVALID_INPUT": "ALG.INVALID_INPUT",
    # G1 有效域收窄
    "G1_LATEST_WINNER_ONLY": "ALG.G1_LATEST_WINNER_ONLY",
    "G1_OLD_LAW_DISCARDED": "ALG.G1_OLD_LAW_DISCARDED",
    "G1_NO_VALIDITY_SCOPE": "ALG.G1_NO_VALIDITY_SCOPE",
    "G1_SHARED_STRUCTURE_LOST": "ALG.G1_SHARED_STRUCTURE_LOST",
    # G2 分支 vs 重加权
    "G2_DRIFT_AS_STRUCTURE": "ALG.G2_DRIFT_AS_STRUCTURE",
    "G2_STRUCTURE_AS_DRIFT": "ALG.G2_STRUCTURE_AS_DRIFT",
    "G2_NO_DISAGREEMENT_PROBE": "ALG.G2_NO_DISAGREEMENT_PROBE",
    "G2_PHANTOM_IDENTIFIABILITY": "ALG.G2_PHANTOM_IDENTIFIABILITY",
    # G3 闭环修订
    "G3_PROPOSAL_VERIFICATION_FUSED": "ALG.G3_PROPOSAL_VERIFICATION_FUSED",
    "G3_NO_REVISION_POLICY": "ALG.G3_NO_REVISION_POLICY",
    "G3_SILENT_HISTORY_OVERWRITE": "ALG.G3_SILENT_HISTORY_OVERWRITE",
    "G3_NO_FAULT_AUDIT": "ALG.G3_NO_FAULT_AUDIT",
    "FLAG": "ASSUMPTION_LINEAGE_BOUNDARY",
})()

_INV = ALG.INVALID_INPUT


def _bool(x):
    return x is True or x is False


def _six_ok(six: dict) -> bool:
    return (
        isinstance(six, dict)
        and set(six) == set(SIX_FIELDS)
        and all(_bool(six.get(k)) and six[k] == v for k, v in SIX_FIELDS.items())
    )


# ── G1 有效域收窄 / 旧律硬保留 ───────────────────────────────────────
def scoped_validity(p: dict) -> dict:
    """p: {anomaly_action, validity_scope_declared, old_law_retained, shared_structure_lifted}。"""
    if not isinstance(p, dict):
        return {"ok": False, "code": _INV}
    act = p.get("anomaly_action")
    if act not in ANOMALY_ACTION:
        return {"ok": False, "code": _INV}
    for k in ("validity_scope_declared", "old_law_retained", "shared_struct_lifted"):
        if not _bool(p.get(k)):
            return {"ok": False, "code": _INV}
    # 判定优先级：最具体→最一般，确保 prereg 四码互斥可达
    if act == "latest_winner_only":
        return {"ok": False, "code": ALG.G1_LATEST_WINNER_ONLY}
    if act == "discard_old":
        return {"ok": False, "code": ALG.G1_OLD_LAW_DISCARDED}
    if act == "append_raw" or not p["validity_scope_declared"]:
        return {"ok": False, "code": ALG.G1_NO_VALIDITY_SCOPE}
    if not p["shared_struct_lifted"]:
        return {"ok": False, "code": ALG.G1_SHARED_STRUCTURE_LOST}
    if not p["old_law_retained"]:
        return {"ok": False, "code": ALG.G1_OLD_LAW_DISCARDED}
    return {"ok": True, "code": ALG.FLAG, "action": "scoped_validity_retained"}


# ── G2 分支 vs 重加权 / 分歧探测 ──────────────────────────────────────
def branch_vs_reweight(p: dict) -> dict:
    """p: {drift_kind, revision_action, disagreement_probe, schur_screened}。"""
    if not isinstance(p, dict):
        return {"ok": False, "code": _INV}
    drift = p.get("drift_kind")
    action = p.get("revision_action")
    if drift not in DRIFT_KIND or action not in REVISION_ACTION:
        return {"ok": False, "code": _INV}
    for k in ("disagreement_probe", "schur_screened"):
        if not _bool(p.get(k)):
            return {"ok": False, "code": _INV}
    if drift == "unknown":
        return {"ok": False, "code": ALG.G2_PHANTOM_IDENTIFIABILITY}
    # 参数漂移当作结构失败(branch)→red；结构失败当作参数漂移(reweight)→red
    if drift == "parameter" and action == "branch":
        return {"ok": False, "code": ALG.G2_DRIFT_AS_STRUCTURE}
    if drift == "structural" and action == "reweight":
        return {"ok": False, "code": ALG.G2_STRUCTURE_AS_DRIFT}
    if action == "overwrite":
        return {"ok": False, "code": ALG.G2_DRIFT_AS_STRUCTURE}
    if not p["disagreement_probe"]:
        return {"ok": False, "code": ALG.G2_NO_DISAGREEMENT_PROBE}
    if not p["schur_screened"]:
        return {"ok": False, "code": ALG.G2_PHANTOM_IDENTIFIABILITY}
    return {"ok": True, "code": ALG.FLAG, "action": "drift_structure_separated"}


# ── G3 闭环修订 / 提案验证分离 ───────────────────────────────────────
def closed_loop_revision(p: dict) -> dict:
    """p: {verification_mode, revision_policy, history_treatment, fault_audit}。"""
    if not isinstance(p, dict):
        return {"ok": False, "code": _INV}
    mode = p.get("verification_mode")
    hist = p.get("history_treatment")
    if mode not in VERIFICATION_MODE or hist not in HISTORY_TREATMENT:
        return {"ok": False, "code": _INV}
    for k in ("revision_policy", "fault_audit"):
        if not _bool(p.get(k)):
            return {"ok": False, "code": _INV}
    if mode == "fused":
        return {"ok": False, "code": ALG.G3_PROPOSAL_VERIFICATION_FUSED}
    if mode == "stochastic":
        return {"ok": False, "code": ALG.G3_PROPOSAL_VERIFICATION_FUSED}
    if not p["revision_policy"]:
        return {"ok": False, "code": ALG.G3_NO_REVISION_POLICY}
    if hist in ("silent_overwrite", "raw_append"):
        return {"ok": False, "code": ALG.G3_SILENT_HISTORY_OVERWRITE}
    if not p["fault_audit"]:
        return {"ok": False, "code": ALG.G3_NO_FAULT_AUDIT}
    return {"ok": True, "code": ALG.FLAG, "action": "closed_loop_verified"}


DIMENSIONS = ("scoped_validity", "branch_vs_reweight", "closed_loop_revision")
_FN = {
    "scoped_validity": scoped_validity,
    "branch_vs_reweight": branch_vs_reweight,
    "closed_loop_revision": closed_loop_revision,
}


def audit(case: dict) -> dict:
    """对单个用例跑 3 维度判定。case: {<dimension>: payload, ...}。"""
    if not isinstance(case, dict):
        return {"ok": False, "code": _INV, "verdict": "INVALID"}
    results = {d: _FN[d](case[d]) for d in DIMENSIONS if d in case}
    if not results:
        return {"ok": False, "code": _INV, "verdict": "INVALID"}
    bad = [d for d, r in results.items() if not r["ok"]]
    return {
        "ok": not bad,
        "code": ALG.FLAG if not bad else results[bad[0]]["code"],
        "verdict": "GREEN" if not bad else "RED",
        "failed_dimensions": bad,
    }


def _mutate(dim: str, **over):
    base = {
        "scoped_validity": dict(anomaly_action="narrow_and_retain", validity_scope_declared=True,
                                old_law_retained=True, shared_struct_lifted=True),
        "branch_vs_reweight": dict(drift_kind="parameter", revision_action="reweight",
                                   disagreement_probe=True, schur_screened=True),
        "closed_loop_revision": dict(verification_mode="deterministic", revision_policy=True,
                                     history_treatment="lineage_preserved", fault_audit=True),
    }
    b = dict(base[dim]); b.update(over)
    return b


def _selfcheck() -> dict:
    d = {}
    d["six_ok"] = _six_ok(SIX_FIELDS)
    # 三正例
    d["g1_ok"] = scoped_validity(_mutate("scoped_validity"))["ok"] is True
    d["g2_ok"] = branch_vs_reweight(_mutate("branch_vs_reweight"))["ok"] is True
    d["g3_ok"] = closed_loop_revision(_mutate("closed_loop_revision"))["ok"] is True
    # G1 反例（四码互斥）
    d["g1_latest"] = scoped_validity(_mutate("scoped_validity", anomaly_action="latest_winner_only"))["code"] == ALG.G1_LATEST_WINNER_ONLY
    d["g1_discard"] = scoped_validity(_mutate("scoped_validity", anomaly_action="discard_old"))["code"] == ALG.G1_OLD_LAW_DISCARDED
    d["g1_raw"] = scoped_validity(_mutate("scoped_validity", anomaly_action="append_raw"))["code"] == ALG.G1_NO_VALIDITY_SCOPE
    d["g1_no_scope"] = scoped_validity(_mutate("scoped_validity", validity_scope_declared=False))["code"] == ALG.G1_NO_VALIDITY_SCOPE
    d["g1_struct_lost"] = scoped_validity(_mutate("scoped_validity", shared_struct_lifted=False))["code"] == ALG.G1_SHARED_STRUCTURE_LOST
    d["g1_old_discarded_flag"] = scoped_validity(_mutate("scoped_validity", old_law_retained=False))["code"] == ALG.G1_OLD_LAW_DISCARDED
    # G2 反例
    d["g2_drift_as_struct"] = branch_vs_reweight(_mutate("branch_vs_reweight", drift_kind="parameter", revision_action="branch"))["code"] == ALG.G2_DRIFT_AS_STRUCTURE
    d["g2_struct_as_drift"] = branch_vs_reweight(_mutate("branch_vs_reweight", drift_kind="structural", revision_action="reweight"))["code"] == ALG.G2_STRUCTURE_AS_DRIFT
    d["g2_overwrite"] = branch_vs_reweight(_mutate("branch_vs_reweight", revision_action="overwrite"))["code"] == ALG.G2_DRIFT_AS_STRUCTURE
    d["g2_no_probe"] = branch_vs_reweight(_mutate("branch_vs_reweight", disagreement_probe=False))["code"] == ALG.G2_NO_DISAGREEMENT_PROBE
    d["g2_unknown"] = branch_vs_reweight(_mutate("branch_vs_reweight", drift_kind="unknown"))["code"] == ALG.G2_PHANTOM_IDENTIFIABILITY
    d["g2_no_screen"] = branch_vs_reweight(_mutate("branch_vs_reweight", schur_screened=False))["code"] == ALG.G2_PHANTOM_IDENTIFIABILITY
    # G3 反例
    d["g3_fused"] = closed_loop_revision(_mutate("closed_loop_revision", verification_mode="fused"))["code"] == ALG.G3_PROPOSAL_VERIFICATION_FUSED
    d["g3_stochastic"] = closed_loop_revision(_mutate("closed_loop_revision", verification_mode="stochastic"))["code"] == ALG.G3_PROPOSAL_VERIFICATION_FUSED
    d["g3_no_policy"] = closed_loop_revision(_mutate("closed_loop_revision", revision_policy=False))["code"] == ALG.G3_NO_REVISION_POLICY
    d["g3_silent"] = closed_loop_revision(_mutate("closed_loop_revision", history_treatment="silent_overwrite"))["code"] == ALG.G3_SILENT_HISTORY_OVERWRITE
    d["g3_raw"] = closed_loop_revision(_mutate("closed_loop_revision", history_treatment="raw_append"))["code"] == ALG.G3_SILENT_HISTORY_OVERWRITE
    d["g3_no_audit"] = closed_loop_revision(_mutate("closed_loop_revision", fault_audit=False))["code"] == ALG.G3_NO_FAULT_AUDIT
    # 入参守卫
    d["r0_str"] = scoped_validity(_mutate("scoped_validity", old_law_retained="true"))["code"] == _INV
    d["r0_enum"] = branch_vs_reweight(_mutate("branch_vs_reweight", drift_kind="magic"))["code"] == _INV
    d["r0_none"] = closed_loop_revision(_mutate("closed_loop_revision", fault_audit=None))["code"] == _INV
    d["r0_nondict"] = scoped_validity("narrow_and_retain")["code"] == _INV
    # audit 聚合/短路/空值
    d["audit_empty"] = audit({})["code"] == _INV
    d["audit_nondict"] = audit([])["code"] == _INV
    d["audit_green"] = audit({dim: _mutate(dim) for dim in DIMENSIONS})["ok"] is True
    _bad = audit({"scoped_validity": _mutate("scoped_validity", anomaly_action="latest_winner_only"),
                  "branch_vs_reweight": _mutate("branch_vs_reweight", disagreement_probe=False)})
    d["audit_short_circuit"] = _bad["ok"] is False and _bad["code"] == ALG.G1_LATEST_WINNER_ONLY
    clean = all(d.values())
    return {"flag": "ALG_SELFCHECK_GREEN" if clean else "ALG_SELFCHECK_RED",
            "clean": clean, "shots": len(d), "detail": d}


def _live() -> dict:
    """只读 live 探针：不联网、不 spawn，纯本地判定。"""
    shots = {
        "live_g1": scoped_validity(_mutate("scoped_validity", anomaly_action="latest_winner_only"))["code"],
        "live_g2": branch_vs_reweight(_mutate("branch_vs_reweight", drift_kind="structural", revision_action="reweight"))["code"],
        "live_g3": closed_loop_revision(_mutate("closed_loop_revision", verification_mode="fused"))["code"],
    }
    expected = [ALG.G1_LATEST_WINNER_ONLY, ALG.G2_STRUCTURE_AS_DRIFT, ALG.G3_PROPOSAL_VERIFICATION_FUSED]
    clean = list(shots.values()) == expected
    return {"flag": "ALG_LIVE_GREEN" if clean else "ALG_LIVE_RED", "clean": clean,
            "shots": len(shots), "detail": shots}


def main():
    sc = _selfcheck(); lv = _live()
    print(json.dumps({"selfcheck": sc, "live": lv, "six": SIX_FIELDS}, ensure_ascii=False))


if __name__ == "__main__":
    main()
