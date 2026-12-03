"""memory_snapshot_integrity_probe 只读探针回归测试（2026-12-03 MemT-1.0 官方仓库阅鉴借鉴）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import memory_snapshot_integrity_probe as msi


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = msi.selfcheck()
    assert r["flag"] == "MSI_PROBE_SCORED"
    assert r["passed"] == r["n"] == 15
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    assert msi.selfcheck()[key] is BOUNDARY[key]


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_audit_boundary(key):
    assert msi.audit("x")[key] is BOUNDARY[key]


def test_audit_clean_and_flag():
    a = msi.audit("x")
    assert a["ok"] is True
    assert a["flag"] == "MSI_SCORED"
    assert a["gaps"] == []
    assert len(a["checks"]) == 7


def test_v1_identity_bound():
    assert msi.check_identity_bound("x", True, 5).msi_code == "MSI.IDENTITY_BOUND"
    assert msi.check_identity_bound("x", True, 2).msi_code == "MSI.IDENTITY_UNBOUND"
    assert msi.check_identity_bound("x", False, 0).msi_code == "MSI.IDENTITY_BOUND"


def test_v2_path_scrubbed():
    assert msi.check_path_scrubbed("x", True, True, True).msi_code == "MSI.PATH_SCRUBBED"
    assert msi.check_path_scrubbed("x", True, True, False).msi_code == "MSI.PATH_UNSCRUBBED"
    assert msi.check_path_scrubbed("x", True, False, True).msi_code == "MSI.PATH_UNSCRUBBED"
    assert msi.check_path_scrubbed("x", False, False, False).msi_code == "MSI.PATH_SCRUBBED"


def test_v3_atomic_no_overwrite():
    assert msi.check_atomic_no_overwrite("x", True, True, True).msi_code == "MSI.ATOMIC_NO_OVERWRITE"
    assert msi.check_atomic_no_overwrite("x", True, True, False).msi_code == "MSI.DESTRUCTIVE_OVERWRITE"
    assert msi.check_atomic_no_overwrite("x", True, False, True).msi_code == "MSI.DESTRUCTIVE_OVERWRITE"
    assert msi.check_atomic_no_overwrite("x", False, False, False).msi_code == "MSI.ATOMIC_NO_OVERWRITE"


def test_v4_schema_exact():
    assert msi.check_schema_exact("x", True, "yes").msi_code == "MSI.SCHEMA_EXACT"
    assert msi.check_schema_exact("x", True, "no").msi_code == "MSI.SCHEMA_MISMATCH"
    assert msi.check_schema_exact("x", False, "no").msi_code == "MSI.SCHEMA_EXACT"


def test_v5_finite_enforced():
    assert msi.check_finite_enforced("x", True, True).msi_code == "MSI.FINITE_ENFORCED"
    assert msi.check_finite_enforced("x", True, False).msi_code == "MSI.NONFINITE_ACCEPTED"
    assert msi.check_finite_enforced("x", False, False).msi_code == "MSI.FINITE_ENFORCED"


def test_v6_validate_before_mutate():
    assert msi.check_validate_before_mutate("x", True, True).msi_code == "MSI.VALIDATE_BEFORE_MUTATE"
    assert msi.check_validate_before_mutate("x", True, False).msi_code == "MSI.MUTATE_BEFORE_VALIDATE"
    assert msi.check_validate_before_mutate("x", False, False).msi_code == "MSI.VALIDATE_BEFORE_MUTATE"


def test_v7_client_server_identity():
    assert msi.check_client_server_identity("x", True, True).msi_code == "MSI.CLIENT_SERVER_IDENTITY_CONSISTENT"
    assert msi.check_client_server_identity("x", True, False).msi_code == "MSI.CLIENT_SERVER_IDENTITY_MISMATCH"
    assert msi.check_client_server_identity("x", False, False).msi_code == "MSI.CLIENT_SERVER_IDENTITY_CONSISTENT"


def test_invalid_bool_enum_int():
    assert msi.check_identity_bound("x", 1, 5).msi_code == "MSI.INVALID_INPUT"
    assert msi.check_finite_enforced("x", "yes", True).msi_code == "MSI.INVALID_INPUT"
    assert msi.check_schema_exact("x", True, "maybe").msi_code == "MSI.INVALID_INPUT"
    assert msi.check_schema_exact("x", True, "partial").msi_code == "MSI.INVALID_INPUT"
    assert msi.check_identity_bound("x", True, -1).msi_code == "MSI.INVALID_INPUT"
    assert msi.check_identity_bound("x", True, True).msi_code == "MSI.INVALID_INPUT"


def test_audit_detects_gaps():
    a = msi.audit("x", binding_factors=2, symlink_rejected=False, finite_checked=False)
    assert a["ok"] is False
    assert "V1_identity_bound" in a["gaps"]
    assert "V2_path_scrubbed" in a["gaps"]
    assert "V5_finite_enforced" in a["gaps"]


def test_audit_invalid_partial_only_affects_v4():
    a = msi.audit("x", schema_scope="partial")
    assert a["ok"] is False
    assert a["checks"]["V4_schema_exact"]["msi_code"] == "MSI.INVALID_INPUT"
    assert a["checks"]["V1_identity_bound"]["msi_code"] == "MSI.IDENTITY_BOUND"
