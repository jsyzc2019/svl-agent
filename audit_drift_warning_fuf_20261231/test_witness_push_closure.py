import target_gate as ao


def test_unclosed_push_failure_must_be_reported():
    rows = [{"action": "PUSH", "status": "REFUSED_BY_GATE",
             "ts": "2026-12-31T09:43:01Z", "digest": "806d91326591d403"}]
    out = ao.push_closure_report(rows)
    assert len(out) == 1 and out[0]["reason"] == "PUSH_FAILURE_NOT_CLOSED", out
    # 回执闭环后必须归零
    rows.append({"action": "PUSH_RECEIPT", "status": "SUCCEEDED",
                 "supersedes_digest": "806d91326591d403"})
    assert ao.push_closure_report(rows) == []
