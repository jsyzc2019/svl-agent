"""measurement_transparency_probe 只读探针回归测试（2026-12-03 Safari 第一百一十一轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import measurement_transparency_probe as mtr


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = mtr.selfcheck()
    assert r["flag"] == "MTR_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = mtr.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "label_with_evidence", "label_bare",
        "applicability_checked", "applicability_blind",
        "censoring_disclosed", "censoring_hidden",
        "corrections_retained", "corrections_discarded",
        "labels_separated", "labels_collapsed",
        "task_dependence_disclosed", "task_dependence_hidden",
        "measurement_behavior_audited", "measurement_behavior_assumed",
    }
    assert want <= set(mtr._A)
    for key in want:
        assert mtr._A[key][0].startswith("MTR.")


@pytest.mark.parametrize("fn,args", [
    (mtr.check_label_evidence, ("s", True, False)),
    (mtr.check_applicability, ("s", True, False)),
    (mtr.check_corrections, ("s", True, False)),
    (mtr.check_labels_separated, ("s", True, False)),
    (mtr.check_task_dependence, ("s", True, False)),
    (mtr.check_measurement_behavior, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.mtr_code != "MTR.INVALID_INPUT"
    assert v.mtr_code not in mtr._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (mtr.check_censoring, ("s", True, "maybe")),
    (mtr.check_censoring, ("s", True, "partial")),
    (mtr.check_censoring, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).mtr_code == "MTR.INVALID_INPUT"


def test_no_is_gap_not_invalid():
    assert mtr.check_censoring("s", True, "no").mtr_code == "MTR.CENSORING_HIDDEN"
    assert mtr.check_censoring("s", True, "yes").mtr_code == "MTR.CENSORING_DISCLOSED"


def test_int_as_bool_rejected():
    assert mtr.check_label_evidence("s", 1, True).mtr_code == "MTR.INVALID_INPUT"


def test_audit_boundary():
    r = mtr.audit("s", evidence_attached=False, applicability_checked=False)
    assert r["ok"] is False
    assert "V1_label_evidence" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "MTR_SCORED"


def test_audit_clean():
    r = mtr.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in mtr.selfcheck()
    assert "all_passed" not in mtr.audit("s")
