"""arXiv:2611.07631 MEMOIR 记忆生命周期探针回归测试（§4S313 RD-2）。"""
import pytest

from svagent.memory_lifecycle_probe import (
    selfcheck, audit, _boundary_fields,
    check_prescreen, check_credit_preservation, check_attribution,
    check_nondecreasing, check_exploration, check_highcredit_certificate,
    check_screening_offline,
)


def test_selfcheck_all_detected():
    r = selfcheck()
    assert r["flag"] == "MLP_PROBE_SCORED"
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
    (check_prescreen, ("s", True, False), "MLP.PRESCREEN_MISSING"),
    (check_prescreen, ("s", True, True), "MLP.PRESCREEN_OK"),
    (check_credit_preservation, ("s", True, True), "MLP.CREDIT_DETACHED"),
    (check_credit_preservation, ("s", True, False), "MLP.CREDIT_PRESERVED"),
    (check_attribution, ("s", True, False), "MLP.ATTRIBUTION_MISSING"),
    (check_attribution, ("s", True, True), "MLP.ATTRIBUTION_DONE"),
    (check_nondecreasing, ("s", True, "yes"), "MLP.PREMATURE_DECAY"),
    (check_nondecreasing, ("s", False, "no"), "MLP.NONDECREASING_OK"),
    (check_exploration, ("s", True, False), "MLP.EXPOSURE_LOCKIN"),
    (check_exploration, ("s", True, True), "MLP.EXPLORATION_BONUS"),
    (check_highcredit_certificate, ("s", True, False), "MLP.HIGHCREDIT_REPLACEABLE"),
    (check_highcredit_certificate, ("s", True, True), "MLP.HIGHCREDIT_UNANIMOUS"),
    (check_screening_offline, ("s", True, True), "MLP.SCREENING_ONLINE"),
    (check_screening_offline, ("s", True, False), "MLP.SCREENING_OFFLINE"),
])
def test_check_codes(fn, args, expected):
    assert fn(*args).mlp_code == expected


@pytest.mark.parametrize("fn,args", [
    (check_nondecreasing, ("s", True, "maybe")),
    (check_prescreen, ("s", 1, True)),
    (check_attribution, ("s", "yes", True)),
])
def test_literal_int_disguise_rejected(fn, args):
    assert fn(*args).mlp_code == "MLP.INVALID_INPUT"


def test_audit_clean_ok():
    r = audit("clean")
    assert r["flag"] == "MLP_SCORED" and r["ok"] is True and r["gaps"] == []


def test_audit_each_gap_isolated():
    cases = [
        (dict(compression_done=True, evidence_preservation_screened=False), "L1_prescreen"),
        (dict(evidence_lost=True, retrieval_credit_retained=True), "L2_credit_preservation"),
        (dict(retrieval_by_static_only=True, attribution_after_use=False), "L3_attribution"),
        (dict(importance_decayed_after_use=True, dormant_facts_at_risk="yes"), "L4_nondecreasing"),
        (dict(exposure_lockin_present=True, exploration_bonus_for_underexposed=False), "L5_exploration"),
        (dict(high_credit_in_cluster=True, unanimous_certificate_required=False), "L6_highcredit_cert"),
        (dict(merge_screening_online=True, online_llm_call_added=True), "L7_offline_screening"),
    ]
    for kw, gap in cases:
        r = audit("g", **kw)
        assert r["ok"] is False, kw
        assert gap in r["gaps"], (gap, r["gaps"])


def test_credit_preservation_invariant():
    """论文核心不变量：证据已丢却仍持有检索信用——陈旧记忆挤占，必拦。"""
    r = audit("stale", evidence_lost=True, retrieval_credit_retained=True)
    assert r["ok"] is False and "L2_credit_preservation" in r["gaps"]
