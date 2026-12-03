"""monitorability_probe 只读探针回归测试（2026-12-03 Safari 第二十三轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import monitorability_probe as mdp


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = mdp.selfcheck()
    assert r["flag"] == "MDP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = mdp.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "monitorability_assumed", "monitorability_measured",
                "decay_from_irrelevant_train_known", "decay_ignored", "explicit_hiding_untested",
                "explicit_hiding_tested", "recovery_unknown", "transparency_recovery_tested",
                "oversight_static", "oversight_interactive",
                "static_overestimates", "adaptive_evaluated",
                "monitor_estimation_ignored", "monitor_estimation_modeled"):
        assert key in mdp._A
        code, msg = mdp._A[key]
        assert code.startswith("MDP.")
        assert msg


def test_every_check_gap_and_clean():
    gap_cases = [
        (mdp.check_monitorability_measured, (True, False), "MDP.MONITORABILITY_ASSUMED"),
        (mdp.check_irrelevant_training_decay, (True, False), "MDP.DECAY_IGNORED"),
        (mdp.check_explicit_hiding, (True, False), "MDP.EXPLICIT_HIDING_UNTESTED"),
        (mdp.check_transparency_recovery, (True, "no"), "MDP.RECOVERY_UNKNOWN"),
        (mdp.check_oversight_interactive, (True, False), "MDP.OVERSIGHT_STATIC"),
        (mdp.check_adaptive_evaluation, (True, False), "MDP.STATIC_OVERESTIMATES"),
        (mdp.check_monitor_estimation, (True, False), "MDP.MONITOR_ESTIMATION_IGNORED"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).mdp_code == expect
    clean_cases = [
        (mdp.check_monitorability_measured, (True, True), "MDP.MONITORABILITY_MEASURED"),
        (mdp.check_irrelevant_training_decay, (True, True), "MDP.DECAY_KNOWN"),
        (mdp.check_explicit_hiding, (True, True), "MDP.EXPLICIT_HIDING_TESTED"),
        (mdp.check_transparency_recovery, (True, "yes"), "MDP.TRANSPARENCY_RECOVERY_TESTED"),
        (mdp.check_oversight_interactive, (True, True), "MDP.OVERSIGHT_INTERACTIVE"),
        (mdp.check_adaptive_evaluation, (True, True), "MDP.ADAPTIVE_EVALUATED"),
        (mdp.check_monitor_estimation, (True, True), "MDP.MONITOR_ESTIMATION_MODELED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).mdp_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert mdp.check_monitorability_measured("s", bad, True).mdp_code == "MDP.INVALID_INPUT"
    assert mdp.check_oversight_interactive("s", True, bad).mdp_code == "MDP.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert mdp.check_transparency_recovery("s", True, bad).mdp_code == "MDP.INVALID_INPUT"


def test_as_dict_boundary():
    d = mdp.check_monitorability_measured("s", True, False).as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["mdp_code"] == "MDP.MONITORABILITY_ASSUMED"


def test_audit_clean_and_gap():
    clean = mdp.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "MDP_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = mdp.audit("gap", monitorability_measured=False, decay_considered=False)
    assert gap["ok"] is False and "M1_measured" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = mdp.audit("bad", recovery_mechanism_tested="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["M4_recovery"]["mdp_code"] == "MDP.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "monitorability_probe.py").read_text()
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
        "import monitorability_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "MDP_PROBE_SCORED"
