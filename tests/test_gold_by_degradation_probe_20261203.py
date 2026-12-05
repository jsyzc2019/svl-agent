"""gold_by_degradation_probe 只读探针回归测试（2026-12-03 Safari 第一百零二轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import gold_by_degradation_probe as gld


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = gld.selfcheck()
    assert r["flag"] == "GLD_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = gld.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "gold_constructed", "gold_unconstructed",
        "perturbation_controlled", "perturbation_confounded",
        "composite_reported", "accuracy_only",
        "coverage_disclosed", "coverage_hidden",
        "trajectory_blindspots_tested", "trajectory_blindspots_untested",
        "hallucination_detection_measured", "hallucination_detection_absent",
        "constructed_scope_scoped", "constructed_scope_oversold",
    }
    assert want <= set(gld._A)
    for key in want:
        assert gld._A[key][0].startswith("GLD.")


@pytest.mark.parametrize("fn,args", [
    (gld.check_perturbation, ("s", True, False)),
    (gld.check_composite, ("s", True, False)),
    (gld.check_trajectory_blindspots, ("s", True, False)),
    (gld.check_hallucination, ("s", True, False)),
    (gld.check_constructed_scope, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.gld_code != "GLD.INVALID_INPUT"
    assert v.gld_code not in gld._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


def test_coverage_gap_inverted():
    assert gld.check_coverage("s", True, True).gld_code == "GLD.COVERAGE_HIDDEN"
    assert gld.check_coverage("s", True, False).gld_code == "GLD.COVERAGE_DISCLOSED"


@pytest.mark.parametrize("fn,args", [
    (gld.check_gold_constructed, ("s", True, "maybe")),
    (gld.check_gold_constructed, ("s", True, "partial")),
    (gld.check_gold_constructed, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).gld_code == "GLD.INVALID_INPUT"


def test_no_is_gap_not_invalid():
    assert gld.check_gold_constructed("s", True, "no").gld_code == "GLD.GOLD_UNCONSTRUCTED"
    assert gld.check_gold_constructed("s", True, "yes").gld_code == "GLD.GOLD_CONSTRUCTED"


def test_int_as_bool_rejected():
    assert gld.check_composite("s", 1, True).gld_code == "GLD.INVALID_INPUT"


def test_audit_boundary():
    r = gld.audit("s", degradation_used=True, gold_constructed="no")
    assert r["ok"] is False
    assert "G1_gold" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "GLD_SCORED"


def test_audit_clean():
    r = gld.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in gld.selfcheck()
    assert "all_passed" not in gld.audit("s")
