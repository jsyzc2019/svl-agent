"""judge_reliability_aggregation_probe 只读探针回归测试（2026-12-03 Safari 第一百一十七轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import judge_reliability_aggregation_probe as jra


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = jra.selfcheck()
    assert r["flag"] == "JRA_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = jra.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "heterogeneity_modeled", "reliability_ignored",
        "jointly_estimated", "labels_required",
        "ordinal_structure_used", "params_unconstrained",
        "reliability_weighted", "equal_weighted",
        "sample_efficiency", "large_sample_only",
        "dispersion_diagnostic", "weighting_unmotivated",
        "weights_validity_checked", "weights_unvalidated",
    }
    assert want <= set(jra._A)
    for key in want:
        assert jra._A[key][0].startswith("JRA.")


@pytest.mark.parametrize("fn,args", [
    (jra.check_heterogeneity, ("s", True, False)),
    (jra.check_joint_estimation, ("s", True, False)),
    (jra.check_ordinal, ("s", True, False)),
    (jra.check_sample_efficiency, ("s", True, False)),
    (jra.check_dispersion, ("s", True, False)),
    (jra.check_weight_validity, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.jra_code != "JRA.INVALID_INPUT"
    assert v.jra_code not in jra._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (jra.check_weighting, ("s", True, "maybe")),
    (jra.check_weighting, ("s", True, "partial")),
    (jra.check_weighting, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).jra_code == "JRA.INVALID_INPUT"


def test_no_is_gap_not_invalid():
    assert jra.check_weighting("s", True, "no").jra_code == "JRA.EQUAL_WEIGHTED"
    assert jra.check_weighting("s", True, "yes").jra_code == "JRA.RELIABILITY_WEIGHTED"


def test_int_as_bool_rejected():
    assert jra.check_heterogeneity("s", 1, True).jra_code == "JRA.INVALID_INPUT"


def test_audit_boundary():
    r = jra.audit("s", modeled=False, jointly_estimated=False)
    assert r["ok"] is False
    assert "V1_heterogeneity" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "JRA_SCORED"


def test_audit_clean():
    r = jra.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in jra.selfcheck()
    assert "all_passed" not in jra.audit("s")


# --- P2 跨 PYTHONHASHSEED 稳健性守护(2026-12-04,承§4S462评估V2补强) ---
# 实测 seed=0/1/2/42 下 selfcheck flag 恒定,固化为可证伪回归保护。
@pytest.mark.parametrize("seed", ["0", "1", "2", "42"])
def test_hashseed_invariance(seed):
    import os
    import sys
    import subprocess
    code = (
        "import sys; sys.path.insert(0,'svagent');"
        "import judge_reliability_aggregation_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "JRA_PROBE_SCORED"
