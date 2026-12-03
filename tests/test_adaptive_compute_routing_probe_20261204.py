"""adaptive_compute_routing_probe 只读探针回归测试（2026-12-04 Safari R33/R6/R4 借鉴）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import adaptive_compute_routing_probe as acr


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = acr.selfcheck()
    assert r["flag"] == "ACR_PROBE_SCORED"
    assert r["passed"] == r["n"] == 15
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    assert acr.selfcheck()[key] is BOUNDARY[key]


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_audit_boundary(key):
    assert acr.audit("x")[key] is BOUNDARY[key]


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_each_check_boundary(key):
    v = acr.check_difficulty_adaptation("x", "adaptive", True)
    assert v.as_dict()[key] is BOUNDARY[key]


def test_audit_clean_and_flag():
    a = acr.audit("x")
    assert a["ok"] is True
    assert a["flag"] == "ACR_SCORED"
    assert a["gaps"] == []
    assert len(a["checks"]) == 7


def test_a1_difficulty_adaptation():
    assert acr.check_difficulty_adaptation("x", "adaptive", True).acr_code == "ACR.ADAPTIVE"
    assert acr.check_difficulty_adaptation("x", "uniform_sampling", True).acr_code == "ACR.FIXED_BUDGET"
    assert acr.check_difficulty_adaptation("x", "adaptive", False).acr_code == "ACR.FIXED_BUDGET"
    assert acr.check_difficulty_adaptation("x", "scale_up", True).acr_code == "ACR.FIXED_BUDGET"


def test_a2_verifier_grounding():
    assert acr.check_verifier_grounding("x", True, True).acr_code == "ACR.VERIFIER_GROUNDED"
    assert acr.check_verifier_grounding("x", False, False).acr_code == "ACR.VERIFIER_GROUNDED"
    assert acr.check_verifier_grounding("x", True, False).acr_code == "ACR.UNGROUNDED_SEARCH"


def test_a3_per_unit_output():
    assert acr.check_per_unit_output("x", True, False).acr_code == "ACR.EFFICIENCY_MEASURED"
    assert acr.check_per_unit_output("x", False, True).acr_code == "ACR.SCALE_ONLY"
    assert acr.check_per_unit_output("x", False, False).acr_code == "ACR.SCALE_ONLY"


def test_a4_nontrivial_baseline():
    assert acr.check_nontrivial_baseline("x", True, True).acr_code == "ACR.BASELINE_HONEST"
    assert acr.check_nontrivial_baseline("x", False, False).acr_code == "ACR.BASELINE_HONEST"
    assert acr.check_nontrivial_baseline("x", False, True).acr_code == "ACR.CAPABILITY_FROM_VOID"


def test_a5_difficulty_resource_match():
    assert acr.check_difficulty_resource_match("x", False, False).acr_code == "ACR.MATCHED"
    assert acr.check_difficulty_resource_match("x", True, True).acr_code == "ACR.MATCHED"
    assert acr.check_difficulty_resource_match("x", True, False).acr_code == "ACR.MISMATCHED"


def test_a6_mechanism_coverage():
    assert acr.check_mechanism_coverage("x", 2, True).acr_code == "ACR.MECHANISM_COMPARED"
    assert acr.check_mechanism_coverage("x", 3, True).acr_code == "ACR.MECHANISM_COMPARED"
    assert acr.check_mechanism_coverage("x", 1, True).acr_code == "ACR.SINGLE_MECHANISM"
    assert acr.check_mechanism_coverage("x", 2, False).acr_code == "ACR.SINGLE_MECHANISM"
    assert acr.check_mechanism_coverage("x", 0, True).acr_code == "ACR.SINGLE_MECHANISM"


def test_a7_scope_limitation():
    assert acr.check_scope_limitation("x", True, True).acr_code == "ACR.SCOPE_LIMITED"
    assert acr.check_scope_limitation("x", False, False).acr_code == "ACR.SCOPE_LIMITED"
    assert acr.check_scope_limitation("x", False, True).acr_code == "ACR.UNIVERSAL_OVERCLAIM"


def test_invalid_inputs():
    assert acr.check_difficulty_adaptation("x", "maybe", True).acr_code == "ACR.INVALID_INPUT"
    assert acr.check_difficulty_adaptation("x", 1, True).acr_code == "ACR.INVALID_INPUT"
    assert acr.check_difficulty_adaptation("x", "adaptive", 1).acr_code == "ACR.INVALID_INPUT"
    assert acr.check_verifier_grounding("x", 1, True).acr_code == "ACR.INVALID_INPUT"
    assert acr.check_per_unit_output("x", "yes", False).acr_code == "ACR.INVALID_INPUT"
    assert acr.check_nontrivial_baseline("x", True, 0).acr_code == "ACR.INVALID_INPUT"
    assert acr.check_difficulty_resource_match("x", -1, True).acr_code == "ACR.INVALID_INPUT"
    assert acr.check_mechanism_coverage("x", -1, True).acr_code == "ACR.INVALID_INPUT"
    assert acr.check_mechanism_coverage("x", 2, 1).acr_code == "ACR.INVALID_INPUT"
    assert acr.check_scope_limitation("x", True, "yes").acr_code == "ACR.INVALID_INPUT"


def test_audit_gaps_detected():
    a = acr.audit(
        "x", strategy="scale_up", difficulty_triage_present=False,
        search_against_verifier=True, verifier_quality_validated=False,
        measured_per_unit_compute=False, only_model_scale_reported=True,
        small_model_nontrivial_success=False, claims_capability_from_zero=True,
        triage_claimed=True, matched_strategy_to_difficulty=False,
        mechanisms_evaluated=1, both_mechanisms_considered=False,
        scope_limited_to_tested_setup=False, claims_universal_gain=True,
    )
    assert a["ok"] is False
    assert set(a["gaps"]) == {
        "A1_difficulty_adaptation", "A2_verifier_grounding", "A3_per_unit_output",
        "A4_nontrivial_baseline", "A5_difficulty_resource_match",
        "A6_mechanism_coverage", "A7_scope_limitation",
    }


def test_audit_invalid_propagates():
    a = acr.audit("x", strategy="maybe")
    assert a["ok"] is False
    assert a["checks"]["A1_difficulty_adaptation"]["acr_code"] == "ACR.INVALID_INPUT"


@pytest.mark.parametrize("seed", ["0", "1", "2", "42"])
def test_hashseed_invariance(seed):
    import os
    import subprocess
    code = (
        "import sys; sys.path.insert(0,'svagent');"
        "import adaptive_compute_routing_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=str(Path(__file__).resolve().parents[1]), env=env)
    assert out.decode().strip() == "ACR_PROBE_SCORED"
