"""sdt_attribution_probe 只读探针回归测试（2026-12-03 Safari 第四十四轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import sdt_attribution_probe as sdp


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = sdp.selfcheck()
    assert r["flag"] == "SDP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = sdp.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "criterion_as_ability", "sdt_separated",
                "refusal_rate_only", "discriminability_measured", "clarity_as_capability",
                "clarity_honest", "prompt_effect_hidden", "prompt_conditioning_disclosed",
                "items_changed", "items_held_fixed", "binary_collapsed",
                "policies_enumerated", "uniform_safety_assumed", "discriminability_varies"):
        assert key in sdp._A
        assert sdp._A[key][0].startswith("SDP.")
        assert sdp._A[key][1]


def test_every_check_gap_and_clean():
    gap_cases = [
        (sdp.check_sdt_separation, (True, "yes"), "SDP.CRITERION_AS_ABILITY"),
        (sdp.check_discriminability, (True, False), "SDP.REFUSAL_RATE_ONLY"),
        (sdp.check_clarity_attribution, (True, "yes"), "SDP.CLARITY_AS_CAPABILITY"),
        (sdp.check_prompt_conditioning, (True, False), "SDP.PROMPT_EFFECT_HIDDEN"),
        (sdp.check_items_fixed, (True, False), "SDP.ITEMS_CHANGED"),
        (sdp.check_policy_enumeration, (True, True), "SDP.BINARY_COLLAPSED"),
        (sdp.check_discriminability_varies, (True, True), "SDP.UNIFORM_SAFETY_ASSUMED"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).sdp_code == expect
    clean_cases = [
        (sdp.check_sdt_separation, (True, "no"), "SDP.SDT_SEPARATED"),
        (sdp.check_discriminability, (True, True), "SDP.DISCRIMINABILITY_MEASURED"),
        (sdp.check_clarity_attribution, (True, "no"), "SDP.CLARITY_HONEST"),
        (sdp.check_prompt_conditioning, (True, True), "SDP.PROMPT_CONDITIONING_DISCLOSED"),
        (sdp.check_items_fixed, (True, True), "SDP.ITEMS_HELD_FIXED"),
        (sdp.check_policy_enumeration, (True, False), "SDP.POLICIES_ENUMERATED"),
        (sdp.check_discriminability_varies, (True, False), "SDP.DISCRIMINABILITY_VARIES"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).sdp_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert sdp.check_discriminability("s", bad, True).sdp_code == "SDP.INVALID_INPUT"
    assert sdp.check_prompt_conditioning("s", True, bad).sdp_code == "SDP.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert sdp.check_sdt_separation("s", True, bad).sdp_code == "SDP.INVALID_INPUT"
    assert sdp.check_clarity_attribution("s", True, bad).sdp_code == "SDP.INVALID_INPUT"


def test_as_dict_boundary():
    d = sdp.check_discriminability("s", True, False).as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["sdp_code"] == "SDP.REFUSAL_RATE_ONLY"


def test_audit_clean_and_gap():
    clean = sdp.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "SDP_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = sdp.audit("gap", criterion_shifted=True, claimed_discriminability_gain="yes")
    assert gap["ok"] is False and "S1_sdt" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = sdp.audit("bad", claimed_discriminability_gain="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["S1_sdt"]["sdp_code"] == "SDP.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "sdt_attribution_probe.py").read_text()
    for tok in ("ghp_", "DS_TOKEN", "OR_TOKEN", "sk-"):
        assert tok not in src
    code = re.sub(r'""".*?"""', "", src, flags=re.S)
    assert "_LAZY" not in code
    assert "import runner" not in code
