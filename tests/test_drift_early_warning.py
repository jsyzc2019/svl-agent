# -*- coding: utf-8 -*-
"""DEW 漂移早期预警探针测试（§4S894 原型 v0）。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from svagent.drift_early_warning_probe import evaluate_drift, normalize_events  # noqa: E402


def _ev(cid, ok, obj="", step=None, ts=""):
    e = {"check_id": cid, "ok": ok, "obj": obj, "ts": ts}
    if step is not None:
        e["step"] = step
    return e


def test_01_no_live_input():
    r = evaluate_drift([])
    assert r["status"] == "NO_LIVE_INPUT"
    assert r["alerts"] == []
    assert r["verdict_unchanged"] is True and r["enters_verdict"] is False


def test_02_repeat_failure_must_alert():
    evs = [_ev("gate_x", False, step=i) for i in range(2)]
    r = evaluate_drift(evs, window=5, repeat_threshold=2)
    codes = [a["code"] for a in r["alerts"]]
    assert "D1_REPEAT_FAILURE" in codes, r
    assert r["status"] == "DRIFT_DETECTED"


def test_03_single_failure_below_threshold_no_alert():
    evs = [_ev("gate_a", True), _ev("gate_b", False), _ev("gate_c", True)]
    r = evaluate_drift(evs, window=5, repeat_threshold=2)
    assert r["status"] == "NO_SIGNAL", r


def test_04_fail_rate_spike_alert():
    # 前窗全成功、紧邻后窗全失败：ΔFR=1.0 > delta=0.2（相邻不重叠窗口）
    ok_run = [_ev(f"ok_{i}", True) for i in range(15)]
    bad_run = [_ev(f"bad_{i}", False) for i in range(5)]
    r = evaluate_drift(ok_run + bad_run, window=5, delta=0.2)
    codes = [a["code"] for a in r["alerts"]]
    assert "D2_FAIL_RATE_SPIKE" in codes, r


def test_04b_gradual_noise_below_delta_no_spike():
    evs = ([_ev(f"ok_{i}", True) for i in range(9)] + [_ev("m", False)]
           + [_ev(f"ok2_{i}", True) for i in range(5)] + [_ev("m2", False)])
    r = evaluate_drift(evs, window=5, delta=0.2)
    assert "D2_FAIL_RATE_SPIKE" not in [a["code"] for a in r["alerts"]], r


def test_05_rework_alert_ok_then_fail_same_obj():
    evs = [_ev("gate_y", True, obj="obj1"), _ev("gate_y", False, obj="obj1")]
    r = evaluate_drift(evs, window=5)
    codes = [a["code"] for a in r["alerts"]]
    assert "D3_REWORK" in codes, r


def test_06_rework_requires_same_obj():
    evs = [_ev("gate_y", True, obj="obj1"), _ev("gate_y", False, obj="obj2")]
    r = evaluate_drift(evs, window=5)
    assert r["status"] == "NO_SIGNAL", r


def test_07_invalid_events_counted_not_assumed():
    evs = ["junk", {"check_id": 1, "ok": True}, _ev("g", True)]
    norm, invalid = normalize_events(evs)
    assert invalid == 2 and len(norm) == 1


def test_08_sorting_by_step_not_input_order():
    evs = [_ev("b", False, step=1), _ev("a", False, step=0)]
    norm, _ = normalize_events(evs)
    assert [e["check_id"] for e in norm] == ["a", "b"]


def test_09_repair_success_clears_repeat_only_after_repair():
    # 失败两次触发 D1；随后修复成功；返工判据只在再次失败时触发
    evs = [_ev("g", False), _ev("g", False), _ev("g", True)]
    r = evaluate_drift(evs, window=5)
    codes = [a["code"] for a in r["alerts"]]
    assert "D1_REPEAT_FAILURE" in codes and "D3_REWORK" not in codes
    evs2 = evs + [_ev("g", False)]
    r2 = evaluate_drift(evs2, window=5)
    codes2 = [a["code"] for a in r2["alerts"]]
    assert "D3_REWORK" in codes2


def test_10_six_fields_constant_on_every_status():
    for evs in ([], [_ev("g", True)], [_ev("g", False), _ev("g", False)]):
        r = evaluate_drift(evs)
        assert r["verdict_unchanged"] is True
        assert r["consumed"] is False and r["is_gate_verdict"] is False
        assert r["ambient_still_zero"] is True and r["enters_verdict"] is False
        assert r["never_self_declare_L5"] is True


def test_11_push_receipt_maps_to_closed_push_check():
    # §4S895：回执在语义上关闭原推送失败步，须映射回 ops:PUSH 且 obj 取 supersedes 键
    from tools.run_drift_warning import map_ops
    from svagent.first_unrecovered_failure_gate import first_unrecovered_failure
    rows = [{"action": "PUSH", "status": "REFUSED_BY_GATE",
             "ts": "t1", "digest": "d0" * 8},
            {"action": "PUSH_RECEIPT", "status": "SUCCEEDED", "ts": "t2",
             "supersedes_digest": "d0" * 8, "digest": "d1" * 8}]
    ev, sk = map_ops(rows)
    assert sk == 0 and len(ev) == 2, (ev, sk)
    assert ev[1]["check_id"] == "ops:PUSH" and ev[1]["ok"] is True
    assert ev[1]["obj"] == "d0" * 8 == ev[0]["obj"]
    r = first_unrecovered_failure(ev)
    assert r["status"] == "NO_CRITICAL_FAILURE", r
