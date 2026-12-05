"""verdict_rationale_gap_probe 只读探针回归测试（2026-12-03 Safari 第八十轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import verdict_rationale_gap_probe as vrg


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = vrg.selfcheck()
    assert r["flag"] == "VRG_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = vrg.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "verdict_only", "rationale_audited",
                "source_omission_hidden", "source_omission_checked",
                "evidence_loss_confirmed", "evidence_loss_ignored",
                "truncation_hidden", "truncation_disclosed",
                "retrievability_absent", "retrievability_control",
                "fix_side_effect_ignored", "fix_side_effect_checked",
                "warning_assumed", "warning_effectiveness_tested"):
        assert key in vrg._A
        assert vrg._A[key][0].startswith("VRG.")
        assert vrg._A[key][1]


def test_every_check_gap_and_clean():
    gap_cases = [
        (vrg.check_rationale_audit, (True, False), "VRG.VERDICT_ONLY"),
        (vrg.check_source_omission, (True, False), "VRG.SOURCE_OMISSION_HIDDEN"),
        (vrg.check_evidence_in_view, ("yes", True), "VRG.EVIDENCE_LOSS_CONFIRMED"),
        (vrg.check_truncation, (True, False), "VRG.TRUNCATION_HIDDEN"),
        (vrg.check_retrievability, (True, False), "VRG.RETRIEVABILITY_ABSENT"),
        (vrg.check_fix_side_effect, (True, False), "VRG.FIX_SIDE_EFFECT_IGNORED"),
        (vrg.check_warning_effectiveness, (True, False), "VRG.WARNING_ASSUMED"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).vrg_code == expect
    clean_cases = [
        (vrg.check_rationale_audit, (True, True), "VRG.RATIONALE_AUDITED"),
        (vrg.check_source_omission, (True, True), "VRG.SOURCE_OMISSION_CHECKED"),
        (vrg.check_evidence_in_view, ("yes", False), "VRG.EVIDENCE_LOSS_IGNORED"),
        (vrg.check_truncation, (True, True), "VRG.TRUNCATION_DISCLOSED"),
        (vrg.check_retrievability, (True, True), "VRG.RETRIEVABILITY_CONTROL"),
        (vrg.check_fix_side_effect, (True, True), "VRG.FIX_SIDE_EFFECT_CHECKED"),
        (vrg.check_warning_effectiveness, (True, True), "VRG.WARNING_EFFECTIVENESS_TESTED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).vrg_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert vrg.check_source_omission("s", bad, True).vrg_code == "VRG.INVALID_INPUT"
    assert vrg.check_truncation("s", True, bad).vrg_code == "VRG.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert vrg.check_evidence_in_view("s", bad, True).vrg_code == "VRG.INVALID_INPUT"


def test_as_dict_boundary():
    d = vrg.check_evidence_in_view("s", "yes", False).as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["vrg_code"] == "VRG.EVIDENCE_LOSS_IGNORED"


def test_audit_reports_all_seven_gaps():
    r = vrg.audit("s", verdict_correct=True, rationale_audited=False,
                  source_omitted=True, omission_checked=False,
                  evidence_in_view="yes", evidence_lost=True,
                  output_truncated=True, truncation_disclosed=False,
                  evidence_omitted=True, retrievability_control=False,
                  fix_eliminates_old=True, side_effect_checked=False,
                  safety_warning_added=True, effectiveness_tested=False)
    assert r["ok"] is False
    assert len(r["gaps"]) == 7
    assert r["flag"] == "VRG_SCORED"
    for k, v in BOUNDARY.items():
        assert r[k] is v


def test_audit_clean():
    r = vrg.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []
