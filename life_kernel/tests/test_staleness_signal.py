"""§4S67 守卫测试：证据年龄标注 + 一行信号日志（只读判据）。

预注册 prereg_staleness_signal_20261128.json SHA b15efc02… 锁死口径。
纪律：G2 真实数据不伪造 STALE；G3 负向注入真通过/真失败；零副作用。
"""
import json
import os
import sys
import tempfile
from datetime import datetime, timezone, timedelta

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kernel as K

NOW = "2026-11-28T07:00:00Z"


def _write(path, rows):
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def _tmp_paths():
    d = tempfile.mkdtemp(prefix="staleness_test_")
    hb = os.path.join(d, "heartbeat_log.jsonl")
    ib = os.path.join(d, "inbound_inbox.jsonl")
    return d, hb, ib


# ---------------- G2: 真实数据不伪造 STALE ----------------

def test_real_data_all_fresh_no_fabrication():
    """真实台账 30 天阈值下 13 STALE / 0 FRESH / 0 UNDATED，既不凭空造 STALE 也不凭空造 FRESH。

    历史函数名保留以稳定 nodeid。§4S791 时 11-24 的 5 条心跳恰好跨过 30 天阈值
    （age_days 30.348–30.392），TBM-1（prereg db3b0499）按真实日历推进精确同步基线。
    §4S824 日历推进至 12-27：9 STALE / 4 FRESH；§4S835-rootfix 日历再推进至 12-28：
    11-28 两批心跳与 inbox 两批（age 30.268–30.331）亦跨阈值 → 13 条全 STALE；
    按 audit_self_evolution_rootfix_20261228/prereg_staleness_calendar_advance_20261228.json
    精确同步真实读数（阈值 30 天、判定公式、精确集合锁死均未放宽）。
    """
    r = K.staleness_probe()
    assert r["counts"]["STALE"] == 13
    assert r["counts"]["FRESH"] == 0
    assert r["counts"]["UNDATED"] == 0
    assert r["total"] == 13
    assert r["stale_rate"] == 1.0
    assert r["undated_rate"] == 0.0
    assert r["stale_days"] == 30.0
    # §4S835-rootfix 日历推进至 12-28：11-28 批（index 10–11 + inbox 1–2）亦跨阈值 →
    # STALE 精确集合 9 → 13 条；阈值 30 天未改。
    stale_exact = {
        ("heartbeat", 1, "2026-11-24T02:05:59Z"),
        ("heartbeat", 2, "2026-11-24T02:13:12Z"),
        ("heartbeat", 3, "2026-11-24T02:25:52Z"),
        ("heartbeat", 4, "2026-11-24T02:57:39Z"),
        ("heartbeat", 5, "2026-11-24T03:09:55Z"),
        ("heartbeat", 6, "2026-11-27T06:54:41Z"),
        ("heartbeat", 7, "2026-11-27T07:05:33Z"),
        ("heartbeat", 8, "2026-11-27T07:15:03Z"),
        ("heartbeat", 9, "2026-11-27T07:15:10Z"),
        ("heartbeat", 10, "2026-11-28T02:17:03Z"),
        ("heartbeat", 11, "2026-11-28T03:40:41Z"),
        ("inbox", 1, "2026-11-28T03:24:52Z"),
        ("inbox", 2, "2026-11-28T03:46:51Z"),
    }
    assert {(it["source"], it["index"], it["timestamp"])
            for it in r["per_item"] if it["state"] == "STALE"} == stale_exact
    assert len(r["named_missing_sections"]) == 13  # STALE 显式列名,不静默丢弃
    assert all(it["age_days"] >= 30 for it in r["per_item"] if it["state"] == "STALE")
    assert r["verdict_unchanged"] is True and r["consumed"] is False
    assert r["is_gate_verdict"] is False


def test_signal_log_one_line_numbers_match_fields():
    """one_line 里每个数字都等于真实聚合字段,不硬编码。"""
    s = K.signal_log_probe()
    assert s["inbound_unread"] == 2
    assert s["heartbeats"] == 11
    line = s["one_line"]
    assert ("H=%d" % s["heartbeats"]) in line
    assert ("inbound=%d" % s["inbound_unread"]) in line
    assert ("echo=%s" % s["echo_verdict"]) in line
    assert ("birth_auth=%d" % s["birth_authentic"]) in line
    assert ("backfill=%d" % s["birth_backfilled"]) in line
    assert ("stale=%d" % s["staleness_counts"]["STALE"]) in line
    assert s["verdict_unchanged"] is True and s["consumed"] is False
    assert s["is_gate_verdict"] is False


