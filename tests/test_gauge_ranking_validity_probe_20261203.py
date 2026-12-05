"""gauge_ranking_validity_probe 只读探针回归测试（2026-12-03 Safari 第一百一十六轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import gauge_ranking_validity_probe as gag


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = gag.selfcheck()
    assert r["flag"] == "GAG_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = gag.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "validities_separated", "validities_conflated",
        "satisfaction_success_gap", "satisfaction_as_success",
        "close_pairs_measured", "close_pairs_unmeasured",
        "misanchored_disclosed", "misanchored_hidden",
        "tripwire_present", "tripwire_absent",
        "cross_population_checked", "single_population",
        "calibrate_then_trust", "trust_before_calibration",
    }
    assert want <= set(gag._A)
    for key in want:
        assert gag._A[key][0].startswith("GAG.")


@pytest.mark.parametrize("fn,args", [
    (gag.check_validities, ("s", True, False)),
    (gag.check_satisfaction_gap, ("s", True, False)),
    (gag.check_misanchored, ("s", True, False)),
    (gag.check_tripwire, ("s", True, False)),
    (gag.check_cross_population, ("s", True, False)),
    (gag.check_calibrate_trust, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.gag_code != "GAG.INVALID_INPUT"
    assert v.gag_code not in gag._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (gag.check_close_pairs, ("s", True, "maybe")),
    (gag.check_close_pairs, ("s", True, "partial")),
    (gag.check_close_pairs, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).gag_code == "GAG.INVALID_INPUT"


def test_no_is_gap_not_invalid():
    assert gag.check_close_pairs("s", True, "no").gag_code == "GAG.CLOSE_PAIRS_UNMEASURED"
    assert gag.check_close_pairs("s", True, "yes").gag_code == "GAG.CLOSE_PAIRS_MEASURED"


def test_int_as_bool_rejected():
    assert gag.check_validities("s", 1, True).gag_code == "GAG.INVALID_INPUT"


def test_audit_boundary():
    r = gag.audit("s", construct_checked=False, success_checked=False)
    assert r["ok"] is False
    assert "V1_validities" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "GAG_SCORED"


def test_audit_clean():
    r = gag.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in gag.selfcheck()
    assert "all_passed" not in gag.audit("s")
