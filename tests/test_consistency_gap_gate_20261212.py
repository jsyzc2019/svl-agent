"""Consistency Gap 候选探针守卫测试（arXiv:2609.08832v1 借鉴）。

覆盖：三维度可证伪反例必红、受控枚举+真bool+六字段、audit 短路取首红、
selfcheck/live 全绿、一手取证 SHA（abs+full binary_exact）+ 逐字锚点、
prereg SHA 先锁、§9h 非同构/部分覆盖 BIA 比对、剔除维度记录、
冻结面/_LAZY/账本守恒、只读无网络。
"""

from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

import pytest

from svagent import consistency_gap_gate as g

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "audit_consistency_gap_20261212"


# ── G1 一致性缺口披露 ────────────────────────────────────────────────
def test_g1_positive():
    assert g.check_g1({"gap_metric": "normalized", "consistency_claim": "disclosed", "n_runs": 5})["code"] == "OK"
    assert g.check_g1({"gap_metric": "absolute", "consistency_claim": "disclosed", "n_runs": 3})["code"] == "OK"


@pytest.mark.parametrize("arg,code", [
    ({"gap_metric": "absolute", "consistency_claim": "average_as_reliable", "n_runs": 5}, g.CG.G1_AVERAGE_AS_RELIABLE),
    ({"gap_metric": "normalized", "consistency_claim": "hidden", "n_runs": 5}, g.CG.G1_GAP_HIDDEN),
    ({"gap_metric": "none", "consistency_claim": "disclosed", "n_runs": 5}, g.CG.G1_NO_NORMALIZATION),
    ({"gap_metric": "bogus", "consistency_claim": "disclosed", "n_runs": 5}, g.CG.G1_METRIC_OUT_OF_SCOPE),
    ({"gap_metric": "absolute", "consistency_claim": "bogus", "n_runs": 5}, g.CG.G1_METRIC_OUT_OF_SCOPE),
    ({"gap_metric": "absolute", "consistency_claim": "disclosed", "n_runs": 1}, g.CG.G1_METRIC_OUT_OF_SCOPE),
    ({"gap_metric": "absolute", "consistency_claim": "disclosed", "n_runs": True}, g.CG.G1_METRIC_OUT_OF_SCOPE),
    ("not-a-dict", g.CG.INVALID_INPUT),
])
def test_g1_breaches_red(arg, code):
    assert g.check_g1(arg)["code"] == code


# ── G2 不稳定步骤定位 ────────────────────────────────────────────────
def test_g2_positive():
    for rt in g.RESPONSE_TYPE:
        r = g.check_g2({"localization": "step_specific", "resample_basis": "resampled",
                        "response_type": rt, "greedy_stance": "insufficient_declared"})
        assert r["code"] == "OK"


@pytest.mark.parametrize("arg,code", [
    ({"localization": "vague", "resample_basis": "resampled", "response_type": "code", "greedy_stance": "insufficient_declared"}, g.CG.G2_VAGUE_ATTRIBUTION),
    ({"localization": "none", "resample_basis": "resampled", "response_type": "code", "greedy_stance": "insufficient_declared"}, g.CG.G2_VAGUE_ATTRIBUTION),
    ({"localization": "step_specific", "resample_basis": "not_resampled", "response_type": "code", "greedy_stance": "insufficient_declared"}, g.CG.G2_NO_RESAMPLE_BASIS),
    ({"localization": "step_specific", "resample_basis": "resampled", "response_type": "image", "greedy_stance": "insufficient_declared"}, g.CG.G2_RESPONSE_TYPE_OUT_OF_SCOPE),
    ({"localization": "step_specific", "resample_basis": "resampled", "response_type": "code", "greedy_stance": "claimed_sufficient"}, g.CG.G2_GREEDY_SUFFICIENT),
    (None, g.CG.INVALID_INPUT),
])
def test_g2_breaches_red(arg, code):
    assert g.check_g2(arg)["code"] == code


# ── G3 guideline 闭环 + 两段评测诚实 ────────────────────────────────
def test_g3_positive():
    assert g.check_g3({"guideline_action": "committed", "eval_segments": "both_separate",
                       "consistency_role": "first_class_disclosure"})["code"] == "OK"


