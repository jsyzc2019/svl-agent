"""grader_rule_audit_probe 只读探针回归测试（2026-12-03 Safari 第一百二十五轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import grader_rule_audit_probe as gra


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = gra.selfcheck()
    assert r["flag"] == "GRA_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = gra.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "rule_disclosed", "rule_buried",
        "identical_output_compared", "single_rule_only",
        "noncompliance_reported", "noncompliance_hidden",
        "fallback_audited", "fallback_unexamined",
        "strong_model_mask_disclosed", "mask_undisclosed",
        "attributed_to_fallback", "attributed_to_verbosity",
        "multiple_rules_reported", "single_unexamined_grade",
    }
    assert want <= set(gra._A)
    for key in want:
        assert gra._A[key][0].startswith("GRA.")


@pytest.mark.parametrize("fn,args", [
    (gra.check_rule_disclosed, ("s", True, False)),
    (gra.check_identical_output, ("s", True, False)),
    (gra.check_fallback, ("s", True, False)),
    (gra.check_strong_model_mask, ("s", True, False)),
    (gra.check_attribution, ("s", True, False)),
    (gra.check_multiple_rules, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.gra_code != "GRA.INVALID_INPUT"
    assert v.gra_code not in gra._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (gra.check_noncompliance, ("s", True, "maybe")),
    (gra.check_noncompliance, ("s", True, "partial")),
    (gra.check_noncompliance, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).gra_code == "GRA.INVALID_INPUT"


def test_no_is_gap_not_invalid():
    assert gra.check_noncompliance("s", True, "no").gra_code == "GRA.NONCOMPLIANCE_HIDDEN"
    assert gra.check_noncompliance("s", True, "yes").gra_code == "GRA.NONCOMPLIANCE_REPORTED"


def test_int_as_bool_rejected():
    assert gra.check_rule_disclosed("s", 1, True).gra_code == "GRA.INVALID_INPUT"


def test_audit_boundary():
    r = gra.audit("s", rule_disclosed=False, compared=False)
    assert r["ok"] is False
    assert "V1_rule_disclosed" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "GRA_SCORED"


def test_audit_clean():
    r = gra.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in gra.selfcheck()
    assert "all_passed" not in gra.audit("s")


# --- P2 跨 PYTHONHASHSEED 稳健性守护(2026-12-04,承§4S462评估V2补强) ---
# 实测 seed=0/1/2/42 下 selfcheck flag 恒定,固化为可证伪回归保护。
@pytest.mark.parametrize("seed", ["0", "1", "2", "42"])
def test_hashseed_invariance(seed):
    import os
    import sys
    import subprocess
    code = (
        "import sys; sys.path.insert(0,'svagent');"
        "import grader_rule_audit_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "GRA_PROBE_SCORED"
