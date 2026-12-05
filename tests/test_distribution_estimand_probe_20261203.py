"""distribution_estimand_probe 只读探针回归测试（2026-12-03 Safari 第三十三轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import distribution_estimand_probe as dep


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = dep.selfcheck()
    assert r["flag"] == "DEP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = dep.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "estimands_conflated", "estimands_separated",
                "aggregate_only", "stratified_reported", "no_consistency_screen",
                "consistency_screened", "shift_omitted", "shift_term_included",
                "variance_ignored", "variance_accounted", "metric_gaming_unnamed",
                "adaptation_mechanism_named", "behavior_unmeasured", "behavior_measured"):
        assert key in dep._A
        code, msg = dep._A[key]
        assert code.startswith("DEP.")
        assert msg


def test_every_check_gap_and_clean():
    gap_cases = [
        (dep.check_estimands_separated, (True, True), "DEP.ESTIMANDS_CONFLATED"),
        (dep.check_aggregate_vs_stratified, (True, False), "DEP.AGGREGATE_ONLY"),
        (dep.check_consistency_screen, (True, False), "DEP.NO_CONSISTENCY_SCREEN"),
        (dep.check_shift_term, (True, False), "DEP.SHIFT_OMITTED"),
        (dep.check_loop_variance, (True, True), "DEP.VARIANCE_IGNORED"),
        (dep.check_adaptation_mechanism, (True, "no"), "DEP.METRIC_GAMING_UNNAMED"),
        (dep.check_behavior_measured, (True, False), "DEP.BEHAVIOR_UNMEASURED"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).dep_code == expect
    clean_cases = [
        (dep.check_estimands_separated, (True, False), "DEP.ESTIMANDS_SEPARATED"),
        (dep.check_aggregate_vs_stratified, (True, True), "DEP.STRATIFIED_REPORTED"),
        (dep.check_consistency_screen, (True, True), "DEP.CONSISTENCY_SCREENED"),
        (dep.check_shift_term, (True, True), "DEP.SHIFT_TERM_INCLUDED"),
        (dep.check_loop_variance, (True, False), "DEP.VARIANCE_ACCOUNTED"),
        (dep.check_adaptation_mechanism, (True, "yes"), "DEP.ADAPTATION_MECHANISM_NAMED"),
        (dep.check_behavior_measured, (True, True), "DEP.BEHAVIOR_MEASURED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).dep_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert dep.check_estimands_separated("s", bad, True).dep_code == "DEP.INVALID_INPUT"
    assert dep.check_shift_term("s", True, bad).dep_code == "DEP.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert dep.check_adaptation_mechanism("s", True, bad).dep_code == "DEP.INVALID_INPUT"


def test_as_dict_boundary():
    d = dep.check_estimands_separated("s", True, True).as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["dep_code"] == "DEP.ESTIMANDS_CONFLATED"


def test_audit_clean_and_gap():
    clean = dep.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "DEP_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = dep.audit("gap", offline_eval_used=True, claimed_as_deployment=True)
    assert gap["ok"] is False and "D1_estimand" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = dep.audit("bad", adaptation_mechanism_named="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["D6_mechanism"]["dep_code"] == "DEP.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "distribution_estimand_probe.py").read_text()
    for tok in ("ghp_", "DS_TOKEN", "OR_TOKEN", "sk-"):
        assert tok not in src
    code = re.sub(r'""".*?"""', "", src, flags=re.S)
    assert "_LAZY" not in code
    assert "import runner" not in code
