"""verifier_audit_probe 只读探针回归测试（2026-12-03 Safari 第二十轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import verifier_audit_probe as vap


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = vap.selfcheck()
    assert r["flag"] == "VAP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = vap.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "gap_sign_unknown", "signed_gap_audited",
                "selection_error_unmeasured", "selection_error_measured",
                "saturation_unpiloted", "saturation_piloted", "padding_blind",
                "padding_detected", "starvation_unrecognized", "starvation_handled",
                "harmless_band_ignored", "harmless_band_respected",
                "magnitude_oversold", "magnitude_honest"):
        assert key in vap._A
        code, msg = vap._A[key]
        assert code.startswith("VAP.")
        assert msg


def test_every_check_gap_and_clean():
    gap_cases = [
        (vap.check_signed_gap, (True, False), "VAP.GAP_SIGN_UNKNOWN"),
        (vap.check_selection_error, (True, False), "VAP.SELECTION_ERROR_UNMEASURED"),
        (vap.check_saturation_pilot, (True, False), "VAP.SATURATION_UNPILOTED"),
        (vap.check_padding_detection, (True, False), "VAP.PADDING_BLIND"),
        (vap.check_starvation, (True, "no"), "VAP.STARVATION_UNRECOGNIZED"),
        (vap.check_harmless_band, (True, False), "VAP.HARMLESS_BAND_IGNORED"),
        (vap.check_magnitude_honesty, (False, True), "VAP.MAGNITUDE_OVERSOLD"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).vap_code == expect
    clean_cases = [
        (vap.check_signed_gap, (True, True), "VAP.SIGNED_GAP_AUDITED"),
        (vap.check_selection_error, (True, True), "VAP.SELECTION_ERROR_MEASURED"),
        (vap.check_saturation_pilot, (True, True), "VAP.SATURATION_PILOTED"),
        (vap.check_padding_detection, (True, True), "VAP.PADDING_DETECTED"),
        (vap.check_starvation, (False, "no"), "VAP.STARVATION_HANDLED"),
        (vap.check_starvation, (True, "yes"), "VAP.STARVATION_HANDLED"),
        (vap.check_harmless_band, (True, True), "VAP.HARMLESS_BAND_RESPECTED"),
        (vap.check_magnitude_honesty, (True, False), "VAP.MAGNITUDE_HONEST"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).vap_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert vap.check_signed_gap("s", bad, True).vap_code == "VAP.INVALID_INPUT"
    assert vap.check_padding_detection("s", True, bad).vap_code == "VAP.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert vap.check_starvation("s", True, bad).vap_code == "VAP.INVALID_INPUT"


def test_as_dict_boundary():
    d = vap.check_signed_gap("s", True, False).as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["vap_code"] == "VAP.GAP_SIGN_UNKNOWN"


def test_audit_clean_and_gap():
    clean = vap.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "VAP_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = vap.audit("gap", signed_gap_measured=False, selection_error_measured=False)
    assert gap["ok"] is False and "V1_signed_gap" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = vap.audit("bad", starvation_recognized="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["V5_starvation"]["vap_code"] == "VAP.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "verifier_audit_probe.py").read_text()
    for tok in ("ghp_", "DS_TOKEN", "OR_TOKEN", "sk-"):
        assert tok not in src
    code = re.sub(r'""".*?"""', "", src, flags=re.S)
    assert "_LAZY" not in code
    assert "import runner" not in code


# --- P2 跨 PYTHONHASHSEED 稳健性守护(2026-12-04,承§4S462评估V2补强) ---
# 实测 seed=0/1/2/42 下 selfcheck flag 恒定,固化为可证伪回归保护。
@pytest.mark.parametrize("seed", ["0", "1", "2", "42"])
def test_hashseed_invariance(seed):
    import os
    import sys
    import subprocess
    code = (
        "import sys; sys.path.insert(0,'svagent');"
        "import verifier_audit_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "VAP_PROBE_SCORED"
