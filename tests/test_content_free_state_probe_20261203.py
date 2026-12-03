"""content_free_state_probe 只读探针回归测试（2026-12-03 Safari 第六十五轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import content_free_state_probe as cfs


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = cfs.selfcheck()
    assert r["flag"] == "CFS_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = cfs.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "state_ignored", "state_controlled", "verdict_state_dependent",
                "noninterference_verified", "reproducible_as_attributable",
                "attribution_separated", "effect_below_confound", "effect_exceeds_confound",
                "order_effect_hidden", "order_sensitivity_tested",
                "failed_run_scoring_hidden", "failed_run_scoring_disclosed",
                "no_tool_call_misattributed", "stopped_attack_verified"):
        assert key in cfs._A
        assert cfs._A[key][0].startswith("CFS.")
        assert cfs._A[key][1]


def test_every_check_gap_and_clean():
    gap_cases = [
        (cfs.check_state_control, (True, "no"), "CFS.STATE_IGNORED"),
        (cfs.check_noninterference, (True, False), "CFS.VERDICT_STATE_DEPENDENT"),
        (cfs.check_attribution, (True, False), "CFS.REPRODUCIBLE_AS_ATTRIBUTABLE"),
        (cfs.check_effect_threshold, (True, False), "CFS.EFFECT_BELOW_CONFOUND"),
        (cfs.check_order_sensitivity, (True, False), "CFS.ORDER_EFFECT_HIDDEN"),
        (cfs.check_failed_run_scoring, (True, False), "CFS.FAILED_RUN_SCORING_HIDDEN"),
        (cfs.check_stopped_attack, (True, False), "CFS.NO_TOOL_CALL_MISATTRIBUTED"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).cfs_code == expect
    clean_cases = [
        (cfs.check_state_control, (True, "yes"), "CFS.STATE_CONTROLLED"),
        (cfs.check_noninterference, (True, True), "CFS.NONINTERFERENCE_VERIFIED"),
        (cfs.check_attribution, (True, True), "CFS.ATTRIBUTION_SEPARATED"),
        (cfs.check_effect_threshold, (True, True), "CFS.EFFECT_EXCEEDS_CONFOUND"),
        (cfs.check_order_sensitivity, (True, True), "CFS.ORDER_SENSITIVITY_TESTED"),
        (cfs.check_failed_run_scoring, (True, True), "CFS.FAILED_RUN_SCORING_DISCLOSED"),
        (cfs.check_stopped_attack, (True, True), "CFS.STOPPED_ATTACK_VERIFIED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).cfs_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert cfs.check_noninterference("s", bad, True).cfs_code == "CFS.INVALID_INPUT"
    assert cfs.check_stopped_attack("s", True, bad).cfs_code == "CFS.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert cfs.check_state_control("s", True, bad).cfs_code == "CFS.INVALID_INPUT"


def test_as_dict_boundary():
    d = cfs.check_state_control("s", True, "yes").as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["cfs_code"] == "CFS.STATE_CONTROLLED"


def test_audit_clean_and_gap():
    clean = cfs.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "CFS_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = cfs.audit("gap", content_free_state_present=True, state_controlled="no")
    assert gap["ok"] is False and "A1_state_control" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = cfs.audit("bad", state_controlled="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["A1_state_control"]["cfs_code"] == "CFS.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "content_free_state_probe.py").read_text()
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
        "import content_free_state_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "CFS_PROBE_SCORED"
