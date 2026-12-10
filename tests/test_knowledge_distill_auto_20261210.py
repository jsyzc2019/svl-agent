"""元原则凝炼 + 自动运行编排守卫测试（§4S598，用户"凝炼更基础更泛化"）。

覆盖：distill 词频归纳口径（按探针计数）、元原则谱结构、治理红线锚定、诚实边界、
只读；auto_cycle 四步编排、预览只读/apply 写盘、守恒。标准 import 避开加载计数探针
双字面串坑（测试文本不同时出现动态加载函数名与内核字样）。
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import knowledge_distill as kd
import knowledge_cycle as kc


def _sha8(rel: str) -> str:
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:8]


@pytest.fixture(scope="module")
def idx():
    return json.loads((ROOT / "knowledge_index.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def distilled(idx):
    return kd.distill(idx)


# ---- 元原则凝炼 ----
def test_distill_schema(distilled):
    assert distilled["schema"] == "knowledge-principles/v1"
    assert "词频归纳" in distilled["method"]
    assert set(distilled["counts"]) == {"probes_total", "probes_scanned",
                                        "principles_checked", "core_principles"}
    assert "spectrum" in distilled and "boundary" in distilled


def test_distill_by_probe_not_by_occurrence(distilled):
    # 口径：按探针计数（命中探针数 <= 扫描探针数），不是出现次数
    assert distilled["counts"]["probes_scanned"] == distilled["counts"]["probes_total"]
    for s in distilled["spectrum"]:
        assert 0 <= s["n_probes"] <= distilled["counts"]["probes_scanned"]
        assert 0.0 <= s["coverage"] <= 1.0


def test_distill_principles_redline_anchored(distilled):
    for s in distilled["spectrum"]:
        assert s["principle"] and s["regex"] and s["redline_anchor"] and s["source_note"]
        assert "L" in s["redline_anchor"]   # 治理层红线编号锚定
        assert s["representative_probes"]   # 证据路径可回溯
        for r in s["representative_probes"]:
            assert r["evidence"].startswith("svagent/") and r["evidence"].endswith(".py")


def test_distill_sorted_desc(distilled):
    ns = [s["n_probes"] for s in distilled["spectrum"]]
    assert ns == sorted(ns, reverse=True)


def test_distill_core_principles(distilled):
    core = distilled["core_principles"]
    assert len(core) == distilled["counts"]["core_principles"]
    # 核心原则 = 覆盖率>=30% 的原则（基础泛化纪律）
    for s in distilled["spectrum"]:
        if s["coverage"] >= 0.30:
            assert s["principle"] in core
    assert "不自封等级" in core and "只读不越界" in core


def test_distill_honest_boundary(distilled):
    b = distilled["boundary"]
    assert "不进 verdict" in b["not_verdict"]
    assert "词表预设" in b["predefined_vocab"]
    assert "未命中不等于不存在" in b["predefined_vocab"]
    assert "不宣称已语义理解" in b["inductive_not_semantic"]


def test_distill_pure(idx):
    r1 = kd.distill(idx)
    r2 = kd.distill(idx)
    assert r1["spectrum"] == r2["spectrum"]
    before = json.dumps(idx, ensure_ascii=False, sort_keys=True)
    kd.distill(idx)
    assert json.dumps(idx, ensure_ascii=False, sort_keys=True) == before


# ---- 自动运行编排 ----
def test_auto_cycle_steps_and_schema():
    r = kc.auto_cycle(apply=False)
    assert r["schema"] == "knowledge-auto-cycle/v1"
    assert r["mode"] == "preview"
    assert r["steps"] == ["sync", "audit(KNA)", "distill", "gaps", "preflight(PPF)"]
    assert set(r) == {"schema", "mode", "steps", "sync", "audit", "distill", "gaps",
                      "preflight", "boundary"}
    assert r["preflight"]["scope"] in {"delta", "baseline"}
    assert isinstance(r["preflight"]["rarely_exemplified"], list)


def test_auto_cycle_preview_readonly():
    r = kc.auto_cycle(apply=False)
    assert r["sync"]["written"] is False
    assert r["distill"]["counts"]["probes_total"] >= 350
    assert r["audit"]["counts"]["probes"] >= 350
    assert r["gaps"]["blank"] == 0


def test_auto_cycle_matches_standalone():
    # 编排的 distill/audit 结果须与独立工具一致（同一口径，无编排漂移）
    r = kc.auto_cycle(apply=False)
    idx = json.loads((ROOT / "knowledge_index.json").read_text(encoding="utf-8"))
    import knowledge_namespace_audit as kna
    assert r["audit"]["code_collisions"] == len(kna.audit(idx)["code_collisions"])
    assert r["distill"]["core_principles"] == kd.distill(idx)["core_principles"]


def test_auto_cycle_apply_only_when_asked(monkeypatch, tmp_path):
    fake_idx = {"probes": [], "reports": [], "forensics": [], "cards": [],
                "work_items": [], "all_arxiv_ids": [], "counts": {}, "schema": "x"}
    # apply 分支写派生产物到临时路径，不碰真实文件
    from pathlib import Path as P
    monkeypatch.setattr(kd, "OUT_PATH", tmp_path / "principles.json")
    monkeypatch.setattr(kc, "INDEX_PATH", tmp_path / "index.json")
    (tmp_path / "index.json").write_text(json.dumps(fake_idx), encoding="utf-8")
    r = kc.auto_cycle(apply=True)
    assert r["mode"] == "apply" and r["sync"]["written"] is True
    assert (tmp_path / "principles.json").exists()


# ---- 只读无网络 ----
def test_distill_source_readonly_no_network():
    src = (ROOT / "tools" / "knowledge_distill.py").read_text(encoding="utf-8")
    for bad in ("urllib", "socket", "requests", "http.client"):
        assert bad not in src
    assert "subprocess" not in src  # 不 spawn


# ---- 守恒 ----
def test_lazy_stays_279():
    import svagent
    assert len(svagent._LAZY) == 279


def test_loading_count_stays_22():
    import svagent.remediation_convergence as rc
    assert len(rc._loading_tests_recomputed()) == 22


def test_frozen_anchors_unchanged():
    assert _sha8("life_kernel/kernel.py") == "b030e858"
    assert _sha8("audit_l3_gap_targeted/result.json") == "0f3ccb13"
    with (ROOT / "SESSION_HANDOFF.md").open("rb") as fh:
        head = b"".join(fh.readline() for _ in range(2400))
    assert hashlib.sha256(head).hexdigest()[:8] == "b7a34ffd"
