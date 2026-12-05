"""benchmark_maintenance_debt_probe 只读探针回归测试（2026-12-03 Safari 第一百一十四轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import benchmark_maintenance_debt_probe as bmd


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = bmd.selfcheck()
    assert r["flag"] == "BMD_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = bmd.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "maintenance_debt_disclosed", "debt_assumed_absent",
        "staleness_rechecked", "staleness_unchecked",
        "continuous_validation", "one_time_validation",
        "budget_in_spec", "budget_omitted",
        "post_repair_reported", "post_repair_hidden",
        "rejected_valid_solutions", "rejection_unmeasured",
        "repairs_traceable", "repairs_untraceable",
    }
    assert want <= set(bmd._A)
    for key in want:
        assert bmd._A[key][0].startswith("BMD.")


@pytest.mark.parametrize("fn,args", [
    (bmd.check_maintenance_debt, ("s", True, False)),
    (bmd.check_staleness, ("s", True, False)),
    (bmd.check_continuous_validation, ("s", True, False)),
    (bmd.check_post_repair, ("s", True, False)),
    (bmd.check_rejected_valid, ("s", True, False)),
    (bmd.check_repair_traceability, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.bmd_code != "BMD.INVALID_INPUT"
    assert v.bmd_code not in bmd._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (bmd.check_budget_spec, ("s", True, "maybe")),
    (bmd.check_budget_spec, ("s", True, "partial")),
    (bmd.check_budget_spec, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).bmd_code == "BMD.INVALID_INPUT"


def test_no_is_gap_not_invalid():
    assert bmd.check_budget_spec("s", True, "no").bmd_code == "BMD.BUDGET_OMITTED"
    assert bmd.check_budget_spec("s", True, "yes").bmd_code == "BMD.BUDGET_IN_SPEC"


def test_int_as_bool_rejected():
    assert bmd.check_maintenance_debt("s", 1, True).bmd_code == "BMD.INVALID_INPUT"


def test_audit_boundary():
    r = bmd.audit("s", debt_disclosed=False, rechecked=False)
    assert r["ok"] is False
    assert "V1_maintenance_debt" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "BMD_SCORED"


def test_audit_clean():
    r = bmd.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in bmd.selfcheck()
    assert "all_passed" not in bmd.audit("s")
