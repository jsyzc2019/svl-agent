"""Hermes Learning Loop 候选探针守卫测试（NousResearch/hermes-agent 借鉴）。

覆盖：三维度可证伪反例必红、受控枚举+真bool+六字段、audit 短路取首红与优先级、
selfcheck/live 全绿、一手取证 SHA（README/三源码 binary_exact + 三文档站 text_normalized）
+ 逐字锚点、prereg SHA 先锁、核心术语真空度、§9h 非同构/部分覆盖 BIA 比对、
剔除维度记录、冻结面/_LAZY/账本守恒、只读无网络。
"""

from __future__ import annotations

import ast
import hashlib
import json
import re
from pathlib import Path

import pytest

from svagent import hermes_learning_loop_gate as g

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "audit_hermes_agent_20261212"


# ── G1 闭环分工与抗污染 ──────────────────────────────────────────────
def test_g1_positive():
    assert g.check_g1(g._pos_g1())["code"] == "OK"


@pytest.mark.parametrize("changes,code", [
    ({"lesson_form": "incident_log"}, g.HLC.G1_INCIDENT_LOG),
    ({"lesson_form": "quoted_chat"}, g.HLC.G1_QUOTED_CHAT),
    ({"lesson_form": "bare_rule_no_why"}, g.HLC.G1_BARE_RULE_NO_WHY),
    ({"division": "conflated"}, g.HLC.G1_CONFLATED),
    ({"gate": "gate_undeclared"}, g.HLC.G1_GATE_UNDECLARED),
    ({"skill_trigger": "none"}, g.HLC.G1_NO_SKILL_TRIGGER),
])
def test_g1_negatives(changes, code):
    assert g.check_g1({**g._pos_g1(), **changes})["code"] == code


@pytest.mark.parametrize("changes", [
    {"skill_trigger": "error_deadend_resolved"},
    {"skill_trigger": "user_correction"},
    {"division": "skill_long_procedure_ondemand"},
    {"gate": "approval_required"},
])
def test_g1_other_legal_enums(changes):
    assert g.check_g1({**g._pos_g1(), **changes})["code"] == "OK"


def test_g1_out_of_scope_and_bad_input():
    assert g.check_g1({**g._pos_g1(), "lesson_form": "bogus"})["code"] == g.HLC.INVALID_INPUT
    assert g.check_g1(None)["code"] == g.HLC.INVALID_INPUT
    assert g.check_g1([])["code"] == g.HLC.INVALID_INPUT


def test_g1_priority_form_over_division():
    s = {**g._pos_g1(), "lesson_form": "incident_log", "division": "conflated"}
    assert g.check_g1(s)["code"] == g.HLC.G1_INCIDENT_LOG


# ── G2 陈旧索引每轮披露 ──────────────────────────────────────────────
def test_g2_positive():
    assert g.check_g2(g._pos_g2())["code"] == "OK"


@pytest.mark.parametrize("changes,code", [
    ({"index_compare": "silent_stale"}, g.HLC.G2_SILENT_STALE),
    ({"index_compare": "compare_without_baseline"}, g.HLC.G2_COMPARE_NO_BASELINE),
    ({"index_compare": "no_compare"}, g.HLC.G2_NO_COMPARE),
    ({"diff_scope": "added_only"}, g.HLC.G2_DIFF_INCOMPLETE),
    ({"diff_scope": "none"}, g.HLC.G2_DIFF_INCOMPLETE),
])
def test_g2_negatives(changes, code):
    assert g.check_g2({**g._pos_g2(), **changes})["code"] == code


def test_g2_no_baseline_skip_is_legal():
    assert g.check_g2({"index_compare": "no_baseline_skip", "diff_scope": "none"})["code"] == "OK"


def test_g2_out_of_scope_and_bad_input():
    assert g.check_g2({**g._pos_g2(), "index_compare": "bogus"})["code"] == g.HLC.INVALID_INPUT
    assert g.check_g2(None)["code"] == g.HLC.INVALID_INPUT


def test_g2_priority_fabricate_over_incomplete():
    assert g.check_g2({"index_compare": "silent_stale", "diff_scope": "added_only"})["code"] == g.HLC.G2_SILENT_STALE


# ── G3 有界记忆与作用域硬校验 ────────────────────────────────────────
def test_g3_positive():
    assert g.check_g3(g._pos_g3())["code"] == "OK"


