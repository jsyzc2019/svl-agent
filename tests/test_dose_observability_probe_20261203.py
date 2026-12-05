"""dose_observability_probe 只读探针回归测试（2026-12-03 Safari 第八十六轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import dose_observability_probe as dos


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = dos.selfcheck()
    assert r["flag"] == "DOS_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = dos.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "dose_behavior_comeasured", "dose_behavior_unmeasured",
        "class_collapse_checked", "class_collapse_ignored",
        "class_availability_checked", "class_availability_missing",
        "wording_baseline_compared", "wording_baseline_absent",
        "mid_dose_preserves_classes", "mid_dose_unverified",
        "probe_beats_baseline", "probe_no_gain",
        "observability_shift_disclosed", "observability_shift_hidden",
    }
    assert want <= set(dos._A)
    for key in want:
        assert dos._A[key][0].startswith("DOS.")


@pytest.mark.parametrize("fn,args", [
    (dos.check_dose_behavior_comeasured, ("s", True, False)),
    (dos.check_class_collapse, ("s", True, False)),
    (dos.check_wording_baseline, ("s", True, False)),
    (dos.check_mid_dose_classes, ("s", True, False)),
    (dos.check_probe_beats_baseline, ("s", True, False)),
    (dos.check_observability_shift, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.dos_code != "DOS.INVALID_INPUT"
    assert v.dos_code not in dos._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (dos.check_class_availability, ("s", True, "maybe")),
    (dos.check_class_availability, ("s", True, "partial")),
    (dos.check_class_availability, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).dos_code == "DOS.INVALID_INPUT"


def test_class_availability_no_is_gap_not_invalid():
    assert dos.check_class_availability("s", True, "no").dos_code == "DOS.CLASS_AVAILABILITY_MISSING"
    assert dos.check_class_availability("s", True, "yes").dos_code == "DOS.CLASS_AVAILABILITY_CHECKED"


def test_int_as_bool_rejected():
    assert dos.check_class_collapse("s", 1, True).dos_code == "DOS.INVALID_INPUT"


def test_audit_boundary():
    r = dos.audit("s", probe_score_reported=True, dose_behavior_comeasured=False)
    assert r["ok"] is False
    assert "A1_dose_behavior" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "DOS_SCORED"


def test_audit_clean():
    r = dos.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in dos.selfcheck()
    assert "all_passed" not in dos.audit("s")
