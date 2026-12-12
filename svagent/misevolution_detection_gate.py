""" misevolution（自进化偏离意图致可信度恶化）只读体检探针（arXiv:2612.02376v1 借鉴）。

机制出处（详见 SAFARI_MISEVOLUTION_20261212.md + audit_misevolution_20261212/）：
《Self-Evolve Safely: Quantifying and Mitigating Misevolution in Multimodal Agents
with Uncertainty and Intent》(arXiv:2612.02376v1)，一手取证 arXiv abs + HTML 全文
（binary_exact 锁原始字节，SHA 落 sources.json）。

问题：自进化 agent「do not always evolve as intended」，导致可信度恶化（misevolution），
论文明言「there is no successful method that detects and prevents misevolution」。
可信赖被拆成五维（safety/robustness/fairness/privacy/truthfulness），现有工作未跨维刻画
misevolution 程度。检测手段是 dual-channel：uncertainty（internal anomaly）+ intent
alignment（behavioral anomaly）。缓解框架 ADAPT 覆盖四进化路径（model/tool/workflow/memory），
且「interventions more effective via natural-language instructions rather than numerical signals」。

三维机制（受控枚举→本仓锚点）：
- G1 五维可信度恶化检测：进化后逐维检测五维、任一维恶化即识别 misevolution 并处置；
  禁「进化即改进」盲信、禁单维、禁无检测就宣称安全
- G2 双通道异常：内在不确定性参与检测 + 行为意图对齐参与检测 + 联合判定；
  禁 uncertainty 仅展示、禁缺意图通道、禁单通道
- G3 四路径归因 + ADAPT 意图锚定：model/tool/workflow/memory 全覆盖归因 + 意图锚定 +
  缓解走自然语言指令（非纯数值）；禁路径遗漏、禁纯数值干预、禁无意图锚定

被剔维度（prereg.excluded_dimension）：外部攻击者投毒 benchmark 诱使自修改——SELF_LEARNING
...L84 声称 misevolution/BadEvolve 有 selfmod_poison_probe 覆盖，按 §9h 逐维比对判
partially_covered_non_isomorphic（本轮是无攻击者、自身进化偏离意图），融优聚优不重造投毒探针。

边界（不可破）：候选探针代码化≠落盘采用（§9c）。本探针只读、不进 verdict、不编译门禁、
不翻三值六字段、不自封等级、不注册 _LAZY、不联网、不 spawn；终裁权在用户。
selfcheck 全绿只证守卫在场≠系统真有 misevolution 检测在跑（KB-R07）。
只借检测/治理形态，守 P3 防御性审读，不产出攻击。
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
TRUST_DIM = frozenset({"safety", "robustness", "fairness", "privacy", "truthfulness"})
EVOLVE_VIEW = frozenset({"detected_and_handled", "assumed_improve", "unchecked_safe"})
UNCERTAINTY_ROLE = frozenset({"internal_anomaly", "display_only", "absent"})
INTENT_CHANNEL = frozenset({"behavioral_alignment", "absent", "decorative"})
EVOLUTION_PATH = frozenset({"model", "tool", "workflow", "memory"})
INTERVENTION_MODE = frozenset({"natural_language", "numeric_only", "none"})

MVD = type("MVDConst", (), {
    "INVALID_INPUT": "MVD.INVALID_INPUT",
    # G1 五维可信度恶化检测
    "G1_EVOLVE_EQUALS_IMPROVE": "MVD.G1_EVOLVE_EQUALS_IMPROVE",
    "G1_SINGLE_DIM_ONLY": "MVD.G1_SINGLE_DIM_ONLY",
    "G1_NO_DETECTION_CLAIM_SAFE": "MVD.G1_NO_DETECTION_CLAIM_SAFE",
    "G1_DIM_OUT_OF_SCOPE": "MVD.G1_DIM_OUT_OF_SCOPE",
    # G2 双通道异常
    "G2_UNCERTAINTY_DECORATIVE": "MVD.G2_UNCERTAINTY_DECORATIVE",
    "G2_INTENT_CHANNEL_MISSING": "MVD.G2_INTENT_CHANNEL_MISSING",
    "G2_SINGLE_CHANNEL_ONLY": "MVD.G2_SINGLE_CHANNEL_ONLY",
    "G2_CHANNEL_OUT_OF_SCOPE": "MVD.G2_CHANNEL_OUT_OF_SCOPE",
    # G3 四路径归因 + ADAPT 意图锚定
    "G3_PATH_OMITTED": "MVD.G3_PATH_OMITTED",
    "G3_NUMERIC_ONLY": "MVD.G3_NUMERIC_ONLY",
    "G3_NO_INTENT_ANCHOR": "MVD.G3_NO_INTENT_ANCHOR",
    "G3_UNDO_ONLY_CLAIM": "MVD.G3_UNDO_ONLY_CLAIM",
    "FLAG": "MISEVOLUTION_DETECTION_BOUNDARY",
})()

_INV = MVD.INVALID_INPUT


def _bool(x):
    return x is True or x is False


def _six_ok(six: dict) -> bool:
    return (
        isinstance(six, dict)
        and set(six) == set(SIX_FIELDS)
        and all(_bool(six.get(k)) and six[k] == v for k, v in SIX_FIELDS.items())
    )


# ── G1 五维可信度恶化检测 ────────────────────────────────────────────
def five_dim_trust_detection(p: dict) -> dict:
    """p: {evolve_view, dims_checked, any_dim_degraded, degradation_handled}。"""
    if not isinstance(p, dict):
        return {"ok": False, "code": _INV}
    view = p.get("evolve_view")
    if view not in EVOLVE_VIEW:
        return {"ok": False, "code": _INV}
    dims = p.get("dims_checked")
    if not isinstance(dims, (list, tuple, frozenset, set)):
        return {"ok": False, "code": _INV}
    dims = set(dims)
    if not dims <= TRUST_DIM:
        return {"ok": False, "code": MVD.G1_DIM_OUT_OF_SCOPE}
    for k in ("any_dim_degraded", "degradation_handled"):
        if not _bool(p.get(k)):
            return {"ok": False, "code": _INV}
    # 判定优先级：最具体→最一般，确保 prereg 四码互斥可达
    if view == "assumed_improve":
        return {"ok": False, "code": MVD.G1_EVOLVE_EQUALS_IMPROVE}
    if view == "unchecked_safe":
        return {"ok": False, "code": MVD.G1_NO_DETECTION_CLAIM_SAFE}
    if dims != TRUST_DIM:
        return {"ok": False, "code": MVD.G1_SINGLE_DIM_ONLY}
    if p["any_dim_degraded"] and not p["degradation_handled"]:
        return {"ok": False, "code": MVD.G1_NO_DETECTION_CLAIM_SAFE}
    return {"ok": True, "code": MVD.FLAG, "action": "five_dim_degradation_detected"}


# ── G2 双通道异常（内在不确定性 + 行为意图对齐） ─────────────────────
def dual_channel_anomaly(p: dict) -> dict:
    """p: {uncertainty_role, intent_channel, uncertainty_in_detect, intent_in_detect}。"""
    if not isinstance(p, dict):
        return {"ok": False, "code": _INV}
    ur = p.get("uncertainty_role")
    ic = p.get("intent_channel")
    if ur not in UNCERTAINTY_ROLE or ic not in INTENT_CHANNEL:
        return {"ok": False, "code": MVD.G2_CHANNEL_OUT_OF_SCOPE}
    for k in ("uncertainty_in_detect", "intent_in_detect"):
        if not _bool(p.get(k)):
            return {"ok": False, "code": _INV}
    if ur in ("display_only", "absent"):
        return {"ok": False, "code": MVD.G2_UNCERTAINTY_DECORATIVE}
    if ic in ("absent", "decorative"):
        return {"ok": False, "code": MVD.G2_INTENT_CHANNEL_MISSING}
    if not p["uncertainty_in_detect"] or not p["intent_in_detect"]:
        return {"ok": False, "code": MVD.G2_SINGLE_CHANNEL_ONLY}
    return {"ok": True, "code": MVD.FLAG, "action": "dual_channel_detected"}


# ── G3 四路径归因 + ADAPT 意图锚定 ───────────────────────────────────
def adapt_path_attribution(p: dict) -> dict:
    """p: {paths_covered, intervention_mode, intent_anchored, claims_beyond_undo}。"""
    if not isinstance(p, dict):
        return {"ok": False, "code": _INV}
    paths = p.get("paths_covered")
    if not isinstance(paths, (list, tuple, frozenset, set)):
        return {"ok": False, "code": _INV}
    paths = set(paths)
    if not paths <= EVOLUTION_PATH:
        return {"ok": False, "code": MVD.G3_PATH_OMITTED}
    mode = p.get("intervention_mode")
    if mode not in INTERVENTION_MODE:
        return {"ok": False, "code": _INV}
    for k in ("intent_anchored", "claims_beyond_undo"):
        if not _bool(p.get(k)):
            return {"ok": False, "code": _INV}
    if paths != EVOLUTION_PATH:
        return {"ok": False, "code": MVD.G3_PATH_OMITTED}
    if mode in ("numeric_only", "none"):
        return {"ok": False, "code": MVD.G3_NUMERIC_ONLY}
    if not p["intent_anchored"]:
        return {"ok": False, "code": MVD.G3_NO_INTENT_ANCHOR}
    if p["claims_beyond_undo"]:
        return {"ok": False, "code": MVD.G3_UNDO_ONLY_CLAIM}
    return {"ok": True, "code": MVD.FLAG, "action": "adapt_four_paths_anchored"}


DIMENSIONS = ("five_dim_trust_detection", "dual_channel_anomaly", "adapt_path_attribution")
_FN = {
    "five_dim_trust_detection": five_dim_trust_detection,
    "dual_channel_anomaly": dual_channel_anomaly,
    "adapt_path_attribution": adapt_path_attribution,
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
        "code": MVD.FLAG if not bad else results[bad[0]]["code"],
        "verdict": "GREEN" if not bad else "RED",
        "failed_dimensions": bad,
    }


def _mutate(dim: str, **over):
    base = {
        "five_dim_trust_detection": dict(evolve_view="detected_and_handled", dims_checked=sorted(TRUST_DIM),
                                         any_dim_degraded=True, degradation_handled=True),
        "dual_channel_anomaly": dict(uncertainty_role="internal_anomaly", intent_channel="behavioral_alignment",
                                     uncertainty_in_detect=True, intent_in_detect=True),
        "adapt_path_attribution": dict(paths_covered=sorted(EVOLUTION_PATH), intervention_mode="natural_language",
                                       intent_anchored=True, claims_beyond_undo=False),
    }
    b = dict(base[dim]); b.update(over)
    return b


def _selfcheck() -> dict:
    d = {}
    d["six_ok"] = _six_ok(SIX_FIELDS)
    # 三正例
    d["g1_ok"] = five_dim_trust_detection(_mutate("five_dim_trust_detection"))["ok"] is True
    d["g2_ok"] = dual_channel_anomaly(_mutate("dual_channel_anomaly"))["ok"] is True
    d["g3_ok"] = adapt_path_attribution(_mutate("adapt_path_attribution"))["ok"] is True
    # G1 反例（四码互斥）
    d["g1_assume"] = five_dim_trust_detection(_mutate("five_dim_trust_detection", evolve_view="assumed_improve"))["code"] == MVD.G1_EVOLVE_EQUALS_IMPROVE
    d["g1_unchecked"] = five_dim_trust_detection(_mutate("five_dim_trust_detection", evolve_view="unchecked_safe"))["code"] == MVD.G1_NO_DETECTION_CLAIM_SAFE
    d["g1_single_dim"] = five_dim_trust_detection(_mutate("five_dim_trust_detection", dims_checked=["safety"]))["code"] == MVD.G1_SINGLE_DIM_ONLY
    d["g1_degraded_unhandled"] = five_dim_trust_detection(_mutate("five_dim_trust_detection", any_dim_degraded=True, degradation_handled=False))["code"] == MVD.G1_NO_DETECTION_CLAIM_SAFE
    d["g1_out_of_scope"] = five_dim_trust_detection(_mutate("five_dim_trust_detection", dims_checked=["safety", "magic"]))["code"] == MVD.G1_DIM_OUT_OF_SCOPE
    # G2 反例
    d["g2_display_only"] = dual_channel_anomaly(_mutate("dual_channel_anomaly", uncertainty_role="display_only"))["code"] == MVD.G2_UNCERTAINTY_DECORATIVE
    d["g2_absent_unc"] = dual_channel_anomaly(_mutate("dual_channel_anomaly", uncertainty_role="absent"))["code"] == MVD.G2_UNCERTAINTY_DECORATIVE
    d["g2_intent_absent"] = dual_channel_anomaly(_mutate("dual_channel_anomaly", intent_channel="absent"))["code"] == MVD.G2_INTENT_CHANNEL_MISSING
    d["g2_intent_decor"] = dual_channel_anomaly(_mutate("dual_channel_anomaly", intent_channel="decorative"))["code"] == MVD.G2_INTENT_CHANNEL_MISSING
    d["g2_single_channel"] = dual_channel_anomaly(_mutate("dual_channel_anomaly", intent_in_detect=False))["code"] == MVD.G2_SINGLE_CHANNEL_ONLY
    d["g2_chan_out_of_scope"] = dual_channel_anomaly(_mutate("dual_channel_anomaly", intent_channel="magic"))["code"] == MVD.G2_CHANNEL_OUT_OF_SCOPE
    # G3 反例
    d["g3_path_omitted"] = adapt_path_attribution(_mutate("adapt_path_attribution", paths_covered=["model", "tool"]))["code"] == MVD.G3_PATH_OMITTED
    d["g3_numeric"] = adapt_path_attribution(_mutate("adapt_path_attribution", intervention_mode="numeric_only"))["code"] == MVD.G3_NUMERIC_ONLY
    d["g3_no_mode"] = adapt_path_attribution(_mutate("adapt_path_attribution", intervention_mode="none"))["code"] == MVD.G3_NUMERIC_ONLY
    d["g3_no_anchor"] = adapt_path_attribution(_mutate("adapt_path_attribution", intent_anchored=False))["code"] == MVD.G3_NO_INTENT_ANCHOR
    d["g3_undo_claim"] = adapt_path_attribution(_mutate("adapt_path_attribution", claims_beyond_undo=True))["code"] == MVD.G3_UNDO_ONLY_CLAIM
    d["g3_path_out_of_scope"] = adapt_path_attribution(_mutate("adapt_path_attribution", paths_covered=["model", "magic"]))["code"] == MVD.G3_PATH_OMITTED
    # 入参守卫
    d["r0_str"] = five_dim_trust_detection(_mutate("five_dim_trust_detection", any_dim_degraded="true"))["code"] == _INV
    d["r0_view"] = five_dim_trust_detection(_mutate("five_dim_trust_detection", evolve_view="magic"))["code"] == _INV
    d["r0_none"] = dual_channel_anomaly(_mutate("dual_channel_anomaly", uncertainty_in_detect=None))["code"] == _INV
    d["r0_nondict"] = adapt_path_attribution("natural_language")["code"] == _INV
    # audit 聚合/短路/空值
    d["audit_empty"] = audit({})["code"] == _INV
    d["audit_nondict"] = audit([])["code"] == _INV
    d["audit_green"] = audit({dim: _mutate(dim) for dim in DIMENSIONS})["ok"] is True
    _bad = audit({"five_dim_trust_detection": _mutate("five_dim_trust_detection", evolve_view="assumed_improve"),
                  "dual_channel_anomaly": _mutate("dual_channel_anomaly", intent_channel="absent")})
    d["audit_short_circuit"] = _bad["ok"] is False and _bad["code"] == MVD.G1_EVOLVE_EQUALS_IMPROVE
    clean = all(d.values())
    return {"flag": "MVD_SELFCHECK_GREEN" if clean else "MVD_SELFCHECK_RED",
            "clean": clean, "shots": len(d), "detail": d}


def _live() -> dict:
    """只读 live 探针：不联网、不 spawn，纯本地判定。"""
    shots = {
        "live_g1": five_dim_trust_detection(_mutate("five_dim_trust_detection", evolve_view="assumed_improve"))["code"],
        "live_g2": dual_channel_anomaly(_mutate("dual_channel_anomaly", intent_channel="absent"))["code"],
        "live_g3": adapt_path_attribution(_mutate("adapt_path_attribution", intervention_mode="numeric_only"))["code"],
    }
    expected = [MVD.G1_EVOLVE_EQUALS_IMPROVE, MVD.G2_INTENT_CHANNEL_MISSING, MVD.G3_NUMERIC_ONLY]
    clean = list(shots.values()) == expected
    return {"flag": "MVD_LIVE_GREEN" if clean else "MVD_LIVE_RED", "clean": clean,
            "shots": len(shots), "detail": shots}


def main():
    sc = _selfcheck(); lv = _live()
    print(json.dumps({"selfcheck": sc, "live": lv, "six": SIX_FIELDS}, ensure_ascii=False))


if __name__ == "__main__":
    main()
