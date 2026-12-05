"""arXiv:2603.28052 Meta-Harness 反馈保真度探针回归测试（§4S311 RD-2）。"""
import pytest

from svagent.feedback_fidelity_probe import (
    selfcheck, audit, _boundary_fields,
    check_source_accessible, check_scores_accessible, check_trace_accessible,
    check_not_over_compressed, check_history_traceable, check_new_design,
)


def test_selfcheck_all_detected():
    r = selfcheck()
    assert r["flag"] == "FFP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 13
    assert all(r["detected"].values())


def test_boundary_fields_fixed():
    b = _boundary_fields()
    assert b["verdict_unchanged"] is True
    assert b["consumed"] is False
    assert b["is_gate_verdict"] is False
    assert b["ambient_still_zero"] is True
    assert "all_passed" not in b and "all_pass" not in b


@pytest.mark.parametrize("fn,args,expected", [
    (check_source_accessible, ("s", False, True), "FFP.SOURCE_OPAQUE"),
    (check_source_accessible, ("s", True, True), "FFP.SOURCE_ACCESSIBLE"),
    (check_scores_accessible, ("s", False, "yes"), "FFP.SCORES_HIDDEN"),
    (check_scores_accessible, ("s", True, "yes"), "FFP.SCORES_ACCESSIBLE"),
    (check_trace_accessible, ("s", False, True), "FFP.TRACE_OMITTED"),
    (check_trace_accessible, ("s", True, True), "FFP.TRACE_ACCESSIBLE"),
    (check_not_over_compressed, ("s", "yes", False), "FFP.OVER_COMPRESSED"),
    (check_not_over_compressed, ("s", "no", True), "FFP.FIDELITY_PRESERVED"),
    (check_history_traceable, ("s", True, False), "FFP.HISTORY_LOST"),
    (check_history_traceable, ("s", True, True), "FFP.HISTORY_TRACEABLE"),
    (check_new_design, ("s", True, "yes"), "FFP.ONLY_LOCAL_TWEAK"),
    (check_new_design, ("s", True, "no"), "FFP.NEW_DESIGN_ENABLED"),
])
def test_check_codes(fn, args, expected):
    assert fn(*args).ffp_code == expected


@pytest.mark.parametrize("fn,args", [
    (check_scores_accessible, ("s", True, "maybe")),
    (check_source_accessible, ("s", 1, True)),
    (check_not_over_compressed, ("s", "partial", True)),
    (check_trace_accessible, ("s", "yes", True)),
])
def test_literal_int_disguise_rejected(fn, args):
    assert fn(*args).ffp_code == "FFP.INVALID_INPUT"


def test_audit_clean_ok():
    r = audit("clean")
    assert r["flag"] == "FFP_SCORED" and r["ok"] is True and r["gaps"] == []


def test_audit_each_gap_isolated():
    cases = [
        (dict(proposer_sees_source=False, objects_are_structural=True), "F1_source"),
        (dict(proposer_sees_scores=False, quantitative_feedback_claimed="yes"), "F2_scores"),
        (dict(proposer_sees_full_trace=False, process_failure_to_diagnose=True), "F3_trace"),
        (dict(feedback_is_flat_summary="yes", structural_info_preserved=False), "F4_fidelity"),
        (dict(prior_candidates_exist=True, raw_materials_retained=False), "F5_history"),
        (dict(rich_feedback_available=True, only_local_tweak="yes"), "F6_new_design"),
    ]
    for kw, gap in cases:
        r = audit("g", **kw)
        assert r["ok"] is False, kw
        assert gap in r["gaps"], (gap, r["gaps"])


def test_over_compression_blocks_new_design():
    """论文实证：把反馈压成扁平摘要会丢源码/结构，只能在上一版小修小补。"""
    r = audit("compressed", feedback_is_flat_summary="yes", structural_info_preserved=False,
              proposer_sees_source=False, only_local_tweak="yes")
    assert r["ok"] is False
    assert "F4_fidelity" in r["gaps"]
    assert "F1_source" in r["gaps"]
