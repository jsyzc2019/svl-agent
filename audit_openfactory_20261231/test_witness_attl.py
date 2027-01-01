import target_gate as attl
from datetime import date


def test_expired_attest_must_be_flagged():
    m = {"captured_at": "2026-01-01T00:00:00Z", "attested_files": [
        {"target": "a/x.json", "on": "2027-06-01"},
        {"target": "b/y.json"},
        "garbage",
    ]}
    r = attl.evaluate_attest_ttl(m, date(2027, 6, 30))
    assert r["status"] == "EXPIRED_PRESENT", r
    assert r["expired"] == 1 and r["expired_targets"] == ["b/y.json"], r
    assert r["invalid"] == 1, r
