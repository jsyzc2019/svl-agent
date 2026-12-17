"""Anthropic eval/hillclimb 借鉴探针 EHGP 守卫测试（2026-12-16）。"""
import ast
import json

import pytest

import svagent.eval_hillclimb_discipline_gate as mod
from svagent.eval_hillclimb_discipline_gate import DisciplineVerdict, audit, check_discipline, live_checks, selfcheck

ROOT = "/workspace"
MOD = f"{ROOT}/svagent/eval_hillclimb_discipline_gate.py"
RES = f"{ROOT}/research_claude_eval_hillclimb_20261216"

GOOD = dict(sample_selection="human_or_production_grounded",
            noise_preflight="noise_below_min_actionable",
            failure_isolation="failures_not_pasted_answers_unreachable",
            stall_handling="root_cause_sorted_and_stop_rule")

SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


def _v(**kw):
    return check_discipline("test", **{**GOOD, **kw})


def test_prereg_gate_sha_locked():
    import hashlib
    pr = hashlib.sha256(open(f"{RES}/prereg.json", "rb").read()).hexdigest()
    ga = hashlib.sha256(open(f"{RES}/gate_prereg.json", "rb").read()).hexdigest()
    assert pr.startswith("00cdb3d6"), pr
    assert ga.startswith("992ddc68"), ga


def test_sources_sha_locked():
    import hashlib
    for f, pre in [("blog_full.txt", "622d117a"), ("SKILL.md", "51f061ff"),
                   ("eval_audit.md", "7b06dade"), ("eval_hillclimb.md", "8acade47")]:
        h = hashlib.sha256(open(f"{RES}/sources/{f}", "rb").read()).hexdigest()
        assert h.startswith(pre), (f, h)


def test_anchors_all_hit():
    a = json.load(open(f"{RES}/anchors_final.json", encoding="utf-8"))
    assert a["anchor_hit"] == "16/16"
    assert all(x["hit"] for x in a["anchors"]) and len(a["anchors"]) == 16
    texts = {k: open(f"{RES}/sources/{v}", encoding="utf-8").read() for k, v in a["sources"].items()}
    for x in a["anchors"]:
        assert x["verbatim"] in texts[x["source"]], x["id"]


def test_bia_decision():
    b = json.load(open(f"{RES}/bia.json", encoding="utf-8"))
    assert b["compile_decision"].startswith("仅编译 A+C+D+H")
    assert b["dimensions"]["C_adversarial_sampling"]["class"] == "genuine_gap"
    assert b["dimensions"]["B_train_test_overfit"]["class"] == "fully_covered_existing"
    assert b["dimensions"]["G_within_noise_no_merge"]["class"] == "fully_covered_existing"


def test_r0_type_disguise():
    for kw in [dict(sample_selection="maybe"), dict(noise_preflight=1),
               dict(failure_isolation=None), dict(stall_handling=True)]:
        r = _v(**kw)
        assert r.verdict == "flag" and r.code == "EHGP.INVALID_INPUT"


def test_r1_failure_fingerprint():
    assert _v(sample_selection="model_failure_fingerprint").code == "EHGP.FAILURE_FINGERPRINT_SAMPLING"
    assert _v(sample_selection="selection_basis_undisclosed").code == "EHGP.FAILURE_FINGERPRINT_SAMPLING"


def test_r2_noise_preflight():
    assert _v(noise_preflight="noise_exceeds_min_actionable").code == "EHGP.NO_NOISE_PREFLIGHT"
    assert _v(noise_preflight="noise_unmeasured").code == "EHGP.NO_NOISE_PREFLIGHT"


def test_r3_failure_isolation():
    assert _v(failure_isolation="failures_pasted_into_prompt").code == "EHGP.FAILURE_LEAK_INTO_PROMPT"
    assert _v(failure_isolation="isolation_undisclosed").code == "EHGP.FAILURE_LEAK_INTO_PROMPT"


def test_r4_stall_handling():
    assert _v(stall_handling="kept_patching_on_stall").code == "EHGP.STALL_BLIND_PATCHING"
    assert _v(stall_handling="stall_handling_undisclosed").code == "EHGP.STALL_BLIND_PATCHING"


def test_r5_not_self_declare():
    r = _v()
    assert r.verdict == "ok" and r.code == "EHGP_DISCIPLINE_SCORED"
    assert "GREEN" not in r.code


def test_short_circuit_order():
    r = check_discipline("x", sample_selection="model_failure_fingerprint",
                         noise_preflight="noise_unmeasured",
                         failure_isolation="failures_pasted_into_prompt",
                         stall_handling="kept_patching_on_stall")
    assert r.code == "EHGP.FAILURE_FINGERPRINT_SAMPLING"


def test_audit_six_fields():
    for subj in [{"claim": "x", **GOOD},
                 {"claim": "x", **GOOD, "noise_preflight": "noise_unmeasured"},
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
    assert isinstance(r, DisciplineVerdict)
    with pytest.raises(Exception):
        r.verdict = "flag"
