# -*- coding: utf-8 -*-
"""云端副本新鲜度门禁单测（§4S908）。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from svagent import cloud_copy_freshness_gate as CFG  # noqa: E402

_SIX = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True}


def test_01_parse_round():
    assert CFG.parse_round("§4S906") == 906
    assert CFG.parse_round("prefix §4S871 trailing") == 871
    assert CFG.parse_round(None) is None
    assert CFG.parse_round("") is None
    assert CFG.parse_round("bogus") is None


def test_02_classify_all_branches():
    assert CFG.classify("§4S906", "§4S906") == "FRESH"
    assert CFG.classify("§4S906", "§4S871") == "REMOTE_STALE"
    assert CFG.classify("§4S871", "§4S906") == "LOCAL_STALE"
    assert CFG.classify("§4S906", None) is None
    assert CFG.classify("§4S906", "bogus") is None


def test_03_probe_injected_fetch():
    import json
    from pathlib import Path
    local = json.loads(Path("LIVE_STATE_SNAPSHOT.json").read_text(encoding="utf-8"))["live_round"]
    local_num = CFG.parse_round(local)

    def _far(delta):
        return {"remote_live_round": "§4S%d" % (local_num + delta), "error": None}

    monkeypatch_target = CFG
    orig = CFG.fetch_remote_live_round
    monkeypatch_target.fetch_remote_live_round = lambda repo, token: _far(0)
    assert CFG.probe("owner/repo", "tok")["status"] == "FRESH"

    monkeypatch_target.fetch_remote_live_round = lambda repo, token: _far(-35)
    assert CFG.probe("owner/repo", "tok")["status"] == "REMOTE_STALE"

    monkeypatch_target.fetch_remote_live_round = lambda repo, token: _far(1)
    assert CFG.probe("owner/repo", "tok")["status"] == "LOCAL_STALE"

    monkeypatch_target.fetch_remote_live_round = lambda repo, token: {
        "remote_live_round": None, "error": "HTTPError: 404"}
    r = CFG.probe("owner/repo", "tok")
    assert r["status"] == "FETCH_FAILED" and r["error"]
    CFG.fetch_remote_live_round = orig


def test_04_selfcheck_six_fields_and_falsifiable():
    r = CFG.selfcheck()
    assert r["ok"] is True and r["cases"] == 5
    assert {k: r[k] for k in _SIX} == _SIX


def test_05_probe_result_carries_six_fields():
    import json
    from pathlib import Path
    real = json.loads(Path("LIVE_STATE_SNAPSHOT.json").read_text(encoding="utf-8"))
    # 注入与本地一致的远端值 → FRESH 且六字段恒定（不联网，用 monkeypatch）
    CFG.fetch_remote_live_round = lambda repo, token: {
        "remote_live_round": real["live_round"], "error": None}
    r = CFG.probe("owner/repo", "tok")
    assert r["status"] == "FRESH" and r["local_live_round"] == real["live_round"]
    assert {k: r[k] for k in _SIX} == _SIX