@pytest.mark.parametrize("changes,code", [
    ({"target": "batch_inconsistent"}, g.HLC.G3_BATCH_MIXED_TARGET),
    ({"target": "missing"}, g.HLC.G3_TARGET_MISSING),
    ({"agent_home": "multi_agent_same_home"}, g.HLC.G3_MULTI_AGENT_HOME),
    ({"memory_bound": "unbounded"}, g.HLC.G3_UNBOUNDED),
    ({"snapshot": "live_rewrite"}, g.HLC.G3_LIVE_REWRITE),
])
def test_g3_negatives(changes, code):
    assert g.check_g3({**g._pos_g3(), **changes})["code"] == code


def test_g3_user_target_legal():
    assert g.check_g3({**g._pos_g3(), "target": "user"})["code"] == "OK"


def test_g3_out_of_scope_and_bad_input():
    assert g.check_g3({**g._pos_g3(), "target": "bogus"})["code"] == g.HLC.INVALID_INPUT
    assert g.check_g3(None)["code"] == g.HLC.INVALID_INPUT


def test_g3_priority_target_over_bound():
    s = {**g._pos_g3(), "target": "missing", "memory_bound": "unbounded"}
    assert g.check_g3(s)["code"] == g.HLC.G3_TARGET_MISSING


# ── audit 短路取首红 + 六字段 ────────────────────────────────────────
def test_audit_ok():
    r = g.audit(g.SIX_FIELDS, g._pos_g1(), g._pos_g2(), g._pos_g3())
    assert r["flag"] == g.HLC.FLAG and r["first_red"] is None
    assert r["verdict"] == "GAP_INCONCLUSIVE"


@pytest.mark.parametrize("dim,changes,code", [
    ("g1", {"lesson_form": "incident_log"}, g.HLC.G1_INCIDENT_LOG),
    ("g2", {"index_compare": "silent_stale"}, g.HLC.G2_SILENT_STALE),
    ("g3", {"target": "missing"}, g.HLC.G3_TARGET_MISSING),
])
def test_audit_short_circuit(dim, changes, code):
    args = {"g1": g._pos_g1(), "g2": g._pos_g2(), "g3": g._pos_g3()}
    args[dim] = {**args[dim], **changes}
    r = g.audit(g.SIX_FIELDS, args["g1"], args["g2"], args["g3"])
    assert r["first_red"] == code
    assert r["consumed"] is False and r["enters_verdict"] is False


@pytest.mark.parametrize("six", [{}, {**g.SIX_FIELDS, "extra": True}, {**g.SIX_FIELDS, "consumed": 0}])
def test_audit_six_fields_invalid(six):
    assert g.audit(six, g._pos_g1(), g._pos_g2(), g._pos_g3())["first_red"] == "SIX_FIELDS_INVALID"


def test_six_fields_exact():
    assert g._six_ok(g.SIX_FIELDS)
    expected = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
                "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True}
    assert g.SIX_FIELDS == expected
    assert all(type(v) is bool for v in g.SIX_FIELDS.values())


# ── selfcheck / live ─────────────────────────────────────────────────
def test_selfcheck_green():
    r = g.selfcheck()
    assert r["flag"] == "HLC_SELFCHECK_GREEN" and r["clean"] is True
    assert r["shots"] >= 40


def test_live_green():
    r = g.live()
    assert r["flag"] == "HLC_LIVE_GREEN" and r["clean"] is True
    assert r["shots"] == 3


# ── 一手取证 SHA（binary_exact + text_normalized）────────────────────
def _sha(rel):
    return hashlib.sha256((BASE / rel).read_bytes()).hexdigest()


def test_binary_exact_source_sha():
    expected = {
        "downloads/S_readme.md": "d64434df3a3d22d085a2a5fa18d44f4f3d3868aae63ddb73929802386a606ed5",
        "src/learning_graph.py": "9e453895c8d2ce7daac2ad2fc8cf763283de6c606a0fd899bb041a4af25497ad",
        "src/skills_index_delta.py": "b01dd7ca48ebcf35ead90f94c1df0e1227b66982b91fc33378e66c3596f22a90",
        "src/self_repo_guard.py": "e630e71ec276173c8ab0eb95df3f9c1fcdc8c5d4bd6e0f18cd3640a316543030",
    }
    for rel, want in expected.items():
        assert _sha(rel) == want, rel


def test_text_normalized_source_sha():
    expected = {
        "docs_user-guide_features_skills.html": "939b8a45ad16831d671649eb8ccde44d5eed9a1fc9b3484a6b4dbaa4f6470534",
        "docs_user-guide_features_memory.html": "3ef2d40b3b90c8ca0c980a0fee7e6149a1048dcd7c9dd9cfff9e93a4f643613b",
    }
    for rel, want in expected.items():
        assert _sha(rel) == want, rel


