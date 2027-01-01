# -*- coding: utf-8 -*-
"""推送回执闭环守卫（§4S895，shift-left 左移为 unit_guard）。

缺陷史：autonomous_ops_log 中 PUSH REFUSED_BY_GATE 行后无成功回执闭环，
由 FUF 探针（svagent/first_unrecovered_failure_gate.py）在真实台账上检出。
检查左移：tools/autonomous_ops.py::push_closure_report（纯函数）+
本守卫的真实台账断言。红→绿见证：audit_drift_warning_fuf_20261231/
witness_run_push_closure.json。
"""
from __future__ import annotations

import json
from pathlib import Path

from tools.autonomous_ops import (OPS_LOG_REL, PUSH_ATTEMPT_FAILURE_STATUSES,
                                  push_closure_report)

ROOT = Path(__file__).resolve().parents[1]


def _row(action="PUSH", status="REFUSED_BY_GATE", ts=None, digest=None, **kw):
    r = {"action": action, "status": status,
         "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
         "ambient_still_zero": True, "enters_verdict": False,
         "never_self_declare_L5": True}
    if ts:
        r["ts"] = ts
    if digest:
        r["digest"] = digest
    r.update(kw)
    return r


def test_01_unclosed_failure_detected():
    rows = [_row(ts="2026-01-01T00:00:00Z", digest="a" * 16)]
    out = push_closure_report(rows)
    assert len(out) == 1 and out[0]["reason"] == "PUSH_FAILURE_NOT_CLOSED", out


def test_02_receipt_by_digest_closes():
    rows = [_row(ts="2026-01-01T00:00:00Z", digest="a" * 16),
            _row(action="PUSH_RECEIPT", status="SUCCEEDED",
                 supersedes_digest="a" * 16)]
    assert push_closure_report(rows) == []


def test_03_receipt_by_ts_closes_when_no_digest():
    rows = [{"action": "PUSH", "status": "FAILED", "ts": "t1"},
            _row(action="PUSH_RECEIPT", status="SUCCEEDED", supersedes_ts="t1")]
    assert push_closure_report(rows) == []


def test_04_non_matching_receipt_does_not_close():
    rows = [_row(ts="t1", digest="a" * 16),
            _row(action="PUSH_RECEIPT", status="SUCCEEDED",
                 supersedes_digest="b" * 16, supersedes_ts="t2")]
    assert len(push_closure_report(rows)) == 1


def test_05_receipt_wrong_status_does_not_close():
    rows = [_row(ts="t1", digest="a" * 16),
            _row(action="PUSH_RECEIPT", status="REFUSED", supersedes_digest="a" * 16)]
    assert len(push_closure_report(rows)) == 1


def test_06_needs_credentials_not_required_to_close():
    rows = [{"action": "PUSH", "status": "NEEDS_CREDENTIALS", "ts": "t1"}]
    assert push_closure_report(rows) == []


def test_07_failure_status_set_is_conservative():
    assert PUSH_ATTEMPT_FAILURE_STATUSES == frozenset({"REFUSED_BY_GATE", "FAILED"})


def test_08_real_ledger_all_push_failures_closed():
    p = ROOT / OPS_LOG_REL
    rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines()
            if l.strip()]
    out = push_closure_report(rows)
    assert out == [], f"真实台账存在未闭环推送失败行: {out}"


def test_09_real_receipt_rows_carry_six_fields_and_evidence():
    p = ROOT / OPS_LOG_REL
    rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines()
            if l.strip()]
    receipts = [r for r in rows if r.get("action") == "PUSH_RECEIPT"]
    assert receipts, "真实台账应已有 PUSH_RECEIPT 回执行"
    for r in receipts:
        assert r["status"] == "SUCCEEDED"
        assert r["verdict_unchanged"] is True and r["consumed"] is False
        assert r["is_gate_verdict"] is False and r["ambient_still_zero"] is True
        assert r["enters_verdict"] is False and r["never_self_declare_L5"] is True
        assert r.get("evidence") and r.get("commits") and r.get("digest")
