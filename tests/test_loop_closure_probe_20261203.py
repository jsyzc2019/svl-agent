"""arXiv:2611.10719 循环闭合性拆解探针回归测试（§4S310 RD-2）。"""
import pytest

from svagent.loop_closure_probe import (
    selfcheck, audit, _boundary_fields,
    check_closure_assessed, check_unrepeatable_bound, check_decomposition,
    check_breaks_mapped, check_failures_recorded, check_no_endtoend_inflation,
)


def test_selfcheck_all_detected():
    r = selfcheck()
    assert r["flag"] == "LCP_PROBE_SCORED"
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
    (check_closure_assessed, ("s", "no", True), "LCP.CLOSURE_UNASSESSED"),
    (check_closure_assessed, ("s", "yes", True), "LCP.CLOSURE_ASSESSED"),
    (check_unrepeatable_bound, ("s", True, "yes"), "LCP.UNREPEATABLE_OVERCLAIMED"),
    (check_unrepeatable_bound, ("s", True, "no"), "LCP.UNREPEATABLE_BOUNDED"),
    (check_decomposition, ("s", True, False), "LCP.UNDECOMPOSED"),
    (check_decomposition, ("s", True, True), "LCP.DECOMPOSED"),
    (check_breaks_mapped, ("s", True, False), "LCP.BREAKS_UNMAPPED"),
    (check_breaks_mapped, ("s", True, True), "LCP.BREAKS_MAPPED"),
    (check_failures_recorded, ("s", True, False), "LCP.FAILURES_UNRECORDED"),
    (check_failures_recorded, ("s", True, True), "LCP.FAILURES_RECORDED"),
    (check_no_endtoend_inflation, ("s", True, "yes"), "LCP.ENDTOEND_INFLATED"),
    (check_no_endtoend_inflation, ("s", True, "no"), "LCP.SMALL_LOOPS_BOUNDED"),
])
def test_check_codes(fn, args, expected):
    assert fn(*args).lcp_code == expected


@pytest.mark.parametrize("fn,args", [
    (check_closure_assessed, ("s", "maybe", True)),
    (check_failures_recorded, ("s", 1, True)),
    (check_unrepeatable_bound, ("s", True, "partial")),
    (check_decomposition, ("s", "yes", True)),
])
def test_literal_int_disguise_rejected(fn, args):
    assert fn(*args).lcp_code == "LCP.INVALID_INPUT"


def test_audit_clean_ok():
    r = audit("clean")
    assert r["flag"] == "LCP_SCORED" and r["ok"] is True and r["gaps"] == []


def test_audit_each_gap_isolated():
    cases = [
        (dict(closure_assessed="no", rsi_claimed=True), "C1_closure_assessed"),
        (dict(process_unrepeatable=True, claimed_end_to_end="yes"), "C2_unrepeatable_bound"),
        (dict(end_to_end_not_closable=True, decomposed_into_small_loops=False), "C3_decomposition"),
        (dict(small_loops_exist=True, each_repairs_a_break=False), "C4_breaks_mapped"),
        (dict(failures_occurred=True, recorded_in_shared_notes=False), "C5_failures_recorded"),
        (dict(small_loops_accumulated=True, claimed_end_to_end_rsi="yes"), "C6_no_endtoend_inflation"),
    ]
    for kw, gap in cases:
        r = audit("g", **kw)
        assert r["ok"] is False, kw
        assert gap in r["gaps"], (gap, r["gaps"])


def test_pretraining_unrepeatable_cannot_claim_end_to_end():
    """论文实证：预训练单次 run 不可重复→端到端循环无法闭合；强称端到端 RSI 必拦。"""
    r = audit("pretrain", process_unrepeatable=True, claimed_end_to_end="yes",
              end_to_end_not_closable=True, decomposed_into_small_loops=False)
    assert r["ok"] is False
    assert "C2_unrepeatable_bound" in r["gaps"]
    assert "C3_decomposition" in r["gaps"]
