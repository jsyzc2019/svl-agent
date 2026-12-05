"""ruler_leaderboard_uncertainty_probe 只读探针回归测试（2026-12-03 Safari 第一百二十二轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import ruler_leaderboard_uncertainty_probe as rlb


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = rlb.selfcheck()
    assert r["flag"] == "RLB_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = rlb.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "bias_corrected", "top_only",
        "bootstrap_used", "naive_scores",
        "rank_interval_reported", "point_rank_only",
        "tier_grouped", "total_order_forced",
        "finite_sample_validated", "validation_absent",
        "assumptions_declared", "assumptions_implicit",
        "published_alongside", "adjusted_only",
    }
    assert want <= set(rlb._A)
    for key in want:
        assert rlb._A[key][0].startswith("RLB.")


@pytest.mark.parametrize("fn,args", [
    (rlb.check_rank_induced_bias, ("s", True, False)),
    (rlb.check_bootstrap, ("s", True, False)),
    (rlb.check_rank_interval, ("s", True, False)),
    (rlb.check_finite_sample_validation, ("s", True, False)),
    (rlb.check_assumptions, ("s", True, False)),
    (rlb.check_publish_alongside, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.rlb_code != "RLB.INVALID_INPUT"
    assert v.rlb_code not in rlb._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (rlb.check_tier_grouping, ("s", True, "maybe")),
    (rlb.check_tier_grouping, ("s", True, "partial")),
    (rlb.check_tier_grouping, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).rlb_code == "RLB.INVALID_INPUT"


def test_no_is_gap_not_invalid():
    assert rlb.check_tier_grouping("s", True, "no").rlb_code == "RLB.TOTAL_ORDER_FORCED"
    assert rlb.check_tier_grouping("s", True, "yes").rlb_code == "RLB.TIER_GROUPED"


def test_int_as_bool_rejected():
    assert rlb.check_rank_induced_bias("s", 1, True).rlb_code == "RLB.INVALID_INPUT"


def test_audit_boundary():
    r = rlb.audit("s", bias_corrected=False, bootstrap_used=False)
    assert r["ok"] is False
    assert "V1_rank_induced_bias" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "RLB_SCORED"


def test_audit_clean():
    r = rlb.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in rlb.selfcheck()
    assert "all_passed" not in rlb.audit("s")
