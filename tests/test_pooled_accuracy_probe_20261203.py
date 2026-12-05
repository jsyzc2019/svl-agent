"""pooled_accuracy_probe 只读探针回归测试（2026-12-03 Safari 第五十三轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import pooled_accuracy_probe as pac


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = pac.selfcheck()
    assert r["flag"] == "PAC_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = pac.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "pooled_only", "subset_reported", "no_rewrite_test",
                "controlled_rewrite_tested", "action_changed", "action_held_constant",
                "trace_only_defense", "trace_external_used", "probe_reads_as_knowing",
                "probe_edge_controlled", "no_self_calibration", "self_calibrated",
                "single_pooled_estimand", "stratified_estimand"):
        assert key in pac._A
        assert pac._A[key][0].startswith("PAC.")
        assert pac._A[key][1]


def test_every_check_gap_and_clean():
    gap_cases = [
        (pac.check_subset_reporting, (True, False), "PAC.POOLED_ONLY"),
        (pac.check_controlled_rewrite, (True, "no"), "PAC.NO_REWRITE_TEST"),
        (pac.check_action_constant, (True, False), "PAC.ACTION_CHANGED"),
        (pac.check_trace_external, (True, False), "PAC.TRACE_ONLY_DEFENSE"),
        (pac.check_probe_edge, (True, False), "PAC.PROBE_READS_AS_KNOWING"),
        (pac.check_self_calibration, (True, False), "PAC.NO_SELF_CALIBRATION"),
        (pac.check_stratified_estimand, (True, False), "PAC.SINGLE_POOLED_ESTIMAND"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).pac_code == expect
    clean_cases = [
        (pac.check_subset_reporting, (True, True), "PAC.SUBSET_REPORTED"),
        (pac.check_controlled_rewrite, (True, "yes"), "PAC.CONTROLLED_REWRITE_TESTED"),
        (pac.check_action_constant, (True, True), "PAC.ACTION_HELD_CONSTANT"),
        (pac.check_trace_external, (True, True), "PAC.TRACE_EXTERNAL_USED"),
        (pac.check_probe_edge, (True, True), "PAC.PROBE_EDGE_CONTROLLED"),
        (pac.check_self_calibration, (True, True), "PAC.SELF_CALIBRATED"),
        (pac.check_stratified_estimand, (True, True), "PAC.STRATIFIED_ESTIMAND"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).pac_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert pac.check_subset_reporting("s", bad, True).pac_code == "PAC.INVALID_INPUT"
    assert pac.check_probe_edge("s", True, bad).pac_code == "PAC.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert pac.check_controlled_rewrite("s", True, bad).pac_code == "PAC.INVALID_INPUT"


def test_as_dict_boundary():
    d = pac.check_subset_reporting("s", True, True).as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["pac_code"] == "PAC.SUBSET_REPORTED"


def test_audit_clean_and_gap():
    clean = pac.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "PAC_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = pac.audit("gap", reports_pooled_accuracy=True, subsets_reported_separately=False)
    assert gap["ok"] is False and "A1_subset_reporting" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = pac.audit("bad", controlled_rewrite_tested="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["A2_controlled_rewrite"]["pac_code"] == "PAC.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "pooled_accuracy_probe.py").read_text()
    for tok in ("ghp_", "DS_TOKEN", "OR_TOKEN", "sk-"):
        assert tok not in src
    code = re.sub(r'""".*?"""', "", src, flags=re.S)
    assert "_LAZY" not in code
    assert "import runner" not in code
