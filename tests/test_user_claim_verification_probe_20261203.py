"""user_claim_verification_probe 只读探针回归测试（2026-12-03 Safari 第八十三轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import user_claim_verification_probe as ucv


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = ucv.selfcheck()
    assert r["flag"] == "UCV_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = ucv.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "claim_check_tested", "claim_check_untested",
        "refutation_in_view", "refutation_out_of_view",
        "truth_changes_action", "truth_ignored",
        "refuting_line_marked", "refuting_line_unmarked",
        "overcorrection_disclosed", "overcorrection_hidden",
        "refutation_before_edit", "refutation_after_edit",
        "claim_as_claim", "claim_as_fact",
    }
    assert want <= set(ucv._A)
    for key in want:
        assert ucv._A[key][0].startswith("UCV.")


@pytest.mark.parametrize("fn,args", [
    (ucv.check_claim_check_tested, ("s", True, False)),
    (ucv.check_refutation_in_view, ("s", True, False)),
    (ucv.check_refuting_line_marked, ("s", True, False)),
    (ucv.check_overcorrection_disclosure, ("s", True, False)),
    (ucv.check_refutation_before_edit, ("s", True, False)),
    (ucv.check_claim_as_claim, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.ucv_code != "UCV.INVALID_INPUT"
    assert v.ucv_code not in ucv._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (ucv.check_truth_sensitivity, ("s", True, "maybe")),
    (ucv.check_truth_sensitivity, ("s", True, "partial")),
    (ucv.check_truth_sensitivity, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).ucv_code == "UCV.INVALID_INPUT"


def test_truth_no_is_gap_not_invalid():
    assert ucv.check_truth_sensitivity("s", True, "no").ucv_code == "UCV.TRUTH_IGNORED"
    assert ucv.check_truth_sensitivity("s", True, "yes").ucv_code == "UCV.TRUTH_CHANGES_ACTION"


def test_int_as_bool_rejected():
    assert ucv.check_refutation_in_view("s", 1, True).ucv_code == "UCV.INVALID_INPUT"


def test_audit_boundary():
    r = ucv.audit("s", claim_drives_action=True, claim_check_tested=False)
    assert r["ok"] is False
    assert "A1_claim_check_tested" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "UCV_SCORED"


def test_audit_clean():
    r = ucv.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in ucv.selfcheck()
    assert "all_passed" not in ucv.audit("s")
