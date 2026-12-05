"""instrument_calibration_probe 只读探针回归测试（2026-12-03 Safari 第九十一轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import instrument_calibration_probe as icl


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = icl.selfcheck()
    assert r["flag"] == "ICL_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = icl.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "constructed_foil_used", "constructed_foil_absent",
        "instrument_independently_checked", "instrument_agreement_only",
        "shared_cause_separated", "shared_cause_conflated",
        "target_not_training", "training_not_target",
        "instruction_vs_training_separated", "instruction_training_confounded",
        "relearning_diagnosed", "relearning_undiagnosed",
        "agreement_not_validity", "agreement_as_validity",
    }
    assert want <= set(icl._A)
    for key in want:
        assert icl._A[key][0].startswith("ICL.")


@pytest.mark.parametrize("fn,args", [
    (icl.check_constructed_foil, ("s", True, False)),
    (icl.check_independent_check, ("s", True, False)),
    (icl.check_target_vs_training, ("s", True, False)),
    (icl.check_instruction_vs_training, ("s", True, False)),
    (icl.check_relearning, ("s", True, False)),
    (icl.check_agreement_validity, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.icl_code != "ICL.INVALID_INPUT"
    assert v.icl_code not in icl._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (icl.check_shared_cause, ("s", True, "maybe")),
    (icl.check_shared_cause, ("s", True, "partial")),
    (icl.check_shared_cause, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).icl_code == "ICL.INVALID_INPUT"


def test_foil_no_is_gap_not_invalid():
    assert icl.check_shared_cause("s", True, "no").icl_code == "ICL.SHARED_CAUSE_CONFLATED"
    assert icl.check_shared_cause("s", True, "yes").icl_code == "ICL.SHARED_CAUSE_SEPARATED"


def test_int_as_bool_rejected():
    assert icl.check_independent_check("s", 1, True).icl_code == "ICL.INVALID_INPUT"


def test_audit_boundary():
    r = icl.audit("s", instruments_agree=True, constructed_foil_used=False)
    assert r["ok"] is False
    assert "A1_constructed_foil" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "ICL_SCORED"


def test_audit_clean():
    r = icl.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in icl.selfcheck()
    assert "all_passed" not in icl.audit("s")
