import target_gate as dew


def test_repeat_failure_must_alert():
    evs = [{"check_id": "g", "ok": False}, {"check_id": "g", "ok": False}]
    r = dew.evaluate_drift(evs, window=5, repeat_threshold=2)
    assert r["status"] == "DRIFT_DETECTED", r
    assert any(a["code"] == "D1_REPEAT_FAILURE" for a in r["alerts"]), r
