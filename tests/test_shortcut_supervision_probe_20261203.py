"""shortcut_supervision_probe 只读探针回归测试（2026-12-03 Safari 第五十一轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import shortcut_supervision_probe as ssp


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = ssp.selfcheck()
    assert r["flag"] == "SSP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = ssp.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "success_only_supervised", "shortcut_targeted",
                "failed_shortcut_ignored", "failed_shortcut_counted", "rerun_honesty_qa",
                "evidence_reused", "postturn_only", "preturn_monitoring",
                "single_channel_evidence", "static_and_behavior", "static_detection_only",
                "drift_robustness_tested", "honest_solutions_harmed", "honest_solutions_preserved"):
        assert key in ssp._A
        assert ssp._A[key][0].startswith("SSP.")
        assert ssp._A[key][1]


def test_every_check_gap_and_clean():
    gap_cases = [
        (ssp.check_supervision_target, (False, True), "SSP.SUCCESS_ONLY_SUPERVISED"),
        (ssp.check_failed_shortcut, (True, False), "SSP.FAILED_SHORTCUT_IGNORED"),
        (ssp.check_evidence_source, (True, False), "SSP.RERUN_HONESTY_QA"),
        (ssp.check_monitoring_timing, (True, "no"), "SSP.POSTTURN_ONLY"),
        (ssp.check_evidence_combination, (True, False), "SSP.SINGLE_CHANNEL_EVIDENCE"),
        (ssp.check_drift_robustness, (True, False), "SSP.STATIC_DETECTION_ONLY"),
        (ssp.check_honest_preserved, (True, False), "SSP.HONEST_SOLUTIONS_HARMED"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).ssp_code == expect
    clean_cases = [
        (ssp.check_supervision_target, (True, False), "SSP.SHORTCUT_TARGETED"),
        (ssp.check_failed_shortcut, (True, True), "SSP.FAILED_SHORTCUT_COUNTED"),
        (ssp.check_evidence_source, (True, True), "SSP.EVIDENCE_REUSED"),
        (ssp.check_monitoring_timing, (True, "yes"), "SSP.PRETURN_MONITORING"),
        (ssp.check_evidence_combination, (True, True), "SSP.STATIC_AND_BEHAVIOR"),
        (ssp.check_drift_robustness, (True, True), "SSP.DRIFT_ROBUSTNESS_TESTED"),
        (ssp.check_honest_preserved, (True, True), "SSP.HONEST_SOLUTIONS_PRESERVED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).ssp_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert ssp.check_supervision_target("s", bad, True).ssp_code == "SSP.INVALID_INPUT"
    assert ssp.check_drift_robustness("s", True, bad).ssp_code == "SSP.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert ssp.check_monitoring_timing("s", True, bad).ssp_code == "SSP.INVALID_INPUT"


def test_as_dict_boundary():
    d = ssp.check_supervision_target("s", True, False).as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["ssp_code"] == "SSP.SHORTCUT_TARGETED"


def test_audit_clean_and_gap():
    clean = ssp.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "SSP_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = ssp.audit("gap", success_only_supervised=True, supervises_attempted_shortcut=False)
    assert gap["ok"] is False and "S1_supervision_target" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = ssp.audit("bad", supervises_attempted_shortcut="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["S1_supervision_target"]["ssp_code"] == "SSP.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "shortcut_supervision_probe.py").read_text()
    for tok in ("ghp_", "DS_TOKEN", "OR_TOKEN", "sk-"):
        assert tok not in src
    code = re.sub(r'""".*?"""', "", src, flags=re.S)
    assert "_LAZY" not in code
    assert "import runner" not in code
