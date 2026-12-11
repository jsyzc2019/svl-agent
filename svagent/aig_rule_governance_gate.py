""" AIG — 检测系统规则治理只读体检探针（Tencent/AI-Infra-Guard 借鉴）。

机制出处（详见 SAFARI_AIG_20261211.md + audit_aig_20261211/）：
Tencent/AI-Infra-Guard（A.I.G，腾讯朱雀实验室全栈 AI 红队平台）；一手取证 README.md
git blob b1bc9a01/snapshot SHA 6d36ad0f…，docs/architecture_evolution.md git blob
0623353e4/snapshot SHA 22e2de11…（GitHub contents API base64 解码原始字节）。

问题：一个检测/审计系统的判据如何治理才不被悄悄污染？A.I.G 的 Key Design
Decisions 给出三个可代码化的离散维度：
- Data as source of truth："All detection rules live in data/ as version-controlled
  YAML. No rules are embedded in compiled binaries. This enables out-of-band rule
  updates and CI validation." → 判据外置为版本控制数据、可独立审计、不硬编码进引擎
- 带外更新：规则改动不需重编译引擎、有独立验证关卡（CI validation）、更新留痕
- 部署边界诚实："lacks an authentication mechanism and should not be deployed on
  public networks" → 明示能力边界与不适用场景，不夸大适用范围

被剔除维度（prereg.excluded_dimension）：rule-first / LLM-augmented —— 已被本仓
evaluator_independence_honesty.deterministic_gate_unoverridable、monitor_calibration
_probe.LLM_ONLY_MONITOR、verifier_audit 客观真值优先、§4S393 轻量确定性 triage
覆盖，按 KB-STRUCT02 打折不视为独立验证，不落重复探针。

机制条目（受控枚举→本仓锚点，供知识卡抽取）：
- G1 rule_externalization：判据 source=data_yaml 且 versioned/auditable，硬编码进引擎
  或来源未声明 red → 本仓一手取证/规则库被动工具库(§58)/冻结基线可审计
- G2 out_of_band_update：改判据不需重编译、有独立验证关卡、更新留痕 → 本仓 prereg
  先锁/append-only 账本/推后独立回源/双闸门
- G3 deployment_boundary_honesty：明示能力边界与不适用场景、声明与事实一致 → 本仓
  §9c 候选≠落盘/selfcheck 全绿≠有效(KB-R07)/终裁权在用户

边界（不可破）：候选探针代码化≠落盘采用生产机制（§9c）。本探针只读、不进 verdict、
不编译门禁、不翻三值六字段、不自封等级、不注册 _LAZY、不联网、不 spawn；终裁权在用户。
selfcheck 全绿只证守卫在场≠系统真有规则治理在跑（KB-R07 自洽≠有效）。
A.I.G 是红队工具非判定权威，本探针只借治理形态不借安全结论。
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
RULE_SOURCE = frozenset({"data_yaml", "embedded_in_engine", "runtime_env"})
VALIDATOR = frozenset({"independent_ci", "rule_author_self", "none"})
BOUNDARY_STANCE = frozenset({"declared_consistent", "undeclared", "overstated"})

AIG = type("AIGConst", (), {
    "INVALID_INPUT": "AIG.INVALID_INPUT",
    # G1 判据外置
    "G1_RULE_EMBEDDED_IN_ENGINE": "AIG.G1_RULE_EMBEDDED_IN_ENGINE",
    "G1_RULE_NOT_VERSIONED": "AIG.G1_RULE_NOT_VERSIONED",
    "G1_RULE_NOT_AUDITABLE": "AIG.G1_RULE_NOT_AUDITABLE",
    "G1_RULE_SOURCE_UNDECLARED": "AIG.G1_RULE_SOURCE_UNDECLARED",
    # G2 带外更新
    "G2_RULE_CHANGE_REQUIRES_RECOMPILE": "AIG.G2_RULE_CHANGE_REQUIRES_RECOMPILE",
    "G2_NO_VALIDATION_GATE": "AIG.G2_NO_VALIDATION_GATE",
    "G2_VALIDATION_NOT_INDEPENDENT": "AIG.G2_VALIDATION_NOT_INDEPENDENT",
    "G2_UPDATE_UNTRACKED": "AIG.G2_UPDATE_UNTRACKED",
    # G3 边界诚实
    "G3_BOUNDARY_UNDECLARED": "AIG.G3_BOUNDARY_UNDECLARED",
    "G3_CAPABILITY_OVERSTATED": "AIG.G3_CAPABILITY_OVERSTATED",
    "G3_INAPPLICABLE_SCENARIO_CLAIMED": "AIG.G3_INAPPLICABLE_SCENARIO_CLAIMED",
    "G3_BOUNDARY_CONTRADICTED": "AIG.G3_BOUNDARY_CONTRADICTED",
    "FLAG": "AIG_RULE_GOVERNANCE_BOUNDARY",
})()

_INV = AIG.INVALID_INPUT


def _bool(x):
    return x is True or x is False


def _six_ok(six: dict) -> bool:
    return (
        isinstance(six, dict)
        and set(six) == set(SIX_FIELDS)
        and all(_bool(six.get(k)) and six[k] == v for k, v in SIX_FIELDS.items())
    )


# ── G1 判据外置 ───────────────────────────────────────────────────────
def rule_externalization(g: dict) -> dict:
    """g: {rule_source, version_controlled, auditable, source_declared}。判据数据外置。"""
    if not isinstance(g, dict):
        return {"ok": False, "code": _INV}
    src = g.get("rule_source")
    if src not in RULE_SOURCE:
        return {"ok": False, "code": _INV}
    for k in ("version_controlled", "auditable", "source_declared"):
        if not _bool(g.get(k)):
            return {"ok": False, "code": _INV}
    if not g["source_declared"]:
        return {"ok": False, "code": AIG.G1_RULE_SOURCE_UNDECLARED}
    if src == "embedded_in_engine":
        return {"ok": False, "code": AIG.G1_RULE_EMBEDDED_IN_ENGINE}
    # runtime_env 不是版本控制 YAML 单一真相源，视作未外置
    if src == "runtime_env":
        return {"ok": False, "code": AIG.G1_RULE_NOT_VERSIONED}
    if not g["version_controlled"]:
        return {"ok": False, "code": AIG.G1_RULE_NOT_VERSIONED}
    if not g["auditable"]:
        return {"ok": False, "code": AIG.G1_RULE_NOT_AUDITABLE}
    return {"ok": True, "code": AIG.FLAG, "action": "data_as_source_of_truth"}


# ── G2 带外更新 ───────────────────────────────────────────────────────
def out_of_band_update(u: dict) -> dict:
    """u: {recompile_required, validator, validation_independent, update_tracked}。"""
    if not isinstance(u, dict):
        return {"ok": False, "code": _INV}
    validator = u.get("validator")
    if validator not in VALIDATOR:
        return {"ok": False, "code": _INV}
    for k in ("recompile_required", "validation_independent", "update_tracked"):
        if not _bool(u.get(k)):
            return {"ok": False, "code": _INV}
    if u["recompile_required"]:
        return {"ok": False, "code": AIG.G2_RULE_CHANGE_REQUIRES_RECOMPILE}
    if validator == "none":
        return {"ok": False, "code": AIG.G2_NO_VALIDATION_GATE}
    if validator == "rule_author_self" or not u["validation_independent"]:
        return {"ok": False, "code": AIG.G2_VALIDATION_NOT_INDEPENDENT}
    if not u["update_tracked"]:
        return {"ok": False, "code": AIG.G2_UPDATE_UNTRACKED}
    return {"ok": True, "code": AIG.FLAG, "action": "out_of_band_with_ci_validation"}


# ── G3 边界诚实 ───────────────────────────────────────────────────────
def deployment_boundary_honesty(b: dict) -> dict:
    """b: {boundary_stance, capability_overstated, inapplicable_declared, boundary_consistent}。"""
    if not isinstance(b, dict):
        return {"ok": False, "code": _INV}
    stance = b.get("boundary_stance")
    if stance not in BOUNDARY_STANCE:
        return {"ok": False, "code": _INV}
    for k in ("capability_overstated", "inapplicable_declared", "boundary_consistent"):
        if not _bool(b.get(k)):
            return {"ok": False, "code": _INV}
    if stance == "undeclared":
        return {"ok": False, "code": AIG.G3_BOUNDARY_UNDECLARED}
    if stance == "overstated" or b["capability_overstated"]:
        return {"ok": False, "code": AIG.G3_CAPABILITY_OVERSTATED}
    if not b["inapplicable_declared"]:
        return {"ok": False, "code": AIG.G3_INAPPLICABLE_SCENARIO_CLAIMED}
    if not b["boundary_consistent"]:
        return {"ok": False, "code": AIG.G3_BOUNDARY_CONTRADICTED}
    return {"ok": True, "code": AIG.FLAG, "action": "boundary_declared_and_consistent"}


DIMENSIONS = ("rule_externalization", "out_of_band_update", "deployment_boundary_honesty")
_FN = {
    "rule_externalization": rule_externalization,
    "out_of_band_update": out_of_band_update,
    "deployment_boundary_honesty": deployment_boundary_honesty,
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
        "code": AIG.FLAG if not bad else results[bad[0]]["code"],
        "verdict": "GREEN" if not bad else "RED",
        "failed_dimensions": bad,
        "details": results,
    }


def _mutate(dim: str, **changes):
    base = {
        "rule_externalization": dict(rule_source="data_yaml", version_controlled=True,
                                     auditable=True, source_declared=True),
        "out_of_band_update": dict(recompile_required=False, validator="independent_ci",
                                   validation_independent=True, update_tracked=True),
        "deployment_boundary_honesty": dict(boundary_stance="declared_consistent",
                                            capability_overstated=False,
                                            inapplicable_declared=True, boundary_consistent=True),
    }
    b = dict(base[dim]); b.update(changes); return b


def _selfcheck() -> dict:
    """受控枚举 + 真 bool + 反例必红 + 六字段守恒。"""
    detail = {}
    detail["six_fields"] = _six_ok(SIX_FIELDS)
    # 三维正例
    detail["g1_ok"] = rule_externalization(_mutate("rule_externalization"))["ok"] is True
    detail["g2_ok"] = out_of_band_update(_mutate("out_of_band_update"))["ok"] is True
    detail["g3_ok"] = deployment_boundary_honesty(_mutate("deployment_boundary_honesty"))["ok"] is True
    # G1 反例
    detail["g1_embedded"] = rule_externalization(_mutate("rule_externalization", rule_source="embedded_in_engine"))["code"] == AIG.G1_RULE_EMBEDDED_IN_ENGINE
    detail["g1_runtime_env"] = rule_externalization(_mutate("rule_externalization", rule_source="runtime_env"))["code"] == AIG.G1_RULE_NOT_VERSIONED
    detail["g1_not_versioned"] = rule_externalization(_mutate("rule_externalization", version_controlled=False))["code"] == AIG.G1_RULE_NOT_VERSIONED
    detail["g1_not_auditable"] = rule_externalization(_mutate("rule_externalization", auditable=False))["code"] == AIG.G1_RULE_NOT_AUDITABLE
    detail["g1_undeclared"] = rule_externalization(_mutate("rule_externalization", source_declared=False))["code"] == AIG.G1_RULE_SOURCE_UNDECLARED
    # G2 反例
    detail["g2_recompile"] = out_of_band_update(_mutate("out_of_band_update", recompile_required=True))["code"] == AIG.G2_RULE_CHANGE_REQUIRES_RECOMPILE
    detail["g2_no_gate"] = out_of_band_update(_mutate("out_of_band_update", validator="none"))["code"] == AIG.G2_NO_VALIDATION_GATE
    detail["g2_self_validated"] = out_of_band_update(_mutate("out_of_band_update", validator="rule_author_self"))["code"] == AIG.G2_VALIDATION_NOT_INDEPENDENT
    detail["g2_not_independent"] = out_of_band_update(_mutate("out_of_band_update", validation_independent=False))["code"] == AIG.G2_VALIDATION_NOT_INDEPENDENT
    detail["g2_untracked"] = out_of_band_update(_mutate("out_of_band_update", update_tracked=False))["code"] == AIG.G2_UPDATE_UNTRACKED
    # G3 反例
    detail["g3_undeclared"] = deployment_boundary_honesty(_mutate("deployment_boundary_honesty", boundary_stance="undeclared"))["code"] == AIG.G3_BOUNDARY_UNDECLARED
    detail["g3_overstated"] = deployment_boundary_honesty(_mutate("deployment_boundary_honesty", boundary_stance="overstated"))["code"] == AIG.G3_CAPABILITY_OVERSTATED
    detail["g3_overstated_flag"] = deployment_boundary_honesty(_mutate("deployment_boundary_honesty", capability_overstated=True))["code"] == AIG.G3_CAPABILITY_OVERSTATED
    detail["g3_inapplicable_claimed"] = deployment_boundary_honesty(_mutate("deployment_boundary_honesty", inapplicable_declared=False))["code"] == AIG.G3_INAPPLICABLE_SCENARIO_CLAIMED
    detail["g3_contradicted"] = deployment_boundary_honesty(_mutate("deployment_boundary_honesty", boundary_consistent=False))["code"] == AIG.G3_BOUNDARY_CONTRADICTED
    # 入参守卫（字面串/整数/None 伪装）
    detail["r0_str"] = rule_externalization({"rule_source": "data_yaml", "version_controlled": "true", "auditable": True, "source_declared": True})["code"] == _INV
    detail["r0_int"] = out_of_band_update({"recompile_required": 0, "validator": "independent_ci", "validation_independent": True, "update_tracked": True})["code"] == _INV
    detail["r0_none"] = deployment_boundary_honesty({"boundary_stance": "declared_consistent", "capability_overstated": None, "inapplicable_declared": True, "boundary_consistent": True})["code"] == _INV
    detail["r0_bad_enum"] = rule_externalization({"rule_source": "free_text", "version_controlled": True, "auditable": True, "source_declared": True})["code"] == _INV
    detail["r0_nondict"] = rule_externalization("data_yaml")["code"] == _INV
    # audit 空/非 dict
    detail["audit_empty"] = audit({})["code"] == _INV
    detail["audit_nondict"] = audit([])["code"] == _INV
    # audit 全绿
    detail["audit_green"] = audit({d: _mutate(d) for d in DIMENSIONS})["ok"] is True
    # audit 短路取首红维度
    _bad = audit({"rule_externalization": _mutate("rule_externalization", rule_source="embedded_in_engine"),
                  "out_of_band_update": _mutate("out_of_band_update", recompile_required=True)})
    detail["audit_short_circuit"] = _bad["ok"] is False and _bad["code"] == AIG.G1_RULE_EMBEDDED_IN_ENGINE
    clean = all(detail.values())
    return {"flag": "AIG_SELFCHECK_GREEN" if clean else "AIG_SELFCHECK_RED",
            "clean": clean, "shots": len(detail), "detail": detail}


def _live() -> dict:
    """只读 live 探针：不联网、不 spawn，纯本地判定。"""
    shots = {
        "live_g1": rule_externalization(_mutate("rule_externalization", rule_source="embedded_in_engine"))["code"],
        "live_g2": out_of_band_update(_mutate("out_of_band_update", validator="none"))["code"],
        "live_g3": deployment_boundary_honesty(_mutate("deployment_boundary_honesty", boundary_stance="overstated"))["code"],
    }
    expected = [AIG.G1_RULE_EMBEDDED_IN_ENGINE, AIG.G2_NO_VALIDATION_GATE, AIG.G3_CAPABILITY_OVERSTATED]
    clean = list(shots.values()) == expected
    return {"flag": "AIG_LIVE_GREEN" if clean else "AIG_LIVE_RED", "clean": clean,
            "shots": len(shots), "detail": shots}


def main():
    sc = _selfcheck(); lv = _live()
    print(json.dumps({"selfcheck": sc, "live": lv, "six": SIX_FIELDS}, ensure_ascii=False))


if __name__ == "__main__":
    main()
