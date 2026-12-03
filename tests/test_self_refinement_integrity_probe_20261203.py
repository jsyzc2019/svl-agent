"""self_refinement_integrity_probe 只读探针回归测试（2026-12-03 madaan/self-refine 仓库阅鉴借鉴）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import self_refinement_integrity_probe as sri


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = sri.selfcheck()
    assert r["flag"] == "SRI_PROBE_SCORED"
    assert r["passed"] == r["n"] == 16
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    assert sri.selfcheck()[key] is BOUNDARY[key]


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_audit_boundary(key):
    assert sri.audit("x")[key] is BOUNDARY[key]


def test_audit_clean_and_flag():
    a = sri.audit("x")
    assert a["ok"] is True
    assert a["flag"] == "SRI_SCORED"
    assert a["gaps"] == []
    assert len(a["checks"]) == 7


def test_v1_criteria_separated():
    assert sri.check_criteria_separated("x", True, True).sri_code == "SRI.CRITERIA_SEPARATED"
    assert sri.check_criteria_separated("x", False, False).sri_code == "SRI.CRITERIA_CONFLATED"
    assert sri.check_criteria_separated("x", True, False).sri_code == "SRI.CRITERIA_CONFLATED"
    assert sri.check_criteria_separated("x", False, True).sri_code == "SRI.CRITERIA_CONFLATED"


def test_v2_aggregate_excluded():
    assert sri.check_aggregate_excluded("x", "components_only").sri_code == "SRI.AGGREGATE_EXCLUDED"
    assert sri.check_aggregate_excluded("x", "components_and_total").sri_code == "SRI.AGGREGATE_DOUBLE_COUNTED"


def test_v3_dedup_cache():
    assert sri.check_dedup_cache("x", True, 4).sri_code == "SRI.DEDUP_CACHE_PRESENT"
    assert sri.check_dedup_cache("x", False, 4).sri_code == "SRI.DEDUP_CACHE_ABSENT"
    assert sri.check_dedup_cache("x", False, 1).sri_code == "SRI.DEDUP_CACHE_PRESENT"


def test_v4_feedback_writeback():
    assert sri.check_feedback_writeback("x", False, False).sri_code == "SRI.FEEDBACK_WRITEBACK_DISCLOSED"
    assert sri.check_feedback_writeback("x", True, True).sri_code == "SRI.FEEDBACK_WRITEBACK_DISCLOSED"
    assert sri.check_feedback_writeback("x", True, False).sri_code == "SRI.FEEDBACK_WRITEBACK_HIDDEN"


def test_v5_bounded_attempts():
    assert sri.check_bounded_attempts("x", 4).sri_code == "SRI.BOUNDED_ATTEMPTS"
    assert sri.check_bounded_attempts("x", 0).sri_code == "SRI.UNBOUNDED_ATTEMPTS"


def test_v6_transition_evidence():
    assert sri.check_transition_evidence("x", True, True).sri_code == "SRI.TRANSITION_EMPIRICALLY_SHOWN"
    assert sri.check_transition_evidence("x", True, False).sri_code == "SRI.TRANSITION_CLAIMED_ONLY"
    assert sri.check_transition_evidence("x", False, True).sri_code == "SRI.TRANSITION_CLAIMED_ONLY"


def test_v7_feedback_revision_trace():
    assert sri.check_feedback_revision_trace("x", True, True).sri_code == "SRI.FEEDBACK_REVISION_TRACEABLE"
    assert sri.check_feedback_revision_trace("x", False, True).sri_code == "SRI.FEEDBACK_REVISION_COLLAPSED"
    assert sri.check_feedback_revision_trace("x", True, False).sri_code == "SRI.FEEDBACK_REVISION_COLLAPSED"


def test_invalid_inputs():
    assert sri.check_criteria_separated("x", 1, True).sri_code == "SRI.INVALID_INPUT"
    assert sri.check_aggregate_excluded("x", "maybe").sri_code == "SRI.INVALID_INPUT"
    assert sri.check_aggregate_excluded("x", "partial").sri_code == "SRI.INVALID_INPUT"
    assert sri.check_dedup_cache("x", True, -1).sri_code == "SRI.INVALID_INPUT"
    assert sri.check_dedup_cache("x", "yes", 4).sri_code == "SRI.INVALID_INPUT"
    assert sri.check_feedback_writeback("x", 1, True).sri_code == "SRI.INVALID_INPUT"
    assert sri.check_bounded_attempts("x", -1).sri_code == "SRI.INVALID_INPUT"
    assert sri.check_bounded_attempts("x", True).sri_code == "SRI.INVALID_INPUT"
    assert sri.check_transition_evidence("x", "yes", True).sri_code == "SRI.INVALID_INPUT"
    assert sri.check_feedback_revision_trace("x", True, "no").sri_code == "SRI.INVALID_INPUT"


def test_audit_gaps_detected():
    a = sri.audit(
        "x", delivery_by_quality=False, weight_basis="components_and_total",
        feedback_written_back=True, writeback_disclosed=False, max_attempts=0,
        error_to_correct_recorded=False, per_round_logged=False,
    )
    assert a["ok"] is False
    assert set(a["gaps"]) == {
        "V1_criteria_separated", "V2_aggregate_excluded",
        "V4_feedback_writeback", "V5_bounded_attempts",
        "V6_transition_evidence", "V7_feedback_revision_trace",
    }


def test_audit_invalid_propagates():
    a = sri.audit("x", max_attempts=-1)
    assert a["ok"] is False
    assert a["checks"]["V5_bounded_attempts"]["sri_code"] == "SRI.INVALID_INPUT"
