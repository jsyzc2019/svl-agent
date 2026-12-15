# -*- coding: utf-8 -*-
"""§4S669 SCHG 技能污染诚实性门禁守卫测试（arXiv:2608.05810v2 借鉴）。

守护：
- prereg 先锁（prereg.json + SHA）与 32 逐字锚点 HIT
- 八维判据（相变/三层污染/不可逆/谱系缺口/pre-commit/三critic/联合边际/heuristic 诚实）
- audit 首红短路、受控 bool/枚举、六字段固定、selfcheck/live 全绿
- 负面断言覆盖律：核心术语在既有语料真空、BIA 去重成立、不进 verdict/不注册 _LAZY
"""
import hashlib
import json
from pathlib import Path

import svagent.skill_contamination_honesty_gate as schg

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "research_skill_contamination_20261215"
A = schg._A  # noqa: SLF001 - 测试内检查受控码表


# ---------- 取证与 prereg ----------
def test_sources_sha_locked():
    s = json.loads((D / "sources.json").read_text())
    for src in s["sources"]:
        b = (D / src["file"]).read_bytes()
        assert len(b) == src["bytes"]
        assert hashlib.sha256(b).hexdigest() == src["sha256"]


def test_anchors_all_verbatim_hit():
    norm = (D / "downloads" / "paper_text_norm.txt").read_text()
    anchors = json.loads((D / "anchors.json").read_text())
    assert anchors["anchor_count"] == 32 == len(anchors["anchors"])
    for a in anchors["anchors"]:
        assert a["a"] in norm, a


def test_prereg_sha_locked():
    b = (D / "prereg.json").read_bytes()
    assert hashlib.sha256(b).hexdigest() == (D / "prereg.json.sha256").read_text().strip()


def test_prereg_fields():
    d = json.loads((D / "prereg.json").read_text())
    assert d["prereg_locked_before_code"] is True
    assert d["dedup_result"].startswith("genuine_gap")
    assert len(d["pre_registered_hypotheses"]) == 8
    assert [h["id"] for h in d["pre_registered_hypotheses"]] == [f"H{i}" for i in range(1, 9)]


# ---------- H1 相变 ----------
def test_h1_monotonic_rejected():
    assert schg.check_phase_transition("t", monotonic_claim=True)["schg_code"] == A["monotonic_claim"]


def test_h1_no_kstar_rejected():
    assert schg.check_phase_transition("t", k_star_declared=False)["schg_code"] == A["kstar_undeclared"]


def test_h1_clean():
    assert schg.check_phase_transition("t")["schg_code"] == A["ok"]


# ---------- H2 三层污染 ----------
def test_h2_each_level_required():
    for kw in ("individual_defined", "combinatorial_defined", "systemic_defined"):
        assert schg.check_taxonomy_three_levels("t", **{kw: False})["schg_code"] == A["taxonomy_incomplete"]


def test_h2_clean():
    assert schg.check_taxonomy_three_levels("t")["schg_code"] == A["ok"]


# ---------- H3 不可逆 ----------
def test_h3_denied():
    assert schg.check_irreversibility("t", descendants_inherit_flawed=False)["schg_code"] == A["irreversibility_denied"]


def test_h3_rollback_overclaim():
    assert schg.check_irreversibility("t", source_rollback_sufficient=True)["schg_code"] == A["rollback_overclaimed"]


def test_h3_clean():
    assert schg.check_irreversibility("t")["schg_code"] == A["ok"]


# ---------- H4 谱系缺口 ----------
def test_h4_lineage_hidden():
    r = schg.check_lineage_gap("t", write_time_context_recorded=False, recovery_gap_declared=False)
    assert r["schg_code"] == A["lineage_gap_hidden"]


def test_h4_lineage_ok_when_gap_declared():
    r = schg.check_lineage_gap("t", write_time_context_recorded=False, recovery_gap_declared=True)
    assert r["schg_code"] == A["ok"]


def test_h4_posthoc_overclaim():
    assert schg.check_lineage_gap("t", posthoc_cleanup_complete=True)["schg_code"] == A["posthoc_overclaimed"]


# ---------- H5 pre-commit ----------
def test_h5_identity_rejected():
    assert schg.check_precommit_boundary("t", identity_admission=True)["schg_code"] == A["identity_admission"]


def test_h5_no_gate_rejected():
    assert schg.check_precommit_boundary("t", gate_before_context=False)["schg_code"] == A["no_precommit"]


def test_h5_clean():
    assert schg.check_precommit_boundary("t")["schg_code"] == A["ok"]


# ---------- H6 三 critic ----------
def test_h6_each_critic_required():
    for kw in ("schema_validity", "behavioral_replay", "semantic_consistency"):
        assert schg.check_critic_complementarity("t", **{kw: False})["schg_code"] == A["critic_missing"]


def test_h6_substitutable_rejected():
    assert schg.check_critic_complementarity("t", critics_substitutable=True)["schg_code"] == A["critics_substitutable"]


def test_h6_clean():
    assert schg.check_critic_complementarity("t")["schg_code"] == A["ok"]


# ---------- H7 联合边际评估 ----------
def test_h7_per_skill_only_rejected():
    assert schg.check_joint_marginal_eval("t", per_skill_only=True)["schg_code"] == A["per_skill_only"]


