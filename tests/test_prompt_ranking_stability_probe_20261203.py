"""prompt_ranking_stability_probe 只读探针回归测试（2026-12-03 Safari 第一百零四轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import prompt_ranking_stability_probe as prs


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = prs.selfcheck()
    assert r["flag"] == "PRS_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = prs.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "decision_stability_checked", "correlation_as_stability",
        "top1_changes_disclosed", "top1_changes_hidden",
        "variability_tested", "variability_untested",
        "lower_bound_selection", "mean_only_selection",
        "uncertainty_accounted", "uncertainty_ignored",
        "regimes_differentiated", "regimes_pooled",
        "robustness_attributed", "robustness_unattributed",
    }
    assert want <= set(prs._A)
    for key in want:
        assert prs._A[key][0].startswith("PRS.")


@pytest.mark.parametrize("fn,args", [
    (prs.check_decision_stability, ("s", True, False)),
    (prs.check_variability, ("s", True, False)),
    (prs.check_lower_bound, ("s", True, False)),
    (prs.check_uncertainty, ("s", True, False)),
    (prs.check_regimes, ("s", True, False)),
    (prs.check_robustness_attribution, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.prs_code != "PRS.INVALID_INPUT"
    assert v.prs_code not in prs._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (prs.check_top1_disclosure, ("s", True, "maybe")),
    (prs.check_top1_disclosure, ("s", True, "partial")),
    (prs.check_top1_disclosure, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).prs_code == "PRS.INVALID_INPUT"


def test_no_is_gap_not_invalid():
    assert prs.check_top1_disclosure("s", True, "no").prs_code == "PRS.TOP1_CHANGES_HIDDEN"
    assert prs.check_top1_disclosure("s", True, "yes").prs_code == "PRS.TOP1_CHANGES_DISCLOSED"


def test_int_as_bool_rejected():
    assert prs.check_variability("s", 1, True).prs_code == "PRS.INVALID_INPUT"


def test_audit_boundary():
    r = prs.audit("s", high_rank_corr=True, decision_stability_checked=False)
    assert r["ok"] is False
    assert "P1_decision" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "PRS_SCORED"


def test_audit_clean():
    r = prs.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in prs.selfcheck()
    assert "all_passed" not in prs.audit("s")
