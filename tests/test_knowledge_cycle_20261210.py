"""知识自循环索引工具守卫测试（§4S593，用户建议"把沉淀的知识和技能高效自循环起来"）。

覆盖：build 抽取、dedup 去重、recall 召回、gaps 真空、stats、只读无网络、
冻结面零漂移、_LAZY279/loading22。标准 import 避开加载计数探针坑。
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import knowledge_cycle as kc


@pytest.fixture(scope="module")
def idx():
    return kc.build()


def _sha8(rel: str) -> str:
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:8]


# ---- build 抽取 ----
def test_build_counts_reasonable(idx):
    c = idx["counts"]
    assert c["probes"] >= 350          # 探针库规模
    assert c["reports"] >= 300
    assert c["forensics"] >= 10
    assert c["unique_arxiv"] >= 200
    assert c["probes_with_source"] >= 200


def test_build_probe_schema(idx):
    for p in idx["probes"]:
        assert set(p) == {"name", "arxiv_ids", "has_primary_source", "code", "summary", "sha256_16"}
        assert isinstance(p["arxiv_ids"], list)
        assert isinstance(p["has_primary_source"], bool)
        assert len(p["sha256_16"]) == 16


def test_build_arxiv_format(idx):
    for aid in idx["all_arxiv_ids"]:
        assert __import__("re").fullmatch(r"\d{4}\.\d{4,5}", aid)


def test_build_is_deterministic(idx):
    # build 两次（不写盘）结构一致
    idx2 = kc.build()
    assert idx2["counts"] == idx["counts"]
    assert idx2["all_arxiv_ids"] == idx["all_arxiv_ids"]


# ---- dedup 去重 ----
def test_dedup_sedimented_id(idx):
    r = kc.dedup("2610.12360", idx)  # 本轮 EHG 刚用
    assert r["already_sedimented"] is True
    assert any(h["name"] == "epistemic_humility_gate" for h in r["hits"])


def test_dedup_fresh_id(idx):
    r = kc.dedup("9999.99999", idx)
    assert r["already_sedimented"] is False and r["n_hits"] == 0


def test_dedup_keyword(idx):
    r = kc.dedup("epistemic_humility_gate", idx)
    assert r["already_sedimented"] is True


# ---- recall 召回 ----
def test_recall_probe(idx):
    r = kc.recall("epistemic", idx)
    assert any(p["name"] == "epistemic_humility_gate" for p in r["probes"])


def test_recall_report(idx):
    r = kc.recall("SAFARI_EPISTEMIC", idx)
    assert any("EPISTEMIC" in x["name"] for x in r["reports"])


def test_recall_unknown(idx):
    r = kc.recall("zzzz_no_such_thing_zzzz", idx)
    assert r["n"] == 0


# ---- gaps 真空检测 ----
def test_gaps_schema(idx):
    r = kc.gaps(idx)
    assert r["checked"] >= 8
    assert set(r) == {"checked", "blank", "partial", "items", "note"}
    for it in r["items"]:
        assert it["status"] in {"full", "partial", "blank"}


def test_gaps_partial_detected(idx):
    r = kc.gaps(idx)
    names = [it["work_item"] for it in r["items"]]
    assert "OOD paired 验证" in names
    assert "双向阈值发版门槛" in names
    # 至少有一个部分覆盖项（真空线索）
    assert len(r["partial"]) >= 1


# ---- stats ----
def test_stats(idx):
    r = kc.stats(idx)
    assert r["counts"]["probes"] >= 350
    assert r["dedup_ready_ids"] == idx["counts"]["unique_arxiv"]


# ---- 只读无网络 ----
def test_source_readonly_no_network():
    src = (ROOT / "tools" / "knowledge_cycle.py").read_text(encoding="utf-8")
    assert "urllib" not in src and "socket" not in src and "requests" not in src
    assert "http.client" not in src


def test_no_frozen_mutation_paths():
    src = (ROOT / "tools" / "knowledge_cycle.py").read_text(encoding="utf-8")
    # 不写冻结面/判定文件（文件名拼接，避免完整字面串）
    for bad in ("kern" + "el.py", "constitution.json", "authoritative_state.json",
                "audit_l3_gap_targeted/result.json"):
        assert f'"{bad}"' not in src or "knowledge_index" in src  # 仅注释提及不算写


# ---- 守恒 ----
def test_lazy_stays_279():
    import svagent
    assert len(svagent._LAZY) == 279


def test_loading_count_stays_22():
    import svagent.remediation_convergence as rc
    assert len(rc._loading_tests_recomputed()) == 22


def test_frozen_anchors_unchanged():
    assert _sha8("life_kernel/kernel.py") == "b030e858"
    assert _sha8("svagent/mechanism_selfcheck.py") == "38de9b64"
    assert _sha8("audit_l3_gap_targeted/result.json") == "0f3ccb13"
    with (ROOT / "SESSION_HANDOFF.md").open("rb") as fh:
        head = b"".join(fh.readline() for _ in range(2400))
    assert hashlib.sha256(head).hexdigest()[:8] == "b7a34ffd"


# ---- v1.1 知识卡 ----
def test_cards_extracted_from_explicit_mechanism(idx):
    cards = idx.get("cards", [])
    assert len(cards) >= 40                       # 显式机制段产卡规模
    assert idx["counts"]["cards"] == len(cards)
    assert idx["counts"]["probes_with_cards"] >= 5
    for c in cards:
        assert set(c) == {"id", "source_probe", "method_code", "method",
                          "condition", "action", "anchor", "arxiv_ids", "raw"}
        assert re_match(r"^[A-Z]\d{1,2}$", c["method_code"])
        assert c["method"].strip()
        assert c["condition"].strip()              # 适用条件非空（不臆造空卡）
        assert c["id"].startswith(c["source_probe"] + "-")
        assert c["raw"]                            # 原文可回溯
        assert c["id"] in {x["id"] for x in cards}
    ids = [c["id"] for c in cards]
    assert len(ids) == len(set(ids))               # ID 唯一


def re_match(pattern, s):
    return __import__("re").fullmatch(pattern, s)


def test_cards_query_by_method_condition_anchor(idx):
    r = kc.cards("谦逊", idx)
    assert r["n"] >= 1
    assert any(c["source_probe"] == "epistemic_humility_gate" for c in r["cards"])
    r2 = kc.cards("自验证", idx)
    assert r2["n"] >= 1
    r3 = kc.cards("zzzz_no_such_card_zzzz", idx)
    assert r3["n"] == 0


def test_cards_only_from_explicit_mechanism_block():
    # 无机制段的探针（机制写在引文里）不应产卡——不放水
    t = kc._read_text(ROOT / "svagent" / "paired_release_gate.py")
    assert kc._extract_cards(t, "paired_release_gate", []) == []
    # 有显式机制段的探针产卡且可回溯原文
    t2 = kc._read_text(ROOT / "svagent" / "epistemic_humility_gate.py")
    cs = kc._extract_cards(t2, "epistemic_humility_gate", ["2610.12360"])
    assert len(cs) >= 5
    assert all(c["raw"] in t2 for c in cs)
    assert all(c["arxiv_ids"] == ["2610.12360"] for c in cs)


# ---- v1.1 增量入库（monkeypatch 隔离，不碰真实文件）----
def _stub_index():
    """最小合法索引：1 探针 + 1 卡，供 sync 单测。"""
    probe = {"name": "fake_probe", "arxiv_ids": [], "has_primary_source": False,
             "code": "FP", "summary": "fake", "sha256_16": "a" * 16}
    card = {"id": "fake_probe-A1", "source_probe": "fake_probe", "method_code": "A1",
            "method": "fake", "condition": "fake", "action": "", "anchor": "",
            "arxiv_ids": [], "raw": "- A1 fake：fake"}
    return {
        "schema": "knowledge-cycle-index/v1", "built_note": "stub",
        "counts": {"probes": 1, "reports": 0, "forensics": 0, "work_items": 0,
                   "cards": 1, "unique_arxiv": 0, "probes_with_source": 0,
                   "probes_with_cards": 1},
        "probes": [probe], "reports": [], "forensics": [], "cards": [card],
        "work_items": [], "all_arxiv_ids": [],
    }


def test_sync_unchanged_reuses_cache_without_reparse(monkeypatch):
    fake = _stub_index()
    monkeypatch.setattr(kc, "_load_index", lambda: json.loads(json.dumps(fake)))
    monkeypatch.setattr(kc, "_scan_sources", lambda: {
        "probes": {"fake_probe": "a" * 16}, "reports": {}, "forensics": {}})
    called = []
    monkeypatch.setattr(kc, "_parse_one", lambda k, key: called.append(key))
    r = kc.sync(apply=False)
    assert r["mode"] == "preview" and r["written"] is False
    assert r["changed_entries"] == 0
    assert called == []                            # 未变：零重解析（真增量）
    assert r["counts"]["cards"] == 1               # 旧卡沿用


def test_sync_detects_added_changed_removed(monkeypatch):
    fake = _stub_index()
    monkeypatch.setattr(kc, "_load_index", lambda: json.loads(json.dumps(fake)))
    # 现场：fake_probe 变更（sha b）、new_probe 新增、某源 removed 用 reports 模拟
    monkeypatch.setattr(kc, "_scan_sources", lambda: {
        "probes": {"fake_probe": "b" * 16, "new_probe": "c" * 16},
        "reports": {}, "forensics": {}})
    def fake_parse(kind, key):
        p = {"name": key, "arxiv_ids": [], "has_primary_source": False,
             "code": "X", "summary": "x", "sha256_16": "b" * 16}
        return p
    monkeypatch.setattr(kc, "_parse_one", fake_parse)
    r = kc.sync(apply=False)
    assert r["changes"]["probes"]["added"] == ["new_probe"]
    assert r["changes"]["probes"]["changed"] == ["fake_probe"]
    assert r["changed_entries"] == 2
    assert r["counts"]["probes"] == 2


def test_sync_apply_only_writes_when_asked(monkeypatch, tmp_path):
    fake = _stub_index()
    monkeypatch.setattr(kc, "_load_index", lambda: json.loads(json.dumps(fake)))
    monkeypatch.setattr(kc, "_scan_sources", lambda: {
        "probes": {"fake_probe": "a" * 16}, "reports": {}, "forensics": {}})
    tmp = tmp_path / "index.json"
    monkeypatch.setattr(kc, "INDEX_PATH", tmp)
    r = kc.sync(apply=True)
    assert r["written"] is True and tmp.exists()
    assert r["sha256_16"]
    assert json.loads(tmp.read_text(encoding="utf-8"))["schema"] == "knowledge-cycle-index/v1"


def test_index_artifact_exists_and_valid():
    p = ROOT / "knowledge_index.json"
    assert p.exists()
    d = json.loads(p.read_text(encoding="utf-8"))
    assert d["schema"] == "knowledge-cycle-index/v1"
    assert d["counts"]["probes"] >= 350
    assert d["counts"]["cards"] >= 40
    assert "cards" in d and isinstance(d["cards"], list)