def test_h7_no_joint_rejected():
    assert schg.check_joint_marginal_eval("t", joint_heldout_eval=False)["schg_code"] == A["no_joint_eval"]


def test_h7_no_marginal_rejected():
    assert schg.check_joint_marginal_eval("t", marginal_gain_greedy=False)["schg_code"] == A["no_marginal_gain"]


def test_h7_clean():
    assert schg.check_joint_marginal_eval("t")["schg_code"] == A["ok"]


# ---------- H8 heuristic 诚实 ----------
def test_h8_worstcase_rejected():
    assert schg.check_heuristic_caveat("t", worstcase_guarantee_claimed=True)["schg_code"] == A["worstcase_overclaimed"]


def test_h8_no_discount_rejected():
    assert schg.check_heuristic_caveat("t", selfreported_discounted=False)["schg_code"] == A["selfreported_not_discounted"]


def test_h8_clean():
    assert schg.check_heuristic_caveat("t")["schg_code"] == A["ok"]


# ---------- 受控输入守卫 ----------
def test_bool_guard_string():
    assert schg.check_phase_transition("t", monotonic_claim="yes")["schg_code"] == A["invalid"]


def test_bool_guard_int():
    assert schg.check_critic_complementarity("t", semantic_consistency=1)["schg_code"] == A["invalid"]


def test_bool_guard_all_checks():
    checkers = [
        (schg.check_phase_transition, "monotonic_claim"),
        (schg.check_taxonomy_three_levels, "individual_defined"),
        (schg.check_irreversibility, "descendants_inherit_flawed"),
        (schg.check_lineage_gap, "recovery_gap_declared"),
        (schg.check_precommit_boundary, "gate_before_context"),
        (schg.check_critic_complementarity, "schema_validity"),
        (schg.check_joint_marginal_eval, "joint_heldout_eval"),
        (schg.check_heuristic_caveat, "selfreported_discounted"),
    ]
    for fn, kw in checkers:
        assert fn("t", **{kw: "false"})["schg_code"] == A["invalid"]


# ---------- audit 首红 ----------
def test_audit_clean():
    r = schg.audit("t")
    assert r["ok"] is True and r["blocked_at"] is None


def test_audit_first_red_wins():
    # 同时制造 H1 与 H5 失败，首红应是 H1（按维度顺序）
    r = schg.audit("t", monotonic_claim=True, identity_admission=True)
    assert r["ok"] is False and r["blocked_at"] == A["monotonic_claim"]


def test_audit_each_dimension_blocks():
    blocking = {
        "monotonic_claim": True,
        "combinatorial_defined": False,
        "descendants_inherit_flawed": False,
        "posthoc_cleanup_complete": True,
        "identity_admission": True,
        "critics_substitutable": True,
        "per_skill_only": True,
        "worstcase_guarantee_claimed": True,
    }
    for kw, val in blocking.items():
        r = schg.audit("t", **{kw: val})
        assert r["ok"] is False and r["blocked_at"] != A["ok"], kw


def test_audit_invalid_propagates():
    assert schg.audit("t", monotonic_claim="yes")["blocked_at"] == A["invalid"]


# ---------- 六字段 / selfcheck / live ----------
def test_boundary_fields_exact():
    b = schg._boundary_fields()  # noqa: SLF001
    assert b == {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


def test_every_result_carries_boundary_fields():
    results = [
        schg.check_phase_transition("t"), schg.check_taxonomy_three_levels("t"),
        schg.check_irreversibility("t"), schg.check_lineage_gap("t"),
        schg.check_precommit_boundary("t"), schg.check_critic_complementarity("t"),
        schg.check_joint_marginal_eval("t"), schg.check_heuristic_caveat("t"),
        schg.audit("t"), schg.selfcheck(), schg.live_shots(),
    ]
    bf = schg._boundary_fields()  # noqa: SLF001
    for r in results:
        for k, v in bf.items():
            assert r[k] is v, k


def test_selfcheck_all_green():
    sc = schg.selfcheck()
    assert sc["flag"] == "SCHG_PROBE_SCORED"
    assert sc["passed"] == sc["n"] and sc["n"] >= 30
    assert all(sc["detected"].values())


def test_live_shots_all_green():
    live = schg.live_shots()
    assert live["flag"] == "SCHG_LIVE_GREEN"
    assert live["clean"] is True and all(live["shots"].values())


def test_no_live_regression_defined():
    assert not hasattr(schg, "live_regression")


def test_no_lazy_registration():
    # 语义检查：模块未真正定义/注册这些符号（docstring 提及纪律措辞不算注册）
    assert not hasattr(schg, "_LAZY")
    assert not hasattr(schg, "register_probe")
    assert not hasattr(schg, "live_regression")


# ---------- 负面断言覆盖律：术语真空 ----------
def test_vacuum_terms_zero_in_existing_corpus():
    terms = ["capability–contamination", "pre-commit gating", "marginal-gain greedy",
             "post-hoc curation", "recovery gap", "tipping point"]
    for term in terms:
        hits = [p.name for p in (ROOT / "svagent").glob("*.py")
                if p.name != "skill_contamination_honesty_gate.py"
                and term.strip().lower() in p.read_text(encoding="utf-8", errors="replace").lower()]
        assert hits == [], (term, hits)
