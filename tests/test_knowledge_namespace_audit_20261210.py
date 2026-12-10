"""知识命名空间审计 KNA 守卫测试（§4S597，自组织第一步）。

覆盖：代号声明三类判定（mechanism/phase/none）、阶段编号排除、锚点别名归一化、
audit 真实输出与快照、只读无网络、纯函数幂等、冻结面/_LAZY279/loading22 守恒。
标准 import 避开加载计数探针双字面串坑（测试文本不同时含动态加载函数名与内核字样）。
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import knowledge_namespace_audit as kna


def _sha8(rel: str) -> str:
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:8]


@pytest.fixture(scope="module")
def idx():
    return json.loads((ROOT / "knowledge_index.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def report(idx):
    return kna.audit(idx)


# ---- classify_code_line 三类判定 ----
def test_classify_mechanism_code():
    assert kna.classify_code_line('""" CRG — Capability Release Gate 只读体检探针。') == ("mechanism", "CRG")
    assert kna.classify_code_line('"""TNG — Terminology Namespace Gate 术语门控。') == ("mechanism", "TNG")
    assert kna.classify_code_line('""" EHG — Epistemic Humility Gate 认知谦逊。') == ("mechanism", "EHG")


def test_classify_phase_code_excluded():
    # 阶段编号 P0-4/P4-5 不是机制代号，必须排除（避免误报代号冲突）
    assert kna.classify_code_line('"""P0-4 外部对抗样本锚——纯只读承接层。') == ("phase", "P0")
    assert kna.classify_code_line('"""P4-5 外部基准占位探针骨架（§4S218）。') == ("phase", "P4")


def test_classify_none():
    assert kna.classify_code_line('"""双向统计护栏体检探针（BCG）—— 只读。') == ("none", "")
    assert kna.classify_code_line("") == ("none", "")


# ---- norm_anchor 别名归一化 ----
def test_norm_anchor_word_order():
    assert kna.norm_anchor("E1/R3-2 paired") == kna.norm_anchor("R3-2/E1 paired")


def test_norm_anchor_source_prefix():
    assert kna.norm_anchor("本仓 ERROR.md 自洽≠有效") == kna.norm_anchor("自洽≠有效")


def test_norm_anchor_distinct():
    # 不同锚点不能被归一化合并（防过度归一臆造）
    assert kna.norm_anchor("三角色分离") != kna.norm_anchor("自洽≠有效")


# ---- audit 真实输出 ----
def test_audit_schema(report):
    assert report["schema"] == "knowledge-namespace-audit/v1"
    assert set(report["counts"]) == {
        "probes", "cards", "mechanism_codes", "code_collisions",
        "anchor_aliases", "cards_missing_anchor", "shared_sources", "template_similar_pairs",
    }
    assert set(report) == {"schema", "counts", "code_collisions", "anchor_aliases",
                           "cards_missing_anchor", "shared_sources", "notes", "boundary"}


def test_audit_code_collisions_real(report):
    codes = {c["code"] for c in report["code_collisions"]}
    assert "CRG" in codes and "ISG" in codes
    assert report["counts"]["code_collisions"] == len(report["code_collisions"])
    # 每条冲突必须有源码行证据（负面断言覆盖律：证据可回溯）
    for c in report["code_collisions"]:
        assert c["n"] >= 2
        for p in c["probes"]:
            assert p["probe"] and p["evidence"]


def test_audit_phase_codes_excluded(report):
    exc = report["notes"]["phase_codes_excluded"]
    assert "P0" in exc and "P4" in exc
    # 编号前缀不得出现在代号冲突里
    assert "P0" not in {c["code"] for c in report["code_collisions"]}
    assert "P4" not in {c["code"] for c in report["code_collisions"]}


def test_audit_anchor_aliases_real(report):
    assert report["counts"]["anchor_aliases"] == len(report["anchor_aliases"])
    normalized = {a["normalized"] for a in report["anchor_aliases"]}
    assert "自洽≠有效" in normalized
    assert "E1/R3-2/paired" in normalized
    for a in report["anchor_aliases"]:
        assert a["n"] >= 2 and len(a["variants"]) >= 2
        assert a["cards"]


def test_audit_shared_sources_not_judged(report):
    assert report["counts"]["shared_sources"] == len(report["shared_sources"])
    assert all(s["n"] >= 2 for s in report["shared_sources"])
    # 明确标注"不判冗余"（诚实边界）
    assert "不判冗余" in report["notes"]["shared_sources"]
    assert "只统计不判冗余" in report["notes"]["template_similar"]


def test_audit_code_harm_honest(report):
    # 代号冲突危害须如实声明为"引用指代歧义"，且记录 recall 命中0 的实测
    assert "引用指代歧义" in report["notes"]["code_collision_harm"]
    assert "命中0" in report["notes"]["code_collision_harm"]


def test_audit_pure_and_idempotent(idx):
    r1 = kna.audit(idx)
    r2 = kna.audit(idx)
    assert r1["counts"] == r2["counts"]
    assert r1["code_collisions"] == r2["code_collisions"]
    assert r1["anchor_aliases"] == r2["anchor_aliases"]


def test_audit_no_auto_mutation(idx):
    # 审计不得改变索引（纯只读）
    before = json.dumps(idx, ensure_ascii=False, sort_keys=True)
    kna.audit(idx)
    after = json.dumps(idx, ensure_ascii=False, sort_keys=True)
    assert before == after


# ---- 只读无网络 ----
def test_source_readonly_no_network():
    src = (ROOT / "tools" / "knowledge_namespace_audit.py").read_text(encoding="utf-8")
    for bad in ("urllib", "socket", "requests", "http.client"):
        assert bad not in src
    # 不写产物（仅 stdout）
    assert "write_text" not in src and "write_bytes" not in src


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
