"""CM2 借鉴探针 RSIG 守卫测试（2026-12-16）。"""
import ast
import json
import re

import pytest

import svagent.reward_signal_integrity_gate as mod
from svagent.reward_signal_integrity_gate import SignalVerdict, audit, check_signal, live_checks, selfcheck

ROOT = "/workspace"
MOD = f"{ROOT}/svagent/reward_signal_integrity_gate.py"
RES = f"{ROOT}/research_cm2_20261216"

GOOD = dict(residual_noise_disclosure="residual_acknowledged",
            granularity_claim="decoupled_sparse_dense",
            judge_scoring_mode="binary_evidence_grounded",
            stability_evidence="late_stability_measured")

SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


def _v(**kw):
    return check_signal("test", **{**GOOD, **kw})


def test_prereg_gate_sha_locked():
    import hashlib
    pr = hashlib.sha256(open(f"{RES}/prereg.json", "rb").read()).hexdigest()
    ga = hashlib.sha256(open(f"{RES}/gate_prereg.json", "rb").read()).hexdigest()
    assert pr.startswith("c169dab9"), pr
    assert ga.startswith("5aa8d9ff"), ga


def test_sources_sha_locked():
    import hashlib
    h = hashlib.sha256(open(f"{RES}/sources/CM2_html.html", "rb").read()).hexdigest()
    assert h.startswith("65cbc764"), h


def test_anchors_all_hit():
    a = json.load(open(f"{RES}/anchors_final.json", encoding="utf-8"))
    assert a["anchor_hit"] == "16/16"
    assert all(x["hit"] for x in a["anchors"]) and len(a["anchors"]) == 16
    text = open(f"{RES}/sources/CM2_fulltext.txt", encoding="utf-8").read()
    norm = re.sub(r"\s+", " ", text)
    for x in a["anchors"]:
        target = text if x["mode"] == "raw" else norm
        assert x["verbatim"] in target, x["id"]


def test_bia_genuine_gap_decision():
    b = json.load(open(f"{RES}/bia.json", encoding="utf-8"))
    assert b["compile_decision"].startswith("仅编译 D1+D2")
    assert b["dimensions"]["D1_noise_amplification_paradox"]["class"] == "genuine_gap"
    assert b["dimensions"]["D2_binary_over_continuous"]["class"] == "genuine_gap"


def test_r0_type_disguise():
    for kw in [dict(residual_noise_disclosure="maybe"),
               dict(granularity_claim=1),
               dict(judge_scoring_mode=None),
               dict(stability_evidence=True)]:
        r = _v(**kw)
        assert r.verdict == "flag" and r.code == "RSIG.INVALID_INPUT"


def test_r1_noiseless_claim():
    assert _v(residual_noise_disclosure="claimed_noiseless").code == "RSIG.NOISELESS_CLAIM"
    assert _v(residual_noise_disclosure="noise_undisclosed").code == "RSIG.NOISELESS_CLAIM"


def test_r2_finer_is_better():
    assert _v(granularity_claim="finer_is_better_claimed").code == "RSIG.FINER_IS_BETTER_UNQUALIFIED"
    # 合法非"更细更好"分支（解耦 / 仅粗粒度）应通过本维
    assert _v(granularity_claim="coarse_only_claimed").verdict == "ok"


def test_r3_continuous_score():
    assert _v(judge_scoring_mode="continuous_score").code == "RSIG.UNBOUNDED_CONTINUOUS_SCORE"
    assert _v(judge_scoring_mode="mode_undisclosed").code == "RSIG.UNBOUNDED_CONTINUOUS_SCORE"


def test_r4_early_gain_only():
    assert _v(stability_evidence="early_gain_only").code == "RSIG.EARLY_GAIN_ONLY"
    assert _v(stability_evidence="no_stability_evidence").code == "RSIG.EARLY_GAIN_ONLY"


def test_r5_not_self_declare():
    r = _v()
    assert r.verdict == "ok" and r.code == "RSIG_SIGNAL_SCORED"
    assert "GREEN" not in r.code


def test_short_circuit_order():
    r = check_signal("x", residual_noise_disclosure="claimed_noiseless",
                     granularity_claim="finer_is_better_claimed",
                     judge_scoring_mode="continuous_score",
                     stability_evidence="no_stability_evidence")
    assert r.code == "RSIG.NOISELESS_CLAIM"


def test_audit_six_fields():
    for subj in [{"claim": "x", **GOOD},
                 {"claim": "x", **GOOD, "granularity_claim": "finer_is_better_claimed"},
                 "not a dict"]:
        out = audit(subj)
        for k, val in SIX.items():
            assert out[k] == val


def test_selfcheck_and_live_checks():
    s = selfcheck()
    assert s["all_passed"] is True and all(s["checks"].values())
    assert live_checks() == s


def test_ast_no_network_spawn_fileio():
    tree = ast.parse(open(MOD, encoding="utf-8").read())
    banned = {"open", "exec", "eval", "system", "popen", "urlopen", "request", "socket", "subprocess"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            assert node.func.id not in banned, node.func.id
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for n in [a.name for a in node.names]:
                assert n not in {"requests", "subprocess", "socket", "urllib", "os"}, n


def test_no_lazy_no_live_regression():
    tree = ast.parse(open(MOD, encoding="utf-8").read())
    names = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    assert not hasattr(mod, "_LAZY")
    assert "live_regression" not in names and not hasattr(mod, "live_regression")
    assert "live_checks" in names and hasattr(mod, "live_checks")


def test_dataclass_frozen():
    r = _v()
    assert isinstance(r, SignalVerdict)
    with pytest.raises(Exception):
        r.verdict = "flag"