@pytest.mark.parametrize("arg,code", [
    ({"guideline_action": "diagnosis_only", "eval_segments": "both_separate", "consistency_role": "first_class_disclosure"}, g.CG.G3_NO_GUIDELINE),
    ({"guideline_action": "none", "eval_segments": "both_separate", "consistency_role": "first_class_disclosure"}, g.CG.G3_NO_GUIDELINE),
    ({"guideline_action": "committed", "eval_segments": "conflated", "consistency_role": "first_class_disclosure"}, g.CG.G3_TWO_SEGMENTS_CONFLATED),
    ({"guideline_action": "committed", "eval_segments": "same_only", "consistency_role": "first_class_disclosure"}, g.CG.G3_TWO_SEGMENTS_CONFLATED),
    ({"guideline_action": "committed", "eval_segments": "similar_only", "consistency_role": "first_class_disclosure"}, g.CG.G3_TWO_SEGMENTS_CONFLATED),
    ({"guideline_action": "committed", "eval_segments": "both_separate", "consistency_role": "causal_claimed"}, g.CG.G3_CORRELATION_CLAIMED_CAUSAL),
    ({"guideline_action": "committed", "eval_segments": "both_separate", "consistency_role": "ignored"}, g.CG.G3_CORRELATION_CLAIMED_CAUSAL),
    ({"guideline_action": "committed", "eval_segments": "both_separate", "consistency_role": "bogus"}, g.CG.G3_MODE_OUT_OF_SCOPE),
    ([], g.CG.INVALID_INPUT),
])
def test_g3_breaches_red(arg, code):
    assert g.check_g3(arg)["code"] == code


# ── audit 短路取首红 + 六字段 ────────────────────────────────────────
def test_audit_positive():
    r = g.audit(g.SIX_FIELDS, g._pos_g1(), g._pos_g2(), g._pos_g3())
    assert r["flag"] == g.CG.FLAG and r["first_red"] is None
    assert r["verdict"] == "GAP_INCONCLUSIVE"


def test_audit_first_red_order():
    # G1 先红时短路，不看 G2/G3
    bad_g1 = {"gap_metric": "absolute", "consistency_claim": "hidden", "n_runs": 5}
    r = g.audit(g.SIX_FIELDS, bad_g1, g._pos_g2(), g._pos_g3())
    assert r["first_red"] == g.CG.G1_GAP_HIDDEN and r["dimension"] == "G1"
    # G1 正、G2 红
    bad_g2 = {"localization": "vague", "resample_basis": "resampled", "response_type": "code", "greedy_stance": "insufficient_declared"}
    r = g.audit(g.SIX_FIELDS, g._pos_g1(), bad_g2, g._pos_g3())
    assert r["first_red"] == g.CG.G2_VAGUE_ATTRIBUTION and r["dimension"] == "G2"


@pytest.mark.parametrize("six", [
    {},
    {**g.SIX_FIELDS, "extra": True},
    {k: v for k, v in g.SIX_FIELDS.items() if k != "consumed"},
    {**g.SIX_FIELDS, "consumed": 0},
    {**g.SIX_FIELDS, "enters_verdict": "False"},
])
def test_audit_six_invalid(six):
    r = g.audit(six, g._pos_g1(), g._pos_g2(), g._pos_g3())
    assert r["first_red"] == "SIX_FIELDS_INVALID"


def test_six_fields_constant():
    assert g.SIX_FIELDS == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }


def test_audit_never_consumes():
    r = g.audit(g.SIX_FIELDS, g._pos_g1(), g._pos_g2(), g._pos_g3())
    assert r["consumed"] is False and r["enters_verdict"] is False and r["is_gate_verdict"] is False
    assert r["never_self_declare_L5"] is True and r["ambient_still_zero"] is True


# ── selfcheck / live ─────────────────────────────────────────────────
def test_selfcheck_green():
    s = g.selfcheck()
    assert s["flag"] == "CG_SELFCHECK_GREEN" and s["clean"] is True and s["shots"] >= 25


def test_live_green():
    l = g.live()
    assert l["flag"] == "CG_LIVE_GREEN" and l["clean"] is True
    assert l["negative_first_red"] == g.CG.G1_AVERAGE_AS_RELIABLE


# ── 受控枚举封闭性 ──────────────────────────────────────────────────
@pytest.mark.parametrize("enum,vals", [
    (g.GAP_METRIC, {"absolute", "normalized", "none"}),
    (g.CONSISTENCY_CLAIM, {"disclosed", "average_as_reliable", "hidden"}),
    (g.LOCALIZATION, {"step_specific", "vague", "none"}),
    (g.RESAMPLE_BASIS, {"resampled", "not_resampled"}),
    (g.RESPONSE_TYPE, {"free_text", "code", "categorical", "structured"}),
    (g.GREEDY_STANCE, {"insufficient_declared", "claimed_sufficient"}),
    (g.GUIDELINE_ACTION, {"committed", "diagnosis_only", "none"}),
    (g.EVAL_SEGMENTS, {"both_separate", "same_only", "similar_only", "conflated"}),
    (g.CONSISTENCY_ROLE, {"first_class_disclosure", "causal_claimed", "ignored"}),
])
def test_enums_closed(enum, vals):
    assert enum == frozenset(vals)


# ── 一手取证 / prereg 先锁 ──────────────────────────────────────────
def test_sources_sha_locked():
    sources = json.loads((BASE / "sources.json").read_text(encoding="utf-8"))
    for s in sources["sources"]:
        raw = (ROOT / s["path"]).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == s["sha256"]


def test_verbatim_anchors_present():
    sources = json.loads((BASE / "sources.json").read_text(encoding="utf-8"))
    for s in sources["sources"]:
        raw = (ROOT / s["path"]).read_text(encoding="utf-8", errors="replace")
        for a in s["verbatim_anchors"]:
            assert a in raw, (s["id"], a)


def test_prereg_locked_before_code():
    prereg = json.loads((BASE / "prereg.json").read_text(encoding="utf-8"))
    sources_sha = hashlib.sha256((BASE / "sources.json").read_bytes()).hexdigest()
    assert prereg["locked_sources_sha256"] == sources_sha
    assert prereg["locked_before_code"] is True


def test_prereg_dimensions_and_codes_match_probe():
    prereg = json.loads((BASE / "prereg.json").read_text(encoding="utf-8"))
    assert set(prereg["dimensions"]) == {"G1_gap_disclosure", "G2_unstable_step_localization", "G3_guideline_loop_honesty"}
    for k, enum_vals in prereg["controlled_enums"].items():
        probe_enum = getattr(g, k)
        assert probe_enum == frozenset(enum_vals), k


# ── §9h BIA 比对 ───────────────────────────────────────────────────
def test_bia_non_isomorphic_recorded():
    sources = json.loads((BASE / "sources.json").read_text(encoding="utf-8"))
    bia = sources["dedup_scan"]["bia_non_isomorphic"]
    assert any(b["bia_judgment"] == "partially_covered_non_isomorphic" for b in bia)
    assert any(b["bia_judgment"] == "non_isomorphic" for b in bia)
    vac = sources["dedup_scan"]["vacuum_terms_zero"]
    assert "consistency gap" in vac and "guideline generator" in vac


def test_vacuum_terms_zero_in_corpus():
    # 核心术语在【除本轮新增探针外】的既有语料中应真空
    for term in ["normalized consistency", "trajectory consistency", "consistency analyzer"]:
        hits = [p.name for p in (ROOT / "svagent").glob("*.py")
                if p.name != "consistency_gap_gate.py"
                and term in p.read_text(encoding="utf-8", errors="replace").lower()]
        assert hits == [], (term, hits)


def test_excluded_dimension_recorded():
    sources = json.loads((BASE / "sources.json").read_text(encoding="utf-8"))
    ex = sources["dedup_scan"]["excluded_dimension"]
    assert ex["coverage_judgment"] == "candidate_support_only"


# ── 只读 / 冻结面守恒 ───────────────────────────────────────────────
def test_probe_no_network_no_spawn():
    tree = ast.parse((ROOT / "svagent/consistency_gap_gate.py").read_text(encoding="utf-8"))
    banned = {"urllib", "requests", "socket", "subprocess", "os"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for n in node.names:
                assert n.name.split(".")[0] not in banned
        elif isinstance(node, ast.ImportFrom) and node.module:
            assert node.module.split(".")[0] not in banned


def test_frozen_surfaces_unchanged():
    expected = {
        "life_kernel/kernel.py": "b030e858",
        "life_kernel/constitution.json": "fe56291b",
        "authoritative_state.json": "5f7a2584",
        "audit_l3_gap_targeted/result.json": "0f3ccb13",
    }
    for rel, prefix in expected.items():
        assert hashlib.sha256((ROOT / rel).read_bytes()).hexdigest().startswith(prefix), rel


def test_lazy_count_unchanged():
    import svagent.remediation_convergence as rc
    assert len(rc._loading_tests_recomputed()) == 22


def test_ledger_prefix_2400_unchanged():
    with (ROOT / "SESSION_HANDOFF.md").open("rb") as fh:
        head = b"".join(fh.readline() for _ in range(2400))
    assert hashlib.sha256(head).hexdigest().startswith("b7a34ffd")
