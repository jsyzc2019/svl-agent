"""judge_panel_agreement_probe 只读探针回归测试（2026-12-03 Safari 第六十二轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import judge_panel_agreement_probe as jpa


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = jpa.selfcheck()
    assert r["flag"] == "JPA_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = jpa.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "agreement_without_panel", "panel_named",
                "agreement_as_property", "agreement_contextualized",
                "panel_difference_hidden", "panel_difference_reported",
                "weak_panel_dismissed", "weak_panel_not_noise", "scaling_assumed",
                "scaling_limit_tested", "reliability_blind", "reliability_blindness_checked",
                "gate_overclaimed", "gate_caveat_stated"):
        assert key in jpa._A
        assert jpa._A[key][0].startswith("JPA.")
        assert jpa._A[key][1]


def test_every_check_gap_and_clean():
    gap_cases = [
        (jpa.check_panel_naming, (True, "no"), "JPA.AGREEMENT_WITHOUT_PANEL"),
        (jpa.check_agreement_property, (True, False), "JPA.AGREEMENT_AS_PROPERTY"),
        (jpa.check_panel_difference, (True, False), "JPA.PANEL_DIFFERENCE_HIDDEN"),
        (jpa.check_weak_panel, (True, True), "JPA.WEAK_PANEL_DISMISSED"),
        (jpa.check_scaling_limit, (True, False), "JPA.SCALING_ASSUMED"),
        (jpa.check_reliability_blindness, (True, False), "JPA.RELIABILITY_BLIND"),
        (jpa.check_gate_caveat, (True, False), "JPA.GATE_OVERCLAIMED"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).jpa_code == expect
    clean_cases = [
        (jpa.check_panel_naming, (True, "yes"), "JPA.PANEL_NAMED"),
        (jpa.check_agreement_property, (True, True), "JPA.AGREEMENT_CONTEXTUALIZED"),
        (jpa.check_panel_difference, (True, True), "JPA.PANEL_DIFFERENCE_REPORTED"),
        (jpa.check_weak_panel, (True, False), "JPA.WEAK_PANEL_NOT_NOISE"),
        (jpa.check_scaling_limit, (True, True), "JPA.SCALING_LIMIT_TESTED"),
        (jpa.check_reliability_blindness, (True, True), "JPA.RELIABILITY_BLINDNESS_CHECKED"),
        (jpa.check_gate_caveat, (True, True), "JPA.GATE_CAVEAT_STATED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).jpa_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert jpa.check_agreement_property("s", bad, True).jpa_code == "JPA.INVALID_INPUT"
    assert jpa.check_gate_caveat("s", True, bad).jpa_code == "JPA.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert jpa.check_panel_naming("s", True, bad).jpa_code == "JPA.INVALID_INPUT"


def test_as_dict_boundary():
    d = jpa.check_panel_naming("s", True, "yes").as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["jpa_code"] == "JPA.PANEL_NAMED"


def test_audit_clean_and_gap():
    clean = jpa.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "JPA_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = jpa.audit("gap", agreement_reported=True, panel_named="no")
    assert gap["ok"] is False and "A1_panel_naming" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = jpa.audit("bad", panel_named="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["A1_panel_naming"]["jpa_code"] == "JPA.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "judge_panel_agreement_probe.py").read_text()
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
        "import judge_panel_agreement_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "JPA_PROBE_SCORED"
