"""两篇一组 JEPA 借鉴候选探针守卫测试（Fast-JEPA + JEPA-Anything，2026-12-15）。

prereg 先锁 SHA c7792d9e / gate 32345661；逐字锚点 18/18(SHA fc229703)。
两探针：anchor_conservation_gate(ANCHORCONS) / orthogonal_factor_audit_gate(ORTHFACTOR)。
纪律：受控枚举、R0 短路、六字段固定、AST 无网络、盲区 98/98/98、不进 verdict/门禁。
"""
import ast
import inspect
import json
import os

import pytest

import svagent
from svagent.anchor_conservation_gate import (
    check_anchor, audit as anchor_audit, selfcheck as anchor_sc,
    AnchorVerdict,
)
from svagent.orthogonal_factor_audit_gate import (
    check_factor, audit as factor_audit, selfcheck as factor_sc,
    FactorVerdict,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESDIR = os.path.join(ROOT, "research_jepa_pair_20261215")

SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

# ===== 探针 F：anchor_conservation_gate =====
F_GOOD = dict(anchor_use="observed_fixed", eval_mode="direct_terminal",
              reporting="success_cost_dual_axis")


def test_f_r1_anchor_reused():
    r = check_anchor("x", **{**F_GOOD, "anchor_use": "predicted_reused"})
    assert r.verdict == "flag" and r.code == "ANCHORCONS.ANCHOR_REUSED"


def test_f_r2_recursive_eval():
    r = check_anchor("x", **{**F_GOOD, "eval_mode": "recursive_rollout"})
    assert r.code == "ANCHORCONS.RECURSIVE_EVAL"


def test_f_r3_single_point():
    r = check_anchor("x", **{**F_GOOD, "reporting": "single_point_only"})
    assert r.code == "ANCHORCONS.SINGLE_POINT"


def test_f_all_good():
    assert check_anchor("x", **F_GOOD).verdict == "ok"


@pytest.mark.parametrize("bad", [1, 0, "maybe", None, True, False])
def test_f_r0_disguise(bad):
    assert check_anchor("x", anchor_use=bad).code == "ANCHORCONS.INVALID_INPUT"


def test_f_claim_type_guard():
    assert check_anchor(123).code == "ANCHORCONS.INVALID_INPUT"


def test_f_short_circuit_r0_over_r1():
    r = check_anchor("x", anchor_use="bogus", eval_mode="recursive_rollout")
    assert r.code == "ANCHORCONS.INVALID_INPUT"


def test_f_short_circuit_r1_over_r2():
    r = check_anchor("x", anchor_use="predicted_reused", eval_mode="recursive_rollout")
    assert r.code == "ANCHORCONS.ANCHOR_REUSED"


def test_f_audit_six_fields_fixed():
    d = anchor_audit(dict(claim="x", **F_GOOD))
    assert all(d[k] == SIX[k] for k in SIX)


def test_f_audit_non_dict_flag():
    d = anchor_audit("bad")
    assert d["verdict"] == "flag" and all(d[k] == SIX[k] for k in SIX)


def test_f_audit_exception_flag():
    d = anchor_audit({"claim": "x", "eval_mode": ["direct_terminal"]})
    assert d["code"] == "ANCHORCONS.INVALID_INPUT"
    assert all(d[k] == SIX[k] for k in SIX)


def test_f_dataclass_frozen():
    v = check_anchor("x", **F_GOOD)
    assert isinstance(v, AnchorVerdict)
    with pytest.raises(Exception):
        v.claim = "mutated"


def test_f_selfcheck():
    assert anchor_sc()["all_passed"] is True
    assert len(anchor_sc()["checks"]) >= 8


# ===== 探针 J：orthogonal_factor_audit_gate =====
J_GOOD = dict(orth_audit="four_axis_complete", factor_structure="complementary_dedicated",
              nomination="experimentally_grounded")


def test_j_r1_axis_missing():
    r = check_factor("x", **{**J_GOOD, "orth_audit": "axis_missing"})
    assert r.code == "ORTHFACTOR.AUDIT_INCOMPLETE"


def test_j_r2_collapsed_dense():
    r = check_factor("x", **{**J_GOOD, "factor_structure": "collapsed_dense"})
    assert r.code == "ORTHFACTOR.COLLAPSED_DENSE"


def test_j_r3_prediction_only():
    r = check_factor("x", **{**J_GOOD, "nomination": "prediction_only"})
    assert r.code == "ORTHFACTOR.NOMINATION_UNGROUNDED"


def test_j_all_good():
    assert check_factor("x", **J_GOOD).verdict == "ok"


@pytest.mark.parametrize("bad", [1, 0, "maybe", None, True, False])
def test_j_r0_disguise(bad):
    assert check_factor("x", orth_audit=bad).code == "ORTHFACTOR.INVALID_INPUT"


def test_j_claim_type_guard():
    assert check_factor(123).code == "ORTHFACTOR.INVALID_INPUT"


def test_j_short_circuit_r1_over_r2():
    r = check_factor("x", orth_audit="axis_missing", factor_structure="collapsed_dense")
    assert r.code == "ORTHFACTOR.AUDIT_INCOMPLETE"


def test_j_audit_six_fields_fixed():
    d = factor_audit(dict(claim="x", **J_GOOD))
    assert all(d[k] == SIX[k] for k in SIX)


def test_j_audit_non_dict_flag():
    d = factor_audit("bad")
    assert d["verdict"] == "flag" and all(d[k] == SIX[k] for k in SIX)


def test_j_dataclass_frozen():
    v = check_factor("x", **J_GOOD)
    assert isinstance(v, FactorVerdict)
    with pytest.raises(Exception):
        v.claim = "mutated"


def test_j_selfcheck():
    assert factor_sc()["all_passed"] is True
    assert len(factor_sc()["checks"]) >= 7


# ===== 候选探针边界：不留死入口 / 不注册 / 不进 run_loop / 无网络 =====
@pytest.mark.parametrize("mod_name", ["anchor_conservation_gate", "orthogonal_factor_audit_gate"])
def test_no_dead_live_regression_entry(mod_name):
    mod = getattr(svagent, mod_name)
    tree = ast.parse(inspect.getsource(mod))
    assert not any(isinstance(n, ast.FunctionDef) and n.name == "live_regression"
                   for n in ast.walk(tree))


@pytest.mark.parametrize("mod_name", ["anchor_conservation_gate", "orthogonal_factor_audit_gate"])
def test_not_registered_in_lazy(mod_name):
    reg = getattr(svagent, "_LAZY", {})
    assert f"{mod_name}_live_regression" not in reg


@pytest.mark.parametrize("mod_name", ["anchor_conservation_gate", "orthogonal_factor_audit_gate"])
def test_not_in_run_loop(mod_name):
    src = inspect.getsource(svagent.run_loop) if hasattr(svagent, "run_loop") else ""
    assert mod_name not in src


@pytest.mark.parametrize("mod_name", ["anchor_conservation_gate", "orthogonal_factor_audit_gate"])
def test_no_network_no_spawn_ast(mod_name):
    mod = getattr(svagent, mod_name)
    tree = ast.parse(inspect.getsource(mod))
    banned = {"requests", "urllib", "socket", "subprocess", "Popen", "os", "sys", "shutil", "pathlib"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert not any((a.name or "").split(".")[0] in banned for a in node.names)
        if isinstance(node, ast.ImportFrom):
            m = (node.module or "").split(".")[0]
            assert m not in banned or m == "__future__"


# ===== BIA 真空纪律：新组合关键词在既有探针不复发（排除两新探针）=====
def test_bia_gap_keywords_absent_in_existing_probes():
    svdir = os.path.dirname(svagent.__file__)
    skip = {"anchor_conservation_gate.py", "orthogonal_factor_audit_gate.py"}
    probe_files = [f for f in os.listdir(svdir) if f.endswith(".py") and f not in skip]
    hits = []
    for fn in probe_files:
        txt = open(os.path.join(svdir, fn), encoding="utf-8", errors="ignore").read()
        if "predicted_reused_as_anchor" in txt or "factor-nominated" in txt.lower():
            hits.append(fn)
    assert hits == [], f"真空被打破：{hits}"


# ===== prereg / 锚点取证完整性 =====
def test_prereg_locked_non_future_and_sha():
    import hashlib
    pre = json.load(open(os.path.join(RESDIR, "prereg.json")))
    gate = json.load(open(os.path.join(RESDIR, "gate_prereg.json")))
    assert pre["locked_at_local"].startswith("2026-12-15T21:38")
    assert gate["locked_at_local"].startswith("2026-12-15T21:38")
    assert len(pre["sources"]) == 2
    assert gate["design"]["probes"] == 2
    # 现场 SHA 与 result 引用一致
    pre_sha = hashlib.sha256(open(os.path.join(RESDIR, "prereg.json"), "rb").read()).hexdigest()[:16]
    gate_sha = hashlib.sha256(open(os.path.join(RESDIR, "gate_prereg.json"), "rb").read()).hexdigest()[:16]
    assert pre_sha == "c7792d9ea279cba2"
    assert gate_sha == "3234566192bdf585"


def test_anchors_all_hit():
    a = json.load(open(os.path.join(RESDIR, "anchors_final.json")))
    assert a["anchor_hit"] == "18/18"
    assert all(x["hit"] for x in a["anchors"])


def test_sources_sha_present():
    pre = json.load(open(os.path.join(RESDIR, "prereg.json")))
    for s in pre["sources"]:
        assert s["arxiv"] in {"2611.25927", "2609.20800"}
        loc = s["local"]
        assert "pdf_sha256" in loc and "html_sha256" in loc and "abs_sha256" in loc
