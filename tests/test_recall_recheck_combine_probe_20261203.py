"""recall_recheck_combine_probe 只读探针回归测试（2026-12-03 Safari 第一百一十三轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import recall_recheck_combine_probe as rrc


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = rrc.selfcheck()
    assert r["flag"] == "RRC_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = rrc.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "dual_source_separated", "memory_as_truth",
        "source_decision_measured", "source_decision_absent",
        "recoverability_measured", "storage_as_recovery",
        "difficulty_by_count", "difficulty_by_age",
        "formation_timing_tradeoff", "formation_timing_hidden",
        "cheap_baseline_compared", "cheap_baseline_omitted",
        "task_types_separated", "task_types_pooled",
    }
    assert want <= set(rrc._A)
    for key in want:
        assert rrc._A[key][0].startswith("RRC.")


@pytest.mark.parametrize("fn,args", [
    (rrc.check_dual_source, ("s", True, False)),
    (rrc.check_source_decision, ("s", True, False)),
    (rrc.check_difficulty, ("s", True, False)),
    (rrc.check_formation_timing, ("s", True, False)),
    (rrc.check_cheap_baseline, ("s", True, False)),
    (rrc.check_task_types, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.rrc_code != "RRC.INVALID_INPUT"
    assert v.rrc_code not in rrc._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (rrc.check_recoverability, ("s", True, "maybe")),
    (rrc.check_recoverability, ("s", True, "partial")),
    (rrc.check_recoverability, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).rrc_code == "RRC.INVALID_INPUT"


def test_no_is_gap_not_invalid():
    assert rrc.check_recoverability("s", True, "no").rrc_code == "RRC.STORAGE_AS_RECOVERY"
    assert rrc.check_recoverability("s", True, "yes").rrc_code == "RRC.RECOVERABILITY_MEASURED"


def test_int_as_bool_rejected():
    assert rrc.check_dual_source("s", 1, True).rrc_code == "RRC.INVALID_INPUT"


def test_audit_boundary():
    r = rrc.audit("s", sources_separated=False, source_scope="no")
    assert r["ok"] is False
    assert "V1_dual_source" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "RRC_SCORED"


def test_audit_clean():
    r = rrc.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in rrc.selfcheck()
    assert "all_passed" not in rrc.audit("s")
