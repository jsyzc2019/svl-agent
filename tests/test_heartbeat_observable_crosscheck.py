"""L2 心跳可观测性交叉对账探针测试（§4S167+，prereg SHA 0aeb0b02… 编译产物）。"""
import pytest

from svagent.heartbeat_observable_crosscheck import (
    check_heartbeat_observable_crosscheck, live_regression,
)
import svagent


RUNS = [
    {"id": 100, "event": "schedule", "conclusion": "success", "created_at": "2026-11-29T00:00:00Z"},
    {"id": 101, "event": "schedule", "conclusion": "success", "created_at": "2026-11-29T01:00:00Z"},
]
BEATS = [
    {"at": "x", "woken_by": "github_actions:run=100:utc=x"},
    {"at": "y", "woken_by": "github_actions:run=101:utc=y"},
]


def test_live_regression_matches_locked_expectation():
    r = live_regression()
    assert r["flag"] == "L2_HEARTBEAT_OBSERVABLE"
    assert r["paired_ok"] == 9
    assert r["runner_fault"] == 0
    assert r["run_no_heartbeat"] == 3
    assert r["orphan"] == 0
    assert r["runner_fault_hypothesis"] == "EXCLUDED"
    assert r["schedule_gap_cause"] == "UNDETERMINED_BY_THIS_CROSSCHECK"


def test_live_regression_boundary_fields():
    r = live_regression()
    assert r["verdict_unchanged"] is True and r["ambient_still_zero"] is True
    assert r["consumed"] is False and r["is_gate_verdict"] is False


def test_failed_run_is_runner_fault_not_schedule_skip():
    runs = [{"id": 100, "conclusion": "failure", "created_at": "2026-11-29T00:00:00Z"}]
    beats = [{"at": "x", "woken_by": "github_actions:run=100:utc=x"}]
    v = check_heartbeat_observable_crosscheck(runs, beats)
    assert v.counts["RUNNER_FAULT"] == 1
    assert v.runner_fault_hypothesis == "CONFIRMED"
    # 故障run的心跳被吸收，不误判为孤儿
    assert v.counts["ORPHAN_HEARTBEAT"] == 0
    assert v.counts["ABSORBED_BY_FAULT"] == 1


def test_orphan_heartbeat_flagged():
    v = check_heartbeat_observable_crosscheck(RUNS, BEATS + [
        {"at": "z", "woken_by": "github_actions:run=999:utc=z"}])
    assert v.counts["ORPHAN_HEARTBEAT"] == 1
    # 守恒被孤儿心跳打破 → 仍守恒(孤儿也是心跳侧一类)，flag 仍可观测
    assert v.flag == "L2_HEARTBEAT_OBSERVABLE"


def test_anchor_missing_degrades():
    v = check_heartbeat_observable_crosscheck(RUNS, BEATS + [
        {"at": "z", "woken_by": "manual:no-run-anchor"}])
    assert v.counts["ANCHOR_MISSING"] == 1
    # 锚提取率仍>0，守恒成立 → 可观测但记录了缺失
    assert v.flag == "L2_HEARTBEAT_OBSERVABLE"


def test_all_anchors_missing_is_incomplete():
    v = check_heartbeat_observable_crosscheck(RUNS, [
        {"at": "x", "woken_by": "manual:no-anchor"},
        {"at": "y", "woken_by": "manual:no-anchor"},
    ])
    assert v.flag == "L2_INCOMPLETE"


def test_empty_signals_incomplete():
    v = check_heartbeat_observable_crosscheck([], [])
    assert v.flag == "L2_INCOMPLETE"
    assert v.counts["PAIRED_OK"] == 0


def test_run_no_heartbeat_is_gap_not_fault():
    v = check_heartbeat_observable_crosscheck(RUNS, BEATS[:1])
    assert v.counts["RUN_NO_HEARTBEAT"] == 1
    assert v.counts["RUNNER_FAULT"] == 0
    assert v.runner_fault_hypothesis == "EXCLUDED"


def test_count_conservation():
    v = check_heartbeat_observable_crosscheck(RUNS, BEATS)
    hb = (v.counts["PAIRED_OK"] + v.counts["ORPHAN_HEARTBEAT"]
          + v.counts["ANCHOR_MISSING"] + v.counts["ABSORBED_BY_FAULT"])
    assert hb == 2  # 每条心跳恰好落一类


def test_lazy_import():
    assert callable(svagent.check_heartbeat_observable_crosscheck)
    assert callable(svagent.heartbeat_observable_crosscheck_live_regression)
