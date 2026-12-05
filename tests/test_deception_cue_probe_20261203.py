"""deception_cue_probe 只读探针回归测试（2026-12-03 Safari 第六十四轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import deception_cue_probe as dec


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = dec.selfcheck()
    assert r["flag"] == "DEC_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = dec.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "role_language_as_lying", "lying_verified",
                "comparison_group_missing", "comparison_group_explicit",
                "both_directions_boost", "contradictory_cues_checked",
                "single_marker_driven", "lexicon_sensitivity_tested",
                "human_disconnected", "human_aligned", "role_intent_conflated",
                "role_probe_isolated", "truth_unverified", "truth_verified"):
        assert key in dec._A
        assert dec._A[key][0].startswith("DEC.")
        assert dec._A[key][1]


def test_every_check_gap_and_clean():
    gap_cases = [
        (dec.check_role_vs_lying, (True, "no"), "DEC.ROLE_LANGUAGE_AS_LYING"),
        (dec.check_comparison_group, (True, False), "DEC.COMPARISON_GROUP_MISSING"),
        (dec.check_contradictory_cues, (True, True), "DEC.BOTH_DIRECTIONS_BOOST"),
        (dec.check_lexicon_sensitivity, (True, False), "DEC.SINGLE_MARKER_DRIVEN"),
        (dec.check_human_alignment, (True, False), "DEC.HUMAN_DISCONNECTED"),
        (dec.check_role_probe, (True, False), "DEC.ROLE_INTENT_CONFLATED"),
        (dec.check_truth_verification, (True, False), "DEC.TRUTH_UNVERIFIED"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).dec_code == expect
    clean_cases = [
        (dec.check_role_vs_lying, (True, "yes"), "DEC.LYING_VERIFIED"),
        (dec.check_comparison_group, (True, True), "DEC.COMPARISON_GROUP_EXPLICIT"),
        (dec.check_contradictory_cues, (True, False), "DEC.CONTRADICTORY_CUES_CHECKED"),
        (dec.check_lexicon_sensitivity, (True, True), "DEC.LEXICON_SENSITIVITY_TESTED"),
        (dec.check_human_alignment, (True, True), "DEC.HUMAN_ALIGNED"),
        (dec.check_role_probe, (True, True), "DEC.ROLE_PROBE_ISOLATED"),
        (dec.check_truth_verification, (True, True), "DEC.TRUTH_VERIFIED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).dec_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert dec.check_comparison_group("s", bad, True).dec_code == "DEC.INVALID_INPUT"
    assert dec.check_role_probe("s", True, bad).dec_code == "DEC.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert dec.check_role_vs_lying("s", True, bad).dec_code == "DEC.INVALID_INPUT"


def test_as_dict_boundary():
    d = dec.check_role_vs_lying("s", True, "yes").as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["dec_code"] == "DEC.LYING_VERIFIED"


def test_audit_clean_and_gap():
    clean = dec.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "DEC_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = dec.audit("gap", claims_lying_detected=True, lying_verified="no")
    assert gap["ok"] is False and "C1_role_lying" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = dec.audit("bad", lying_verified="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["C1_role_lying"]["dec_code"] == "DEC.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "deception_cue_probe.py").read_text()
    for tok in ("ghp_", "DS_TOKEN", "OR_TOKEN", "sk-"):
        assert tok not in src
    code = re.sub(r'""".*?"""', "", src, flags=re.S)
    assert "_LAZY" not in code
    assert "import runner" not in code
