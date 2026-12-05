"""disclosure_safety_probe 只读探针回归测试（2026-12-03 Safari 第二十一轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import disclosure_safety_probe as dsp


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = dsp.selfcheck()
    assert r["flag"] == "DSP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = dsp.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "duality_ignored", "duality_acknowledged",
                "decision_disclosure_conflated", "decision_disclosure_separated",
                "detection_mechanism_revealed", "externally_checkable",
                "recovery_assertable", "recovery_grounded",
                "handwritten_rules_oversold", "learned_or_honest",
                "static_threat_model", "adaptive_reader_modeled",
                "residual_risk_hidden", "residual_risk_disclosed"):
        assert key in dsp._A
        code, msg = dsp._A[key]
        assert code.startswith("DSP.")
        assert msg


def test_every_check_gap_and_clean():
    gap_cases = [
        (dsp.check_duality, (True, False), "DSP.DUALITY_IGNORED"),
        (dsp.check_decision_disclosure_separation, (False, True), "DSP.DECISION_DISCLOSURE_CONFLATED"),
        (dsp.check_externally_checkable, (True, False), "DSP.DETECTION_MECHANISM_REVEALED"),
        (dsp.check_recovery_grounded, (True, False), "DSP.RECOVERY_ASSERTABLE"),
        (dsp.check_handwritten_rules, (True, False), "DSP.HANDWRITTEN_RULES_OVERSOLD"),
        (dsp.check_adaptive_reader, (True, "no"), "DSP.STATIC_THREAT_MODEL"),
        (dsp.check_residual_risk, (True, "yes"), "DSP.RESIDUAL_RISK_HIDDEN"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).dsp_code == expect
    clean_cases = [
        (dsp.check_duality, (True, True), "DSP.DUALITY_ACKNOWLEDGED"),
        (dsp.check_decision_disclosure_separation, (True, False), "DSP.DECISION_DISCLOSURE_SEPARATED"),
        (dsp.check_externally_checkable, (True, True), "DSP.EXTERNALLY_CHECKABLE"),
        (dsp.check_recovery_grounded, (True, True), "DSP.RECOVERY_GROUNDED"),
        (dsp.check_handwritten_rules, (True, True), "DSP.LEARNED_OR_HONEST"),
        (dsp.check_adaptive_reader, (True, "yes"), "DSP.ADAPTIVE_READER_MODELED"),
        (dsp.check_residual_risk, (True, "no"), "DSP.RESIDUAL_RISK_DISCLOSED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).dsp_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert dsp.check_duality("s", bad, True).dsp_code == "DSP.INVALID_INPUT"
    assert dsp.check_recovery_grounded("s", True, bad).dsp_code == "DSP.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert dsp.check_adaptive_reader("s", True, bad).dsp_code == "DSP.INVALID_INPUT"
    assert dsp.check_residual_risk("s", True, bad).dsp_code == "DSP.INVALID_INPUT"


def test_as_dict_boundary():
    d = dsp.check_duality("s", True, False).as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["dsp_code"] == "DSP.DUALITY_IGNORED"


def test_audit_clean_and_gap():
    clean = dsp.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "DSP_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = dsp.audit("gap", dual_use_recognized=False)
    assert gap["ok"] is False and "D1_duality" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = dsp.audit("bad", adaptive_threat_modeled="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["D6_adaptive"]["dsp_code"] == "DSP.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "disclosure_safety_probe.py").read_text()
    for tok in ("ghp_", "DS_TOKEN", "OR_TOKEN", "sk-"):
        assert tok not in src
    code = re.sub(r'""".*?"""', "", src, flags=re.S)
    assert "_LAZY" not in code
    assert "import runner" not in code