def test_binary_exact_verbatim_anchors():
    rm = (BASE / "downloads/S_readme.md").read_text(encoding="utf-8")
    assert "it creates skills from experience, improves them during use, nudges itself to persist knowledge" in rm
    src = (BASE / "src/skills_index_delta.py").read_text(encoding="utf-8")
    assert "def stage_skills_index_note" in src
    assert "A prompt without an index is never compared: it has no baseline" in src


def test_text_normalized_verbatim_anchors():
    def clean(p):
        raw = p.read_text(encoding="utf-8", errors="replace")
        t = re.sub(r"<script[^>]*>.*?</script>", " ", raw, flags=re.S | re.I)
        t = re.sub(r"<style[^>]*>.*?</style>", " ", t, flags=re.S | re.I)
        t = re.sub(r"<[^>]+>", " ", t)
        import html as _h
        return re.sub(r"\s+", " ", _h.unescape(t))
    sk = clean(BASE / "docs_user-guide_features_skills.html")
    me = clean(BASE / "docs_user-guide_features_memory.html")
    assert "This is the agent's procedural memory" in sk
    assert "it captures lessons, not logs" in sk
    assert "the rule has to stand without the story behind it" in sk
    assert "frozen snapshot at session start" in me


# ── prereg 先锁 ──────────────────────────────────────────────────────
def test_prereg_locked_before_code():
    pre = json.loads((BASE / "prereg.json").read_text(encoding="utf-8"))
    assert pre["locked_before_code"] is True
    assert pre["locked_sources_sha256"] == _sha("sources.json")
    assert set(pre["dimensions"]) == {"G1", "G2", "G3"}
    assert len(pre["controlled_enums"]) == 12


# ── 真空度 + §9h BIA ─────────────────────────────────────────────────
def test_vacuum_terms_zero_in_corpus():
    # 排除本轮新增探针与证据目录，核心术语应在既有语料真空
    terms = ["hermes-agent", " NousResearch", "frozen snapshot", "index freshness", "memory tool"]
    for term in terms:
        hits = []
        for p in (ROOT / "svagent").glob("*.py"):
            if "hermes_learning_loop_gate" in p.name:
                continue
            if term.strip().lower() in p.read_text(encoding="utf-8", errors="replace").lower():
                hits.append(p.name)
        assert not hits, (term, hits)


def test_bia_classification_declared():
    src = json.loads((BASE / "sources.json").read_text(encoding="utf-8"))
    scan = src["dedup_scan"]
    judgments = [x["bia_judgment"] for x in scan["bia_non_isomorphic"]]
    assert judgments and all(j in {"non_isomorphic", "partially_covered_non_isomorphic"} for j in judgments)
    assert any(x.get("coverage_judgment") == "true_increment" for x in scan["vacuum_true_increment"])


def test_excluded_dimension_recorded():
    pre = json.loads((BASE / "prereg.json").read_text(encoding="utf-8"))
    assert "self_repo_guard" in pre["topic"] or "self_repo_guard" in (BASE / "sources.json").read_text(encoding="utf-8")
    assert any("P3" in b for b in pre["boundaries"])


# ── 冻结面 / _LAZY / 账本 / 只读无网络 ───────────────────────────────
def test_frozen_surfaces_unchanged():
    expected = {
        "life_kernel/kernel.py": "b030e858",
        "life_kernel/constitution.json": "fe56291b",
        "authoritative_state.json": "5f7a2584",
        "audit_l3_gap_targeted/result.json": "0f3ccb13",
    }
    for rel, prefix in expected.items():
        assert hashlib.sha256((ROOT / rel).read_bytes()).hexdigest().startswith(prefix), rel


def test_lazy_count_unchanged():
    import svagent.remediation_convergence as rc
    assert len(rc._loading_tests_recomputed()) == 22


def test_ledger_prefix_2400_unchanged():
    with (ROOT / "SESSION_HANDOFF.md").open("rb") as fh:
        head = b"".join(fh.readline() for _ in range(2400))
    assert hashlib.sha256(head).hexdigest().startswith("b7a34ffd")


def test_probe_readonly_no_network():
    tree = ast.parse((ROOT / "svagent/hermes_learning_loop_gate.py").read_text(encoding="utf-8"))
    banned = {"urllib", "requests", "socket", "subprocess", "os"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for n in node.names:
                assert n.name.split(".")[0] not in banned
        elif isinstance(node, ast.ImportFrom) and node.module:
            assert node.module.split(".")[0] not in banned
