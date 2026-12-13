"""夜间巩固轨道"每晚不断档"可靠性升级守卫测试 2026-12-13。

针对 tools/nightly_consolidation.py 新增的：
  - ledger_date(ts)              ISO 时间戳 → Asia/Shanghai 归属日
  - plan_backfill(records,today) 幂等/缺口规划（纯函数）
  - run_catchup(...)             幂等落账 + 诚实补记缺口日

纪律：
- 六字段严格等于固定 bool 值；verdict 恒 GAP_INCONCLUSIVE
- 补给是"当前快照冒充不了当晚真跑"——必须 replay_mode=BACKFILL + backfilled_for
- 幂等：同日不重复 append；窗口只补最近 N 天，不凭空造历史
- 可证伪：日期解析反例、时区边界、缺口正反例、越界、monkeypatch 临时台账
- 冻结面零漂移；台账写排除区；不进判定/不自封；无联网 spawn
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, str(ROOT))

import tools.nightly_consolidation as NC  # noqa: E402

SIX = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
}

SWEEP = {
    "scanned_modules": 255, "all_py_modules": 399, "n_real_run": 12,
    "n_awake": 1, "n_scored": 0, "n_no_contract": 11, "n_dormant": 243,
    "side_effect": "ZERO",
}
SC = {"flag": "SCG_SELFCHECK_GREEN", "shots": 37, "clean": True}


def _rec(cover_date: str, ts: str = None) -> dict:
    r = dict(SIX)
    r.update({"ts": ts or f"{cover_date}T03:00:00+08:00",
              "cover_date": cover_date, "verdict": "GAP_INCONCLUSIVE",
              "replay_mode": "LIVE", "backfilled_for": []})
    return r


# ---------------------------------------------------------------------------
# A. ledger_date 时区归属（可证伪反例）
# ---------------------------------------------------------------------------
def test_01_ledger_date_basic():
    assert NC.ledger_date("2026-12-13T09:17:52.716284+08:00") == "2026-12-13"
    assert NC.ledger_date("2026-12-13T03:00:00+08:00") == "2026-12-13"


def test_02_ledger_date_utc_crosses_to_shanghai_next_day():
    # UTC 20:00 12-12 = 上海 04:00 12-13 → 归属日必须是 12-13
    assert NC.ledger_date("2026-12-12T20:00:00+00:00") == "2026-12-13"


def test_03_ledger_date_naive_treated_as_night_tz():
    assert NC.ledger_date("2026-12-13T03:00:00") == "2026-12-13"


def test_04_ledger_date_invalid_raises():
    for bad in ("", "not-a-date", "2026-13-45T99:99:99+08:00"):
        with pytest.raises(Exception):
            NC.ledger_date(bad)


# ---------------------------------------------------------------------------
# B. plan_backfill 幂等 / 缺口（纯函数）
# ---------------------------------------------------------------------------
def test_05_plan_all_covered_is_idempotent():
    p = NC.plan_backfill([_rec("2026-12-12"), _rec("2026-12-13")], "2026-12-13")
    assert p["append_needed"] is False
    assert p["missing"] == []
    assert p["covered"] == ["2026-12-12", "2026-12-13"]
    assert p["first_date"] == "2026-12-12"


def test_06_plan_detects_gap():
    # 窗口 7 天内只有 12-12 有记录 → 12-13 缺
    p = NC.plan_backfill([_rec("2026-12-12")], "2026-12-13")
    assert p["append_needed"] is True
    assert p["missing"] == ["2026-12-13"]


def test_07_plan_multiple_gaps():
    p = NC.plan_backfill([_rec("2026-12-12"), _rec("2026-12-15")], "2026-12-15", horizon_days=7)
    # 窗口 12-09..12-15；first=12-12；缺 12-13、12-14
    assert p["missing"] == ["2026-12-13", "2026-12-14"]


def test_08_plan_no_history_only_today():
    p = NC.plan_backfill([], "2026-12-13")
    assert p["missing"] == ["2026-12-13"]
    assert p["first_date"] is None


def test_09_plan_window_bounded_no_infinite_backfill():
    # 台账很旧（12-01），今天 12-13，窗口 3 天 → 只补 12-11..12-13 内缺的
    p = NC.plan_backfill([_rec("2026-12-01")], "2026-12-13", horizon_days=3)
    assert p["window"] == ["2026-12-11", "2026-12-12", "2026-12-13"]
    assert p["missing"] == ["2026-12-11", "2026-12-12", "2026-12-13"]
    assert len(p["missing"]) <= 3


def test_10_plan_ignores_bad_records():
    p = NC.plan_backfill([{"bad": 1}, _rec("2026-12-13")], "2026-12-13")
    assert p["missing"] == []
    assert p["covered"] == ["2026-12-13"]


def test_11_plan_legacy_record_without_cover_date():
    # 向后兼容：旧记录无 cover_date，从 ts 提取
    legacy = dict(SIX)
    legacy.update({"ts": "2026-12-13T03:00:00+08:00", "verdict": "GAP_INCONCLUSIVE"})
    p = NC.plan_backfill([legacy], "2026-12-13")
    assert p["missing"] == []


# ---------------------------------------------------------------------------
# C. run_catchup 落账（monkeypatch 临时台账，完全隔离）
# ---------------------------------------------------------------------------
def _patch_ledger(tmp_path, monkeypatch, records):
    rel = "life_kernel/data/consolidation_log.jsonl"
    full = tmp_path / rel
    full.parent.mkdir(parents=True, exist_ok=True)
    with open(full, "w", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    monkeypatch.setattr(NC, "LEDGER_REL", rel)
    # run_catchup 用 ROOT 拼路径 → 把 ROOT 指到 tmp_path
    monkeypatch.setattr(NC, "ROOT", str(tmp_path))
    return full


def test_12_catchup_idempotent_no_write(tmp_path, monkeypatch):
    led = _patch_ledger(tmp_path, monkeypatch, [_rec("2026-12-12"), _rec("2026-12-13")])
    before = led.read_text(encoding="utf-8")
    r = NC.run_catchup(SWEEP, SC, now_iso="2026-12-13T09:00:00+08:00", write=True)
    assert r["appended_count"] == 0
    assert r["idempotent_hit"] is True
    assert led.read_text(encoding="utf-8") == before


def test_13_catchup_backfills_gap_honestly(tmp_path, monkeypatch):
    led = _patch_ledger(tmp_path, monkeypatch, [_rec("2026-12-12")])
    r = NC.run_catchup(SWEEP, SC, now_iso="2026-12-13T09:00:00+08:00", write=True)
    assert r["appended_count"] == 1
    rec = json.loads(led.read_text(encoding="utf-8").splitlines()[-1])
    assert rec["cover_date"] == "2026-12-13"
    assert rec["replay_mode"] == "LIVE"  # 今天是当场体检，非补跑
    assert rec["backfilled_for"] == []


def test_14_catchup_backfill_day_marked_not_faked(tmp_path, monkeypatch):
    # 12-12 已有，模拟 12-14 触发 → 补 12-13(BACKFILL) + 12-14(LIVE)
    led = _patch_ledger(tmp_path, monkeypatch, [_rec("2026-12-12")])
    r = NC.run_catchup(SWEEP, SC, now_iso="2026-12-14T03:05:00+08:00", write=True)
    assert r["appended_count"] == 2
    lines = [json.loads(x) for x in led.read_text(encoding="utf-8").splitlines()]
    backfill = [x for x in lines if x["replay_mode"] == "BACKFILL"]
    live = [x for x in lines if x["replay_mode"] == "LIVE"]
    assert len(backfill) == 1 and backfill[0]["cover_date"] == "2026-12-13"
    assert backfill[0]["backfilled_for"] == ["2026-12-13"]
    # 诚实性：补跑记录 ts 是真实补跑时刻，不伪装成 12-13 当晚
    assert backfill[0]["ts"] == "2026-12-14T03:05:00+08:00"
    assert any(x["cover_date"] == "2026-12-14" and x["replay_mode"] == "LIVE" for x in live)


def test_15_catchup_plan_no_write(tmp_path, monkeypatch):
    led = _patch_ledger(tmp_path, monkeypatch, [_rec("2026-12-12")])
    before = led.read_text(encoding="utf-8")
    r = NC.run_catchup(SWEEP, SC, now_iso="2026-12-13T09:00:00+08:00", write=False)
    assert r["appended_count"] == 0
    assert r["plan"]["append_needed"] is True
    assert led.read_text(encoding="utf-8") == before


# ---------------------------------------------------------------------------
# D. 每条记录守纪律：六字段 + verdict + 分级自洽 + append-only
# ---------------------------------------------------------------------------
def test_16_every_appended_record_has_sidecar(tmp_path, monkeypatch):
    led = _patch_ledger(tmp_path, monkeypatch, [_rec("2026-12-12")])
    before_n = len(led.read_text(encoding="utf-8").splitlines())
    NC.run_catchup(SWEEP, SC, now_iso="2026-12-14T03:05:00+08:00", write=True)
    new_lines = led.read_text(encoding="utf-8").splitlines()[before_n:]
    assert len(new_lines) == 2  # 12-13 BACKFILL + 12-14 LIVE
    for line in new_lines:
        rec = json.loads(line)
        for k, v in SIX.items():
            assert rec[k] is v
        assert rec["verdict"] == "GAP_INCONCLUSIVE"
        parts = sum(rec[k] for k in ("n_awake", "n_scored", "n_no_contract", "n_dormant"))
        assert rec["scanned_modules"] == parts
        assert rec["side_effect"] == "ZERO"


def test_17_append_only_history_untouched(tmp_path, monkeypatch):
    old = _rec("2026-12-12")
    led = _patch_ledger(tmp_path, monkeypatch, [old])
    before_lines = led.read_text(encoding="utf-8").splitlines()
    NC.run_catchup(SWEEP, SC, now_iso="2026-12-13T09:00:00+08:00", write=True)
    after_lines = led.read_text(encoding="utf-8").splitlines()
    assert after_lines[:len(before_lines)] == before_lines  # 历史行逐字未改


def test_18_no_overwrite_open_mode_a():
    src = (ROOT / "tools" / "nightly_consolidation.py").read_text(encoding="utf-8")
    assert '"a"' in src or "'a'" in src


def test_19_ledger_in_excluded_zone():
    from tools.sync_via_api import LEDGER_RE
    assert LEDGER_RE.match("life_kernel/data/consolidation_log.jsonl")


def test_20_does_not_enter_verdict():
    src = (ROOT / "tools" / "nightly_consolidation.py").read_text(encoding="utf-8")
    assert "GAP_INCONCLUSIVE" in src
    assert "never_self_declare_L5" in src
    # 不注册 _LAZY、不联网 spawn
    assert "requests" not in src
    assert "subprocess" not in src


# ---------------------------------------------------------------------------
# E. 冻结面与判定三值零漂移
# ---------------------------------------------------------------------------
def test_21_frozen_faces_unchanged():
    expect = {
        "life_kernel/kernel.py": "b030e858",
        "life_kernel/constitution.json": "fe56291b",
        "authoritative_state.json": "5f7a2584",
        "audit_l3_gap_targeted/result.json": "0f3ccb13",
    }
    for rel, pre in expect.items():
        h = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:8]
        assert h == pre, f"{rel} 冻结面漂移 {h}!={pre}"


def test_22_three_values_unchanged():
    st = json.loads((ROOT / "authoritative_state.json").read_text(encoding="utf-8"))
    v = st.get("verdict", st.get("state", {}).get("verdict"))
    assert v is None or v == "GAP_INCONCLUSIVE"  # 冻结权威态不因本改动变化
