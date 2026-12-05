"""total_evaluation_error_probe 只读探针回归测试（2026-12-03 Safari 第一百一十八轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import total_evaluation_error_probe as tee


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = tee.selfcheck()
    assert r["flag"] == "TEE_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = tee.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "setup_variance_included", "item_only_error",
        "se_corrected", "se_naive",
        "coverage_monitored", "coverage_assumed",
        "coverage_drop_detected", "more_data_assumed_fix",
        "variance_decomposed", "variance_pooled",
        "design_projection", "design_unprojected",
        "gaming_range_bounded", "gaming_range_unbounded",
    }
    assert want <= set(tee._A)
    for key in want:
        assert tee._A[key][0].startswith("TEE.")


@pytest.mark.parametrize("fn,args", [
    (tee.check_setup_variance, ("s", True, False)),
    (tee.check_se_correction, ("s", True, False)),
    (tee.check_coverage, ("s", True, False)),
    (tee.check_variance_decomposition, ("s", True, False)),
    (tee.check_design_projection, ("s", True, False)),
    (tee.check_gaming_range, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.tee_code != "TEE.INVALID_INPUT"
    assert v.tee_code not in tee._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (tee.check_coverage_drop, ("s", True, "maybe")),
    (tee.check_coverage_drop, ("s", True, "partial")),
    (tee.check_coverage_drop, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).tee_code == "TEE.INVALID_INPUT"


def test_no_is_gap_not_invalid():
    assert tee.check_coverage_drop("s", True, "no").tee_code == "TEE.MORE_DATA_ASSUMED_FIX"
    assert tee.check_coverage_drop("s", True, "yes").tee_code == "TEE.COVERAGE_DROP_DETECTED"


def test_int_as_bool_rejected():
    assert tee.check_setup_variance("s", 1, True).tee_code == "TEE.INVALID_INPUT"


def test_audit_boundary():
    r = tee.audit("s", included=False, corrected=False)
    assert r["ok"] is False
    assert "V1_setup_variance" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "TEE_SCORED"


def test_audit_clean():
    r = tee.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in tee.selfcheck()
    assert "all_passed" not in tee.audit("s")
