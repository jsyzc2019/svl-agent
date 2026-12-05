"""contract_explicit_evaluation_probe 只读探针回归测试（2026-12-03 Safari 第一百二十轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import contract_explicit_evaluation_probe as cev


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = cev.selfcheck()
    assert r["flag"] == "CEV_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = cev.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "contract_declared", "contract_implicit",
        "reversal_measured", "single_contract",
        "survivors_identified", "survivors_unknown",
        "scope_certified", "scope_unbounded",
        "hedge_applied", "hedge_absent",
        "error_vs_ambiguity", "ambiguity_assumed",
        "withdrawal_conditions", "certificate_unconditional",
    }
    assert want <= set(cev._A)
    for key in want:
        assert cev._A[key][0].startswith("CEV.")


@pytest.mark.parametrize("fn,args", [
    (cev.check_contract_declared, ("s", True, False)),
    (cev.check_reversal, ("s", True, False)),
    (cev.check_survivors, ("s", True, False)),
    (cev.check_hedge, ("s", True, False)),
    (cev.check_error_vs_ambiguity, ("s", True, False)),
    (cev.check_withdrawal, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.cev_code != "CEV.INVALID_INPUT"
    assert v.cev_code not in cev._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (cev.check_scope, ("s", True, "maybe")),
    (cev.check_scope, ("s", True, "partial")),
    (cev.check_scope, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).cev_code == "CEV.INVALID_INPUT"


def test_no_is_gap_not_invalid():
    assert cev.check_scope("s", True, "no").cev_code == "CEV.SCOPE_UNBOUNDED"
    assert cev.check_scope("s", True, "yes").cev_code == "CEV.SCOPE_CERTIFIED"


def test_int_as_bool_rejected():
    assert cev.check_contract_declared("s", 1, True).cev_code == "CEV.INVALID_INPUT"


def test_audit_boundary():
    r = cev.audit("s", contract_declared=False, reversal_measured=False)
    assert r["ok"] is False
    assert "V1_contract_declared" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "CEV_SCORED"


def test_audit_clean():
    r = cev.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in cev.selfcheck()
    assert "all_passed" not in cev.audit("s")
