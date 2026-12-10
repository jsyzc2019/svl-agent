"""HMEM 候选探针守卫测试（hindsightai/hindsight 借鉴，§9c）。

标准 import，不出现动态加载函数名 + 内核字样双字面串（避 §4S585 加载计数坑）。
覆盖：六维度可证伪反例必红、六字段真bool、受控枚举、只读无网络、守恒、prereg SHA。
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import pytest

from svagent import hindsight_memory_gate as h

ROOT = Path(__file__).resolve().parent.parent


# ── 基线构造 ─────────────────────────────────────────────────────────
def _four(**kw):
    d = {"network": "opinion", "confidence": 0.7, "has_timestamp": True,
         "is_evidence": False, "is_inference": True}
    d.update(kw)
    return d


def _belief(**kw):
    d = {"old_c": 0.7, "new_c": 0.85, "direction": "strengthen", "new_evidence": True,
         "has_timestamp": True, "silent_overwrite": False}
    d.update(kw)
    return d


def _obs(**kw):
    d = {"preference_neutral": True, "disposition_influence": False, "confidence": None,
         "async_synthesis": True, "source_facts": 3, "full_refresh": False, "page_cleared": False}
    d.update(kw)
    return d


def _op(**kw):
    d = {"operation": "recall", "strategies": set(h.RETRIEVAL_STRATEGY), "rrf": True,
         "rerank": True, "budget_tokens": 2048, "graph_links": set(h.GRAPH_LINK),
         "profile_disposition": False}
    d.update(kw)
    return d


def _def(**kw):
    d = {"bank_id_retain": "u-1", "bank_id_query": "u-1", "has_secret": True, "defense_action": "redact"}
    d.update(kw)
    return d


def _clr(**kw):
    d = {"fact_belief_summary_distinct": True, "traceable": True, "auditable": True,
         "decision_typed": True, "benchmark_discounted": True}
    d.update(kw)
    return d


# ── 结构 ─────────────────────────────────────────────────────────────
def test_six_fields_exact_and_true_bool():
    assert h.SIX_FIELDS == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }
    assert all(type(v) is bool for v in h.SIX_FIELDS.values())


def test_six_ok_rejects_disguise():
    assert h._six_ok(h.SIX_FIELDS) is True
    for bad_val in ("false", 0, 1, "true", None, []):
        bad = dict(h.SIX_FIELDS)
        bad["consumed"] = bad_val
        assert h._six_ok(bad) is False


@pytest.mark.parametrize("enum", [
    h.NETWORK, h.EVIDENCE_DIR, h.RETRIEVAL_STRATEGY,
    h.GRAPH_LINK, h.DEFENSE_ACTION, h.DISPOSITION, h.OPERATION,
])
def test_controlled_enums_frozenset(enum):
    assert isinstance(enum, frozenset)
    assert all(isinstance(x, str) for x in enum)


# ── H1 四网络分区 ────────────────────────────────────────────────────
def test_four_baseline_ok():
    assert h.four_networks(_four())["ok"] is True


def test_four_world_no_confidence_ok():
    assert h.four_networks(_four(network="world", confidence=None,
                                 is_evidence=True, is_inference=False))["ok"] is True


@pytest.mark.parametrize("kw,code", [
    ({"confidence": None}, "HMEM.OPINION_MISSING_CONFIDENCE"),
    ({"confidence": 1.5}, "HMEM.CONFIDENCE_OUT_OF_RANGE"),
    ({"network": "world", "confidence": 0.5}, "HMEM.OBJECTIVE_CARRIES_CONFIDENCE"),
    ({"network": "unknown"}, "HMEM.INVALID_INPUT"),
    ({"is_evidence": True, "is_inference": True}, "HMEM.EVIDENCE_IN_INFERENCE"),
    ({"has_timestamp": "false"}, "HMEM.INVALID_INPUT"),
])
def test_four_breaches_red(kw, code):
    assert h.four_networks(_four(**kw))["code"] == code


# ── H2 信念演化 ──────────────────────────────────────────────────────
def test_belief_baseline_ok():
    assert h.belief_evolution(_belief())["ok"] is True


@pytest.mark.parametrize("kw,code", [
    ({"silent_overwrite": True}, "HMEM.SILENT_OVERWRITE"),
    ({"direction": "weaken"}, "HMEM.DIRECTION_MISMATCH"),
    ({"new_c": 1.5}, "HMEM.CONFIDENCE_OUT_OF_RANGE"),
    ({"has_timestamp": False}, "HMEM.MISSING_TIMESTAMP"),
    ({"direction": "sideways"}, "HMEM.INVALID_INPUT"),
])
def test_belief_breaches_red(kw, code):
    assert h.belief_evolution(_belief(**kw))["code"] == code


def test_belief_weaken_ok():
    assert h.belief_evolution(_belief(old_c=0.85, new_c=0.55, direction="weaken"))["ok"] is True


def test_belief_no_new_evidence_skips_direction_check():
    # 无新证据时不改置信度，方向检查不适用；此处 new_c==old_c 合法
    assert h.belief_evolution(_belief(old_c=0.7, new_c=0.7, new_evidence=False,
                                      direction="weaken"))["ok"] is True


# ── H3 observation 中性 ──────────────────────────────────────────────
def test_obs_baseline_ok():
    assert h.observation_neutrality(_obs())["ok"] is True


@pytest.mark.parametrize("kw,code", [
    ({"disposition_influence": True}, "HMEM.OBSERVATION_DISPOSITION_LEAK"),
    ({"preference_neutral": False}, "HMEM.OBSERVATION_DISPOSITION_LEAK"),
    ({"confidence": 0.6}, "HMEM.OBSERVATION_CARRIES_CONFIDENCE"),
    ({"full_refresh": True, "source_facts": 0}, "HMEM.STALE_PAGE_NOT_CLEARED"),
])
def test_obs_breaches_red(kw, code):
    assert h.observation_neutrality(_obs(**kw))["code"] == code


def test_obs_full_refresh_source_gone_cleared_ok():
    assert h.observation_neutrality(
        _obs(full_refresh=True, source_facts=0, page_cleared=True))["ok"] is True


# ── H4 三操作 + 检索融合 ─────────────────────────────────────────────
def test_op_baseline_ok():
    assert h.retain_recall_reflect(_op())["ok"] is True


@pytest.mark.parametrize("kw,code", [
    ({"strategies": {"semantic"}}, "HMEM.MISSING_RETRIEVAL_STRATEGY"),
    ({"rrf": False}, "HMEM.MISSING_RRF"),
    ({"rerank": False}, "HMEM.MISSING_RERANK"),
    ({"budget_tokens": None}, "HMEM.MISSING_BUDGET"),
    ({"strategies": {"semantic", "unknown"}}, "HMEM.FREE_FORM_ENUM"),
    ({"operation": "bad"}, "HMEM.INVALID_INPUT"),
])
def test_op_breaches_red(kw, code):
    assert h.retain_recall_reflect(_op(**kw))["code"] == code


def test_op_reflect_needs_disposition():
    assert h.retain_recall_reflect(_op(operation="reflect", profile_disposition=True))["ok"] is True
    assert h.retain_recall_reflect(_op(operation="reflect"))["code"] == "HMEM.OP_MIXED"


def test_op_retain_must_not_carry_disposition():
    assert h.retain_recall_reflect(_op(operation="retain", profile_disposition=True))["code"] == "HMEM.OP_MIXED"


# ── H5 bank 隔离 / defense ───────────────────────────────────────────
def test_defense_baseline_ok():
    assert h.bank_isolation_defense(_def())["ok"] is True


@pytest.mark.parametrize("kw,code", [
    ({"bank_id_query": "u-2"}, "HMEM.CROSS_BANK_LEAKAGE"),
    ({"defense_action": None}, "HMEM.SECRET_NOT_DEFENDED"),
    ({"defense_action": "log"}, "HMEM.FREE_FORM_ENUM"),
])
def test_defense_breaches_red(kw, code):
    assert h.bank_isolation_defense(_def(**kw))["code"] == code


def test_defense_no_secret_no_action_ok():
    assert h.bank_isolation_defense(_def(has_secret=False, defense_action=None))["ok"] is True


# ── H6 epistemic clarity ─────────────────────────────────────────────
def test_clarity_baseline_ok():
    assert h.epistemic_clarity(_clr())["ok"] is True


@pytest.mark.parametrize("kw,code", [
    ({"fact_belief_summary_distinct": False}, "HMEM.EVIDENCE_IN_INFERENCE"),
    ({"traceable": False}, "HMEM.UNTRACEABLE_UPDATE"),
    ({"auditable": False}, "HMEM.UNTRACEABLE_UPDATE"),
    ({"decision_typed": False}, "HMEM.DECISION_TEXT_UNPARSED"),
])
def test_clarity_breaches_red(kw, code):
    assert h.epistemic_clarity(_clr(**kw))["code"] == code


# ── selfcheck / live / CLI ───────────────────────────────────────────
def test_selfcheck_all_green():
    s = h.selfcheck()
    assert s["flag"] == "HMEM_SELFCHECK_GREEN" and s["clean"] and all(s["detail"].values())


def test_live_all_green():
    l = h.live()
    assert l["flag"] == "HMEM_LIVE_GREEN" and l["clean"]


def test_cli_contract():
    p = subprocess.run(["python3.11", "-m", "svagent.hindsight_memory_gate"],
                       cwd=ROOT, capture_output=True, text=True)
    assert p.returncode == 0
    out = json.loads(p.stdout)
    assert out["selfcheck"]["clean"] and out["live"]["clean"]
    assert out["six_fields"] == h.SIX_FIELDS


# ── 只读 / 守恒 / 证据 ───────────────────────────────────────────────
def test_source_readonly_no_runtime_network_import():
    src = (ROOT / "svagent" / "hindsight_memory_gate.py").read_text(encoding="utf-8")
    import ast
    tree = ast.parse(src)
    banned = {"urllib", "socket", "http", "httpx", "requests", "subprocess"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                assert a.name.split(".")[0] not in banned
        elif isinstance(node, ast.ImportFrom) and node.module:
            assert node.module.split(".")[0] not in banned


def test_frozen_surfaces_unchanged():
    expected = {
        "life_kernel/kernel.py": "b030e858",
        "life_kernel/constitution.json": "fe56291b",
        "authoritative_state.json": "5f7a2584",
        "audit_l3_gap_targeted/result.json": "0f3ccb13",
    }
    for rel, prefix in expected.items():
        digest = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
        assert digest.startswith(prefix), rel


def test_lazy_count_unchanged():
    import svagent.remediation_convergence as rc
    assert len(rc._loading_tests_recomputed()) == 22


def test_prereg_sha_locked_before_code():
    pre = json.loads((ROOT / "audit_hindsight_20261210" / "prereg.json").read_text())
    raw = (ROOT / "audit_hindsight_20261210" / "sources.json").read_bytes()
    assert pre["source_sha256"] == hashlib.sha256(raw).hexdigest()


def test_source_file_sha256_match_downloaded_bytes():
    src = json.loads((ROOT / "audit_hindsight_20261210" / "sources.json").read_text())
    for entry in src["files"]:
        fp = ROOT / entry["path"]
        assert fp.exists(), entry["path"]
        assert hashlib.sha256(fp.read_bytes()).hexdigest() == entry["sha256"], entry["path"]
