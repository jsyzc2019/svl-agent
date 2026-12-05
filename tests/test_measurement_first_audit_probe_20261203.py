"""measurement_first_audit_probe 只读探针回归测试（2026-12-03 Safari 第一百轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import measurement_first_audit_probe as mfa


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = mfa.selfcheck()
    assert r["flag"] == "MFA_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = mfa.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "channels_separated", "channels_conflated",
        "fail_closed_coded", "fail_open_coded",
        "symmetric_screening", "asymmetric_screening",
        "matched_control", "unmatched_control",
        "scorer_validated", "scorer_unvalidated",
        "interval_excludes_zero", "gap_inconclusive",
        "claim_scoped_to_evidence", "claim_exceeds_evidence",
    }
    assert want <= set(mfa._A)
    for key in want:
        assert mfa._A[key][0].startswith("MFA.")


@pytest.mark.parametrize("fn,args", [
    (mfa.check_channels, ("s", True, False)),
    (mfa.check_symmetric_screening, ("s", True, False)),
    (mfa.check_matched_control, ("s", True, False)),
    (mfa.check_scorer_validation, ("s", True, False)),
    (mfa.check_interval, ("s", True, False)),
    (mfa.check_claim_scope, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.mfa_code != "MFA.INVALID_INPUT"
    assert v.mfa_code not in mfa._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (mfa.check_fail_closed, ("s", True, "maybe")),
    (mfa.check_fail_closed, ("s", True, "partial")),
    (mfa.check_fail_closed, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).mfa_code == "MFA.INVALID_INPUT"


def test_no_is_gap_not_invalid():
    assert mfa.check_fail_closed("s", True, "no").mfa_code == "MFA.FAIL_OPEN_CODED"
    assert mfa.check_fail_closed("s", True, "yes").mfa_code == "MFA.FAIL_CLOSED_CODED"


def test_int_as_bool_rejected():
    assert mfa.check_matched_control("s", 1, True).mfa_code == "MFA.INVALID_INPUT"


def test_audit_boundary():
    r = mfa.audit("s", multiple_channels=True, channels_separated=False)
    assert r["ok"] is False
    assert "M1_channels" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "MFA_SCORED"


def test_audit_clean():
    r = mfa.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in mfa.selfcheck()
    assert "all_passed" not in mfa.audit("s")
