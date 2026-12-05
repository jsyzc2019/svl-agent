"""trustworthy_verdict_probe 只读探针回归测试（2026-12-03 Safari 第九十七轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import trustworthy_verdict_probe as tvr


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = tvr.selfcheck()
    assert r["flag"] == "TVR_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = tvr.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "joint_rate_reported", "single_axis_reported",
        "determinism_not_reliability", "determinism_as_reliability",
        "ceiling_derived", "ceiling_ignored",
        "item_specific", "model_level_overgeneralized",
        "noise_position_decomposed", "loss_undecomposed",
        "all_cells_reported", "best_cell_reported",
        "paradigm_upgrade_tested", "prompt_only_intervention",
    }
    assert want <= set(tvr._A)
    for key in want:
        assert tvr._A[key][0].startswith("TVR.")


@pytest.mark.parametrize("fn,args", [
    (tvr.check_joint_rate, ("s", True, False)),
    (tvr.check_determinism_reliability, ("s", True, False)),
    (tvr.check_accuracy_ceiling, ("s", True, False)),
    (tvr.check_item_granularity, ("s", True, False)),
    (tvr.check_loss_decomposition, ("s", True, False)),
    (tvr.check_paradigm_upgrade, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.tvr_code != "TVR.INVALID_INPUT"
    assert v.tvr_code not in tvr._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (tvr.check_cell_scope, ("s", True, "maybe")),
    (tvr.check_cell_scope, ("s", True, "partial")),
    (tvr.check_cell_scope, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).tvr_code == "TVR.INVALID_INPUT"


def test_no_is_gap_not_invalid():
    assert tvr.check_cell_scope("s", True, "no").tvr_code == "TVR.BEST_CELL_REPORTED"
    assert tvr.check_cell_scope("s", True, "yes").tvr_code == "TVR.ALL_CELLS_REPORTED"


def test_int_as_bool_rejected():
    assert tvr.check_joint_rate("s", 1, True).tvr_code == "TVR.INVALID_INPUT"


def test_audit_boundary():
    r = tvr.audit("s", multidim_measured=True, joint_reported=False)
    assert r["ok"] is False
    assert "V1_joint" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "TVR_SCORED"


def test_audit_clean():
    r = tvr.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in tvr.selfcheck()
    assert "all_passed" not in tvr.audit("s")
