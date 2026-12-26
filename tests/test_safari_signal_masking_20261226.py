#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S812 Safari 候选遮蔽修复 + 幂等口径守卫测试。

覆盖：
  1. 候选遮蔽修复：全部逐字通过条目逐条判重，picked 取首个未被去重命中者；
  2. 负向：全部候选均已留痕 → 整轮如实报 duplicate，不硬造新候选；
  3. 负向：verbatim 锚点不达标 → 仍报 NO_VERBATIM_ANCHOR（不放宽锚点要求）；
  4. 幂等：同候选跨运行 signal_sha 稳定 → append_events 不重复落账；
  5. 事实时间戳口径：ts 取候选 published（非墙钟），墙钟另存 observed_at；
  6. 边界：allowlist / 配额 / 六字段 / 不自封等级。
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import evolution_governance as G  # noqa: E402
import heartbeat_evolution as HE  # noqa: E402

ATOM_NS = HE.ATOM_NS


def _six_ok(d: dict) -> bool:
    return (d.get("verdict") == "GAP_INCONCLUSIVE"
            and d.get("verdict_unchanged") is True
            and d.get("consumed") is False
            and d.get("is_gate_verdict") is False
            and d.get("ambient_still_zero") is True
            and d.get("enters_verdict") is False
            and d.get("never_self_declare_L5") is True)


def _entry(aid: str, title: str, published: str, summary: str = "offline fixture") -> str:
    return (f"<entry><id>http://arxiv.org/abs/{aid}v1</id><title>{title}</title>"
            f"<published>{published}</published><summary>{summary}</summary></entry>")


def _atom(*entries: str) -> bytes:
    return ("<feed xmlns=\"http://www.w3.org/2005/Atom\">" + "".join(entries)
            + "</feed>").encode("utf-8")


class _Resp:
    status = 200

    def __init__(self, raw: bytes):
        self._raw = raw

    def read(self):
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _patch_fetch(monkeypatch, raw: bytes):
    monkeypatch.setattr(HE.urllib.request, "urlopen", lambda *a, **kw: _Resp(raw))


def _safari_and_persist(gov: str, raw: bytes, monkeypatch, now: str = "2026-12-26T13:50:00Z"):
    """跑一次 Safari 并把 governance_events 落盘（对齐 run_beat_evolution 的真实落账路径）。"""
    _patch_fetch(monkeypatch, raw)
    ev = HE.safari_once(now, "2026-12-26", governance_path=gov)
    if ev.get("status") == "SUCCESS":
        G.append_events(ev.get("governance_events", []), gov)
    return ev


# ── 1. 候选遮蔽修复 ───────────────────────────────────────────────────

def test_01_masking_fix_picks_first_non_duplicate(tmp_path, monkeypatch):
    """首条已留痕 → 不再整轮判重复；picked 取首个未被去重命中者。"""
    gov = tmp_path / "gov.jsonl"
    hb = tmp_path / "hb.jsonl"
    # 预置：首条候选已留痕
    G.append_events([{
        "event": "SAFARI_SIGNAL", "arxiv_id": "2612.41455",
        "signal_sha": "seed", "ts": "2026-12-26T15:30:00Z",
        "title": "old", "url": HE.SAFARI_URL, "source_sha256": "x" * 64,
        "borrow_stage": "SIGNAL", "auto_compiled": False, **_boundary()}], str(gov))
    raw = _atom(_entry("2612.41455", "Already Seen", "2026-12-24T18:59:54Z"),
                _entry("2612.41454", "Brand New A", "2026-12-24T18:59:52Z"),
                _entry("2612.41447", "Brand New B", "2026-12-24T18:59:21Z"))
    _patch_fetch(monkeypatch, raw)
    ev = HE.safari_once("2026-12-26T13:50:00Z", "2026-12-26", governance_path=str(gov))
    assert ev["status"] == "SUCCESS"
    assert ev["all_candidates_duplicate"] is False
    # picked 必须是未被去重命中的首个（2612.41454），而**不是**首条（2612.41455）
    assert ev["picked_entry"]["id"] == "http://arxiv.org/abs/2612.41454v1"
    # 全列表逐条判重留痕
    sigs = ev["candidate_signals"]
    assert len(sigs) == 3
    assert [s["event"] for s in sigs] == ["SAFARI_DUPLICATE", "SAFARI_SIGNAL", "SAFARI_SIGNAL"]
    assert [s["arxiv_id"] for s in sigs] == ["2612.41455", "2612.41454", "2612.41447"]
    # 三条锚点逐字验证全绿
    assert len(ev["anchors_checked"]) == 3
    assert all(a["verbatim_verified"] is True for a in ev["anchors_checked"])
    assert ev["verbatim_anchors_ok"] is True
    assert _six_ok(ev)


