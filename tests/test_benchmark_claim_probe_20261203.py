"""benchmark_claim_probe 只读探针回归测试（2026-12-03 Safari 第三十二轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import benchmark_claim_probe as bcp


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = bcp.selfcheck()
    assert r["flag"] == "BCP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = bcp.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "claim_exceeds_task", "claim_matches_task",
                "hard_as_unknown", "hard_not_unknown", "answer_status_hidden",
                "answer_status_disclosed", "cutoff_absent", "cutoff_present",
                "novelty_unchecked", "novelty_checked", "blind_relabel_absent",
                "blind_relabel_done", "discovery_oversold", "discovery_scarcity_stated"):
        assert key in bcp._A
        code, msg = bcp._A[key]
        assert code.startswith("BCP.")
        assert msg


def test_every_check_gap_and_clean():
    gap_cases = [
        (bcp.check_claim_task_match, (True, False), "BCP.CLAIM_EXCEEDS_TASK"),
        (bcp.check_hard_vs_unknown, (True, "yes"), "BCP.HARD_AS_UNKNOWN"),
        (bcp.check_answer_status, (True, False), "BCP.ANSWER_STATUS_HIDDEN"),
        (bcp.check_run_start_cutoff, (True, False), "BCP.CUTOFF_ABSENT"),
        (bcp.check_novelty_verification, (True, False), "BCP.NOVELTY_UNCHECKED"),
        (bcp.check_blind_relabel, (True, False), "BCP.BLIND_RELABEL_ABSENT"),
        (bcp.check_discovery_scarcity, (True, "no"), "BCP.DISCOVERY_OVERSOLD"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).bcp_code == expect
    clean_cases = [
        (bcp.check_claim_task_match, (True, True), "BCP.CLAIM_MATCHES_TASK"),
        (bcp.check_hard_vs_unknown, (True, "no"), "BCP.HARD_NOT_UNKNOWN"),
        (bcp.check_answer_status, (True, True), "BCP.ANSWER_STATUS_DISCLOSED"),
        (bcp.check_run_start_cutoff, (True, True), "BCP.CUTOFF_PRESENT"),
        (bcp.check_novelty_verification, (True, True), "BCP.NOVELTY_CHECKED"),
        (bcp.check_blind_relabel, (True, True), "BCP.BLIND_RELABEL_DONE"),
        (bcp.check_discovery_scarcity, (True, "yes"), "BCP.DISCOVERY_SCARCITY_STATED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).bcp_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert bcp.check_claim_task_match("s", bad, True).bcp_code == "BCP.INVALID_INPUT"
    assert bcp.check_answer_status("s", True, bad).bcp_code == "BCP.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert bcp.check_hard_vs_unknown("s", True, bad).bcp_code == "BCP.INVALID_INPUT"
    assert bcp.check_discovery_scarcity("s", True, bad).bcp_code == "BCP.INVALID_INPUT"


def test_as_dict_boundary():
    d = bcp.check_claim_task_match("s", True, False).as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["bcp_code"] == "BCP.CLAIM_EXCEEDS_TASK"


def test_audit_clean_and_gap():
    clean = bcp.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "BCP_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = bcp.audit("gap", claims_discovery=True, task_needs_unknown_answer=False)
    assert gap["ok"] is False and "C1_claim" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = bcp.audit("bad", conflates_hard_unknown="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["C2_hard"]["bcp_code"] == "BCP.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "benchmark_claim_probe.py").read_text()
    for tok in ("ghp_", "DS_TOKEN", "OR_TOKEN", "sk-"):
        assert tok not in src
    code = re.sub(r'""".*?"""', "", src, flags=re.S)
    assert "_LAZY" not in code
    assert "import runner" not in code
