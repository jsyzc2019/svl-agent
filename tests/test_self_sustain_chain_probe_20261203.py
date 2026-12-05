"""self_sustain_chain_probe 只读探针测试（2026-12-03，操作 RD-2）。"""
import pytest

from svagent.self_sustain_chain_probe import (
    check_append_only_heartbeat, check_monitor_never_sleeps, check_restart_cap,
    check_nap_respects_deadline, check_circuit_breaker,
    check_dispatch_primary_schedule_fallback, check_expected_vs_created,
    check_idle_disable_guard, audit, selfcheck, _A,
)


def _assert_boundary(v):
    assert v["verdict_unchanged"] is True
    assert v["consumed"] is False
    assert v["is_gate_verdict"] is False
    assert v["ambient_still_zero"] is True


# ---------- S1 append-only ----------
def test_s1_erased_history_gap():
    assert check_append_only_heartbeat("t", 100, 90)["code"] == _A["gap"]
    assert check_append_only_heartbeat("t", 100, 100)["code"] == _A["clean"]
    assert check_append_only_heartbeat("t", 100, 110)["code"] == _A["clean"]


# ---------- S2 monitor never sleeps ----------
def test_s2_monitor_slept_gap():
    assert check_monitor_never_sleeps("t", True, False)["code"] == _A["gap"]
    assert check_monitor_never_sleeps("t", True, True)["code"] == _A["clean"]
    assert check_monitor_never_sleeps("t", False, False)["code"] == _A["clean"]


def test_s2_str_rejected():
    assert check_monitor_never_sleeps("t", "yes", True)["code"] == _A["invalid"]


# ---------- S3 restart cap ----------
def test_s3_over_cap():
    assert check_restart_cap("t", 3, 2)["code"] == _A["gap"]
    assert check_restart_cap("t", 2, 2)["code"] == _A["clean"]


@pytest.mark.parametrize("r,c", [("3", 2), (True, 2), (3, "2")])
def test_s3_literal_rejected(r, c):
    assert check_restart_cap("t", r, c)["code"] == _A["invalid"]


# ---------- S4 nap deadline ----------
def test_s4_nap_crosses_deadline():
    assert check_nap_respects_deadline("t", 9, 7)["code"] == _A["gap"]
    assert check_nap_respects_deadline("t", 5, 7)["code"] == _A["clean"]


# ---------- S5 circuit breaker ----------
def test_s5_no_circuit_gap():
    assert check_circuit_breaker("t", 6, 6, False)["code"] == _A["gap"]
    assert check_circuit_breaker("t", 6, 6, True)["code"] == _A["clean"]
    assert check_circuit_breaker("t", 2, 6, False)["code"] == _A["clean"]


def test_s5_bool_as_int_rejected():
    assert check_circuit_breaker("t", True, 6, True)["code"] == _A["invalid"]


# ---------- S6 trigger redundancy ----------
def test_s6_both_required():
    assert check_dispatch_primary_schedule_fallback("t", True, True)["code"] == _A["clean"]
    assert check_dispatch_primary_schedule_fallback("t", False, True)["code"] == _A["gap"]
    assert check_dispatch_primary_schedule_fallback("t", True, False)["code"] == _A["gap"]


# ---------- S7 expected vs created ----------
def test_s7_missing_ticks():
    r = check_expected_vs_created("t", 24, 18)
    assert r["code"] == _A["gap"] and r["missing"] == 6
    assert check_expected_vs_created("t", 24, 24)["code"] == _A["clean"]


# ---------- S8 idle disable guard ----------
def test_s8_idle_no_keepalive():
    assert check_idle_disable_guard("t", 60, False)["code"] == _A["gap"]
    assert check_idle_disable_guard("t", 60, True)["code"] == _A["clean"]
    assert check_idle_disable_guard("t", 10, False)["code"] == _A["clean"]


# ---------- audit + selfcheck ----------
def test_audit_clean_and_gap():
    a = audit("clean")
    assert a["ok"] is True and a["gaps"] == [] and a["flag"] == "SELF_SUSTAIN_SCORED"
    _assert_boundary(a)
    g = audit("bad", historical_lines=100, current_lines=90, quiet_hours=True,
              base_monitor_active=False, expected_slots=24, created_runs=12)
    assert g["ok"] is False
    assert "S1_append_only" in g["gaps"] and "S2_monitor_never_sleeps" in g["gaps"]
    assert "S7_expected_vs_created" in g["gaps"]
    assert "all_passed" not in g


def test_selfcheck_all_detected():
    r = selfcheck()
    assert r["flag"] == _A["selfcheck_ok"]
    assert r["passed"] == r["n"] == 13
    _assert_boundary(r)