def test_02_all_duplicates_reported_truthfully(tmp_path, monkeypatch):
    """全部候选均已留痕 → 整轮如实报 duplicate，picked 为 None，不硬造新候选。"""
    gov = tmp_path / "gov.jsonl"
    raw = _atom(_entry("2612.41454", "Seen A", "2026-12-24T18:59:52Z"),
                _entry("2612.41447", "Seen B", "2026-12-24T18:59:21Z"))
    # 先跑一次把两条登记进候选库
    _safari_and_persist(str(gov), raw, monkeypatch)
    # 再跑一次
    ev = _safari_and_persist(str(gov), raw, monkeypatch, now="2026-12-26T13:51:00Z")
    assert ev["status"] == "SUCCESS"
    assert ev["all_candidates_duplicate"] is True
    assert ev["picked_entry"] is None
    assert all(s["event"] == "SAFARI_DUPLICATE" for s in ev["candidate_signals"])
    assert "不硬造新候选" in ev["borrowed_candidate"]["note"]
    assert _six_ok(ev)


def test_03_verbatim_anchor_requirement_not_loosened(tmp_path, monkeypatch):
    """负向：锚点不达标 → 仍报 NO_VERBATIM_ANCHOR（不因修复而放宽）。"""
    gov = tmp_path / "gov.jsonl"
    raw = (b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>other</id>'
           b"<title>No Match</title></entry></feed>")
    _patch_fetch(monkeypatch, raw)
    ev = HE.safari_once("2026-12-26T13:50:00Z", "2026-12-26", governance_path=str(gov))
    assert ev["status"] == "FAILED" and ev["error"] == "NO_VERBATIM_ANCHOR"
    assert _six_ok(ev)


# ── 2. 幂等口径 ───────────────────────────────────────────────────────

def test_04_signal_sha_is_candidate_level_not_batch_level():
    """signal_sha 必须是候选级（arxiv_id + url），不含批次字节 → 跨运行稳定。"""
    a = G.dedup_safari([], arxiv_id="http://arxiv.org/abs/2612.41454v1",
                       title="T", url="https://export.arxiv.org/api/query",
                       source_sha256="a" * 64, now="2026-12-26T16:00:00Z")
    b = G.dedup_safari([], arxiv_id="http://arxiv.org/abs/2612.41454v1",
                       title="T", url="https://export.arxiv.org/api/query",
                       source_sha256="b" * 64, now="2026-12-27T16:00:00Z")
    assert a["signal_sha"] == b["signal_sha"], "批次字节变化不得改变候选身份"
    assert a["batch_signal_sha"] != b["batch_signal_sha"], "批次字节须另存作取料证据"
    assert a["event"] == "SAFARI_SIGNAL" and b["event"] == "SAFARI_SIGNAL"


def test_05_cross_run_append_is_idempotent(tmp_path, monkeypatch):
    """跨运行幂等：同候选反复观测，治理台账行数不增长。"""
    gov = tmp_path / "gov.jsonl"
    raw = _atom(_entry("2612.41454", "Stable A", "2026-12-24T18:59:52Z"),
                _entry("2612.41447", "Stable B", "2026-12-24T18:59:21Z"))
    _safari_and_persist(str(gov), raw, monkeypatch)
    n1 = len(G.read_ledger(str(gov)))
    # 第一轮重复观测：SIGNAL→DUPLICATE 的一次性转换落账（有界的一次性增长）
    _safari_and_persist(str(gov), raw, monkeypatch, now="2026-12-26T14:00:00Z")
    n2 = len(G.read_ledger(str(gov)))
    # 之后必须完全稳定：再跑 4 轮不得再增长（无界增长即缺陷）
    for i in range(1, 5):
        _safari_and_persist(str(gov), raw, monkeypatch, now=f"2026-12-26T14:0{i}:00Z")
    n3 = len(G.read_ledger(str(gov)))
    assert n3 == n2, f"稳态后不得再增长，{n2} → {n3}"
    assert n2 - n1 == 2, f"转换增长应为每候选一次（2 候选 → 2 行），实测 {n2 - n1}"
    # 每一候选恰有 1 条 SIGNAL
    rows = G.read_ledger(str(gov))
    for aid in ("2612.41454", "2612.41447"):
        sigs = [r for r in rows if r.get("event") == "SAFARI_SIGNAL" and r.get("arxiv_id") == aid]
        assert len(sigs) == 1, (aid, len(sigs))
    assert all(_six_ok(r) for r in rows)


