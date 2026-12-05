"""benchmark_task_validity_probe 只读探针回归测试（2026-12-03 Safari 第一百二十三轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import benchmark_task_validity_probe as bla


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = bla.selfcheck()
    assert r["flag"] == "BLA_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = bla.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "task_level_audited", "aggregate_only",
        "architecture_stratified", "architecture_pooled",
        "defect_direction_separated", "defect_direction_pooled",
        "checklist_aligned", "checklist_mismatch",
        "harness_audited", "harness_unaudited",
        "isolation_repaired", "shared_container_unfixed",
        "ceiling_reestimated", "ceiling_as_capability",
    }
    assert want <= set(bla._A)
    for key in want:
        assert bla._A[key][0].startswith("BLA.")


@pytest.mark.parametrize("fn,args", [
    (bla.check_tripartite_alignment, ("s", True, False)),
    (bla.check_defect_direction, ("s", True, False)),
    (bla.check_checklist_alignment, ("s", True, False)),
    (bla.check_harness_audit, ("s", True, False)),
    (bla.check_isolation_repair, ("s", True, False)),
    (bla.check_ceiling_reestimate, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.bla_code != "BLA.INVALID_INPUT"
    assert v.bla_code not in bla._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (bla.check_architecture_stratification, ("s", True, "maybe")),
    (bla.check_architecture_stratification, ("s", True, "partial")),
    (bla.check_architecture_stratification, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).bla_code == "BLA.INVALID_INPUT"


def test_no_is_gap_not_invalid():
    assert bla.check_architecture_stratification("s", True, "no").bla_code == "BLA.ARCHITECTURE_POOLED"
    assert bla.check_architecture_stratification("s", True, "yes").bla_code == "BLA.ARCHITECTURE_STRATIFIED"


def test_int_as_bool_rejected():
    assert bla.check_tripartite_alignment("s", 1, True).bla_code == "BLA.INVALID_INPUT"


def test_audit_boundary():
    r = bla.audit("s", task_level_audited=False, direction_separated=False)
    assert r["ok"] is False
    assert "V1_tripartite_alignment" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "BLA_SCORED"


def test_audit_clean():
    r = bla.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in bla.selfcheck()
    assert "all_passed" not in bla.audit("s")
