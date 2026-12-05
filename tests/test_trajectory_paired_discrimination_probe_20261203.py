"""trajectory_paired_discrimination_probe 只读探针回归测试（2026-12-03 Safari 第一百零八轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import trajectory_paired_discrimination_probe as tpd


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = tpd.selfcheck()
    assert r["flag"] == "TPD_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = tpd.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "clean_parent_paired", "clean_parent_absent",
        "paired_discrimination", "raw_recall_only",
        "input_reach_stratified", "input_reach_pooled",
        "outcome_survival_stratified", "outcome_survival_pooled",
        "reply_verified", "reply_unverified",
        "vote_gain_checked", "vote_gain_assumed",
        "clean_baseline_reported", "clean_baseline_hidden",
    }
    assert want <= set(tpd._A)
    for key in want:
        assert tpd._A[key][0].startswith("TPD.")


@pytest.mark.parametrize("fn,args", [
    (tpd.check_clean_parent, ("s", True, False)),
    (tpd.check_paired_discrimination, ("s", True, False)),
    (tpd.check_outcome_survival, ("s", True, False)),
    (tpd.check_reply_verified, ("s", True, False)),
    (tpd.check_vote_gain, ("s", True, False)),
    (tpd.check_clean_baseline, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.tpd_code != "TPD.INVALID_INPUT"
    assert v.tpd_code not in tpd._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (tpd.check_input_reach, ("s", True, "maybe")),
    (tpd.check_input_reach, ("s", True, "partial")),
    (tpd.check_input_reach, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).tpd_code == "TPD.INVALID_INPUT"


def test_no_is_gap_not_invalid():
    assert tpd.check_input_reach("s", True, "no").tpd_code == "TPD.INPUT_REACH_POOLED"
    assert tpd.check_input_reach("s", True, "yes").tpd_code == "TPD.INPUT_REACH_STRATIFIED"


def test_int_as_bool_rejected():
    assert tpd.check_clean_parent("s", 1, True).tpd_code == "TPD.INVALID_INPUT"


def test_audit_boundary():
    r = tpd.audit("s", parent_paired=False, paired_used=False)
    assert r["ok"] is False
    assert "V1_clean_parent" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "TPD_SCORED"


def test_audit_clean():
    r = tpd.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in tpd.selfcheck()
    assert "all_passed" not in tpd.audit("s")
