"""arXiv:2610.22466 HDA 增益三分归因探针回归测试（§4S306 RD-2）。"""
import pytest

from svagent.gain_attribution_probe import (
    selfcheck, audit, _boundary_fields,
    check_trichotomy, check_residual_upperbound, check_overfit_lowerbound,
    check_validation_insufficient, check_heldout_plus_attribution,
    check_compute_matching, check_significance_gate,
)


def test_selfcheck_all_detected():
    r = selfcheck()
    assert r["flag"] == "GDA_PROBE_SCORED"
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
    (check_trichotomy, ("s", True, False, True), "GDA.ATTRIBUTION_UNDISSECTED"),
    (check_trichotomy, ("s", True, True, True), "GDA.TRICHOTOMY_OK"),
    (check_residual_upperbound, ("s", True, "yes"), "GDA.RESIDUAL_AS_PROOF"),
    (check_residual_upperbound, ("s", False, "yes"), "GDA.RESIDUAL_BOUNDED"),
    (check_overfit_lowerbound, ("s", True, True), "GDA.OVERFIT_POINT_EXACT"),
    (check_overfit_lowerbound, ("s", False, True), "GDA.OVERFIT_LOWERBOUND"),
    (check_validation_insufficient, ("s", True, False), "GDA.VALIDATION_OVERSOLD"),
    (check_validation_insufficient, ("s", True, True), "GDA.VALIDATION_HONEST"),
    (check_heldout_plus_attribution, ("s", True, False), "GDA.HELDOUT_ONLY"),
    (check_heldout_plus_attribution, ("s", True, True), "GDA.HELDOUT_PLUS_ATTRIBUTION"),
    (check_compute_matching, ("s", True, False), "GDA.COMPUTE_UNMATCHED"),
    (check_compute_matching, ("s", True, True), "GDA.COMPUTE_MATCHED"),
    (check_significance_gate, ("s", False, "yes"), "GDA.NOISE_ATTRIBUTED"),
    (check_significance_gate, ("s", False, "no"), "GDA.SIGNIFICANCE_GATED"),
])
def test_check_codes(fn, args, expected):
    assert fn(*args).gda_code == expected


@pytest.mark.parametrize("fn,args", [
    (check_residual_upperbound, ("s", False, "maybe")),
    (check_trichotomy, ("s", 1, True, True)),
    (check_significance_gate, ("s", True, "partial")),
    (check_compute_matching, ("s", "yes", True)),
])
def test_literal_int_disguise_rejected(fn, args):
    assert fn(*args).gda_code == "GDA.INVALID_INPUT"


def test_audit_clean_ok():
    r = audit("clean")
    assert r["flag"] == "GDA_SCORED" and r["ok"] is True and r["gaps"] == []


def test_audit_each_gap_isolated():
    cases = [
        (dict(compute_separated=False), "D1_trichotomy"),
        (dict(residual_claimed_as_transfer=True), "D2_residual_upperbound"),
        (dict(overfit_share_claimed_exact=True, implicit_mechanisms_may_remain=True), "D3_overfit_lowerbound"),
        (dict(validation_claimed_prevents_overfit=True, heldout_recheck_done=False), "D4_validation_insufficient"),
        (dict(heldout_only=True, attribution_done=False), "D5_heldout_plus_attribution"),
        (dict(inference_cost_increased=True, compute_matched_baseline=False), "D6_compute_matching"),
        (dict(gain_statistically_significant=False, attribution_performed="yes"), "D7_significance_gate"),
    ]
    for kw, gap in cases:
        r = audit("g", **kw)
        assert r["ok"] is False, kw
        assert gap in r["gaps"], (gap, r["gaps"])


def test_surface_transfer_with_overfitting_is_flagged():
    """论文实证：ALFWorld 表面强 transfer 但 89% 增益来自 overfitting——held-out 单独不够。"""
    r = audit("alfworld", heldout_only=True, attribution_done=False,
              residual_claimed_as_transfer=True)
    assert r["ok"] is False
    assert "D5_heldout_plus_attribution" in r["gaps"]
    assert "D2_residual_upperbound" in r["gaps"]
