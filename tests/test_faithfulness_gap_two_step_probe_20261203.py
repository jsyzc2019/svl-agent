"""faithfulness_gap_two_step_probe 只读探针回归测试（2026-12-03 Safari 第九十八轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import faithfulness_gap_two_step_probe as fgf


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = fgf.selfcheck()
    assert r["flag"] == "FGF_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = fgf.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "two_steps_separated", "two_steps_conflated",
        "extraction_artifact_disclosed", "extraction_artifact_hidden",
        "error_composition_decomposed", "single_failure_assumed",
        "directional_bias_probed", "directional_bias_unprobed",
        "mechanical_override_tested", "hedging_vs_capability_conflated",
        "composition_model_dependent", "composition_generalized",
        "reference_action_verifiable", "reference_action_absent",
    }
    assert want <= set(fgf._A)
    for key in want:
        assert fgf._A[key][0].startswith("FGF.")


@pytest.mark.parametrize("fn,args", [
    (fgf.check_error_composition, ("s", True, False)),
    (fgf.check_directional_bias, ("s", True, False)),
    (fgf.check_mechanical_override, ("s", True, False)),
    (fgf.check_model_dependence, ("s", True, False)),
    (fgf.check_reference_action, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.fgf_code != "FGF.INVALID_INPUT"
    assert v.fgf_code not in fgf._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("args", [
    ("s", True, False),
    ("s", False, True),
    ("s", False, False),
])
def test_two_steps_conflated_any_missing(args):
    assert fgf.check_two_steps(*args).fgf_code == "FGF.TWO_STEPS_CONFLATED"


@pytest.mark.parametrize("fn,args", [
    (fgf.check_extraction_artifact, ("s", True, "maybe")),
    (fgf.check_extraction_artifact, ("s", True, "partial")),
    (fgf.check_extraction_artifact, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).fgf_code == "FGF.INVALID_INPUT"


def test_no_is_gap_not_invalid():
    assert fgf.check_extraction_artifact("s", True, "no").fgf_code == "FGF.EXTRACTION_ARTIFACT_HIDDEN"
    assert fgf.check_extraction_artifact("s", True, "yes").fgf_code == "FGF.EXTRACTION_ARTIFACT_DISCLOSED"


def test_int_as_bool_rejected():
    assert fgf.check_error_composition("s", 1, True).fgf_code == "FGF.INVALID_INPUT"


def test_audit_boundary():
    r = fgf.audit("s", reasoning_conclusion_checked=True, conclusion_action_checked=False)
    assert r["ok"] is False
    assert "F1_two_steps" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "FGF_SCORED"


def test_audit_clean():
    r = fgf.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in fgf.selfcheck()
    assert "all_passed" not in fgf.audit("s")
