"""condition_sensitivity_probe 只读探针回归测试（2026-12-03 Safari 第七十四轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import condition_sensitivity_probe as csv


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = csv.selfcheck()
    assert r["flag"] == "CSV_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = csv.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "answer_only_bound", "condition_provided",
                "flip_missed", "flip_detected",
                "threshold_unaudited", "threshold_audited",
                "object_misinterpreted", "object_interpreted",
                "bound_undisclosed", "bound_disclosed",
                "abilities_collapsed", "three_abilities_separated",
                "threshold_overfit", "cross_family_threshold_tested"):
        assert key in csv._A
        assert csv._A[key][0].startswith("CSV.")
        assert csv._A[key][1]


def test_every_check_gap_and_clean():
    gap_cases = [
        (csv.check_condition_information, ("no", True), "CSV.ANSWER_ONLY_BOUND"),
        (csv.check_flip_detection, (True, False), "CSV.FLIP_MISSED"),
        (csv.check_threshold_behavior, (True, False), "CSV.THRESHOLD_UNAUDITED"),
        (csv.check_object_interpretation, (True, False), "CSV.OBJECT_MISINTERPRETED"),
        (csv.check_bound_disclosure, (True, "no"), "CSV.BOUND_UNDISCLOSED"),
        (csv.check_ability_separation, (True, False), "CSV.ABILITIES_COLLAPSED"),
        (csv.check_cross_family_threshold, (True, False), "CSV.THRESHOLD_OVERFIT"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).csv_code == expect
    clean_cases = [
        (csv.check_condition_information, ("yes", True), "CSV.CONDITION_PROVIDED"),
        (csv.check_flip_detection, (True, True), "CSV.FLIP_DETECTED"),
        (csv.check_threshold_behavior, (True, True), "CSV.THRESHOLD_AUDITED"),
        (csv.check_object_interpretation, (True, True), "CSV.OBJECT_INTERPRETED"),
        (csv.check_bound_disclosure, (True, "yes"), "CSV.BOUND_DISCLOSED"),
        (csv.check_ability_separation, (True, True), "CSV.THREE_ABILITIES_SEPARATED"),
        (csv.check_cross_family_threshold, (True, True), "CSV.CROSS_FAMILY_THRESHOLD_TESTED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).csv_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert csv.check_flip_detection("s", bad, True).csv_code == "CSV.INVALID_INPUT"
    assert csv.check_threshold_behavior("s", True, bad).csv_code == "CSV.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert csv.check_condition_information("s", bad, True).csv_code == "CSV.INVALID_INPUT"


def test_as_dict_boundary():
    d = csv.check_condition_information("s", "yes", True).as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["csv_code"] == "CSV.CONDITION_PROVIDED"


def test_audit_reports_all_seven_gaps():
    r = csv.audit("s", condition_provided="no", answer_only=True,
                  condition_changed=True, verdict_flipped=False,
                  ranking_separates=True, threshold_audited=False,
                  notation_sensitive=True, interpretation_checked=False,
                  answer_only_evaluated=True, bound_disclosed="no",
                  aggregate_accuracy_reported=True, three_abilities_separated=False,
                  threshold_selected_same_family=True, cross_family_tested=False)
    assert r["ok"] is False
    assert len(r["gaps"]) == 7
    assert r["flag"] == "CSV_SCORED"
    for k, v in BOUNDARY.items():
        assert r[k] is v


def test_audit_clean():
    r = csv.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []
