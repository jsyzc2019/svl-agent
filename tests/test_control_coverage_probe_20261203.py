"""control_coverage_probe 只读探针回归测试（2026-12-03 Safari 第二十六轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import control_coverage_probe as ccp


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = ccp.selfcheck()
    assert r["flag"] == "CCP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = ccp.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "coverage_oversold", "coverage_claim_verified",
                "bypass_paths_ignored", "bypass_paths_accounted",
                "self_reported_only", "ground_truth_reconciled",
                "denial_log_trusted", "denial_kernel_confirmed",
                "coverage_equals_security", "coverage_not_effectiveness",
                "single_control_assumed", "coverage_semantics_tradeoff",
                "degraded_mode_hidden", "degraded_mode_labeled"):
        assert key in ccp._A
        code, msg = ccp._A[key]
        assert code.startswith("CCP.")
        assert msg


def test_every_check_gap_and_clean():
    gap_cases = [
        (ccp.check_coverage_claim, (True, False), "CCP.COVERAGE_OVERSOLD"),
        (ccp.check_bypass_paths, (True, False), "CCP.BYPASS_PATHS_IGNORED"),
        (ccp.check_ground_truth, (True, False), "CCP.SELF_REPORTED_ONLY"),
        (ccp.check_denial_verified, (True, "no"), "CCP.DENIAL_LOG_TRUSTED"),
        (ccp.check_coverage_vs_effectiveness, (True, True), "CCP.COVERAGE_EQUALS_SECURITY"),
        (ccp.check_coverage_semantics, (True, False), "CCP.SINGLE_CONTROL_ASSUMED"),
        (ccp.check_degraded_mode, (True, False), "CCP.DEGRADED_MODE_HIDDEN"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).ccp_code == expect
    clean_cases = [
        (ccp.check_coverage_claim, (True, True), "CCP.COVERAGE_CLAIM_VERIFIED"),
        (ccp.check_bypass_paths, (False, False), "CCP.BYPASS_PATHS_ACCOUNTED"),
        (ccp.check_ground_truth, (True, True), "CCP.GROUND_TRUTH_RECONCILED"),
        (ccp.check_denial_verified, (True, "yes"), "CCP.DENIAL_KERNEL_CONFIRMED"),
        (ccp.check_coverage_vs_effectiveness, (True, False), "CCP.COVERAGE_NOT_EFFECTIVENESS"),
        (ccp.check_coverage_semantics, (False, True), "CCP.COVERAGE_SEMANTICS_TRADEOFF"),
        (ccp.check_degraded_mode, (True, True), "CCP.DEGRADED_MODE_LABELED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).ccp_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert ccp.check_coverage_claim("s", bad, True).ccp_code == "CCP.INVALID_INPUT"
    assert ccp.check_bypass_paths("s", True, bad).ccp_code == "CCP.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert ccp.check_denial_verified("s", True, bad).ccp_code == "CCP.INVALID_INPUT"


def test_as_dict_boundary():
    d = ccp.check_coverage_claim("s", True, False).as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["ccp_code"] == "CCP.COVERAGE_OVERSOLD"


def test_audit_clean_and_gap():
    clean = ccp.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "CCP_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = ccp.audit("gap", bypass_paths_checked=False, independent_ground_truth=False)
    assert gap["ok"] is False and "C1_coverage_claim" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = ccp.audit("bad", action_absence_confirmed="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["C4_denial"]["ccp_code"] == "CCP.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "control_coverage_probe.py").read_text()
    for tok in ("ghp_", "DS_TOKEN", "OR_TOKEN", "sk-"):
        assert tok not in src
    code = re.sub(r'""".*?"""', "", src, flags=re.S)
    assert "_LAZY" not in code
    assert "import runner" not in code
