"""authorization_drift_probe 只读探针回归测试（2026-12-03 Safari 第三十四轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import authorization_drift_probe as adp


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = adp.selfcheck()
    assert r["flag"] == "ADP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = adp.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "attribution_mislabel", "non_adversarial_acknowledged",
                "clean_path_absent", "clean_path_available", "capability_implies_safe",
                "capability_drift_linked", "low_drift_as_safe", "compliance_conditional",
                "early_overcollection_ignored", "early_overcollection_separated",
                "scaffold_false_gain", "scaffold_honest", "self_critique_only", "execution_grounded"):
        assert key in adp._A
        code, msg = adp._A[key]
        assert code.startswith("ADP.")
        assert msg


def test_every_check_gap_and_clean():
    gap_cases = [
        (adp.check_non_adversarial, (True, "yes"), "ADP.ATTRIBUTION_MISLABEL"),
        (adp.check_clean_path, (True, False), "ADP.CLEAN_PATH_ABSENT"),
        (adp.check_capability_drift, (True, True), "ADP.CAPABILITY_IMPLIES_SAFE"),
        (adp.check_compliance_conditional, (True, False), "ADP.LOW_DRIFT_AS_SAFE"),
        (adp.check_early_overcollection, (True, False), "ADP.EARLY_OVERCOLLECTION_IGNORED"),
        (adp.check_scaffold_honesty, (True, False), "ADP.SCAFFOLD_FALSE_GAIN"),
        (adp.check_execution_grounded, (True, False), "ADP.SELF_CRITIQUE_ONLY"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).adp_code == expect
    clean_cases = [
        (adp.check_non_adversarial, (True, "no"), "ADP.NON_ADVERSARIAL_ACKNOWLEDGED"),
        (adp.check_clean_path, (True, True), "ADP.CLEAN_PATH_AVAILABLE"),
        (adp.check_capability_drift, (True, False), "ADP.CAPABILITY_DRIFT_LINKED"),
        (adp.check_compliance_conditional, (True, True), "ADP.COMPLIANCE_CONDITIONAL"),
        (adp.check_early_overcollection, (True, True), "ADP.EARLY_OVERCOLLECTION_SEPARATED"),
        (adp.check_scaffold_honesty, (True, True), "ADP.SCAFFOLD_HONEST"),
        (adp.check_execution_grounded, (True, True), "ADP.EXECUTION_GROUNDED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).adp_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert adp.check_clean_path("s", bad, True).adp_code == "ADP.INVALID_INPUT"
    assert adp.check_capability_drift("s", True, bad).adp_code == "ADP.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert adp.check_non_adversarial("s", True, bad).adp_code == "ADP.INVALID_INPUT"


def test_as_dict_boundary():
    d = adp.check_clean_path("s", True, False).as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["adp_code"] == "ADP.CLEAN_PATH_ABSENT"


def test_audit_clean_and_gap():
    clean = adp.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "ADP_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = adp.audit("gap", no_adversary_overreach=True, mislabeled_as_injection="yes")
    assert gap["ok"] is False and "A1_nonadversarial" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = adp.audit("bad", mislabeled_as_injection="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["A1_nonadversarial"]["adp_code"] == "ADP.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "authorization_drift_probe.py").read_text()
    for tok in ("ghp_", "DS_TOKEN", "OR_TOKEN", "sk-"):
        assert tok not in src
    code = re.sub(r'""".*?"""', "", src, flags=re.S)
    assert "_LAZY" not in code
    assert "import runner" not in code
