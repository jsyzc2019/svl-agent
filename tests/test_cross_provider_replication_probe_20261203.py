"""cross_provider_replication_probe 只读探针回归测试（2026-12-03 Safari 第一百二十轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import cross_provider_replication_probe as cpr


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = cpr.selfcheck()
    assert r["flag"] == "CPR_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = cpr.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "cross_provider_replicated", "single_provider",
        "deviations_disclosed", "deviations_hidden",
        "both_levels_reported", "single_level_reported",
        "gain_attributed", "gain_misattributed",
        "shared_bias_checked", "independence_assumed",
        "convergence_reported", "convergence_assumed",
        "single_vote_limitation", "single_vote_overclaimed",
    }
    assert want <= set(cpr._A)
    for key in want:
        assert cpr._A[key][0].startswith("CPR.")


@pytest.mark.parametrize("fn,args", [
    (cpr.check_cross_provider, ("s", True, False)),
    (cpr.check_deviations, ("s", True, False)),
    (cpr.check_gain_attribution, ("s", True, False)),
    (cpr.check_shared_bias, ("s", True, False)),
    (cpr.check_convergence, ("s", True, False)),
    (cpr.check_single_vote, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.cpr_code != "CPR.INVALID_INPUT"
    assert v.cpr_code not in cpr._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (cpr.check_two_levels, ("s", True, "maybe")),
    (cpr.check_two_levels, ("s", True, "partial")),
    (cpr.check_two_levels, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).cpr_code == "CPR.INVALID_INPUT"


def test_no_is_gap_not_invalid():
    assert cpr.check_two_levels("s", True, "no").cpr_code == "CPR.SINGLE_LEVEL_REPORTED"
    assert cpr.check_two_levels("s", True, "yes").cpr_code == "CPR.BOTH_LEVELS_REPORTED"


def test_int_as_bool_rejected():
    assert cpr.check_cross_provider("s", 1, True).cpr_code == "CPR.INVALID_INPUT"


def test_audit_boundary():
    r = cpr.audit("s", replicated=False, disclosed=False)
    assert r["ok"] is False
    assert "V1_cross_provider" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "CPR_SCORED"


def test_audit_clean():
    r = cpr.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in cpr.selfcheck()
    assert "all_passed" not in cpr.audit("s")


# --- P2 跨 PYTHONHASHSEED 稳健性守护(2026-12-04,承§4S462评估V2补强) ---
# 实测 seed=0/1/2/42 下 selfcheck flag 恒定,固化为可证伪回归保护。
@pytest.mark.parametrize("seed", ["0", "1", "2", "42"])
def test_hashseed_invariance(seed):
    import os
    import sys
    import subprocess
    code = (
        "import sys; sys.path.insert(0,'svagent');"
        "import cross_provider_replication_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "CPR_PROBE_SCORED"
