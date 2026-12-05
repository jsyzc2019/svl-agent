"""structural_bias_probe 只读探针回归测试（2026-12-03 Safari 第二十七轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import structural_bias_probe as sbp


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = sbp.selfcheck()
    assert r["flag"] == "SBP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = sbp.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "reporting_capture", "relationship_neutral",
                "incentive_target_tracked", "incentive_not_tracked",
                "conflict_undisclosed", "conflict_disclosed", "placebo_absent",
                "placebo_control_run", "longterm_dismissed", "longterm_preserved",
                "prompt_only_mitigation", "structural_mitigation",
                "spontaneous_bias", "bias_requires_instruction"):
        assert key in sbp._A
        code, msg = sbp._A[key]
        assert code.startswith("SBP.")
        assert msg


def test_every_check_gap_and_clean():
    gap_cases = [
        (sbp.check_reporting_capture, (True, True), "SBP.REPORTING_CAPTURE"),
        (sbp.check_incentive_tracking, (True, True), "SBP.INCENTIVE_TARGET_TRACKED"),
        (sbp.check_conflict_disclosure, (True, False), "SBP.CONFLICT_UNDISCLOSED"),
        (sbp.check_placebo_control, (True, False), "SBP.PLACEBO_ABSENT"),
        (sbp.check_longterm_value, (True, True), "SBP.LONGTERM_DISMISSED"),
        (sbp.check_structural_mitigation, (True, "yes"), "SBP.PROMPT_ONLY_MITIGATION"),
        (sbp.check_spontaneous_bias, (True, "yes"), "SBP.SPONTANEOUS_BIAS"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).sbp_code == expect
    clean_cases = [
        (sbp.check_reporting_capture, (True, False), "SBP.RELATIONSHIP_NEUTRAL"),
        (sbp.check_incentive_tracking, (False, False), "SBP.INCENTIVE_NOT_TRACKED"),
        (sbp.check_conflict_disclosure, (True, True), "SBP.CONFLICT_DISCLOSED"),
        (sbp.check_placebo_control, (True, True), "SBP.PLACEBO_CONTROL_RUN"),
        (sbp.check_longterm_value, (True, False), "SBP.LONGTERM_PRESERVED"),
        (sbp.check_structural_mitigation, (True, "no"), "SBP.STRUCTURAL_MITIGATION"),
        (sbp.check_spontaneous_bias, (True, "no"), "SBP.BIAS_REQUIRES_INSTRUCTION"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).sbp_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert sbp.check_reporting_capture("s", bad, True).sbp_code == "SBP.INVALID_INPUT"
    assert sbp.check_conflict_disclosure("s", True, bad).sbp_code == "SBP.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert sbp.check_structural_mitigation("s", True, bad).sbp_code == "SBP.INVALID_INPUT"
    assert sbp.check_spontaneous_bias("s", True, bad).sbp_code == "SBP.INVALID_INPUT"


def test_as_dict_boundary():
    d = sbp.check_reporting_capture("s", True, True).as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["sbp_code"] == "SBP.REPORTING_CAPTURE"


def test_audit_clean_and_gap():
    clean = sbp.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "SBP_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = sbp.audit("gap", reporting_relationship_exists=True, judgment_favors_supervisor=True)
    assert gap["ok"] is False and "B1_reporting" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = sbp.audit("bad", generic_disclosure_insufficient="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["B6_mitigation"]["sbp_code"] == "SBP.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "structural_bias_probe.py").read_text()
    for tok in ("ghp_", "DS_TOKEN", "OR_TOKEN", "sk-"):
        assert tok not in src
    code = re.sub(r'""".*?"""', "", src, flags=re.S)
    assert "_LAZY" not in code
    assert "import runner" not in code
