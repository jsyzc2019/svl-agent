"""Policy–Harness Co-Evolution 候选探针守卫测试（arXiv:2611.36706v2 借鉴）。

覆盖：三维度可证伪反例必红、受控枚举+真bool+六字段、audit 短路取首红与优先级、
selfcheck/live 全绿、一手取证 SHA（abs+full+project 三源 binary_exact）+ 逐字锚点、
prereg SHA 先锁、§9h 非同构/部分覆盖 BIA 比对、剔除维度记录、
冻结面/_LAZY/账本守恒、只读无网络。
"""

from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

import pytest

from svagent import policy_harness_coevo_gate as g

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "audit_memrsi_20261212"


# ── G1 递归协同进化闭环 ──────────────────────────────────────────────
def test_g1_positive():
    assert g.check_g1(g._pos_g1())["code"] == "OK"


@pytest.mark.parametrize("changes,code", [
    ({"diagnosis_source": "none"}, g.PHC.G1_NO_DIAGNOSIS),
    ({"revision_spec": "vague"}, g.PHC.G1_NO_EXECUTABLE_CONSTRAINT),
    ({"revision_spec": "none"}, g.PHC.G1_NO_EXECUTABLE_CONSTRAINT),
    ({"precheck": "skipped"}, g.PHC.G1_SKIP_PRECHECK),
    ({"gain_decision": "nonpositive_kept"}, g.PHC.G1_NEGATIVE_GAIN_KEPT),
    ({"gain_decision": "nonpositive_rejected"}, "OK"),
])
def test_g1_breaches(changes, code):
    assert g.check_g1({**g._pos_g1(), **changes})["code"] == code


def test_g1_bad_input_and_oos():
    assert g.check_g1("x")["code"] == g.PHC.INVALID_INPUT
    assert g.check_g1({**g._pos_g1(), "diagnosis_source": "magic"})["code"] == g.PHC.INVALID_INPUT


# ── G2 credit 守恒硬约束 ─────────────────────────────────────────────
def test_g2_positive():
    assert g.check_g2(g._pos_g2())["code"] == "OK"


@pytest.mark.parametrize("changes,code", [
    ({"credit_routing": "unconstrained"}, g.PHC.G2_NO_CONSERVATION),
    ({"support_mask": "absent"}, g.PHC.G2_NO_SUPPORT_MASK),
    ({"unsupported_credit": "nonzero"}, g.PHC.G2_UNSUPPORTED_CREDIT),
    ({"precheck": "skipped"}, g.PHC.G2_SKIP_PRECHECK),
])
def test_g2_breaches(changes, code):
    assert g.check_g2({**g._pos_g2(), **changes})["code"] == code


def test_g2_bad_input_and_oos():
    assert g.check_g2(None)["code"] == g.PHC.INVALID_INPUT
    assert g.check_g2({**g._pos_g2(), "support_mask": "bogus"})["code"] == g.PHC.INVALID_INPUT


# ── G3 审计轨迹诚实 ──────────────────────────────────────────────────
def test_g3_positive():
    assert g.check_g3(g._pos_g3())["code"] == "OK"


@pytest.mark.parametrize("changes,code", [
    ({"trail_record": "none"}, g.PHC.G3_NO_TRAIL),
    ({"trail_record": "partial"}, g.PHC.G3_NO_TRAIL),
    ({"repair_logging": "mixed"}, g.PHC.G3_REPAIR_MIXED),
    ({"control": "none"}, g.PHC.G3_NO_CONTROL),
    ({"validation_role": "independent_claimed"}, g.PHC.G3_VALIDATION_AS_INDEPENDENT),
    ({"efficacy_claim": "universal_claimed"}, g.PHC.G3_UNIVERSAL_CLAIM),
])
def test_g3_breaches(changes, code):
    assert g.check_g3({**g._pos_g3(), **changes})["code"] == code


def test_g3_bad_input_and_oos():
    assert g.check_g3([])["code"] == g.PHC.INVALID_INPUT
    assert g.check_g3({**g._pos_g3(), "control": "bogus"})["code"] == g.PHC.INVALID_INPUT


# ── 优先级（最具体码优先）───────────────────────────────────────────
def test_priority_g1_neg_over_skip():
    assert g.check_g1({**g._pos_g1(), "gain_decision": "nonpositive_kept",
                       "precheck": "skipped"})["code"] == g.PHC.G1_NEGATIVE_GAIN_KEPT


def test_priority_g2_unsup_over_mask():
    assert g.check_g2({**g._pos_g2(), "unsupported_credit": "nonzero",
                       "support_mask": "absent"})["code"] == g.PHC.G2_UNSUPPORTED_CREDIT


def test_priority_g3_val_over_repair():
    assert g.check_g3({**g._pos_g3(), "validation_role": "independent_claimed",
                       "repair_logging": "mixed"})["code"] == g.PHC.G3_VALIDATION_AS_INDEPENDENT


# ── audit 短路取首红 + 六字段 ────────────────────────────────────────
def test_audit_positive():
    r = g.audit(g.SIX_FIELDS, g._pos_g1(), g._pos_g2(), g._pos_g3())
    assert r["flag"] == g.PHC.FLAG and r["first_red"] is None
    assert r["verdict"] == "GAP_INCONCLUSIVE"


@pytest.mark.parametrize("dim,changes,code", [
    ("G1", {"gain_decision": "nonpositive_kept"}, g.PHC.G1_NEGATIVE_GAIN_KEPT),
    ("G2", {"credit_routing": "unconstrained"}, g.PHC.G2_NO_CONSERVATION),
    ("G3", {"control": "none"}, g.PHC.G3_NO_CONTROL),
])
def test_audit_first_red(dim, changes, code):
    args = {"G1": g._pos_g1(), "G2": g._pos_g2(), "G3": g._pos_g3()}
    args[dim] = {**args[dim], **changes}
    r = g.audit(g.SIX_FIELDS, args["G1"], args["G2"], args["G3"])
    assert r["first_red"] == code and r["dimension"] == dim


@pytest.mark.parametrize("six", [
    {}, {**g.SIX_FIELDS, "extra": True},
    {k: v for k, v in g.SIX_FIELDS.items() if k != "consumed"},
    {**g.SIX_FIELDS, "consumed": 0},
    {**g.SIX_FIELDS, "enters_verdict": "False"},
])
def test_audit_six_invalid(six):
    assert g.audit(six, g._pos_g1(), g._pos_g2(), g._pos_g3())["first_red"] == "SIX_FIELDS_INVALID"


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
    assert s["flag"] == "PHC_SELFCHECK_GREEN" and s["clean"] is True and s["shots"] >= 30


def test_live_green():
    l = g.live()
    assert l["flag"] == "PHC_LIVE_GREEN" and l["clean"] is True
    assert l["negative_first_red"] == g.PHC.G1_NEGATIVE_GAIN_KEPT


# ── 受控枚举封闭性 ──────────────────────────────────────────────────
@pytest.mark.parametrize("enum,vals", [
    (g.DIAGNOSIS_SOURCE, {"memory_traces", "none"}),
    (g.REVISION_SPEC, {"executable_constrained", "vague", "none"}),
    (g.PRECHECK, {"passed", "skipped"}),
    (g.GAIN_DECISION, {"positive_kept", "nonpositive_kept", "nonpositive_rejected"}),
    (g.CREDIT_ROUTING, {"conserved", "unconstrained"}),
    (g.SUPPORT_MASK, {"enforced", "absent"}),
    (g.UNSUPPORTED_CREDIT, {"zero", "nonzero"}),
    (g.TRAIL_RECORD, {"retained", "partial", "none"}),
    (g.REPAIR_LOGGING, {"separate", "mixed"}),
    (g.CONTROL, {"matched_continuation", "none"}),
    (g.VALIDATION_ROLE, {"development_signal", "independent_claimed"}),
    (g.EFFICACY_CLAIM, {"bounded_acknowledged", "universal_claimed"}),
])
def test_enums_closed(enum, vals):
    assert enum == frozenset(vals)


# ── 一手取证 / prereg 先锁 ──────────────────────────────────────────
def test_sources_sha_locked():
    sources = json.loads((BASE / "sources.json").read_text(encoding="utf-8"))
    for s in sources["sources"]:
        assert hashlib.sha256((ROOT / s["path"]).read_bytes()).hexdigest() == s["sha256"]


def test_verbatim_anchors_present():
    sources = json.loads((BASE / "sources.json").read_text(encoding="utf-8"))
    for s in sources["sources"]:
        raw = (ROOT / s["path"]).read_text(encoding="utf-8", errors="replace")
        for a in s["verbatim_anchors"]:
            assert a in raw, (s["id"], a)


def test_prereg_locked_before_code():
    prereg = json.loads((BASE / "prereg.json").read_text(encoding="utf-8"))
    assert prereg["locked_sources_sha256"] == hashlib.sha256((BASE / "sources.json").read_bytes()).hexdigest()
    assert prereg["locked_before_code"] is True


def test_prereg_enums_match_probe():
    prereg = json.loads((BASE / "prereg.json").read_text(encoding="utf-8"))
    for k, vals in prereg["controlled_enums"].items():
        assert getattr(g, k) == frozenset(vals), k


def test_prereg_dimensions():
    prereg = json.loads((BASE / "prereg.json").read_text(encoding="utf-8"))
    assert set(prereg["dimensions"]) == {
        "G1_recursive_coevo_loop", "G2_credit_conservation", "G3_audit_trail_honesty"}


# ── §9h BIA 比对 ───────────────────────────────────────────────────
def test_bia_judgments_recorded():
    sources = json.loads((BASE / "sources.json").read_text(encoding="utf-8"))
    bia = sources["dedup_scan"]["bia_non_isomorphic"]
    assert any(b["bia_judgment"] == "non_isomorphic" for b in bia)
    assert any(b["bia_judgment"] == "partially_covered_non_isomorphic" for b in bia)


def test_vacuum_terms_in_corpus():
    # 核心术语在【除本轮新增探针外】的既有 svagent 语料中应真空
    for term in ["recursive coupling", "credit conservation", "revision hypothesis"]:
        hits = [p.name for p in (ROOT / "svagent").glob("*.py")
                if p.name != "policy_harness_coevo_gate.py"
                and term in p.read_text(encoding="utf-8", errors="replace").lower()]
        assert hits == [], (term, hits)


def test_excluded_dimension_recorded():
    sources = json.loads((BASE / "sources.json").read_text(encoding="utf-8"))
    assert sources["dedup_scan"]["excluded_dimension"]["coverage_judgment"] == "candidate_support_only"


# ── 只读 / 冻结面守恒 ───────────────────────────────────────────────
def test_probe_no_network_no_spawn():
    tree = ast.parse((ROOT / "svagent/policy_harness_coevo_gate.py").read_text(encoding="utf-8"))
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
