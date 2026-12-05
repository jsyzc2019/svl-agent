"""construct_sensitivity_validity_probe 只读探针回归测试（2026-12-03 Safari 第一百零六轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import construct_sensitivity_validity_probe as csv


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = csv.selfcheck()
    assert r["flag"] == "CVA_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = csv.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "profile_joint_reported", "invariance_only_reported",
        "sensitivity_measured", "sensitivity_omitted",
        "scalar_rejected", "scalar_imposed",
        "highS_lowR_disclosed", "lowr_hidden",
        "scope_strength_separated", "edits_pooled",
        "validation_set_audited", "validation_set_trusted",
        "direction_human_set", "direction_model_set",
    }
    assert want <= set(csv._A)
    for key in want:
        assert csv._A[key][0].startswith("CVA.")


@pytest.mark.parametrize("fn,args", [
    (csv.check_joint_profile, ("s", True, False)),
    (csv.check_sensitivity, ("s", True, False)),
    (csv.check_highS_lowR, ("s", True, False)),
    (csv.check_scope_strength, ("s", True, False)),
    (csv.check_validation_set, ("s", True, False)),
    (csv.check_direction, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.csv_code != "CVA.INVALID_INPUT"
    assert v.csv_code not in csv._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (csv.check_scalar, ("s", True, "maybe")),
    (csv.check_scalar, ("s", True, "partial")),
    (csv.check_scalar, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).csv_code == "CVA.INVALID_INPUT"


def test_no_is_gap_not_invalid():
    assert csv.check_scalar("s", True, "no").csv_code == "CVA.SCALAR_IMPOSED"
    assert csv.check_scalar("s", True, "yes").csv_code == "CVA.SCALAR_REJECTED"


def test_int_as_bool_rejected():
    assert csv.check_sensitivity("s", 1, True).csv_code == "CVA.INVALID_INPUT"


def test_audit_boundary():
    r = csv.audit("s", invariance_reported=True, sensitivity_reported=False)
    assert r["ok"] is False
    assert "V1_profile" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "CVA_SCORED"


def test_audit_clean():
    r = csv.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in csv.selfcheck()
    assert "all_passed" not in csv.audit("s")
