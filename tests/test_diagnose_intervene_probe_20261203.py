"""arXiv:2610.11655 诊断-干预与安慰剂对照探针回归测试（§4S308 RD-2）。"""
import pytest

from svagent.diagnose_intervene_probe import (
    selfcheck, audit, _boundary_fields,
    check_failure_composition, check_process_to_harness,
    check_content_acknowledged, check_edits_read, check_placebo_control,
)


def test_selfcheck_all_detected():
    r = selfcheck()
    assert r["flag"] == "DIP_PROBE_SCORED"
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
    (check_failure_composition, ("s", "no", True), "DIP.COMPOSITION_UNREAD"),
    (check_failure_composition, ("s", "yes", True), "DIP.COMPOSITION_READ"),
    (check_process_to_harness, ("s", True, False), "DIP.PROCESS_MISMATCH"),
    (check_process_to_harness, ("s", True, True), "DIP.PROCESS_TO_HARNESS"),
    (check_content_acknowledged, ("s", True, "yes"), "DIP.CONTENT_OVERCLAIMED"),
    (check_content_acknowledged, ("s", True, "no"), "DIP.CONTENT_ACKNOWLEDGED"),
    (check_edits_read, ("s", True, False), "DIP.EDITS_UNREAD"),
    (check_edits_read, ("s", True, True), "DIP.EDITS_READ"),
    (check_placebo_control, ("s", False, "no"), "DIP.PLACEBO_MISSING"),
    (check_placebo_control, ("s", True, "yes"), "DIP.PLACEBO_NOT_BELOW_BASE"),
    (check_placebo_control, ("s", True, "no"), "DIP.PLACEBO_RUN"),
])
def test_check_codes(fn, args, expected):
    assert fn(*args).dip_code == expected


@pytest.mark.parametrize("fn,args", [
    (check_failure_composition, ("s", "maybe", True)),
    (check_process_to_harness, ("s", 1, True)),
    (check_content_acknowledged, ("s", True, "partial")),
    (check_placebo_control, ("s", True, "maybe")),
])
def test_literal_int_disguise_rejected(fn, args):
    assert fn(*args).dip_code == "DIP.INVALID_INPUT"


def test_audit_clean_ok():
    r = audit("clean")
    assert r["flag"] == "DIP_SCORED" and r["ok"] is True and r["gaps"] == []


def test_audit_each_gap_isolated():
    cases = [
        (dict(first_signal_labeled="no"), "D1_composition"),
        (dict(process_failure_seen=True, harness_or_gate_fix=False), "D2_process_to_harness"),
        (dict(content_failure_seen=True, claimed_fixed_by_harness="yes"), "D3_content_acknowledged"),
        (dict(edits_accepted=True, what_edits_changed_known=False), "D4_edits_read"),
        (dict(placebo_run=False), "D5_placebo_control"),
    ]
    for kw, gap in cases:
        r = audit("g", **kw)
        assert r["ok"] is False, kw
        assert gap in r["gaps"], (gap, r["gaps"])


def test_placebo_above_base_invalidates_claim():
    """论文阴性对照：答案打乱的 placebo adapter 跌破 base；若安慰剂反超，干预不可信。"""
    r = audit("placebo", placebo_run=True, placebo_beats_base="yes")
    assert r["ok"] is False and "D5_placebo_control" in r["gaps"]
    assert r["checks"]["D5_placebo_control"]["dip_code"] == "DIP.PLACEBO_NOT_BELOW_BASE"
