"""feedback_compounding_probe 独立测试（QCon Agentic Infra 演讲借鉴，2026-12-02）。
验证四维 GAP 检出 + 字面串拒绝 + 干净放行 + 边界四值 + 不自封 L5。
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from svagent import feedback_compounding_probe as fcp

BASE = dict(subject="sc", feedback_present=True, claims_acceleration=True,
            verified_improvement_carried=True, claims_recursive=True,
            restarts_from_same_state=False, state_carried_forward=True,
            improvement_verified=True, becomes_next_baseline=True,
            cost_minimized=True, quality_constraint_held=True)


def test_dimension_feedback_without_carry():
    r = fcp.check_feedback_not_acceleration("s", True, True, False)
    assert r["fcp_gap"] is True and r["fcp_detail"] == "FEEDBACK_WITHOUT_CARRY"
    assert r["code"] == fcp._A["gap"]


def test_dimension_feedback_no_accel_claim_is_clean():
    r = fcp.check_feedback_not_acceleration("s", True, False, False)
    assert r["fcp_gap"] is False and r["code"] == fcp._A["clean"]


def test_dimension_restart_not_recursive():
    r = fcp.check_no_restart_claim("s", True, True, False)
    assert r["fcp_gap"] is True and r["fcp_detail"] == "RESTART_NOT_RECURSIVE"


def test_dimension_restart_with_state_carried_is_clean():
    r = fcp.check_no_restart_claim("s", True, True, True)
    assert r["fcp_gap"] is False


def test_dimension_verified_not_carried():
    r = fcp.check_verified_becomes_baseline("s", True, False)
    assert r["fcp_gap"] is True and r["fcp_detail"] == "VERIFIED_NOT_CARRIED"


def test_dimension_not_verified_is_clean():
    r = fcp.check_verified_becomes_baseline("s", False, False)
    assert r["fcp_gap"] is False


def test_dimension_cost_without_quality():
    r = fcp.check_quality_constrained_cost("s", True, False)
    assert r["fcp_gap"] is True and r["fcp_detail"] == "COST_WITHOUT_QUALITY"


def test_dimension_quality_held_is_clean():
    r = fcp.check_quality_constrained_cost("s", True, True)
    assert r["fcp_gap"] is False


def test_audit_clean_baseline():
    r = fcp.audit(BASE)
    assert r["code"] == fcp._A["clean"] and r["fcp_gaps"] == []
    assert len(r["fcp_dimensions"]) == 4


def test_audit_multi_gap():
    r = fcp.audit(dict(BASE, verified_improvement_carried=False,
                       becomes_next_baseline=False, quality_constraint_held=False))
    assert r["code"] == fcp._A["gap"] and len(r["fcp_gaps"]) == 3
    assert "FEEDBACK_WITHOUT_CARRY" in r["fcp_gaps"]
    assert "VERIFIED_NOT_CARRIED" in r["fcp_gaps"]
    assert "COST_WITHOUT_QUALITY" in r["fcp_gaps"]


def test_literal_string_rejected():
    for field in ("feedback_present", "claims_recursive",
                  "improvement_verified", "quality_constraint_held"):
        r = fcp.audit(dict(BASE, **{field: "yes"}))
        assert r["code"] == fcp._A["invalid"], field
        assert r["ok"] is False


def test_integer_not_accepted_as_bool():
    r = fcp.audit(dict(BASE, feedback_present=1))
    assert r["code"] == fcp._A["invalid"]


def test_non_dict_claim_rejected():
    assert fcp.audit("not a dict")["code"] == fcp._A["invalid"]


def test_boundary_fields_fixed():
    r = fcp.audit(BASE)
    for k, v in fcp._boundary_fields().items():
        assert r[k] == v
    assert r["consumed"] is False and r["is_gate_verdict"] is False


def test_gap_result_also_boundary_fixed():
    r = fcp.audit(dict(BASE, verified_improvement_carried=False))
    for k, v in fcp._boundary_fields().items():
        assert r[k] == v


def test_selfcheck():
    r = fcp.selfcheck()
    assert r["passed"] == r["total"] == 13
    assert r["flag"] == fcp._A["selfcheck_ok"]


def test_no_selfseal_l5_in_selfcheck():
    r = fcp.selfcheck()
    assert r["consumed"] is False and r["is_gate_verdict"] is False
    assert r["ambient_still_zero"] is True


def test_no_network_no_key_no_write(monkeypatch):
    import socket
    def deny(*a, **k):
        raise AssertionError("network call blocked")
    monkeypatch.setattr(socket, "socket", deny)
    r = fcp.audit(BASE)
    assert r["code"] == fcp._A["clean"]
