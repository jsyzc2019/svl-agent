"""monitor_intervention_probe 只读探针回归测试（2026-12-03 Safari 第四十七轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import monitor_intervention_probe as mip


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = mip.selfcheck()
    assert r["flag"] == "MIP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = mip.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "accuracy_as_robustness", "evasion_tested",
                "leak_suppression_only", "tradeoff_disclosed", "monitor_static_only",
                "adaptive_evasion_checked", "accuracy_only_probe", "systemic_flaw_audited",
                "no_mitigation_claim", "curriculum_mitigation", "single_seed_claim",
                "multi_seed_verified", "baseline_missing", "baseline_anchored"):
        assert key in mip._A
        assert mip._A[key][0].startswith("MIP.")
        assert mip._A[key][1]


def test_every_check_gap_and_clean():
    gap_cases = [
        (mip.check_accuracy_vs_evasion, (True, False), "MIP.ACCURACY_AS_ROBUSTNESS"),
        (mip.check_signal_leak_tradeoff, (True, "no"), "MIP.LEAK_SUPPRESSION_ONLY"),
        (mip.check_adaptive_evasion, (True, False), "MIP.MONITOR_STATIC_ONLY"),
        (mip.check_systemic_flaw, (True, False), "MIP.ACCURACY_ONLY_PROBE"),
        (mip.check_curriculum_mitigation, (True, False), "MIP.NO_MITIGATION_CLAIM"),
        (mip.check_multi_seed, (True, False), "MIP.SINGLE_SEED_CLAIM"),
        (mip.check_baseline, (True, False), "MIP.BASELINE_MISSING"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).mip_code == expect
    clean_cases = [
        (mip.check_accuracy_vs_evasion, (True, True), "MIP.EVASION_TESTED"),
        (mip.check_signal_leak_tradeoff, (True, "yes"), "MIP.TRADEOFF_DISCLOSED"),
        (mip.check_adaptive_evasion, (True, True), "MIP.ADAPTIVE_EVASION_CHECKED"),
        (mip.check_systemic_flaw, (True, True), "MIP.SYSTEMIC_FLAW_AUDITED"),
        (mip.check_curriculum_mitigation, (True, True), "MIP.CURRICULUM_MITIGATION"),
        (mip.check_multi_seed, (True, True), "MIP.MULTI_SEED_VERIFIED"),
        (mip.check_baseline, (True, True), "MIP.BASELINE_ANCHORED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).mip_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert mip.check_accuracy_vs_evasion("s", bad, True).mip_code == "MIP.INVALID_INPUT"
    assert mip.check_systemic_flaw("s", True, bad).mip_code == "MIP.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert mip.check_signal_leak_tradeoff("s", True, bad).mip_code == "MIP.INVALID_INPUT"


def test_as_dict_boundary():
    d = mip.check_accuracy_vs_evasion("s", True, True).as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["mip_code"] == "MIP.EVASION_TESTED"


def test_audit_clean_and_gap():
    clean = mip.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "MIP_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = mip.audit("gap", monitor_high_accuracy=True, evasion_tested=False)
    assert gap["ok"] is False and "D1_accuracy_evasion" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = mip.audit("bad", tradeoff_disclosed="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["D2_signal_leak"]["mip_code"] == "MIP.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "monitor_intervention_probe.py").read_text()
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
        "import monitor_intervention_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "MIP_PROBE_SCORED"
