"""stability_agreement_probe 只读探针回归测试（2026-12-03 Safari 第九十轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import stability_agreement_probe as sta


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = sta.selfcheck()
    assert r["flag"] == "STA_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = sta.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "stability_agreement_separated", "stability_agreement_conflated",
        "test_retest_measured", "test_retest_unmeasured",
        "cross_judge_measured", "cross_judge_unmeasured",
        "stability_not_extrapolated", "stability_overextrapolated",
        "self_eval_excluded", "self_eval_included",
        "expert_alignment_checked", "expert_alignment_absent",
        "retrieval_failure_attributed", "retrieval_failure_ignored",
    }
    assert want <= set(sta._A)
    for key in want:
        assert sta._A[key][0].startswith("STA.")


@pytest.mark.parametrize("fn,args", [
    (sta.check_stability_agreement, ("s", True, False)),
    (sta.check_test_retest, ("s", True, False)),
    (sta.check_stability_extrapolation, ("s", True, False)),
    (sta.check_self_eval_exclusion, ("s", True, False)),
    (sta.check_expert_alignment, ("s", True, False)),
    (sta.check_retrieval_failure, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.sta_code != "STA.INVALID_INPUT"
    assert v.sta_code not in sta._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (sta.check_cross_judge, ("s", True, "maybe")),
    (sta.check_cross_judge, ("s", True, "partial")),
    (sta.check_cross_judge, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).sta_code == "STA.INVALID_INPUT"


def test_scope_no_is_gap_not_invalid():
    assert sta.check_cross_judge("s", True, "no").sta_code == "STA.CROSS_JUDGE_UNMEASURED"
    assert sta.check_cross_judge("s", True, "yes").sta_code == "STA.CROSS_JUDGE_MEASURED"


def test_int_as_bool_rejected():
    assert sta.check_test_retest("s", 1, True).sta_code == "STA.INVALID_INPUT"


def test_audit_boundary():
    r = sta.audit("s", stability_reported=True, agreement_separated=False)
    assert r["ok"] is False
    assert "A1_stability_agreement" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "STA_SCORED"


def test_audit_clean():
    r = sta.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in sta.selfcheck()
    assert "all_passed" not in sta.audit("s")
