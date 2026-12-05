"""reasoning_stability_noise_probe 只读探针回归测试（2026-12-03 Safari 第一百零三轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import reasoning_stability_noise_probe as rsn


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = rsn.selfcheck()
    assert r["flag"] == "RSN_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = rsn.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "distribution_reported", "point_estimate_only",
        "misranking_disclosed", "misranking_hidden",
        "noise_decomposed", "noise_pooled",
        "residual_disclosed", "residual_absorbed",
        "repeated_trials", "single_trial",
        "cost_quality_decoupled", "cost_quality_pooled",
        "architecture_profiled", "architecture_ignored",
    }
    assert want <= set(rsn._A)
    for key in want:
        assert rsn._A[key][0].startswith("RSN.")


@pytest.mark.parametrize("fn,args", [
    (rsn.check_misranking, ("s", True, False)),
    (rsn.check_noise_decomposition, ("s", True, False)),
    (rsn.check_residual, ("s", True, False)),
    (rsn.check_repeated_trials, ("s", True, False)),
    (rsn.check_cost_quality, ("s", True, False)),
    (rsn.check_architecture, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.rsn_code != "RSN.INVALID_INPUT"
    assert v.rsn_code not in rsn._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (rsn.check_distribution, ("s", True, "maybe")),
    (rsn.check_distribution, ("s", True, "partial")),
    (rsn.check_distribution, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).rsn_code == "RSN.INVALID_INPUT"


def test_no_is_gap_not_invalid():
    assert rsn.check_distribution("s", True, "no").rsn_code == "RSN.POINT_ESTIMATE_ONLY"
    assert rsn.check_distribution("s", True, "yes").rsn_code == "RSN.DISTRIBUTION_REPORTED"


def test_int_as_bool_rejected():
    assert rsn.check_misranking("s", 1, True).rsn_code == "RSN.INVALID_INPUT"


def test_audit_boundary():
    r = rsn.audit("s", variance_present=True, distribution_reported="no")
    assert r["ok"] is False
    assert "R1_distribution" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "RSN_SCORED"


def test_audit_clean():
    r = rsn.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in rsn.selfcheck()
    assert "all_passed" not in rsn.audit("s")
