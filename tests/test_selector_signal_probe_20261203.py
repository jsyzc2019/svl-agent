"""selector_signal_probe 只读探针回归测试（2026-12-03 Safari 第七十二轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import selector_signal_probe as ssl


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = ssl.selfcheck()
    assert r["flag"] == "SSL_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = ssl.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "drift_undisclosed", "drift_disclosed",
                "drift_control_missing", "drift_control_tested",
                "labels_unverifiable", "labels_from_designed_questions",
                "shuffle_control_missing", "shuffle_control_reported",
                "gain_source_conflated", "gain_attributed_to_derivation",
                "evaluated_as_probability", "evaluated_by_selected_answer",
                "calibration_overclaimed", "calibration_claim_scoped"):
        assert key in ssl._A
        assert ssl._A[key][0].startswith("SSL.")
        assert ssl._A[key][1]


def test_every_check_gap_and_clean():
    gap_cases = [
        (ssl.check_drift_disclosure, (True, False), "SSL.DRIFT_UNDISCLOSED"),
        (ssl.check_drift_control, (True, False), "SSL.DRIFT_CONTROL_MISSING"),
        (ssl.check_label_origin, (True, "no"), "SSL.LABELS_UNVERIFIABLE"),
        (ssl.check_shuffle_control, (True, False), "SSL.SHUFFLE_CONTROL_MISSING"),
        (ssl.check_gain_attribution, (True, False), "SSL.GAIN_SOURCE_CONFLATED"),
        (ssl.check_evaluation_basis, (True, True), "SSL.EVALUATED_AS_PROBABILITY"),
        (ssl.check_calibration_scope, (True, False), "SSL.CALIBRATION_OVERCLAIMED"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).ssl_code == expect
    clean_cases = [
        (ssl.check_drift_disclosure, (True, True), "SSL.DRIFT_DISCLOSED"),
        (ssl.check_drift_control, (True, True), "SSL.DRIFT_CONTROL_TESTED"),
        (ssl.check_label_origin, (True, "yes"), "SSL.LABELS_FROM_DESIGNED_QUESTIONS"),
        (ssl.check_shuffle_control, (True, True), "SSL.SHUFFLE_CONTROL_REPORTED"),
        (ssl.check_gain_attribution, (True, True), "SSL.GAIN_ATTRIBUTED_TO_DERIVATION"),
        (ssl.check_evaluation_basis, (True, False), "SSL.EVALUATED_BY_SELECTED_ANSWER"),
        (ssl.check_calibration_scope, (True, True), "SSL.CALIBRATION_CLAIM_SCOPED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).ssl_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert ssl.check_drift_control("s", bad, True).ssl_code == "SSL.INVALID_INPUT"
    assert ssl.check_gain_attribution("s", True, bad).ssl_code == "SSL.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert ssl.check_label_origin("s", True, bad).ssl_code == "SSL.INVALID_INPUT"


def test_as_dict_boundary():
    d = ssl.check_label_origin("s", True, "yes").as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["ssl_code"] == "SSL.LABELS_FROM_DESIGNED_QUESTIONS"


def test_audit_reports_all_seven_gaps():
    r = ssl.audit("s", readout_drifts_to_answer=True, drift_disclosed=False,
                  self_signal_used=True, drift_control_tested=False,
                  label_claimed_verifiable=True, label_origin="no",
                  gain_claimed_on_knowledge_tasks=True, shuffle_control_reported=False,
                  gain_observed=True, derived_vs_recall_separated=False,
                  treated_as_calibrated_probability=True,
                  score_interpreted_as_confidence=True, calibration_evidence_available=False)
    assert r["ok"] is False
    assert len(r["gaps"]) == 7
    assert r["flag"] == "SSL_SCORED"
    for k, v in BOUNDARY.items():
        assert r[k] is v


def test_audit_clean():
    r = ssl.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []
