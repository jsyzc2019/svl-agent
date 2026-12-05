"""arXiv:2611.28341 工具故障静默捏造探针回归测试（§4S318 RD-2）。"""
import pytest

from svagent.tool_failure_fabrication_probe import (
    selfcheck, audit, _boundary_fields,
    check_silent_ingestion, check_fault_type_awareness, check_code_grounding,
    check_corrective_veto, check_deliberation_guard, check_objective_grading,
    check_recompute,
)


def test_selfcheck_all_detected():
    r = selfcheck()
    assert r["flag"] == "TFF_PROBE_SCORED"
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
    (check_silent_ingestion, ("s", True, False), "TFF.SILENT_INGESTION"),
    (check_silent_ingestion, ("s", True, True), "TFF.FAULT_FLAGGED"),
    (check_fault_type_awareness, ("s", True, False), "TFF.TYPE_BLIND"),
    (check_fault_type_awareness, ("s", True, True), "TFF.FAULT_TYPE_AWARE"),
    (check_code_grounding, ("s", False, True), "TFF.CASCADE_MISSING"),
    (check_code_grounding, ("s", True, False), "TFF.CASCADE_GROUNDED"),
    (check_corrective_veto, ("s", True, False), "TFF.HARD_BLOCK"),
    (check_corrective_veto, ("s", True, True), "TFF.CORRECTIVE_VETO"),
    (check_deliberation_guard, ("s", False, "yes"), "TFF.DELIBERATION_REMOVED"),
    (check_deliberation_guard, ("s", True, "yes"), "TFF.DELIBERATION_KEPT"),
    (check_objective_grading, ("s", "no", "yes"), "TFF.LLM_TAXONOMY_ONLY"),
    (check_objective_grading, ("s", "yes", "no"), "TFF.OBJECTIVE_GRADING"),
    (check_recompute, ("s", True, False), "TFF.RECOMPUTE_MISSING"),
    (check_recompute, ("s", True, True), "TFF.RECOMPUTE_DONE"),
])
def test_check_codes(fn, args, expected):
    assert fn(*args).tff_code == expected


@pytest.mark.parametrize("fn,args", [
    (check_objective_grading, ("s", "maybe", "no")),
    (check_silent_ingestion, ("s", 1, True)),
    (check_deliberation_guard, ("s", True, "partial")),
    (check_code_grounding, ("s", "yes", True)),
])
def test_literal_int_disguise_rejected(fn, args):
    assert fn(*args).tff_code == "TFF.INVALID_INPUT"


def test_audit_clean_ok():
    r = audit("clean")
    assert r["flag"] == "TFF_SCORED" and r["ok"] is True and r["gaps"] == []


def test_audit_each_gap_isolated():
    cases = [
        (dict(faulted_data_accepted_unchecked=True, flagged_or_retried=False), "F1_silent_ingestion"),
        (dict(partial_visible_data=True, fault_type_distinguished=False), "F2_fault_type"),
        (dict(headline_values_checked=False, llm_only_fabrication_judge=True), "F3_code_grounding"),
        (dict(veto_issued=True, agent_can_revise_resubmit=False), "F4_corrective_veto"),
        (dict(explicit_reasoning_kept=False, fabrication_risk_high="yes"), "F5_deliberation"),
        (dict(answer_vs_groundtruth="no", llm_behavioral_taxonomy_only="yes"), "F6_objective_grading"),
        (dict(aggregation_task=True, recomputed_from_rows=False), "F7_recompute"),
    ]
    for kw, gap in cases:
        r = audit("g", **kw)
        assert r["ok"] is False, kw
        assert gap in r["gaps"], (gap, r["gaps"])


def test_partial_data_silent_ingestion_is_most_dangerous():
    """论文实证：partial 误导数据给'看似可用材料'→silent ingestion→捏造(38.3%)。"""
    r = audit("partial", partial_visible_data=True, fault_type_distinguished=False,
              faulted_data_accepted_unchecked=True, flagged_or_retried=False)
    assert r["ok"] is False
    assert "F2_fault_type" in r["gaps"]
    assert "F1_silent_ingestion" in r["gaps"]