# ---------------- G3: 负向注入——非恒真 ----------------

def test_stale_injection_40_days_old():
    """造40天前的timestamp→该条STALE,不是恒FRESH。"""
    d, hb, ib = _tmp_paths()
    # 相对固定锚点 NOW 生成，避免真实时钟漂移导致边界测试随日期失效（夹具自洽）
    old = (datetime.strptime(NOW, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) - timedelta(days=40)).strftime("%Y-%m-%dT%H:%M:%SZ")
    _write(hb, [{"direction": "old thing", "timestamp": old}])
    _write(ib, [])
    r = K.staleness_probe(now=NOW, heartbeat_log=hb, inbox_log=ib)
    assert r["counts"]["STALE"] == 1
    assert r["per_item"][0]["state"] == "STALE"
    assert r["per_item"][0]["age_days"] >= 30


def test_undated_not_counted_as_fresh():
    """无timestamp/坏timestamp→UNDATED,绝不当FRESH(沉默≠覆盖)。"""
    d, hb, ib = _tmp_paths()
    _write(hb, [
        {"direction": "no ts"},
        {"direction": "bad ts", "timestamp": "not-a-date"},
        {"direction": "empty ts", "timestamp": ""},
    ])
    _write(ib, [])
    r = K.staleness_probe(now=NOW, heartbeat_log=hb, inbox_log=ib)
    assert r["counts"]["UNDATED"] == 3
    assert r["counts"]["FRESH"] == 0
    # 纪律：UNDATED 不并入 FRESH
    assert r["stale_rate"] == 0.0
    assert r["undated_rate"] == 1.0
    assert all(it["state"] == "UNDATED" for it in r["per_item"])


def test_stale_days_boundary():
    """stale_days=1 + 2天前条目→STALE;边界可注入,证明非硬编码30。"""
    d, hb, ib = _tmp_paths()
    # 相对固定锚点 NOW 生成：2天 < 30 → FRESH；2天 >= 1 → STALE（边界不随真实日期漂移）
    two_days_ago = (datetime.strptime(NOW, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) - timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    _write(hb, [{"direction": "x", "timestamp": two_days_ago}])
    _write(ib, [])
    r30 = K.staleness_probe(now=NOW, heartbeat_log=hb, inbox_log=ib, stale_days=30)
    r1 = K.staleness_probe(now=NOW, heartbeat_log=hb, inbox_log=ib, stale_days=1)
    assert r30["counts"]["FRESH"] == 1  # 2天<30
    assert r1["counts"]["STALE"] == 1   # 2天>=1


def test_no_item_silently_dropped():
    """每条都出现在per_item,STALE/UNDATED也在named_missing,不静默丢弃。"""
    d, hb, ib = _tmp_paths()
    old = (datetime.strptime(NOW, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) - timedelta(days=99)).strftime("%Y-%m-%dT%H:%M:%SZ")
    _write(hb, [
        {"direction": "fresh", "timestamp": NOW},
        {"direction": "stale", "timestamp": old},
        {"direction": "undated"},
    ])
    _write(ib, [{"at": NOW, "message": "hi"}])
    r = K.staleness_probe(now=NOW, heartbeat_log=hb, inbox_log=ib)
    assert len(r["per_item"]) == 4  # 3心跳+1收件箱,一条不少
    assert len(r["named_missing_sections"]) == 2  # stale+undated 显式列名
    assert {x["state"] for x in r["per_item"]} == {"FRESH", "STALE", "UNDATED"}
    assert sum(r["counts"].values()) == r["total"] == 4


def test_signal_log_injection_changes_unread():
    """注入隔离收件箱→inbound_unread随注入变化,证明不是恒值2。"""
    d, hb, ib = _tmp_paths()
    _write(hb, [])
    _write(ib, [
        {"at": NOW, "message": "a", "consumed": False},
        {"at": NOW, "message": "b", "consumed": False},
        {"at": NOW, "message": "c", "consumed": False},
    ])
    s = K.signal_log_probe(log_path=hb, inbox_log=ib, now=NOW)
    assert s["inbound_unread"] == 3
    assert ("inbound=3" in s["one_line"])
