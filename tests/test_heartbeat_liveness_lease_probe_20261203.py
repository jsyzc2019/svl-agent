"""heartbeat_liveness_lease_probe 只读探针测试（2026-12-03，操作 RD-2）。

纪律：只验探针能否检出反例（可证伪）+ 边界四值 + 字面串/bool 伪装拒绝；
不进判定、不自封 L5、不改被评 judge。
"""
from datetime import datetime

import pytest

from svagent.heartbeat_liveness_lease_probe import (
    check_monotonic_lease, check_alert_threshold, check_dual_channel_liveness,
    check_loop_detection, check_restart_storm, audit, selfcheck, _A,
)

BOUNDARY = ("verdict_unchanged", "consumed", "is_gate_verdict", "ambient_still_zero")


def _assert_boundary(v):
    assert v["verdict_unchanged"] is True
    assert v["consumed"] is False
    assert v["is_gate_verdict"] is False
    assert v["ambient_still_zero"] is True


# ---------- M1 单调租约 ----------
def test_m1_clean_monotonic():
    v = check_monotonic_lease("t", ("2026-12-03T00:00:00Z", "2026-12-03T01:00:00Z"), 7200,
                              now=datetime(2026, 12, 3, 1, 30, 0))
    assert v["code"] == _A["clean"] and v["ok"] is True
    _assert_boundary(v)


def test_m1_regressed_detected():
    v = check_monotonic_lease("t", ("2026-12-03T02:00:00Z", "2026-12-03T01:00:00Z"), 7200)
    assert v["code"] == _A["gap"] and v["regressed"] == 1


def test_m1_over_lease_detected():
    v = check_monotonic_lease("t", ("2026-12-03T00:00:00Z", "2026-12-03T05:00:00Z"), 3600)
    assert v["code"] == _A["gap"] and v["over_lease"] == 1


def test_m1_bad_timestamp_invalid():
    assert check_monotonic_lease("t", ("not-a-time",), 3600)["code"] == _A["invalid"]


# ---------- M2 告警阈值 ----------
def test_m2_tolerates_one_miss():
    assert check_alert_threshold("t", 60, 180)["ok"] is True
    assert check_alert_threshold("t", 60, 60)["code"] == _A["gap"]


@pytest.mark.parametrize("p,th", [("60", 180), (60, "180"), (True, 180)])
def test_m2_literal_rejected(p, th):
    assert check_alert_threshold("t", p, th)["code"] == _A["invalid"]


# ---------- M3 双通道 ----------
def test_m3_single_channel_gap():
    assert check_dual_channel_liveness("t", 1)["code"] == _A["gap"]
    assert check_dual_channel_liveness("t", 2)["code"] == _A["clean"]


# ---------- M4 循环检测 ----------
def test_m4_loop_unchecked_gap():
    assert check_loop_detection("t", 3, 3, False)["code"] == _A["gap"]
    assert check_loop_detection("t", 3, 3, True)["code"] == _A["clean"]
    assert check_loop_detection("t", 2, 3, False)["code"] == _A["clean"]


def test_m4_bool_as_int_rejected():
    assert check_loop_detection("t", True, 3, True)["code"] == _A["invalid"]
    assert check_loop_detection("t", 3, 3, "yes")["code"] == _A["invalid"]


# ---------- M5 restart storm ----------
def test_m5_storm_unchecked_gap():
    assert check_restart_storm("t", 5, 4, False)["code"] == _A["gap"]
    assert check_restart_storm("t", 5, 4, True)["code"] == _A["clean"]


# ---------- audit 汇总 ----------
def test_audit_clean_and_gap():
    a = audit("clean")
    assert a["ok"] is True and a["gaps"] == [] and a["flag"] == "LIVENESS_LEASE_SCORED"
    _assert_boundary(a)
    g = audit("bad", channels_observed=1, consecutive_identical=3,
              loop_detection_enabled=False, restarts_1h=9, storm_detection_enabled=False)
    assert g["ok"] is False and "M3_dual_channel" in g["gaps"]
    assert "M4_loop_detection" in g["gaps"] and "M5_restart_storm" in g["gaps"]
    assert "all_passed" not in g


# ---------- selfcheck 可证伪 ----------
def test_selfcheck_all_detected():
    r = selfcheck()
    assert r["flag"] == _A["selfcheck_ok"]
    assert r["passed"] == r["n"] == 14
    _assert_boundary(r)
