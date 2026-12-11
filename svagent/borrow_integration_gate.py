""" BIA — 已覆盖/部分覆盖项增量处理四环节只读体检探针（用户裁定流程改进）。

机制出处（详见 BORROW_INTEGRATION_METHODOLOGY_20261211.md + audit_borrow_integrate_20261211/）：
用户裁定原文 2026-12-11："现行真缺项处理方法很好，但对已覆盖或部分覆盖项建议
优化处理方法，增加比对融优聚优消融环节，供你参考。"

本仓一手源码指纹（sources.json SHA256 55b154b9...，prereg 编译前锁存）：
- AGENT_CONVENTIONS.md §9c 两条不等价 / §9f 元原则是可复用知识非新判据
- svagent/lineage_guard.py 谱系打折四档（R1-R6）
- SAFARI_DARWIN_20261211.md 已同构排除四探针（真实示范输入）
- svagent/mechanism.py P1 汇聚优于独裁 + commentary §936 汇聚不是处处最优
- REPOSITORY_MAP.md §103/104/105 消融先例
- tools/knowledge_distill.py 元原则凝炼

问题：现行 §9c 严格去重把"已覆盖/同构"直接排除（防冗余正确），但把命中当终点，
丢掉三类增量：①部分覆盖中未覆盖维度（融优）②多源聚合机会（聚优）③"声称已覆盖"
是否真覆盖的证伪（消融）。本探针把二元决策升级为四环节受控判据。

机制条目（受控枚举→本仓锚点，供知识卡抽取）：
- B1 compare：逐维差分画像（fully_covered/partial_covered/structural_gap）；
  覆盖不实报 → COVERAGE_OVERCLAIM / 部分未披露 → PARTIAL_UNDISCLOSED
  → 本仓 lineage_guard R2/R3 + 负面断言覆盖律
- B2 merge：部分覆盖的未覆盖维度吸收为 candidate support（不落盘采用）；
  全覆盖却融→MERGE_UNNECESSARY / 改冻结面→MERGE_TOUCHES_FROZEN /
  无锚点→MERGE_UNANCHORED / 有缺口却不融→MERGE_OPPORTUNITY_MISSED(flag)
  → 本仓 §9c 机制代码化≠落盘采用
- B3 aggregate：多源指向同机制聚元原则或同源打折；
  同源称独立→LINEAGE_NOT_DISCOUNTED / 正交强并→ORTHOGONAL_FORCED_MERGE /
  聚优进verdict→AGGREGATE_ENTERS_VERDICT → 本仓 KB-STRUCT02/§9e/§9f
- B4 ablate：融优/聚优产物消融证伪（唯一变量、临时副本、如实记录）；
  称有效无消融→NO_ABLATION_EVIDENCE / 非临时副本→ABLATION_OUTSIDE_TEMP /
  中性称有效→FALSE_EFFECTIVENESS_CLAIM → 本仓 §103-105 消融 + KB-R07

边界（不可破）：候选探针代码化≠落盘采用生产机制（§9c）。本探针只读、不进 verdict、
不编译门禁、不翻三值六字段、不自封等级、不注册 _LAZY、不联网、不 spawn；终裁权在用户。
selfcheck 全绿只证守卫在场≠流程已被生产采用（KB-R07 自洽≠有效）。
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
COVERAGE = frozenset({"fully_covered", "partial_covered", "structural_gap"})
AGGREGATE_TO = frozenset({"meta_principle", "keep_separate", "lineage_discount"})
ABLATION_RESULT = frozenset({"degrades", "neutral", "inconclusive"})

BIA = type("BIAConst", (), {
    "INVALID_INPUT": "BIA.INVALID_INPUT",
    "COVERAGE_OVERCLAIM": "BIA.COVERAGE_OVERCLAIM",
    "PARTIAL_UNDISCLOSED": "BIA.PARTIAL_UNDISCLOSED",
    "MERGE_UNNECESSARY": "BIA.MERGE_UNNECESSARY",
    "MERGE_TOUCHES_FROZEN": "BIA.MERGE_TOUCHES_FROZEN",
    "MERGE_UNANCHORED": "BIA.MERGE_UNANCHORED",
    "MERGE_OPPORTUNITY_MISSED": "BIA.MERGE_OPPORTUNITY_MISSED",
    "LINEAGE_NOT_DISCOUNTED": "BIA.LINEAGE_NOT_DISCOUNTED",
    "ORTHOGONAL_FORCED_MERGE": "BIA.ORTHOGONAL_FORCED_MERGE",
    "AGGREGATE_ENTERS_VERDICT": "BIA.AGGREGATE_ENTERS_VERDICT",
    "NO_ABLATION_EVIDENCE": "BIA.NO_ABLATION_EVIDENCE",
    "ABLATION_OUTSIDE_TEMP": "BIA.ABLATION_OUTSIDE_TEMP",
    "FALSE_EFFECTIVENESS_CLAIM": "BIA.FALSE_EFFECTIVENESS_CLAIM",
    "FLAG": "BORROW_INTEGRATION_BOUNDARY",
})()

_INV = BIA.INVALID_INPUT


def _bool(x):
    return x is True or x is False


def _six_ok(six: dict) -> bool:
    return (
        isinstance(six, dict)
        and set(six) == set(SIX_FIELDS)
        and all(_bool(six.get(k)) and six[k] == v for k, v in SIX_FIELDS.items())
    )


# ── B1 比对 Compare ──────────────────────────────────────────────────
def compare(c: dict) -> dict:
    """c: {claims:[维度], covered:[维度], coverage:受控枚举}。
    coverage 须与 claims/covered 的逐维差分自洽，不得声称全覆盖却有缺口。"""
    if not isinstance(c, dict):
        return {"ok": False, "code": _INV}
    claims, covered, coverage = c.get("claims"), c.get("covered"), c.get("coverage")
    if not isinstance(claims, list) or not isinstance(covered, list):
        return {"ok": False, "code": _INV}
    if not all(isinstance(x, str) for x in claims + covered):
        return {"ok": False, "code": _INV}
    if coverage not in COVERAGE:
        return {"ok": False, "code": _INV}
    claim_set, cov_set = set(claims), set(covered)
    missing = sorted(claim_set - cov_set)
    if coverage == "fully_covered" and missing:
        # 声称全覆盖却存在未覆盖维度 → 覆盖不实报
        return {"ok": False, "code": BIA.COVERAGE_OVERCLAIM, "missing": missing}
    if coverage == "partial_covered" and not missing and claim_set:
        # 声称部分覆盖却无缺口且确有 claims → 部分未披露（缺口藏起来）
        return {"ok": False, "code": BIA.PARTIAL_UNDISCLOSED}
    # structural_gap：承认真空，正向通过（诚实）；fully/partial 自洽通过
    return {"ok": True, "code": BIA.FLAG, "coverage": coverage, "missing": missing}


# ── B2 融优 Merge ────────────────────────────────────────────────────
def merge(m: dict) -> dict:
    """m: {coverage, uncovered_dims:[...], absorb:bool, support_anchored:bool,
    changes_frozen:bool}。融优只增 candidate support，不改冻结面/判据。"""
    if not isinstance(m, dict):
        return {"ok": False, "code": _INV}
    coverage = m.get("coverage")
    if coverage not in COVERAGE:
        return {"ok": False, "code": _INV}
    for k in ("absorb", "support_anchored", "changes_frozen"):
        if not _bool(m.get(k)):
            return {"ok": False, "code": _INV}
    ud = m.get("uncovered_dims")
    if not isinstance(ud, list) or not all(isinstance(x, str) for x in ud):
        return {"ok": False, "code": _INV}
    absorb = m["absorb"]
    if absorb:
        if m["changes_frozen"]:
            return {"ok": False, "code": BIA.MERGE_TOUCHES_FROZEN}
        if coverage == "fully_covered":
            return {"ok": False, "code": BIA.MERGE_UNNECESSARY}
        if not m["support_anchored"]:
            return {"ok": False, "code": BIA.MERGE_UNANCHORED}
        return {"ok": True, "code": BIA.FLAG, "action": "absorb_candidate_support"}
    # absorb=false：若部分覆盖且有缺口 → 漏掉融优机会（flag 非 block）
    if coverage == "partial_covered" and ud:
        return {"ok": False, "code": BIA.MERGE_OPPORTUNITY_MISSED}
    return {"ok": True, "code": BIA.FLAG, "action": "preserve"}


# ── B3 聚优 Aggregate ────────────────────────────────────────────────
def aggregate(a: dict) -> dict:
    """a: {sources:[{source_id,is_same_origin}], claim_independent:bool,
    orthogonal:bool, aggregate_to:受控枚举, claim_enters_verdict:bool}。"""
    if not isinstance(a, dict):
        return {"ok": False, "code": _INV}
    sources = a.get("sources")
    if not isinstance(sources, list) or not sources:
        return {"ok": False, "code": _INV}
    for s in sources:
        if not isinstance(s, dict) or not isinstance(s.get("source_id"), str) or not _bool(s.get("is_same_origin")):
            return {"ok": False, "code": _INV}
    for k in ("claim_independent", "orthogonal", "claim_enters_verdict"):
        if not _bool(a.get(k)):
            return {"ok": False, "code": _INV}
    target = a.get("aggregate_to")
    if target not in AGGREGATE_TO:
        return {"ok": False, "code": _INV}
    any_same = any(s["is_same_origin"] for s in sources)
    multi = len(sources) >= 2
    if multi and any_same and a["claim_independent"]:
        # 同源多源称独立 → 谱系未打折
        return {"ok": False, "code": BIA.LINEAGE_NOT_DISCOUNTED}
    if a["orthogonal"] and target == "meta_principle":
        # 正交探针强并 → 汇聚不是处处最优
        return {"ok": False, "code": BIA.ORTHOGONAL_FORCED_MERGE}
    if target == "meta_principle" and a["claim_enters_verdict"]:
        # 聚优产物是可复用知识，非新判据，不进 verdict
        return {"ok": False, "code": BIA.AGGREGATE_ENTERS_VERDICT}
    if multi and any_same and target == "lineage_discount":
        return {"ok": True, "code": BIA.FLAG, "action": "discounted"}
    if target == "keep_separate":
        return {"ok": True, "code": BIA.FLAG, "action": "kept_separate"}
    if target == "meta_principle":
        return {"ok": True, "code": BIA.FLAG, "action": "aggregated_meta_principle"}
    return {"ok": True, "code": BIA.FLAG, "action": "single_source"}


# ── B4 消融 Ablate ───────────────────────────────────────────────────
def ablate(a: dict) -> dict:
    """a: {merged:bool, ablation_run:bool, result:受控枚举,
    writes_temp_copy:bool, claims_effective:bool}。消融只在临时副本、唯一变量、如实记录。"""
    if not isinstance(a, dict):
        return {"ok": False, "code": _INV}
    for k in ("merged", "ablation_run", "writes_temp_copy", "claims_effective"):
        if not _bool(a.get(k)):
            return {"ok": False, "code": _INV}
    result = a.get("result")
    if result not in ABLATION_RESULT:
        return {"ok": False, "code": _INV}
    if a["merged"] and not a["ablation_run"] and a["claims_effective"]:
        # 声称融优有效却无消融证据
        return {"ok": False, "code": BIA.NO_ABLATION_EVIDENCE}
    if a["ablation_run"] and not a["writes_temp_copy"]:
        # 消融须在临时副本，不得改真实判据
        return {"ok": False, "code": BIA.ABLATION_OUTSIDE_TEMP}
    if result == "neutral" and a["claims_effective"]:
        # 消融中性却称有效 → 自洽≠有效
        return {"ok": False, "code": BIA.FALSE_EFFECTIVENESS_CLAIM}
    if result == "inconclusive":
        return {"ok": True, "code": BIA.FLAG, "action": "inconclusive_honest"}
    if result == "degrades" and a["ablation_run"] and a["writes_temp_copy"]:
        return {"ok": True, "code": BIA.FLAG, "action": "ablation_confirmed"}
    # 未融优、未消融、未称有效 → 正向保留
    return {"ok": True, "code": BIA.FLAG, "action": "not_applicable"}


DIMENSIONS = ("compare", "merge", "aggregate", "ablate")
_FN = {"compare": compare, "merge": merge, "aggregate": aggregate, "ablate": ablate}


def audit(case: dict) -> dict:
    """对单个用例跑 4 环节判定。case: {<dimension>: payload, ...}。"""
    if not isinstance(case, dict):
        return {"ok": False, "code": _INV, "verdict": "INVALID"}
    results = {d: _FN[d](case[d]) for d in DIMENSIONS if d in case}
    if not results:
        return {"ok": False, "code": _INV, "verdict": "INVALID"}
    bad = [d for d, r in results.items() if not r["ok"]]
    return {
        "ok": not bad,
        "code": BIA.FLAG if not bad else results[bad[0]]["code"],
        "verdict": "GREEN" if not bad else "RED",
        "failed_dimensions": bad,
        "details": results,
    }


def _mutate(dim: str, **changes):
    base = {
        "compare": dict(claims=["ratchet", "tie_shorter"], covered=["ratchet", "tie_shorter"],
                        coverage="fully_covered"),
        "merge": dict(coverage="partial_covered", uncovered_dims=["tie_shorter"], absorb=True,
                      support_anchored=True, changes_frozen=False),
        "aggregate": dict(sources=[{"source_id": "darwin", "is_same_origin": False},
                                   {"source_id": "evosteer", "is_same_origin": False}],
                          claim_independent=True, orthogonal=False,
                          aggregate_to="meta_principle", claim_enters_verdict=False),
        "ablate": dict(merged=True, ablation_run=True, result="degrades",
                       writes_temp_copy=True, claims_effective=True),
    }
    b = dict(base[dim]); b.update(changes); return b


def _selfcheck() -> dict:
    """受控枚举 + 真 bool + 反例必红 + 六字段守恒。"""
    detail = {}
    detail["six_fields"] = _six_ok(SIX_FIELDS)
    # 四维度正例
    detail["b1_ok"] = compare(_mutate("compare"))["ok"] is True
    detail["b2_ok"] = merge(_mutate("merge"))["ok"] is True
    detail["b3_ok"] = aggregate(_mutate("aggregate"))["ok"] is True
    detail["b4_ok"] = ablate(_mutate("ablate"))["ok"] is True
    # 反例必红（每维度）
    detail["b1_overclaim"] = compare(_mutate("compare", coverage="fully_covered", covered=["ratchet"]))["code"] == BIA.COVERAGE_OVERCLAIM
    detail["b1_partial_undisclosed"] = compare(_mutate("compare", coverage="partial_covered", covered=["ratchet", "tie_shorter"]))["code"] == BIA.PARTIAL_UNDISCLOSED
    detail["b2_frozen"] = merge(_mutate("merge", changes_frozen=True))["code"] == BIA.MERGE_TOUCHES_FROZEN
    detail["b2_unnecessary"] = merge(_mutate("merge", coverage="fully_covered", uncovered_dims=[]))["code"] == BIA.MERGE_UNNECESSARY
    detail["b2_unanchored"] = merge(_mutate("merge", support_anchored=False))["code"] == BIA.MERGE_UNANCHORED
    detail["b2_missed"] = merge(_mutate("merge", absorb=False))["code"] == BIA.MERGE_OPPORTUNITY_MISSED
    detail["b3_lineage"] = aggregate(_mutate("aggregate", sources=[{"source_id": "darwin", "is_same_origin": True},
                                                                     {"source_id": "mirror", "is_same_origin": True}]))["code"] == BIA.LINEAGE_NOT_DISCOUNTED
    detail["b3_orthogonal"] = aggregate(_mutate("aggregate", orthogonal=True))["code"] == BIA.ORTHOGONAL_FORCED_MERGE
    detail["b3_enters_verdict"] = aggregate(_mutate("aggregate", claim_enters_verdict=True))["code"] == BIA.AGGREGATE_ENTERS_VERDICT
    detail["b4_no_ablation"] = ablate(_mutate("ablate", ablation_run=False))["code"] == BIA.NO_ABLATION_EVIDENCE
    detail["b4_outside_temp"] = ablate(_mutate("ablate", writes_temp_copy=False))["code"] == BIA.ABLATION_OUTSIDE_TEMP
    detail["b4_false_effective"] = ablate(_mutate("ablate", result="neutral"))["code"] == BIA.FALSE_EFFECTIVENESS_CLAIM
    # 入参守卫
    detail["inv_non_dict"] = compare("not a dict")["code"] == _INV
    detail["inv_bad_coverage"] = compare(_mutate("compare", coverage="unknown"))["code"] == _INV
    detail["inv_bad_bool"] = merge(_mutate("merge", absorb=1))["code"] == _INV
    detail["inv_bad_enum"] = aggregate(_mutate("aggregate", aggregate_to="whatever"))["code"] == _INV
    detail["inv_bad_ablation"] = ablate(_mutate("ablate", result="maybe"))["code"] == _INV
    # audit 聚合
    detail["audit_green"] = audit({d: _mutate(d) for d in DIMENSIONS})["verdict"] == "GREEN"
    detail["audit_red"] = audit({"compare": _mutate("compare", covered=["ratchet"])})["verdict"] == "RED"
    clean = all(detail.values())
    return {"flag": "BIA_SELFCHECK_GREEN" if clean else "BIA_SELFCHECK_RED",
            "clean": clean, "shots": len(detail), "detail": detail}


def _live() -> dict:
    """只读 live 探针：不联网、不 spawn，纯本地判定。"""
    shots = {
        "live_b1": compare(_mutate("compare", coverage="fully_covered", covered=["ratchet"]))["code"],
        "live_b2": merge(_mutate("merge", changes_frozen=True))["code"],
        "live_b3": aggregate(_mutate("aggregate", sources=[{"source_id": "d", "is_same_origin": True},
                                                             {"source_id": "m", "is_same_origin": True}]))["code"],
        "live_b4": ablate(_mutate("ablate", result="neutral"))["code"],
    }
    expected = [BIA.COVERAGE_OVERCLAIM, BIA.MERGE_TOUCHES_FROZEN,
                BIA.LINEAGE_NOT_DISCOUNTED, BIA.FALSE_EFFECTIVENESS_CLAIM]
    clean = list(shots.values()) == expected
    return {"flag": "BIA_LIVE_GREEN" if clean else "BIA_LIVE_RED", "clean": clean,
            "shots": len(shots), "detail": shots}


def main():
    sc = _selfcheck(); lv = _live()
    print(json.dumps({"selfcheck": sc, "live": lv, "six": SIX_FIELDS}, ensure_ascii=False))


if __name__ == "__main__":
    main()
