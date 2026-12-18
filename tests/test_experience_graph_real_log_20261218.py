"""守卫测试：路径二经验图构造 + from_jsonl 接真实日志（prereg 07cfc084 实现前锁）。

验证：prereg 实现前锁/真实日志 SHA 保真/映射逐字/六维真实计算/EGD 闭环 ok/
三源各有贡献(非退化)/负向自咬翻转/冻结面与引擎探针日志 SHA 零漂移/纯内存无 IO。
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "audit_experience_graph_real_log"))
import engine as E  # noqa: E402

AUDIT = ROOT / "audit_experience_graph_real_log"
PREREG_SHA = "07cfc0848047c54f8be849537ce34e0bf274c3e0258c15867f09eeb54abbc4f6"
LOG_SHA = "bc5b10cf18a71cc6f540012ba7631ccc261ba4f97e6ae66a3b6ca9ae9549d016"
AUTOPOIESIS_SHA = "8da589e4eeff9f7296ae7db579d4a1d762330ed41ed0698b866b29e968270a1f"
PROBE_SHA = "f9c5b2e5d233597da171664f1147af03471f2a3acd87458846f47ef269b87d6f"


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def graph():
    return E.ExperienceGraph.from_jsonl()


@pytest.fixture(scope="module")
def result():
    return json.loads((AUDIT / "result.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def prereg():
    return json.loads((AUDIT / "prereg.json").read_text(encoding="utf-8"))


# ---------------------------------------------------------------- 取证保真
def test_prereg_locked_before_implementation(prereg):
    assert _sha(AUDIT / "prereg.json") == PREREG_SHA
    assert prereg["locked_at_local"] == "2026-12-18 11:37:08 CST"
    assert prereg["scope"]["touches_frozen_five"] is False
    assert prereg["scope"]["enters_verdict_or_gate"] is False
    assert prereg["scope"]["final_authority"] == "用户"


def test_real_log_sha_unchanged(result):
    assert result["real_log_source"] == "falsification_log.jsonl"
    assert result["real_log_sha256"] == LOG_SHA
    assert _sha(ROOT / "falsification_log.jsonl") == LOG_SHA


def test_engine_probes_untouched(result):
    assert result["autopoiesis_sha256"] == AUTOPOIESIS_SHA
    assert result["probe_sha256"] == PROBE_SHA
    assert _sha(ROOT / "svagent" / "autopoiesis.py") == AUTOPOIESIS_SHA
    assert _sha(ROOT / "svagent" / "experience_graph_discipline_gate.py") == PROBE_SHA


def test_frozen_five_unchanged(prereg):
    fb = prereg["frozen_baseline_sha256"]
    for rel, exp in fb.items():
        if rel == "SESSION_HANDOFF.md:1-2400":
            got = hashlib.sha256(
                "".join((ROOT / "SESSION_HANDOFF.md").read_text(encoding="utf-8").splitlines(True)[:2400]).encode()
            ).hexdigest()
        else:
            got = _sha(ROOT / rel)
        assert got == exp, f"frozen drift: {rel}"


# ---------------------------------------------------------------- 映射保真
def test_all_six_records_parsed(graph):
    assert len(graph.cases) == 6
    assert [c.case_id for c in graph.cases] == [f"C{i:02d}" for i in range(1, 7)]


def test_golden_warning_split(graph, result):
    golden = [c for c in graph.cases if c.r == 1]
    warning = [c for c in graph.cases if c.r == 0]
    assert len(golden) == 2 and len(warning) == 4
    assert result["experience_graph"]["golden"]["count"] == 2
    assert result["experience_graph"]["warning"]["count"] == 4
    assert all(c.session == "§4gn" or c.session == "§4go" for c in golden)


def test_mapping_verbatim(graph):
    # detail/finding 逐字来自真实日志，不改写
    c2 = next(c for c in graph.cases if c.case_id == "C02")
    assert "扫描工具" in c2.detail or "取证工具" in c2.detail
    assert c2.text  # what 字段逐字非空
    for c in graph.cases:
        assert c.kind == "rework_outcome"
        assert c.where == "chapter"
        assert c.text_sha == hashlib.sha256(c.text.encode()).hexdigest()


def test_native_fields_absent_honest(graph):
    for c in graph.cases:
        assert "task_anchor_native" in c.native_fields_absent
        assert "one_hop_semantic_native" in c.native_fields_absent


# ---------------------------------------------------------------- 六维结构
def test_all_warnings_have_repair(graph):
    for w in (c for c in graph.cases if c.r == 0):
        assert w.case_id in graph.fixed_by
        rid = graph.fixed_by[w.case_id]
        assert rid in {rc.case_id for rc in graph.repair_cases.values()}
        assert graph.repair_cases[w.case_id].text  # discipline 真实文本非空


def test_six_dimensions_all_compliant(graph, result):
    dims = graph.dimensions()
    assert dims == {
        "case_typing": "golden_warning_typed_edges",
        "repair_edge": "warning_fixed_by_linked",
        "three_source_retrieval": "three_source_dedup_cap",
        "failure_gate_no_mutation": "two_sided_gate_score_no_mutation",
        "hint_priority_budget": "fixedby_warning_golden_budget",
        "online_offline_split": "online_grow_offline_frozen_inference_only",
    }
    assert result["egd_review"]["dimensions"] == dims


def test_three_sources_non_degenerate(graph):
    src = graph._three_sources("§4gb", "构念 precision 基础率 富集 外推")
    assert src["task_local"], "task-local 源不得恒空"
    assert src["semantic"], "semantic 源不得恒空"
    assert src["corrective"], "corrective 源不得恒空"


def test_retrieve_readonly_bounded(graph):
    before = graph.graph_snapshot()
    out = graph.retrieve("§4gb", "构念 precision 基础率", budget=3)
    assert len(out) <= 3
    assert len({c.case_id for c in out}) == len(out)  # dedup
    assert graph.graph_snapshot() == before  # 不改图


def test_hint_priority(graph):
    seq = graph.hint_sequence(budget=4)
    assert seq[0].startswith("R")  # fixed-by 优先
    assert all(not cid.startswith("C") or graph.fixed_by.get(cid) for cid in seq)


# ---------------------------------------------------------------- EGD 闭环
def test_egd_closed_loop_ok(graph, result):
    review = graph.egd_review()
    assert review["egd"]["verdict"] == "ok"
    assert review["egd"]["code"] == "EGD.EXPERIENCE_GRAPH_DISCIPLINE_SCORED"
    assert review["egd"]["six_fields"] == {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }
    assert result["egd_review"]["egd"]["verdict"] == "ok"


# ---------------------------------------------------------------- 负向自咬
def test_negative_remove_repair_flips_d2(graph):
    g = E.ExperienceGraph.from_jsonl()
    g.fixed_by.clear()
    assert g.dimensions()["repair_edge"] == "failures_without_repair_link"
    assert g.egd_review()["egd"]["verdict"] == "flag"


def test_negative_flatten_split_flips_d1(graph):
    g = E.ExperienceGraph.from_jsonl()
    for c in g.cases:
        object.__setattr__(c, "accepted", True)
    assert g.dimensions()["case_typing"] == "flat_undifferentiated_log"
    assert g.egd_review()["egd"]["verdict"] == "flag"


def test_negative_sha_fail_closed():
    with pytest.raises(ValueError):
        E.ExperienceGraph.from_jsonl(expected_sha="0" * 64)


def test_selfcheck_all_green():
    sc = E.selfcheck()
    assert sc["failed"] == []
    assert sc["passed"] == sc["total"] == 16


# ---------------------------------------------------------------- 纯内存无 IO/spawn
def test_engine_no_network_spawn_file_write():
    import ast
    src = (AUDIT / "engine.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    banned_calls = {"system", "popen", "spawn", "Popen", "urlopen", "requests", "socket"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            fn = node.func
            name = fn.attr if isinstance(fn, ast.Attribute) else (fn.id if isinstance(fn, ast.Name) else "")
            assert name not in banned_calls, f"banned call: {name}"
    # 只读日志：write_text 仅出现在 __main__ 落 result/selfcheck，算法路径无写
    assert "open(" not in src  # 统一用 Path.read_text / read_bytes
