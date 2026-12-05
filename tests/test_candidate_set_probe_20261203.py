"""candidate_set_probe 只读探针回归测试（2026-12-03 Safari 第八十二轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import candidate_set_probe as cse


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = cse.selfcheck()
    assert r["flag"] == "CSE_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = cse.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "candidate_set_sensitivity_tested", "candidate_set_sensitivity_untested",
        "chance_control_present", "chance_control_absent",
        "readout_disclosed", "readout_undisclosed",
        "both_orders_queried", "single_order_position_bias",
        "dominated_candidate_eliminated", "dominated_decoy_retained",
        "invariance_proven", "invariance_unproven",
        "reward_contamination_disclosed", "reward_contamination_hidden",
    }
    assert want <= set(cse._A)
    for key in want:
        assert cse._A[key][0].startswith("CSE.")


@pytest.mark.parametrize("fn,args", [
    (cse.check_candidate_set_sensitivity, ("s", True, False)),
    (cse.check_chance_control, ("s", True, False)),
    (cse.check_two_order, ("s", True, False)),
    (cse.check_dominated_elimination, ("s", True, False)),
    (cse.check_invariance_proof, ("s", True, False)),
    (cse.check_reward_contamination, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.cse_code != "CSE.INVALID_INPUT"
    assert v.cse_code not in cse._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (cse.check_readout_disclosure, ("s", True, "maybe")),
    (cse.check_readout_disclosure, ("s", True, "partial")),
    (cse.check_readout_disclosure, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).cse_code == "CSE.INVALID_INPUT"


def test_readout_no_is_gap_not_invalid():
    assert cse.check_readout_disclosure("s", True, "no").cse_code == "CSE.READOUT_UNDISCLOSED"
    assert cse.check_readout_disclosure("s", True, "yes").cse_code == "CSE.READOUT_DISCLOSED"


def test_int_as_bool_rejected():
    assert cse.check_chance_control("s", 1, True).cse_code == "CSE.INVALID_INPUT"


def test_audit_boundary():
    r = cse.audit("s", listwise_robustness_claimed=True, sensitivity_tested=False)
    assert r["ok"] is False
    assert "A1_candidate_set_sensitivity" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "CSE_SCORED"


def test_audit_clean():
    r = cse.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in cse.selfcheck()
    assert "all_passed" not in cse.audit("s")
