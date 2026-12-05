"""confidence_stratified_audit_probe 只读探针回归测试（2026-12-03 Safari 第一百一十九轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import confidence_stratified_audit_probe as csa


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = csa.selfcheck()
    assert r["flag"] == "CSA_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = csa.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "confidence_stratified", "uniform_sampling",
        "no_calibration_needed", "calibration_required",
        "judge_sensitivity_fpr", "judge_raw_score",
        "error_corrected", "correction_ignores_uncertainty",
        "efficiency_boundary", "single_route",
        "proportional_allocation", "equal_allocation",
        "miscalibration_usable", "miscalibration_discards",
    }
    assert want <= set(csa._A)
    for key in want:
        assert csa._A[key][0].startswith("CSA.")


@pytest.mark.parametrize("fn,args", [
    (csa.check_confidence_stratified, ("s", True, False)),
    (csa.check_no_calibration, ("s", True, False)),
    (csa.check_error_corrected, ("s", True, False)),
    (csa.check_efficiency_boundary, ("s", True, False)),
    (csa.check_proportional, ("s", True, False)),
    (csa.check_miscalibration_usable, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.csa_code != "CSA.INVALID_INPUT"
    assert v.csa_code not in csa._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (csa.check_judge_modeling, ("s", True, "maybe")),
    (csa.check_judge_modeling, ("s", True, "partial")),
    (csa.check_judge_modeling, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).csa_code == "CSA.INVALID_INPUT"


def test_no_is_gap_not_invalid():
    assert csa.check_judge_modeling("s", True, "no").csa_code == "CSA.JUDGE_RAW_SCORE"
    assert csa.check_judge_modeling("s", True, "yes").csa_code == "CSA.JUDGE_SENSITIVITY_FPR"


def test_int_as_bool_rejected():
    assert csa.check_confidence_stratified("s", 1, True).csa_code == "CSA.INVALID_INPUT"


def test_audit_boundary():
    r = csa.audit("s", stratified=False, still_stratifiable=False)
    assert r["ok"] is False
    assert "V1_confidence_stratified" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "CSA_SCORED"


def test_audit_clean():
    r = csa.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in csa.selfcheck()
    assert "all_passed" not in csa.audit("s")
