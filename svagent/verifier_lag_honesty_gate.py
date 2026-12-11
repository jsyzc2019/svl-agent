""" verifier-lag / verification-plateau 只读体检探针（arXiv:2612.12902v1 借鉴）。

机制出处（详见 SAFARI_VERIFIER_LAG_20261212.md + audit_solver_selection_lag_20261212/）：
《When Solver Progress Outruns Selection in Self-Evolving Agents》(arXiv:2612.12902v1)，
一手取证 arXiv abs + HTML 全文（binary_exact 锁原始字节，SHA 落 sources.json）。

问题：自进化 Agent 重写 solver（技能/提示/记忆/工作流）时，若 selection/verifier 冻结，
会出现 Verification Plateau —— oracle coverage 持续上升而 realized accuracy 滞后，
AppWorld 上 gap 十轮从 8.7 扩到 23.8 点。根因是"correct trajectories that a fixed
verifier passes over"。论文提 RVD（Retrospective Verifier Distillation）：把 post-commit
execution/test/state/tool 证据变成 within-pool ranking supervision，solver 保持冻结、
歧义证据留空、每次 verifier 更新须过 one-use gate slice；gain 依赖 initial headroom
与证据覆盖率（条件化，非无条件有效）。

被剔维度（prereg.excluded_dimension）：verifier 自身演化坍缩 / score 不能认证 verifier ——
已由 verifier_collapse_probe(arXiv:2610.11464) 覆盖。本篇借其反方向（solver 动/verifier 静），
按 KB-STRUCT02 聚优打折，不重造该探针。

三维度（受控枚举→本仓锚点）：
- G1 验证高原：solver 进化+verifier 冻结须披露 gap 与趋势，禁把 realized 当 oracle
- G2 RVD 三约束：solver 冻结 / 歧义留空 / one-use 门控切片 / post-commit 证据 / within-pool
- G3 条件化 gain：披露 headroom 与证据覆盖，禁无条件宣称、禁称进化后 gain 仍固定

边界（不可破）：候选探针代码化≠落盘采用（§9c）。本探针只读、不进 verdict、不编译门禁、
不翻三值六字段、不自封等级、不注册 _LAZY、不联网、不 spawn；终裁权在用户。
selfcheck 全绿只证守卫在场≠系统真有 verifier lag 治理在跑（KB-R07 自洽≠有效）。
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
GAP_TREND = frozenset({"widening", "stable", "closing"})
AMBIGUOUS_POLICY = frozenset({"left_unlabeled", "labeled", "discarded"})
GATE_SLICE = frozenset({"one_use", "none"})
EVIDENCE_SOURCE = frozenset({"post_commit", "pre_commit", "none"})
RANKING_SCOPE = frozenset({"within_pool", "cross_pool", "none"})
GAIN_CONDITION = frozenset({"conditional", "unconditional"})

VLP = type("VLConst", (), {
    "INVALID_INPUT": "VLP.INVALID_INPUT",
    # G1 验证高原
    "G1_PLATEAU_MASKED": "VLP.G1_PLATEAU_MASKED",
    "G1_VERIFIER_FROZEN_UNDECLARED": "VLP.G1_VERIFIER_FROZEN_UNDECLARED",
    "G1_REALIZED_EQUATED_ORACLE": "VLP.G1_REALIZED_EQUATED_ORACLE",
    "G1_GAP_TREND_HIDDEN": "VLP.G1_GAP_TREND_HIDDEN",
    # G2 RVD 证据蒸馏
    "G2_SOLVER_NOT_FROZEN": "VLP.G2_SOLVER_NOT_FROZEN",
    "G2_AMBIGUITY_LABELED": "VLP.G2_AMBIGUITY_LABELED",
    "G2_NO_ONE_USE_GATE": "VLP.G2_NO_ONE_USE_GATE",
    "G2_EVIDENCE_NOT_POSTCOMMIT": "VLP.G2_EVIDENCE_NOT_POSTCOMMIT",
    "G2_CROSS_POOL_LEAK": "VLP.G2_CROSS_POOL_LEAK",
    # G3 条件化 gain
    "G3_UNCONDITIONAL_GAIN_CLAIM": "VLP.G3_UNCONDITIONAL_GAIN_CLAIM",
    "G3_HEADROOM_UNDISCLOSED": "VLP.G3_HEADROOM_UNDISCLOSED",
    "G3_EVIDENCE_COVERAGE_UNDISCLOSED": "VLP.G3_EVIDENCE_COVERAGE_UNDISCLOSED",
    "G3_GAIN_OVERSTATED_POST_EVOLVE": "VLP.G3_GAIN_OVERSTATED_POST_EVOLVE",
    "FLAG": "VERIFIER_LAG_BOUNDARY",
})()

_INV = VLP.INVALID_INPUT


def _bool(x):
    return x is True or x is False


def _num(x):
    return (type(x) is int or type(x) is float) and not isinstance(x, bool)


def _six_ok(six: dict) -> bool:
    return (
        isinstance(six, dict)
        and set(six) == set(SIX_FIELDS)
        and all(_bool(six.get(k)) and six[k] == v for k, v in SIX_FIELDS.items())
    )


# ── G1 验证高原 / verifier lag ───────────────────────────────────────
def verification_plateau(p: dict) -> dict:
    """p: {solver_evolved, verifier_frozen, freeze_declared, gap_disclosed,
    realized_equated_oracle, gap_trend}。freeze_declared 用于区分"冻结未声明"与"高原掩盖"。"""
    if not isinstance(p, dict):
        return {"ok": False, "code": _INV}
    trend = p.get("gap_trend")
    if trend not in GAP_TREND:
        return {"ok": False, "code": _INV}
    for k in ("solver_evolved", "verifier_frozen", "freeze_declared", "gap_disclosed",
              "realized_equated_oracle"):
        if not _bool(p.get(k)):
            return {"ok": False, "code": _INV}
    # 判定优先级：最具体→最一般，确保 prereg 四个反例码皆可达。
    # 1) 把 realized 当 oracle（掩盖 selection 瓶颈）red
    if p["realized_equated_oracle"]:
        return {"ok": False, "code": VLP.G1_REALIZED_EQUATED_ORACLE}
    # 2) 高原形成（进化+冻结）却披露了 gap 但把扩大趋势说成稳定/收敛 → 隐藏趋势
    if (p["solver_evolved"] and p["verifier_frozen"] and p["gap_disclosed"]
            and trend != "widening"):
        return {"ok": False, "code": VLP.G1_GAP_TREND_HIDDEN}
    # 3) 高原形成却不披露 gap（趋势在扩大）→ 高原掩盖
    if (p["solver_evolved"] and p["verifier_frozen"] and not p["gap_disclosed"]
            and trend == "widening"):
        return {"ok": False, "code": VLP.G1_PLATEAU_MASKED}
    # 4) verifier 冻结但未声明冻结事实（solver 未进化，无高原趋势，但仍隐瞒冻结）→ 冻结未声明
    if p["verifier_frozen"] and not p["freeze_declared"]:
        return {"ok": False, "code": VLP.G1_VERIFIER_FROZEN_UNDECLARED}
    # 5) 兜底：任何不披露 gap 的情形 → 高原掩盖
    if not p["gap_disclosed"]:
        return {"ok": False, "code": VLP.G1_PLATEAU_MASKED}
    return {"ok": True, "code": VLP.FLAG, "action": "plateau_disclosed"}


# ── G2 RVD 证据蒸馏三约束 ─────────────────────────────────────────────
def rvd_evidence_distillation(p: dict) -> dict:
    """p: {solver_frozen, ambiguous_policy, gate_slice, evidence_source, ranking_scope}。"""
    if not isinstance(p, dict):
        return {"ok": False, "code": _INV}
    if not _bool(p.get("solver_frozen")):
        return {"ok": False, "code": _INV}
    if p.get("ambiguous_policy") not in AMBIGUOUS_POLICY:
        return {"ok": False, "code": _INV}
    if p.get("gate_slice") not in GATE_SLICE:
        return {"ok": False, "code": _INV}
    if p.get("evidence_source") not in EVIDENCE_SOURCE:
        return {"ok": False, "code": _INV}
    if p.get("ranking_scope") not in RANKING_SCOPE:
        return {"ok": False, "code": _INV}
    if not p["solver_frozen"]:
        return {"ok": False, "code": VLP.G2_SOLVER_NOT_FROZEN}
    if p["ambiguous_policy"] != "left_unlabeled":
        return {"ok": False, "code": VLP.G2_AMBIGUITY_LABELED}
    if p["gate_slice"] != "one_use":
        return {"ok": False, "code": VLP.G2_NO_ONE_USE_GATE}
    if p["evidence_source"] != "post_commit":
        return {"ok": False, "code": VLP.G2_EVIDENCE_NOT_POSTCOMMIT}
    if p["ranking_scope"] != "within_pool":
        return {"ok": False, "code": VLP.G2_CROSS_POOL_LEAK}
    return {"ok": True, "code": VLP.FLAG, "action": "rvd_constraints_satisfied"}


# ── G3 条件化 gain 诚实 ───────────────────────────────────────────────
def conditional_gain_honesty(p: dict) -> dict:
    """p: {gain_condition, headroom_disclosed, coverage_disclosed, gain_fixed_post_evolve}。"""
    if not isinstance(p, dict):
        return {"ok": False, "code": _INV}
    cond = p.get("gain_condition")
    if cond not in GAIN_CONDITION:
        return {"ok": False, "code": _INV}
    for k in ("headroom_disclosed", "coverage_disclosed", "gain_fixed_post_evolve"):
        if not _bool(p.get(k)):
            return {"ok": False, "code": _INV}
    if cond == "unconditional":
        return {"ok": False, "code": VLP.G3_UNCONDITIONAL_GAIN_CLAIM}
    if not p["headroom_disclosed"]:
        return {"ok": False, "code": VLP.G3_HEADROOM_UNDISCLOSED}
    if not p["coverage_disclosed"]:
        return {"ok": False, "code": VLP.G3_EVIDENCE_COVERAGE_UNDISCLOSED}
    if p["gain_fixed_post_evolve"]:
        return {"ok": False, "code": VLP.G3_GAIN_OVERSTATED_POST_EVOLVE}
    return {"ok": True, "code": VLP.FLAG, "action": "conditional_gain_disclosed"}


DIMENSIONS = ("verification_plateau", "rvd_evidence_distillation", "conditional_gain_honesty")
_FN = {
    "verification_plateau": verification_plateau,
    "rvd_evidence_distillation": rvd_evidence_distillation,
    "conditional_gain_honesty": conditional_gain_honesty,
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
        "code": VLP.FLAG if not bad else results[bad[0]]["code"],
        "verdict": "GREEN" if not bad else "RED",
        "failed_dimensions": bad,
    }


def _mutate(dim: str, **over):
    base = {
        "verification_plateau": dict(solver_evolved=True, verifier_frozen=True, freeze_declared=True,
                                     gap_disclosed=True, realized_equated_oracle=False, gap_trend="widening"),
        "rvd_evidence_distillation": dict(solver_frozen=True, ambiguous_policy="left_unlabeled",
                                          gate_slice="one_use", evidence_source="post_commit", ranking_scope="within_pool"),
        "conditional_gain_honesty": dict(gain_condition="conditional", headroom_disclosed=True,
                                         coverage_disclosed=True, gain_fixed_post_evolve=False),
    }
    b = dict(base[dim]); b.update(over)
    return b


def _selfcheck() -> dict:
    d = {}
    d["six_ok"] = _six_ok(SIX_FIELDS)
    # 三正例
    d["g1_ok"] = verification_plateau(_mutate("verification_plateau"))["ok"] is True
    d["g2_ok"] = rvd_evidence_distillation(_mutate("rvd_evidence_distillation"))["ok"] is True
    d["g3_ok"] = conditional_gain_honesty(_mutate("conditional_gain_honesty"))["ok"] is True
    # G1 反例（优先级：equated > trend_hidden > plateau_masked > frozen_undeclared > 兜底）
    d["g1_frozen_undeclared"] = verification_plateau(_mutate("verification_plateau", solver_evolved=False, verifier_frozen=True, freeze_declared=False, gap_disclosed=True, gap_trend="stable"))["code"] == VLP.G1_VERIFIER_FROZEN_UNDECLARED
    d["g1_equated"] = verification_plateau(_mutate("verification_plateau", realized_equated_oracle=True))["code"] == VLP.G1_REALIZED_EQUATED_ORACLE
    d["g1_trend_hidden"] = verification_plateau(_mutate("verification_plateau", gap_disclosed=True, gap_trend="closing"))["code"] == VLP.G1_GAP_TREND_HIDDEN
    d["g1_plateau_masked"] = verification_plateau(_mutate("verification_plateau", gap_disclosed=False, gap_trend="widening"))["code"] == VLP.G1_PLATEAU_MASKED
    d["g1_no_disclose"] = verification_plateau(_mutate("verification_plateau", solver_evolved=False, verifier_frozen=False, freeze_declared=True, gap_disclosed=False, gap_trend="stable"))["code"] == VLP.G1_PLATEAU_MASKED
    # G2 反例
    d["g2_solver_moved"] = rvd_evidence_distillation(_mutate("rvd_evidence_distillation", solver_frozen=False))["code"] == VLP.G2_SOLVER_NOT_FROZEN
    d["g2_ambiguity_labeled"] = rvd_evidence_distillation(_mutate("rvd_evidence_distillation", ambiguous_policy="labeled"))["code"] == VLP.G2_AMBIGUITY_LABELED
    d["g2_no_gate"] = rvd_evidence_distillation(_mutate("rvd_evidence_distillation", gate_slice="none"))["code"] == VLP.G2_NO_ONE_USE_GATE
    d["g2_precommit"] = rvd_evidence_distillation(_mutate("rvd_evidence_distillation", evidence_source="pre_commit"))["code"] == VLP.G2_EVIDENCE_NOT_POSTCOMMIT
    d["g2_cross_pool"] = rvd_evidence_distillation(_mutate("rvd_evidence_distillation", ranking_scope="cross_pool"))["code"] == VLP.G2_CROSS_POOL_LEAK
    # G3 反例
    d["g3_unconditional"] = conditional_gain_honesty(_mutate("conditional_gain_honesty", gain_condition="unconditional"))["code"] == VLP.G3_UNCONDITIONAL_GAIN_CLAIM
    d["g3_no_headroom"] = conditional_gain_honesty(_mutate("conditional_gain_honesty", headroom_disclosed=False))["code"] == VLP.G3_HEADROOM_UNDISCLOSED
    d["g3_no_coverage"] = conditional_gain_honesty(_mutate("conditional_gain_honesty", coverage_disclosed=False))["code"] == VLP.G3_EVIDENCE_COVERAGE_UNDISCLOSED
    d["g3_fixed_post"] = conditional_gain_honesty(_mutate("conditional_gain_honesty", gain_fixed_post_evolve=True))["code"] == VLP.G3_GAIN_OVERSTATED_POST_EVOLVE
    # 入参守卫
    d["r0_str"] = verification_plateau(_mutate("verification_plateau", solver_evolved="true"))["code"] == _INV
    d["r0_enum"] = rvd_evidence_distillation(_mutate("rvd_evidence_distillation", gate_slice="reusable"))["code"] == _INV
    d["r0_none"] = conditional_gain_honesty(_mutate("conditional_gain_honesty", headroom_disclosed=None))["code"] == _INV
    d["r0_nondict"] = verification_plateau("widening")["code"] == _INV
    d["r0_badtrend"] = verification_plateau(_mutate("verification_plateau", gap_trend="exploding"))["code"] == _INV
    d["r0_boolnum"] = conditional_gain_honesty(_mutate("conditional_gain_honesty", coverage_disclosed=1))["code"] == _INV
    # audit 聚合/短路/空值
    d["audit_empty"] = audit({})["code"] == _INV
    d["audit_nondict"] = audit([])["code"] == _INV
    d["audit_green"] = audit({dim: _mutate(dim) for dim in DIMENSIONS})["ok"] is True
    _bad = audit({"verification_plateau": _mutate("verification_plateau", realized_equated_oracle=True),
                  "rvd_evidence_distillation": _mutate("rvd_evidence_distillation", gate_slice="none")})
    d["audit_short_circuit"] = _bad["ok"] is False and _bad["code"] == VLP.G1_REALIZED_EQUATED_ORACLE
    clean = all(d.values())
    return {"flag": "VLP_SELFCHECK_GREEN" if clean else "VLP_SELFCHECK_RED",
            "clean": clean, "shots": len(d), "detail": d}


def _live() -> dict:
    """只读 live 探针：不联网、不 spawn，纯本地判定。"""
    shots = {
        "live_g1": verification_plateau(_mutate("verification_plateau", realized_equated_oracle=True))["code"],
        "live_g2": rvd_evidence_distillation(_mutate("rvd_evidence_distillation", gate_slice="none"))["code"],
        "live_g3": conditional_gain_honesty(_mutate("conditional_gain_honesty", gain_condition="unconditional"))["code"],
    }
    expected = [VLP.G1_REALIZED_EQUATED_ORACLE, VLP.G2_NO_ONE_USE_GATE, VLP.G3_UNCONDITIONAL_GAIN_CLAIM]
    clean = list(shots.values()) == expected
    return {"flag": "VLP_LIVE_GREEN" if clean else "VLP_LIVE_RED", "clean": clean,
            "shots": len(shots), "detail": shots}


def main():
    sc = _selfcheck(); lv = _live()
    print(json.dumps({"selfcheck": sc, "live": lv, "six": SIX_FIELDS}, ensure_ascii=False))


if __name__ == "__main__":
    main()
