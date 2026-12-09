"""P1 阶段 C 三角色分离 + G3 旁路见证专项测试（A8 能力层）。

纪律：真 bool / 受控枚举 / 角色互斥 / 旁路不进 verdict / 六字段固定。
"""
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from life_kernel import role_separation as rs  # noqa: E402
from svagent import g3_witness_gate as gwg  # noqa: E402


# ---------- C1 三角色分离 ----------

def test_rs_audit_all_pass():
    a = rs.audit()
    assert a["rs_code"] == "RS_SCORED"
    assert all(a["checks"].values()) and len(a["checks"]) >= 8


def test_rs_role_enum_only_three():
    for r in ("mutation_role", "lock_role", "witness_role"):
        assert rs.check_role(r)["rs_code"] == "RS.AUTHORIZED_OK"
    for bad in ("admin", "root", "", 1, True, None):
        assert rs.check_role(bad)["rs_code"] == "RS.INVALID_INPUT"


def test_rs_single_role_authorized():
    r = rs.authorize_change(
        target="constitution.json", roles=("mutation_role",), actor="user-A",
        authorizations={"mutation_role": True}, mutation_authorized=True)
    assert r["rs_code"] == "RS.AUTHORIZED_OK"
    assert r["role"] == "mutation_role"
    assert len(r["decision_sha256"]) == 64


def test_rs_role_overlap_rejected():
    r = rs.authorize_change(
        target="constitution.json", roles=("mutation_role", "lock_role"), actor="user-A",
        authorizations={"mutation_role": True, "lock_role": True},
        mutation_authorized=True, lock_authorized=True)
    assert r["rs_code"] == "RS.ROLE_OVERLAP"


def test_rs_all_role_pairs_overlap():
    pairs = [("mutation_role", "lock_role"), ("mutation_role", "witness_role"),
             ("lock_role", "witness_role")]
    for pair in pairs:
        r = rs.authorize_change(
            target="kernel.py", roles=pair, actor="u",
            authorizations={k: True for k in pair},
            mutation_authorized=True, lock_authorized=True, witness_authorized=True)
        assert r["rs_code"] == "RS.ROLE_OVERLAP", pair


def test_rs_no_authorization_rejected():
    r = rs.authorize_change(
        target="constitution.json", roles=("mutation_role",), actor="user-A",
        authorizations={"mutation_role": False}, mutation_authorized=False)
    assert r["rs_code"] == "RS.NO_AUTHORIZATION"


def test_rs_string_bool_rejected():
    r = rs.authorize_change(
        target="constitution.json", roles=("mutation_role",), actor="user-A",
        authorizations={"mutation_role": True}, mutation_authorized="true")
    assert r["rs_code"] == "RS.INVALID_INPUT"


def test_rs_unknown_target_rejected():
    r = rs.authorize_change(
        target="evil.json", roles=("mutation_role",), actor="u",
        authorizations={"mutation_role": True}, mutation_authorized=True)
    assert r["rs_code"] == "RS.INVALID_INPUT"


def test_rs_boundary_fields_fixed():
    a = rs.authorize_change(
        target="authoritative_state.json", roles=("lock_role",), actor="u",
        authorizations={"lock_role": True}, lock_authorized=True)
    for k, v in rs._boundary_fields().items():
        assert a[k] is v


# ---------- C2 G3 旁路见证 ----------

def test_gwg_audit_all_pass():
    a = gwg.audit()
    assert a["witness_status"] == "GWG_SCORED"
    assert all(a["checks"].values()) and len(a["checks"]) >= 10


def test_gwg_bypass_not_wired():
    f = gwg._boundary_fields()
    assert f["wired_into_kernel_main_check"] is False
    assert f["enters_verdict"] is False
    assert f["is_gate_verdict"] is False
    assert f["verdict"] == "GAP_INCONCLUSIVE"


def test_gwg_fail_closed_on_missing_pin():
    assert gwg.fail_closed(False)["witness_status"] == "FAIL_CLOSED"
    assert gwg.fail_closed(False)["verdict_display"] == "INCONCLUSIVE"
    assert gwg.g3_forensic_signal(None)["witness_status"] == "FAIL_CLOSED"


def test_gwg_invalid_pin_rejected():
    assert gwg.compare_pin({"digest_scope": "bad"})["witness_status"] == "GWG.INVALID_INPUT"


def test_gwg_no_false_green_logic():
    mismatch = {**gwg._mk("x", gwg._A["mismatch"])}
    r = gwg.no_false_green(True, mismatch)
    assert r["witness_status"] == "NO_FALSE_GREEN"
    ok = {**gwg._mk("x", gwg._A["ok"])}
    assert gwg.no_false_green(True, ok)["witness_status"] == "G3_WITNESS_OK"


def test_gwg_bool_type_guard():
    assert gwg.no_false_green("true", {})["witness_status"] == "GWG.INVALID_INPUT"
    assert gwg.fail_closed("true")["witness_status"] == "GWG.INVALID_INPUT"


def test_gwg_real_pin_normal_repo_ok():
    pin_path = os.path.join(
        os.path.expanduser("~"), ".codebuddy", "artifact",
        "2f8a7d30-9c21-4f0b-1d81-a542e3f19000", "p1_phaseB_pin", "offline_pin_20261209.json")
    if not os.path.exists(pin_path):
        pytest.skip("仓外 pin 本体不在本环境（属正常：pin 由用户/Agent 带外保管）")
    pin = json.load(open(pin_path, encoding="utf-8"))
    r = gwg.g3_forensic_signal(pin, in_repo_verify_ok=True, repo_root=ROOT)
    assert r["witness_status"] == "G3_WITNESS_OK"
    assert r["components"]["compare_pin"]["mismatch_count"] == 0


def test_gwg_signal_boundary_stays_fixed():
    r = gwg.g3_forensic_signal(None)
    for k in ("enters_verdict", "is_gate_verdict", "wired_into_kernel_main_check"):
        assert r[k] is False
