"""arXiv:2610.09239 赢家诅咒探针回归测试（§4S305 RD-2）。"""
import pytest

from svagent.winners_curse_probe import (
    selfcheck, audit, _boundary_fields,
    check_selection_reuse_inflation, check_winner_selection_noise,
    check_lockin_baseline, check_uncertainty_reported,
    check_gate_not_silverbullet, check_harmful_disclosure,
)


def test_selfcheck_all_detected():
    r = selfcheck()
    assert r["flag"] == "WCP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


def test_boundary_fields_fixed():
    b = _boundary_fields()
    assert b["verdict_unchanged"] is True
    assert b["consumed"] is False
    assert b["is_gate_verdict"] is False
    assert b["ambient_still_zero"] is True
    assert "all_passed" not in b and "all_pass" not in b


@pytest.mark.parametrize("fn,args,expected", [
    (check_selection_reuse_inflation, ("s", "yes", False, 16), "WCP.SELECTION_REUSE_INFLATION"),
    (check_selection_reuse_inflation, ("s", "no", True, 256), "WCP.INFLATION_BOUNDED"),
    (check_winner_selection_noise, ("s", "yes", False), "WCP.WINNER_UNCORRECTED"),
    (check_winner_selection_noise, ("s", "yes", True), "WCP.WINNER_CORRECTED"),
    (check_lockin_baseline, ("s", True, False), "WCP.LOCKIN_BASELINE_DRIFT"),
    (check_lockin_baseline, ("s", True, True), "WCP.BASELINE_REFRESHED"),
    (check_uncertainty_reported, ("s", True, "no"), "WCP.POINT_ESTIMATE_CLAIMED"),
    (check_uncertainty_reported, ("s", True, "yes"), "WCP.UNCERTAINTY_REPORTED"),
    (check_gate_not_silverbullet, ("s", "yes", False), "WCP.GATE_OVERSOLD"),
    (check_gate_not_silverbullet, ("s", "yes", True), "WCP.GATE_HONEST"),
    (check_harmful_disclosure, ("s", True, "no"), "WCP.HARMFUL_HIDDEN"),
    (check_harmful_disclosure, ("s", True, "yes"), "WCP.HARMFUL_DISCLOSED"),
])
def test_check_codes(fn, args, expected):
    assert fn(*args).wcp_code == expected


@pytest.mark.parametrize("fn,args", [
    (check_selection_reuse_inflation, ("s", "maybe", True, 16)),
    (check_harmful_disclosure, ("s", 1, "yes")),
    (check_selection_reuse_inflation, ("s", "no", True, True)),
    (check_uncertainty_reported, ("s", True, "partial")),
])
def test_literal_int_bool_disguise_rejected(fn, args):
    assert fn(*args).wcp_code == "WCP.INVALID_INPUT"


def test_audit_clean_ok():
    r = audit("clean")
    assert r["flag"] == "WCP_SCORED" and r["ok"] is True and r["gaps"] == []


def test_audit_each_gap_isolated():
    cases = [
        (dict(selection_set_reused="yes", held_out_reported=False), "W1_selection_reuse"),
        (dict(top_score_taken_as_best="yes", shrinkage_or_recheck=False), "W2_winner_noise"),
        (dict(incumbent_scored_on_reused_set=True, independent_baseline=False), "W3_lockin"),
        (dict(uncertainty_reported="no"), "W4_uncertainty"),
        (dict(gate_claimed_safe="yes", whole_run_validated=False), "W5_gate_not_silverbullet"),
        (dict(harmful_proposals_observed=True, harmful_ratio_disclosed="no"), "W6_harmful_disclosure"),
    ]
    for kw, gap in cases:
        r = audit("g", **kw)
        assert r["ok"] is False, kw
        assert gap in r["gaps"], (gap, r["gaps"])


def test_small_selection_set_without_heldout_is_flagged():
    """论文实证：16 项选择集虚高 13-20 分；复用小集且无 held-out 必拦。"""
    small = audit("small", selection_set_reused="yes", held_out_reported=False, selection_set_size=16)
    assert small["ok"] is False and "W1_selection_reuse" in small["gaps"]