def test_06_fact_ts_is_published_not_wallclock():
    """事实时间戳口径：ts 取候选 published，墙钟另存 observed_at。"""
    gov = G.dedup_safari([], arxiv_id="http://arxiv.org/abs/2612.41454v1",
                         title="T", url="https://export.arxiv.org/api/query",
                         source_sha256="a" * 64,
                         fact_ts="2026-12-24T18:59:52Z", now="2026-12-26T13:50:00Z")
    assert gov["ts"] == "2026-12-24T18:59:52Z"
    assert gov["observed_at"] == "2026-12-26T13:50:00Z"
    # 不传 fact_ts 时退回墙钟（向后兼容）
    nofact = G.dedup_safari([], arxiv_id="http://arxiv.org/abs/2612.99999v1",
                            title="T", url="https://export.arxiv.org/api/query",
                            source_sha256="a" * 64, now="2026-12-26T13:50:00Z")
    assert nofact["ts"] == "2026-12-26T13:50:00Z"


# ── 3. 边界 ───────────────────────────────────────────────────────────

def test_07_allowlist_and_quota_and_boundary_unchanged():
    """allowlist 硬检查、配额口径、六字段守恒均未因修复而改变。"""
    assert HE.check_safari_url("https://evil.example/x")["ef_code"] == "EGRESS.HOST_DENIED"
    ok = HE.check_safari_url(HE.SAFARI_URL)
    assert ok["ef_code"] == "EGRESS.FETCH_OK" and ok["host"] == "export.arxiv.org"
    slot = HE.night_slot("2026-12-26T15:00:00Z")   # 北京 23:00 → 夜间窗口内
    assert slot["in_night"] is True and slot["night_key"] == "2026-12-27"
    day = HE.night_slot("2026-12-26T13:00:00Z")   # 北京 21:00 → 窗口外
    assert day["in_night"] is False
    assert HE.DAILY_QUOTA == 2
    assert _six_ok(HE._boundary())
    assert G._boundary()["never_self_declare_L5"] is True


def test_08_no_auto_compile_and_no_verdict_entry():
    """修复不得引入自动编译或进 verdict。"""
    sig = G.dedup_safari([], arxiv_id="http://arxiv.org/abs/2612.41454v1",
                         title="T", url="https://export.arxiv.org/api/query",
                         source_sha256="a" * 64, now="2026-12-26T16:00:00Z")
    assert sig["auto_compiled"] is False
    assert sig["borrow_stage"] == "SIGNAL"
    assert sig["is_gate_verdict"] is False and sig["enters_verdict"] is False
    assert sig["consumed"] is False


def test_09_audit_dir_prereg_locked():
    """本轮审计目录：分析前锁与授权原文逐字。"""
    AUD = ROOT / "audit_safari_signal_masking_fix_20261226"
    pre = json.loads((AUD / "prereg.json").read_text(encoding="utf-8"))
    assert pre["authorization_verbatim"] == "去Safari吧"
    assert pre["probe_file_exists_at_lock"] is False
    assert pre["anchors_sha8"] == "b30aa3d3"
    anchors = json.loads((AUD / "anchors.json").read_text(encoding="utf-8"))
    assert anchors["count"] == 60 and anchors["all_passed"] is True
    for name in ("prereg.json", "anchors.json", "baseline.json", "first_hand_evidence.json"):
        sid = AUD / (name + ".sha256")
        assert sid.exists(), f"{name} 旁车缺失"
        assert sid.read_text().split()[0] == hashlib.sha256(
            (AUD / name).read_bytes()).hexdigest()
    ev = json.loads((AUD / "first_hand_evidence.json").read_text(encoding="utf-8"))
    assert ev["safari_run"]["verbatim_anchors_ok"] is True
    assert len(ev["three_one_hand_anchors"]) == 3
    assert ev["defect"]["defect_id"] == "D1_SAFARI_PICK_ONLY_FIRST"


def _boundary() -> dict:
    return {"verdict": "GAP_INCONCLUSIVE", "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True, "enters_verdict": False,
            "never_self_declare_L5": True}
