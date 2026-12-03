"""in_situ_monitor_probe 只读探针回归测试（2026-12-03 Safari 第四十五轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import in_situ_monitor_probe as ism


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = ism.selfcheck()
    assert r["flag"] == "ISM_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = ism.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "self_monitor_absent", "self_monitor_present",
                "monitor_control_decoupled", "monitor_control_coupled",
                "confidence_saturated", "confidence_separates_error",
                "external_signal_ignored", "external_signal_effective",
                "false_doubt_cost_hidden", "false_doubt_cost_measured",
                "signal_source_conflated", "signal_source_disclosed",
                "single_capability_claimed", "two_capabilities_separated"):
        assert key in ism._A
        assert ism._A[key][0].startswith("ISM.")
        assert ism._A[key][1]


def test_every_check_gap_and_clean():
    gap_cases = [
        (ism.check_self_monitor, (True, False), "ISM.SELF_MONITOR_ABSENT"),
        (ism.check_monitor_control, (True, False), "ISM.MONITOR_CONTROL_DECOUPLED"),
        (ism.check_confidence_separation, (True, False), "ISM.CONFIDENCE_SATURATED"),
        (ism.check_external_signal, (True, False), "ISM.EXTERNAL_SIGNAL_IGNORED"),
        (ism.check_false_doubt_cost, (True, False), "ISM.FALSE_DOUBT_COST_HIDDEN"),
        (ism.check_signal_source, (True, "yes"), "ISM.SIGNAL_SOURCE_CONFLATED"),
        (ism.check_two_capabilities, (True, False), "ISM.SINGLE_CAPABILITY_CLAIMED"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).ism_code == expect
    clean_cases = [
        (ism.check_self_monitor, (True, True), "ISM.SELF_MONITOR_PRESENT"),
        (ism.check_monitor_control, (True, True), "ISM.MONITOR_CONTROL_COUPLED"),
        (ism.check_confidence_separation, (True, True), "ISM.CONFIDENCE_SEPARATES_ERROR"),
        (ism.check_external_signal, (True, True), "ISM.EXTERNAL_SIGNAL_EFFECTIVE"),
        (ism.check_false_doubt_cost, (True, True), "ISM.FALSE_DOUBT_COST_MEASURED"),
        (ism.check_signal_source, (True, "no"), "ISM.SIGNAL_SOURCE_DISCLOSED"),
        (ism.check_two_capabilities, (True, True), "ISM.TWO_CAPABILITIES_SEPARATED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).ism_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert ism.check_self_monitor("s", bad, True).ism_code == "ISM.INVALID_INPUT"
    assert ism.check_external_signal("s", True, bad).ism_code == "ISM.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert ism.check_signal_source("s", True, bad).ism_code == "ISM.INVALID_INPUT"


def test_as_dict_boundary():
    d = ism.check_self_monitor("s", True, False).as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["ism_code"] == "ISM.SELF_MONITOR_ABSENT"


def test_audit_clean_and_gap():
    clean = ism.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "ISM_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = ism.audit("gap", error_occurred=True, confidence_dropped=False)
    assert gap["ok"] is False and "I1_selfmonitor" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = ism.audit("bad", claimed_spontaneous="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["I6_source"]["ism_code"] == "ISM.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "in_situ_monitor_probe.py").read_text()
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
        "import in_situ_monitor_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "ISM_PROBE_SCORED"
