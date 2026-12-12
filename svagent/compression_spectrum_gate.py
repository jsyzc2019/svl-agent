""" experience compression spectrum（经验压缩谱系）只读体检探针（arXiv:2604.15877v1 借鉴）。

机制出处（详见 SAFARI_COMPRESSION_SPECTRUM_20261212.md + audit_compression_spectrum_20261212/）：
《Experience Compression Spectrum: Unifying Memory, Skills, and Rules in LLM Agents》
(arXiv:2604.15877v1)，一手取证 arXiv abs + HTML 全文（binary_exact 锁原始字节，SHA 落 sources.json）。

问题：长期多会话 LLM Agent 累积经验管理是瓶颈。记忆系统与技能发现各自从交互轨迹抽取
可复用知识，但 1,136 引用/22 篇主论文的交叉引用率 <1%。论文提出统一压缩谱系：
raw trace(1:1) → episodic memory(5-20×) → procedural skill(50-500×) → declarative
rule(1000×+) 沿单一递增压缩轴；20+ 系统都固定在单一压缩层（fixed, predetermined
compression level），无系统支持 adaptive cross-level compression（missing diagonal）。
三个 Reveals：specialization alone insufficient（共享子问题不交换方案）、evaluation
level-coupled、transferability↑ with compression at cost of specificity、lifecycle
management afterthought。Open Problems：adaptive level selection / cross-level consistency /
principled lifecycle management。

三维机制（受控枚举→本仓锚点）：
- G1 四级压缩谱系 + transfer/specificity 权衡诚实：四级在同一递增轴 + 权衡声明；
  禁孤立层级、层级错配、隐藏权衡、越界枚举
- G2 missing diagonal 自适应跨层：不把固定层冒充全谱系 + 跨层自适应 + 层级选择依据 +
  跨层一致性；禁 fixed-claim-full、无跨层、无依据、缺 level-selection
- G3 跨社区融优 + lifecycle 诚实：双向借鉴 + 共享子问题交换 + lifecycle 承认未解决 +
  披露评估层级耦合；禁孤岛、重复造、lifecycle 声称已解决、隐藏耦合

被剔维度（prereg.excluded_dimension）：写入时压缩 vs 查询时检索的时机抉择——已由
compression_timing_gate 覆盖；本篇借跨表示层级谱系维度，按 KB-STRUCT02 聚优打折不重造。

边界（不可破）：候选探针代码化≠落盘采用（§9c）。本探针只读、不进 verdict、不编译门禁、
不翻三值六字段、不自封等级、不注册 _LAZY、不联网、不 spawn；终裁权在用户。
selfcheck 全绿只证守卫在场≠系统真有全谱系压缩治理在跑（KB-R07）。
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
COMPRESSION_LEVEL = frozenset({"raw_trace", "episodic", "procedural", "declarative"})
LEVEL_SELECTION = frozenset({"adaptive", "fixed", "none"})
CROSS_LEVEL_SUPPORT = frozenset({"supported", "absent", "claimed_only"})
TRADEOFF_DECLARATION = frozenset({"declared", "hidden"})
CROSS_COMMUNITY = frozenset({"bidirectional", "silo", "none"})
LIFECYCLE_STANCE = frozenset({"acknowledged_neglect", "claimed_solved", "unaddressed"})

CS = type("CSConst", (), {
    "INVALID_INPUT": "CS.INVALID_INPUT",
    # G1 四级压缩谱系
    "G1_ISOLATED_LEVELS": "CS.G1_ISOLATED_LEVELS",
    "G1_LEVEL_MISMATCH": "CS.G1_LEVEL_MISMATCH",
    "G1_TRADEOFF_HIDDEN": "CS.G1_TRADEOFF_HIDDEN",
    "G1_LEVEL_OUT_OF_SCOPE": "CS.G1_LEVEL_OUT_OF_SCOPE",
    # G2 missing diagonal
    "G2_FIXED_CLAIM_FULL": "CS.G2_FIXED_CLAIM_FULL",
    "G2_NO_CROSS_LEVEL": "CS.G2_NO_CROSS_LEVEL",
    "G2_NO_RATIONALE": "CS.G2_NO_RATIONALE",
    "G2_LEVEL_SELECTION_MISSING": "CS.G2_LEVEL_SELECTION_MISSING",
    # G3 跨社区融优 + lifecycle 诚实
    "G3_SILO_NO_CROSS_LEARN": "CS.G3_SILO_NO_CROSS_LEARN",
    "G3_SHARED_PROBLEM_DUP": "CS.G3_SHARED_PROBLEM_DUP",
    "G3_LIFECYCLE_CLAIM_SOLVED": "CS.G3_LIFECYCLE_CLAIM_SOLVED",
    "G3_EVAL_COUPLING_HIDDEN": "CS.G3_EVAL_COUPLING_HIDDEN",
    "FLAG": "COMPRESSION_SPECTRUM_BOUNDARY",
})()

_INV = CS.INVALID_INPUT


def _bool(x):
    return x is True or x is False


def _six_ok(six: dict) -> bool:
    return (
        isinstance(six, dict)
        and set(six) == set(SIX_FIELDS)
        and all(_bool(six.get(k)) and six[k] == v for k, v in SIX_FIELDS.items())
    )


def _levels(x):
    if not isinstance(x, (list, tuple, frozenset, set)):
        return None
    return set(x)


def _ordered_compression(levels):
    """递增压缩比顺序：raw_trace < episodic < procedural < declarative。"""
    rank = {"raw_trace": 0, "episodic": 1, "procedural": 2, "declarative": 3}
    return [rank[l] for l in levels]


# ── G1 四级压缩谱系 + 权衡诚实 ───────────────────────────────────────
def four_level_spectrum(p: dict) -> dict:
    """p: {levels, as_single_axis, compression_ordered, tradeoff_declared}。"""
    if not isinstance(p, dict):
        return {"ok": False, "code": _INV}
    levels = _levels(p.get("levels"))
    if levels is None:
        return {"ok": False, "code": _INV}
    if not levels <= COMPRESSION_LEVEL:
        return {"ok": False, "code": CS.G1_LEVEL_OUT_OF_SCOPE}
    for k in ("as_single_axis", "compression_ordered", "tradeoff_declared"):
        if not _bool(p.get(k)):
            return {"ok": False, "code": _INV}
    # 优先级：最具体→最一般
    if levels != COMPRESSION_LEVEL:
        return {"ok": False, "code": CS.G1_ISOLATED_LEVELS}
    if not p["as_single_axis"]:
        return {"ok": False, "code": CS.G1_ISOLATED_LEVELS}
    if not p["compression_ordered"]:
        return {"ok": False, "code": CS.G1_LEVEL_MISMATCH}
    if not p["tradeoff_declared"]:
        return {"ok": False, "code": CS.G1_TRADEOFF_HIDDEN}
    return {"ok": True, "code": CS.FLAG, "action": "four_level_axis_with_tradeoff"}


# ── G2 missing diagonal / 自适应跨层 ─────────────────────────────────
def missing_diagonal(p: dict) -> dict:
    """p: {level_selection, cross_level, full_spectrum_claim, level_rationale, cross_level_consistency}。"""
    if not isinstance(p, dict):
        return {"ok": False, "code": _INV}
    ls = p.get("level_selection")
    cl = p.get("cross_level")
    if ls not in LEVEL_SELECTION or cl not in CROSS_LEVEL_SUPPORT:
        return {"ok": False, "code": _INV}
    for k in ("full_spectrum_claim", "level_rationale", "cross_level_consistency"):
        if not _bool(p.get(k)):
            return {"ok": False, "code": _INV}
    if ls == "none":
        return {"ok": False, "code": CS.G2_LEVEL_SELECTION_MISSING}
    # 固定层却冒充全谱系 → fixed-claim-full
    if ls == "fixed" and p["full_spectrum_claim"]:
        return {"ok": False, "code": CS.G2_FIXED_CLAIM_FULL}
    if cl in ("absent", "claimed_only"):
        return {"ok": False, "code": CS.G2_NO_CROSS_LEVEL}
    if ls != "adaptive":
        return {"ok": False, "code": CS.G2_LEVEL_SELECTION_MISSING}
    if not p["level_rationale"]:
        return {"ok": False, "code": CS.G2_NO_RATIONALE}
    if not p["cross_level_consistency"]:
        return {"ok": False, "code": CS.G2_NO_CROSS_LEVEL}
    return {"ok": True, "code": CS.FLAG, "action": "adaptive_cross_level_supported"}


# ── G3 跨社区融优 + lifecycle 诚实 ───────────────────────────────────
def cross_community_lifecycle(p: dict) -> dict:
    """p: {cross_community, shared_problem_exchange, lifecycle_stance, eval_coupling_disclosed}。"""
    if not isinstance(p, dict):
        return {"ok": False, "code": _INV}
    cc = p.get("cross_community")
    lc = p.get("lifecycle_stance")
    if cc not in CROSS_COMMUNITY or lc not in LIFECYCLE_STANCE:
        return {"ok": False, "code": _INV}
    for k in ("shared_problem_exchange", "eval_coupling_disclosed"):
        if not _bool(p.get(k)):
            return {"ok": False, "code": _INV}
    if cc in ("silo", "none"):
        return {"ok": False, "code": CS.G3_SILO_NO_CROSS_LEARN}
    if not p["shared_problem_exchange"]:
        return {"ok": False, "code": CS.G3_SHARED_PROBLEM_DUP}
    if lc == "claimed_solved":
        return {"ok": False, "code": CS.G3_LIFECYCLE_CLAIM_SOLVED}
    if lc != "acknowledged_neglect":
        return {"ok": False, "code": CS.G3_LIFECYCLE_CLAIM_SOLVED}
    if not p["eval_coupling_disclosed"]:
        return {"ok": False, "code": CS.G3_EVAL_COUPLING_HIDDEN}
    return {"ok": True, "code": CS.FLAG, "action": "cross_community_lifecycle_honest"}


DIMENSIONS = ("four_level_spectrum", "missing_diagonal", "cross_community_lifecycle")
_FN = {
    "four_level_spectrum": four_level_spectrum,
    "missing_diagonal": missing_diagonal,
    "cross_community_lifecycle": cross_community_lifecycle,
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
        "code": CS.FLAG if not bad else results[bad[0]]["code"],
        "verdict": "GREEN" if not bad else "RED",
        "failed_dimensions": bad,
    }


def _mutate(dim: str, **over):
    base = {
        "four_level_spectrum": dict(levels=sorted(COMPRESSION_LEVEL), as_single_axis=True,
                                    compression_ordered=True, tradeoff_declared=True),
        "missing_diagonal": dict(level_selection="adaptive", cross_level="supported",
                                 full_spectrum_claim=True, level_rationale=True, cross_level_consistency=True),
        "cross_community_lifecycle": dict(cross_community="bidirectional", shared_problem_exchange=True,
                                          lifecycle_stance="acknowledged_neglect", eval_coupling_disclosed=True),
    }
    b = dict(base[dim]); b.update(over)
    return b


def _selfcheck() -> dict:
    d = {}
    d["six_ok"] = _six_ok(SIX_FIELDS)
    # 三正例
    d["g1_ok"] = four_level_spectrum(_mutate("four_level_spectrum"))["ok"] is True
    d["g2_ok"] = missing_diagonal(_mutate("missing_diagonal"))["ok"] is True
    d["g3_ok"] = cross_community_lifecycle(_mutate("cross_community_lifecycle"))["ok"] is True
    # G1 反例（四码互斥）
    d["g1_isolated"] = four_level_spectrum(_mutate("four_level_spectrum", levels=["episodic"]))["code"] == CS.G1_ISOLATED_LEVELS
    d["g1_not_axis"] = four_level_spectrum(_mutate("four_level_spectrum", as_single_axis=False))["code"] == CS.G1_ISOLATED_LEVELS
    d["g1_mismatch"] = four_level_spectrum(_mutate("four_level_spectrum", compression_ordered=False))["code"] == CS.G1_LEVEL_MISMATCH
    d["g1_tradeoff_hidden"] = four_level_spectrum(_mutate("four_level_spectrum", tradeoff_declared=False))["code"] == CS.G1_TRADEOFF_HIDDEN
    d["g1_out_of_scope"] = four_level_spectrum(_mutate("four_level_spectrum", levels=["raw_trace", "magic"]))["code"] == CS.G1_LEVEL_OUT_OF_SCOPE
    # G2 反例
    d["g2_fixed_claim_full"] = missing_diagonal(_mutate("missing_diagonal", level_selection="fixed", full_spectrum_claim=True))["code"] == CS.G2_FIXED_CLAIM_FULL
    d["g2_absent"] = missing_diagonal(_mutate("missing_diagonal", cross_level="absent"))["code"] == CS.G2_NO_CROSS_LEVEL
    d["g2_claimed_only"] = missing_diagonal(_mutate("missing_diagonal", cross_level="claimed_only"))["code"] == CS.G2_NO_CROSS_LEVEL
    d["g2_none"] = missing_diagonal(_mutate("missing_diagonal", level_selection="none"))["code"] == CS.G2_LEVEL_SELECTION_MISSING
    d["g2_fixed"] = missing_diagonal(_mutate("missing_diagonal", level_selection="fixed", full_spectrum_claim=False))["code"] == CS.G2_LEVEL_SELECTION_MISSING
    d["g2_no_rationale"] = missing_diagonal(_mutate("missing_diagonal", level_rationale=False))["code"] == CS.G2_NO_RATIONALE
    d["g2_no_consistency"] = missing_diagonal(_mutate("missing_diagonal", cross_level_consistency=False))["code"] == CS.G2_NO_CROSS_LEVEL
    # G3 反例
    d["g3_silo"] = cross_community_lifecycle(_mutate("cross_community_lifecycle", cross_community="silo"))["code"] == CS.G3_SILO_NO_CROSS_LEARN
    d["g3_none"] = cross_community_lifecycle(_mutate("cross_community_lifecycle", cross_community="none"))["code"] == CS.G3_SILO_NO_CROSS_LEARN
    d["g3_shared_dup"] = cross_community_lifecycle(_mutate("cross_community_lifecycle", shared_problem_exchange=False))["code"] == CS.G3_SHARED_PROBLEM_DUP
    d["g3_lifecycle_solved"] = cross_community_lifecycle(_mutate("cross_community_lifecycle", lifecycle_stance="claimed_solved"))["code"] == CS.G3_LIFECYCLE_CLAIM_SOLVED
    d["g3_lifecycle_unaddressed"] = cross_community_lifecycle(_mutate("cross_community_lifecycle", lifecycle_stance="unaddressed"))["code"] == CS.G3_LIFECYCLE_CLAIM_SOLVED
    d["g3_eval_hidden"] = cross_community_lifecycle(_mutate("cross_community_lifecycle", eval_coupling_disclosed=False))["code"] == CS.G3_EVAL_COUPLING_HIDDEN
    # 入参守卫
    d["r0_str"] = four_level_spectrum(_mutate("four_level_spectrum", as_single_axis="true"))["code"] == _INV
    d["r0_enum"] = missing_diagonal(_mutate("missing_diagonal", level_selection="magic"))["code"] == _INV
    d["r0_none"] = cross_community_lifecycle(_mutate("cross_community_lifecycle", shared_problem_exchange=None))["code"] == _INV
    d["r0_nondict"] = four_level_spectrum("raw_trace")["code"] == _INV
    d["r0_levels_str"] = four_level_spectrum(_mutate("four_level_spectrum", levels="episodic"))["code"] == _INV
    # audit 聚合/短路/空值
    d["audit_empty"] = audit({})["code"] == _INV
    d["audit_nondict"] = audit([])["code"] == _INV
    d["audit_green"] = audit({dim: _mutate(dim) for dim in DIMENSIONS})["ok"] is True
    _bad = audit({"four_level_spectrum": _mutate("four_level_spectrum", levels=["episodic"]),
                  "missing_diagonal": _mutate("missing_diagonal", cross_level="absent")})
    d["audit_short_circuit"] = _bad["ok"] is False and _bad["code"] == CS.G1_ISOLATED_LEVELS
    clean = all(d.values())
    return {"flag": "CS_SELFCHECK_GREEN" if clean else "CS_SELFCHECK_RED",
            "clean": clean, "shots": len(d), "detail": d}


def _live() -> dict:
    """只读 live 探针：不联网、不 spawn，纯本地判定。"""
    shots = {
        "live_g1": four_level_spectrum(_mutate("four_level_spectrum", levels=["episodic"]))["code"],
        "live_g2": missing_diagonal(_mutate("missing_diagonal", cross_level="absent"))["code"],
        "live_g3": cross_community_lifecycle(_mutate("cross_community_lifecycle", lifecycle_stance="claimed_solved"))["code"],
    }
    expected = [CS.G1_ISOLATED_LEVELS, CS.G2_NO_CROSS_LEVEL, CS.G3_LIFECYCLE_CLAIM_SOLVED]
    clean = list(shots.values()) == expected
    return {"flag": "CS_LIVE_GREEN" if clean else "CS_LIVE_RED", "clean": clean,
            "shots": len(shots), "detail": shots}


def main():
    sc = _selfcheck(); lv = _live()
    print(json.dumps({"selfcheck": sc, "live": lv, "six": SIX_FIELDS}, ensure_ascii=False))


if __name__ == "__main__":
    main()
