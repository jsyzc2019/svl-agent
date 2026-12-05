"""decision_critical_memory_probe 只读探针回归测试（2026-12-03 Safari 第九十九轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import decision_critical_memory_probe as dcm


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = dcm.selfcheck()
    assert r["flag"] == "DCM_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = dcm.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "criticality_defined", "criticality_undefined",
        "layers_separated", "layers_conflated",
        "paired_accuracy_used", "single_accuracy_used",
        "local_perturbation_pair", "pair_confounded",
        "decision_relevant_fields", "relevance_blind",
        "gap_disclosed", "gap_hidden",
        "action_varies_with_value", "action_invariant_assumed",
    }
    assert want <= set(dcm._A)
    for key in want:
        assert dcm._A[key][0].startswith("DCM.")


@pytest.mark.parametrize("fn,args", [
    (dcm.check_layers, ("s", True, True, False)),
    (dcm.check_paired_accuracy, ("s", True, False)),
    (dcm.check_local_perturbation, ("s", True, False)),
    (dcm.check_relevant_fields, ("s", True, False)),
    (dcm.check_gap_disclosure, ("s", True, False)),
    (dcm.check_action_varies, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.dcm_code != "DCM.INVALID_INPUT"
    assert v.dcm_code not in dcm._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (dcm.check_criticality, ("s", True, "maybe")),
    (dcm.check_criticality, ("s", True, "partial")),
    (dcm.check_criticality, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).dcm_code == "DCM.INVALID_INPUT"


def test_no_is_gap_not_invalid():
    assert dcm.check_criticality("s", True, "no").dcm_code == "DCM.CRITICALITY_UNDEFINED"
    assert dcm.check_criticality("s", True, "yes").dcm_code == "DCM.CRITICALITY_DEFINED"


def test_int_as_bool_rejected():
    assert dcm.check_paired_accuracy("s", 1, True).dcm_code == "DCM.INVALID_INPUT"


def test_audit_boundary():
    r = dcm.audit("s", decision_criticality_tested=True, criticality_defined="no")
    assert r["ok"] is False
    assert "D1_criticality" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "DCM_SCORED"


def test_audit_clean():
    r = dcm.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in dcm.selfcheck()
    assert "all_passed" not in dcm.audit("s")
