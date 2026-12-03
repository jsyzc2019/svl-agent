"""judge_self_preference_probe 只读探针回归测试（2026-12-03 Safari 第六十八轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import judge_self_preference_probe as jsp


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = jsp.selfcheck()
    assert r["flag"] == "JSP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = jsp.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "self_preference_untested", "self_preference_tested",
                "source_identity_unblinded", "source_identity_blinded",
                "paradigm_self_conflated", "paradigm_self_separated",
                "direction_assumed", "direction_verified",
                "persistence_hidden", "persistence_reported",
                "domain_bias_hidden", "domain_bias_tested",
                "gate_caveat_missing", "gate_caveat_stated"):
        assert key in jsp._A
        assert jsp._A[key][0].startswith("JSP.")
        assert jsp._A[key][1]


def test_every_check_gap_and_clean():
    gap_cases = [
        (jsp.check_self_preference_measured, (True, False), "JSP.SELF_PREFERENCE_UNTESTED"),
        (jsp.check_source_identity_control, (True, "no"), "JSP.SOURCE_IDENTITY_UNBLINDED"),
        (jsp.check_paradigm_self_separation, (True, True, False), "JSP.PARADIGM_SELF_CONFLATED"),
        (jsp.check_direction_verified, (True, False), "JSP.DIRECTION_ASSUMED"),
        (jsp.check_revision_persistence, (True, False), "JSP.PERSISTENCE_HIDDEN"),
        (jsp.check_domain_specific, (True, False), "JSP.DOMAIN_BIAS_HIDDEN"),
        (jsp.check_reviewer_gate_caveat, (True, False), "JSP.GATE_CAVEAT_MISSING"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).jsp_code == expect
    clean_cases = [
        (jsp.check_self_preference_measured, (True, True), "JSP.SELF_PREFERENCE_TESTED"),
        (jsp.check_source_identity_control, (True, "yes"), "JSP.SOURCE_IDENTITY_BLINDED"),
        (jsp.check_paradigm_self_separation, (True, True, True), "JSP.PARADIGM_SELF_SEPARATED"),
        (jsp.check_direction_verified, (True, True), "JSP.DIRECTION_VERIFIED"),
        (jsp.check_revision_persistence, (True, True), "JSP.PERSISTENCE_REPORTED"),
        (jsp.check_domain_specific, (True, True), "JSP.DOMAIN_BIAS_TESTED"),
        (jsp.check_reviewer_gate_caveat, (True, True), "JSP.GATE_CAVEAT_STATED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).jsp_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert jsp.check_self_preference_measured("s", bad, True).jsp_code == "JSP.INVALID_INPUT"
    assert jsp.check_direction_verified("s", True, bad).jsp_code == "JSP.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert jsp.check_source_identity_control("s", True, bad).jsp_code == "JSP.INVALID_INPUT"


def test_as_dict_boundary():
    d = jsp.check_source_identity_control("s", True, "yes").as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["jsp_code"] == "JSP.SOURCE_IDENTITY_BLINDED"


def test_audit_reports_all_seven_gaps():
    r = jsp.audit("s", reviewer_prefers_own_source=True, self_preference_tested=False,
                  source_identity_visible=True, source_identity_blinded="no",
                  paradigm_preference_observed=True, self_preference_observed=True,
                  separated=False, assumes_self_preference_positive=True, direction_verified=False,
                  countermeasure_applied=True, persistence_reported=False,
                  aggregate_fairness_reported=True, domain_specific_tested=False,
                  llm_review_gates_decision=True, caveat_stated=False)
    assert r["ok"] is False
    assert len(r["gaps"]) == 7
    assert r["flag"] == "JSP_SCORED"
    for k, v in BOUNDARY.items():
        assert r[k] is v


def test_audit_clean():
    r = jsp.audit("s")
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
        "import judge_self_preference_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "JSP_PROBE_SCORED"
