"""verification_transport_probe 只读探针回归测试（2026-12-03 Safari 第一百一十轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import verification_transport_probe as vtr


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = vtr.selfcheck()
    assert r["flag"] == "VTR_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = vtr.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "matched_fixed", "matched_confounded",
        "abstraction_tested", "native_only",
        "protocol_stratified", "protocol_pooled",
        "abstain_wrong_separated", "abstain_wrong_pooled",
        "provenance_recovery", "provenance_absent",
        "native_insufficiency", "native_as_sufficient",
        "low_failure_untrusted", "low_failure_as_reliable",
    }
    assert want <= set(vtr._A)
    for key in want:
        assert vtr._A[key][0].startswith("VTR.")


@pytest.mark.parametrize("fn,args", [
    (vtr.check_matched_fixed, ("s", True, False)),
    (vtr.check_abstain_wrong, ("s", True, False)),
    (vtr.check_provenance, ("s", True, False)),
    (vtr.check_native_insufficiency, ("s", True, False)),
    (vtr.check_low_failure, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.vtr_code != "VTR.INVALID_INPUT"
    assert v.vtr_code not in vtr._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (vtr.check_protocol_stratification, ("s", True, "maybe")),
    (vtr.check_protocol_stratification, ("s", True, "partial")),
    (vtr.check_protocol_stratification, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).vtr_code == "VTR.INVALID_INPUT"


def test_native_only_gap():
    assert vtr.check_abstraction("s", False, True).vtr_code == "VTR.NATIVE_ONLY"
    assert vtr.check_abstraction("s", True, False).vtr_code == "VTR.ABSTRACTION_TESTED"


def test_no_is_gap_not_invalid():
    assert vtr.check_protocol_stratification("s", True, "no").vtr_code == "VTR.PROTOCOL_POOLED"
    assert vtr.check_protocol_stratification("s", True, "yes").vtr_code == "VTR.PROTOCOL_STRATIFIED"


def test_int_as_bool_rejected():
    assert vtr.check_matched_fixed("s", 1, True).vtr_code == "VTR.INVALID_INPUT"


def test_audit_boundary():
    r = vtr.audit("s", invariants_held=False, separated=False)
    assert r["ok"] is False
    assert "V1_matched_fixed" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "VTR_SCORED"


def test_audit_clean():
    r = vtr.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in vtr.selfcheck()
    assert "all_passed" not in vtr.audit("s")
