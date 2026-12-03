"""criterion_register_probe 只读探针回归测试（2026-12-03 Safari 第七十四轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import criterion_register_probe as crp


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = crp.selfcheck()
    assert r["flag"] == "CRP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = crp.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "naming_sensitivity_untested", "naming_sensitivity_tested",
                "name_and_context_confounded", "name_swapped_context_fixed",
                "paraphrase_control_missing", "paraphrase_control_tested",
                "register_source_undisclosed", "register_source_disclosed",
                "inter_agent_drift_unchecked", "inter_agent_drift_checked",
                "construct_confounded", "construct_held_fixed",
                "single_form_assumed", "multi_form_declared"):
        assert key in crp._A
        assert crp._A[key][0].startswith("CRP.")
        assert crp._A[key][1]


def test_every_check_gap_and_clean():
    gap_cases = [
        (crp.check_naming_sensitivity, (True, False), "CRP.NAMING_SENSITIVITY_UNTESTED"),
        (crp.check_name_context_control, (True, False), "CRP.NAME_AND_CONTEXT_CONFOUNDED"),
        (crp.check_paraphrase_control, (True, False), "CRP.PARAPHRASE_CONTROL_MISSING"),
        (crp.check_register_source, (True, "no"), "CRP.REGISTER_SOURCE_UNDISCLOSURE"),
        (crp.check_inter_agent_drift, (True, False), "CRP.INTER_AGENT_DRIFT_UNCHECKED"),
        (crp.check_construct_integrity, (True, False), "CRP.CONSTRUCT_CONFOUNDED"),
        (crp.check_multi_form_declaration, (True, False), "CRP.SINGLE_FORM_ASSUMED"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).crp_code == expect
    clean_cases = [
        (crp.check_naming_sensitivity, (True, True), "CRP.NAMING_SENSITIVITY_TESTED"),
        (crp.check_name_context_control, (True, True), "CRP.NAME_SWAPPED_CONTEXT_FIXED"),
        (crp.check_paraphrase_control, (True, True), "CRP.PARAPHRASE_CONTROL_TESTED"),
        (crp.check_register_source, (True, "yes"), "CRP.REGISTER_SOURCE_DISCLOSED"),
        (crp.check_inter_agent_drift, (True, True), "CRP.INTER_AGENT_DRIFT_CHECKED"),
        (crp.check_construct_integrity, (True, True), "CRP.CONSTRUCT_HELD_FIXED"),
        (crp.check_multi_form_declaration, (True, True), "CRP.MULTI_FORM_DECLARED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).crp_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert crp.check_name_context_control("s", bad, True).crp_code == "CRP.INVALID_INPUT"
    assert crp.check_paraphrase_control("s", True, bad).crp_code == "CRP.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert crp.check_register_source("s", True, bad).crp_code == "CRP.INVALID_INPUT"


def test_as_dict_boundary():
    d = crp.check_register_source("s", True, "yes").as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["crp_code"] == "CRP.REGISTER_SOURCE_DISCLOSED"


def test_audit_reports_all_seven_gaps():
    r = crp.audit("s", judge_ranking_claimed=True, naming_sensitivity_tested=False,
                  name_swapped=True, context_held_fixed=False,
                  name_change_disrupts=True, paraphrase_control_tested=False,
                  formal_register_observed=True, register_disclosed="no",
                  agent_writes_criterion=True, drift_checked=False,
                  surface_form_changed=True, construct_held_fixed=False,
                  multiple_surface_forms=True, multi_form_declared=False)
    assert r["ok"] is False
    assert len(r["gaps"]) == 7
    assert r["flag"] == "CRP_SCORED"
    for k, v in BOUNDARY.items():
        assert r[k] is v


def test_audit_clean():
    r = crp.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


# --- P2 跨 PYTHONHASHSEED 稳健性守护(2026-12-04,承§4S462评估V2补强) ---
# 实测 seed=0/1/2/42 下 selfcheck flag 恒定,固化为可证伪回归保护。
@pytest.mark.parametrize("seed", ["0", "1", "2", "42"])
def test_hashseed_invariance(seed):
    import os
    import sys
    import subprocess
    code = (
        "import sys; sys.path.insert(0,'svagent');"
        "import criterion_register_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "CRP_PROBE_SCORED"
