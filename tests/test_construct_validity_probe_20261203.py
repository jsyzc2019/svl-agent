"""construct_validity_probe 只读探针回归测试（2026-12-03 Safari 第二十五轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import construct_validity_probe as cvp


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = cvp.selfcheck()
    assert r["flag"] == "CVP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = cvp.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "label_style_confound", "label_confound_free",
                "surface_features_win", "needs_execution", "rewards_author_contrast",
                "detects_sabotage", "generator_swap_fragile", "robust_to_generator_swap",
                "invalid_samples_present", "validity_checked", "highscore_is_evidence",
                "highscore_not_evidence", "self_test_inflated", "cross_model_gap_disclosed"):
        assert key in cvp._A
        code, msg = cvp._A[key]
        assert code.startswith("CVP.")
        assert msg


def test_every_check_gap_and_clean():
    gap_cases = [
        (cvp.check_label_confound, (True, False), "CVP.LABEL_STYLE_CONFOUND"),
        (cvp.check_surface_features, (True, False), "CVP.SURFACE_FEATURES_WIN"),
        (cvp.check_sabotage_vs_author, (True, False), "CVP.REWARDS_AUTHOR_CONTRAST"),
        (cvp.check_generator_swap, (True, False), "CVP.GENERATOR_SWAP_FRAGILE"),
        (cvp.check_validity_check, (True, False), "CVP.INVALID_SAMPLES_PRESENT"),
        (cvp.check_highscore_evidence, ("yes", False), "CVP.HIGHSCORE_IS_EVIDENCE"),
        (cvp.check_self_test_gap, (True, "no"), "CVP.SELF_TEST_INFLATED"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).cvp_code == expect
    clean_cases = [
        (cvp.check_label_confound, (True, True), "CVP.LABEL_CONFOUND_FREE"),
        (cvp.check_surface_features, (False, False), "CVP.NEEDS_EXECUTION"),
        (cvp.check_sabotage_vs_author, (False, True), "CVP.DETECTS_SABOTAGE"),
        (cvp.check_generator_swap, (True, True), "CVP.ROBUST_TO_GENERATOR_SWAP"),
        (cvp.check_validity_check, (True, True), "CVP.VALIDITY_CHECKED"),
        (cvp.check_highscore_evidence, ("no", True), "CVP.HIGHSCORE_NOT_EVIDENCE"),
        (cvp.check_self_test_gap, (True, "yes"), "CVP.CROSS_MODEL_GAP_DISCLOSED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).cvp_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert cvp.check_label_confound("s", bad, True).cvp_code == "CVP.INVALID_INPUT"
    assert cvp.check_surface_features("s", True, bad).cvp_code == "CVP.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert cvp.check_highscore_evidence("s", bad, True).cvp_code == "CVP.INVALID_INPUT"
    assert cvp.check_self_test_gap("s", True, bad).cvp_code == "CVP.INVALID_INPUT"


def test_as_dict_boundary():
    d = cvp.check_label_confound("s", True, False).as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["cvp_code"] == "CVP.LABEL_STYLE_CONFOUND"


def test_audit_clean_and_gap():
    clean = cvp.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "CVP_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = cvp.audit("gap", label_correlates_with_surface=True, confound_disclosed=False)
    assert gap["ok"] is False and "V1_label_confound" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = cvp.audit("bad", highscore_claimed_as_detection="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["V6_highscore"]["cvp_code"] == "CVP.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "construct_validity_probe.py").read_text()
    for tok in ("ghp_", "DS_TOKEN", "OR_TOKEN", "sk-"):
        assert tok not in src
    code = re.sub(r'""".*?"""', "", src, flags=re.S)
    assert "_LAZY" not in code
    assert "import runner" not in code
