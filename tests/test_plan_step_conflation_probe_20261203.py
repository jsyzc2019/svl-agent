"""plan_step_conflation_probe 只读探针回归测试（2026-12-03 Safari 第七十一轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import plan_step_conflation_probe as psc


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = psc.selfcheck()
    assert r["flag"] == "PSC_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = psc.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "plan_step_conflated", "failure_sources_separated",
                "remedy_ambiguous", "remedy_disambiguated",
                "labels_unverifiable", "labels_from_independent_executions",
                "single_score_used", "dual_signals_complementary",
                "plan_evidence_unused", "plan_evidence_corrects_selection",
                "intervention_undifferentiated", "intervention_routed",
                "automation_undisclosed", "automation_disclosed"):
        assert key in psc._A
        assert psc._A[key][0].startswith("PSC.")
        assert psc._A[key][1]


def test_every_check_gap_and_clean():
    gap_cases = [
        (psc.check_failure_source_separation, (True, True, False), "PSC.PLAN_STEP_CONFLATED"),
        (psc.check_remedy_disambiguation, (True, False), "PSC.REMEDY_AMBIGUOUS"),
        (psc.check_label_origin, (True, "no"), "PSC.LABELS_UNVERIFIABLE"),
        (psc.check_dual_signals, (True, False), "PSC.SINGLE_SCORE_USED"),
        (psc.check_plan_evidence_correction, (True, False), "PSC.PLAN_EVIDENCE_UNUSED"),
        (psc.check_intervention_routing, (True, False), "PSC.INTERVENTION_UNDIFFERENTIATED"),
        (psc.check_automation_disclosure, (True, False), "PSC.AUTOMATION_UNDISCLOSED"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).psc_code == expect
    clean_cases = [
        (psc.check_failure_source_separation, (True, True, True), "PSC.FAILURE_SOURCES_SEPARATED"),
        (psc.check_remedy_disambiguation, (True, True), "PSC.REMEDY_DISAMBIGUATED"),
        (psc.check_label_origin, (True, "yes"), "PSC.LABELS_FROM_INDEPENDENT_EXECUTIONS"),
        (psc.check_dual_signals, (True, True), "PSC.DUAL_SIGNALS_COMPLEMENTARY"),
        (psc.check_plan_evidence_correction, (True, True), "PSC.PLAN_EVIDENCE_CORRECTS_SELECTION"),
        (psc.check_intervention_routing, (True, True), "PSC.INTERVENTION_ROUTED"),
        (psc.check_automation_disclosure, (True, True), "PSC.AUTOMATION_DISCLOSED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).psc_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert psc.check_remedy_disambiguation("s", bad, True).psc_code == "PSC.INVALID_INPUT"
    assert psc.check_dual_signals("s", True, bad).psc_code == "PSC.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert psc.check_label_origin("s", True, bad).psc_code == "PSC.INVALID_INPUT"


def test_as_dict_boundary():
    d = psc.check_label_origin("s", True, "yes").as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["psc_code"] == "PSC.LABELS_FROM_INDEPENDENT_EXECUTIONS"


def test_audit_reports_all_seven_gaps():
    r = psc.audit("s", unreliable_plan_present=True, incorrect_execution_present=True,
                  sources_separated=False, single_step_score=True, remedy_disambiguated=False,
                  plan_label_claimed=True, label_origin="no",
                  two_scores_available=True, complementarity_tested=False,
                  plan_evidence_available=True, selection_error_corrected=False,
                  multiple_failure_sources=True, intervention_routed=False,
                  labels_machine_derived=True, automation_disclosed=False)
    assert r["ok"] is False
    assert len(r["gaps"]) == 7
    assert r["flag"] == "PSC_SCORED"
    for k, v in BOUNDARY.items():
        assert r[k] is v


def test_audit_clean():
    r = psc.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []
