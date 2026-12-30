#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scheduler_truth 消费端守卫（prereg fbc1c196 工具链充分性根治 T4）。

根因：调度口径权威核对器（tools/scheduler_truth.py）零测试——而 quick 的
『调度口径』段经由 tools/status.py::_recent_scheduler_truth 消费其落盘事件，
该消费端纯判定逻辑（新近 ALIVE / 过期 None / 畸形 None / 无事件 None）此前无守卫。
网络函数（collect/emit_event）不在本守卫面：它们只被 --once 路径调用且 token 仅内存。
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import status as ST  # noqa: E402


def _mk_events(monkeypatch, events):
    from tools import agent_handover_collector as AHC
    monkeypatch.setattr(AHC, "read_events",
                        lambda *a, **k: {"events": events}, raising=False)


def _ev(ts, alive=True):
    return {"event": "M10_SCHEDULED_RUN", "ts": ts,
            "payload": {"cloud_beat_alive": alive}}


def test_01_recent_event_returns_alive(monkeypatch):
    import datetime
    ts = (datetime.datetime.now(datetime.timezone.utc)
          - datetime.timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    _mk_events(monkeypatch, [_ev(ts, True)])
    r = ST._recent_scheduler_truth(max_age_hours=48.0)
    assert r is not None and r["alive"] is True and r["age_hours"] < 48


def test_02_stale_event_returns_none(monkeypatch):
    import datetime
    ts = (datetime.datetime.now(datetime.timezone.utc)
          - datetime.timedelta(hours=72)).strftime("%Y-%m-%dT%H:%M:%SZ")
    _mk_events(monkeypatch, [_ev(ts, True)])
    assert ST._recent_scheduler_truth(max_age_hours=48.0) is None


def test_03_malformed_ts_returns_none(monkeypatch):
    _mk_events(monkeypatch, [_ev("not-a-timestamp", True)])
    assert ST._recent_scheduler_truth(max_age_hours=48.0) is None


def test_04_no_scheduled_run_events_returns_none(monkeypatch):
    _mk_events(monkeypatch, [{"event": "OTHER", "ts": "2026-12-29T00:00:00Z"}])
    assert ST._recent_scheduler_truth(max_age_hours=48.0) is None


def test_05_reader_crash_returns_none_not_raise(monkeypatch):
    from tools import agent_handover_collector as AHC
    def boom(*a, **k):
        raise RuntimeError("simulated")
    monkeypatch.setattr(AHC, "read_events", boom, raising=False)
    assert ST._recent_scheduler_truth(max_age_hours=48.0) is None


def test_06_scheduler_truth_module_smoke():
    """核对器本体可导入、函数齐备（真实核对须 token，不在此触发）。"""
    import scheduler_truth as STr
    assert callable(STr.collect) and callable(STr.emit_event)
    assert "只读" in (STr.collect.__doc__ or "")
