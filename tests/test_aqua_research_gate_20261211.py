"""AQUA 候选探针守卫测试（AQuA 递归研究治理借鉴，arXiv:2608.12841v3）。

覆盖：四维度可证伪反例必红、受控枚举+真bool、六字段、selfcheck/live 全绿、
一手取证 SHA（HTML/abs 原始字节 + 归一化文本）+ 逐字锚点、prereg SHA、
冻结面/_LAZY 守恒、只读无网络。
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from svagent import aqua_research_gate as a

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "audit_aqua_20261211"


# ── A1 因果封闭 ───────────────────────────────────────────────────────
def test_a1_causal_ok():
    assert a.causal_closure(a._mutate("causal_closure"))["ok"] is True


@pytest.mark.parametrize("payload,code", [
    (a._mutate("causal_closure", operator_kind="future_primitive"), a.AQUA.FUTURE_PRIMITIVE_FORBIDDEN),
    (a._mutate("causal_closure", reads="future_data"), a.AQUA.FUTURE_PRIMITIVE_FORBIDDEN),
    (a._mutate("causal_closure", reads="current_timestamp"), a.AQUA.FUTURE_LEAK_TIME_SERIES),
    (a._mutate("causal_closure", operator_kind="cross_sectional", reads="trailing_window"), a.AQUA.FUTURE_LEAK_CROSS_SECTION),
    (a._mutate("causal_closure", registration_checked=False), a.AQUA.OPERATOR_UNREGISTERED),
])
def test_a1_breaches_red(payload, code):
    assert a.causal_closure(payload)["code"] == code


# ── A2 密封沙盒 ───────────────────────────────────────────────────────
def test_a2_sealed_ok():
    assert a.sealed_sandbox(a._mutate("sealed_sandbox"))["ok"] is True


def test_a2_harness_ok():
    r = a.sealed_sandbox(a._mutate("sealed_sandbox", actor="harness"))
    assert r["ok"] is True and r["action"] == "harness_controls"


@pytest.mark.parametrize("field", ["writes_data", "writes_label", "writes_split", "writes_evaluator"])
def test_a2_sandbox_tamper_red(field):
    assert a.sealed_sandbox(a._mutate("sealed_sandbox", **{field: True}))["code"] == a.AQUA.SANDBOX_TAMPERED


def test_a2_unconstrained_red():
    assert a.sealed_sandbox(a._mutate("sealed_sandbox", emits_only_spec=False))["code"] == a.AQUA.UNCONSTRAINED_ACTION


# ── A3 冻结终评窗 ─────────────────────────────────────────────────────
def test_a3_final_sealed_ok():
    r = a.frozen_final_eval(a._mutate("frozen_final_eval"))
    assert r["ok"] is True and r["action"] == "final_eval_sealed"


def test_a3_validation_loop_ok():
    r = a.frozen_final_eval(a._mutate("frozen_final_eval", window="validation",
                                      score_returned_to_agent=True, config_frozen=False, scored_once=False))
    assert r["ok"] is True and r["action"] == "validation_loop"


@pytest.mark.parametrize("changes,code", [
    ({"config_frozen": False}, a.AQUA.FINAL_EVAL_BEFORE_FREEZE),
    ({"score_returned_to_agent": True}, a.AQUA.FINAL_EVAL_LEAKED_TO_SEARCH),
    ({"used_for_ranking": True}, a.AQUA.FINAL_EVAL_LEAKED_TO_SEARCH),
    ({"scored_once": False}, a.AQUA.FINAL_EVAL_REPEATED),
    ({"diff_scope": "touches_sandbox"}, a.AQUA.SANDBOX_TAMPERED),
    ({"diff_scope": "multi_knob"}, a.AQUA.DIFF_NOT_COMPARABLE),
])
def test_a3_breaches_red(changes, code):
    assert a.frozen_final_eval(a._mutate("frozen_final_eval", **changes))["code"] == code


# ── A4 可证伪提案 ─────────────────────────────────────────────────────
def test_a4_falsifiable_ok():
    r = a.falsifiable_proposal(a._mutate("falsifiable_proposal"))
    assert r["ok"] is True and r["action"] == "falsifiable_and_auditable"


@pytest.mark.parametrize("changes,code", [
    ({"has_refutation_conditions": False}, a.AQUA.INCOMPLETE_PROPOSAL),
    ({"has_hypothesis": False}, a.AQUA.INCOMPLETE_PROPOSAL),
    ({"proposal_before_artifact": False}, a.AQUA.PROPOSAL_AFTER_ARTIFACT),
    ({"handoff": "direct_agent_call"}, a.AQUA.MANAGER_BYPASS),
    ({"belief_updated_from_evidence": False}, a.AQUA.BELIEF_NOT_EVIDENCE_BOUND),
])
def test_a4_breaches_red(changes, code):
    assert a.falsifiable_proposal(a._mutate("falsifiable_proposal", **changes))["code"] == code


# ── 入参守卫 ──────────────────────────────────────────────────────────
def test_invalid_inputs():
    assert a.causal_closure("x")["code"] == a.AQUA.INVALID_INPUT
    assert a.causal_closure(a._mutate("causal_closure", operator_kind="x"))["code"] == a.AQUA.INVALID_INPUT
    assert a.causal_closure(a._mutate("causal_closure", reads="yesterday"))["code"] == a.AQUA.INVALID_INPUT
    assert a.sealed_sandbox(a._mutate("sealed_sandbox", writes_data=1))["code"] == a.AQUA.INVALID_INPUT
    assert a.frozen_final_eval(a._mutate("frozen_final_eval", window="test"))["code"] == a.AQUA.INVALID_INPUT
    assert a.falsifiable_proposal(a._mutate("falsifiable_proposal", handoff="self"))["code"] == a.AQUA.INVALID_INPUT


# ── selfcheck / live / audit ──────────────────────────────────────────
def test_selfcheck_green():
    sc = a._selfcheck()
    assert sc["flag"] == "AQUA_SELFCHECK_GREEN" and sc["clean"] is True
    assert sc["shots"] == 32


def test_live_green():
    lv = a._live()
    assert lv["flag"] == "AQUA_LIVE_GREEN" and lv["clean"] is True


def test_audit_aggregate():
    assert a.audit({d: a._mutate(d) for d in a.DIMENSIONS})["verdict"] == "GREEN"
    r = a.audit({"frozen_final_eval": a._mutate("frozen_final_eval", score_returned_to_agent=True)})
    assert r["verdict"] == "RED" and "frozen_final_eval" in r["failed_dimensions"]


# ── 取证完整性 ────────────────────────────────────────────────────────
def test_prereg_sha_locked():
    pre = json.loads((BASE / "prereg.json").read_text())
    raw = (BASE / "sources.json").read_bytes()
    assert pre["locked_before_code"] is True
    assert pre["locked_sources_sha256"] == hashlib.sha256(raw).hexdigest()


def test_result_toplevel_verdict_and_sha():
    """§4S609 教训：result.json 必须带顶层 verdict；SHA 与现场锁定一致。"""
    r = json.loads((BASE / "result.json").read_text())
    assert r["verdict"] == "CODE_INTEGRATED_CANDIDATE"
    assert r["probe_sha256"] == hashlib.sha256((ROOT / "svagent" / "aqua_research_gate.py").read_bytes()).hexdigest()
    assert r["prereg_sha256"] == hashlib.sha256((BASE / "prereg.json").read_bytes()).hexdigest()


def test_source_tiered_provenance():
    src = json.loads((BASE / "sources.json").read_text())
    tiers = {e["id"]: e["provenance_tier"] for e in src["sources"] if "provenance_tier" in e}
    assert tiers["S1"] == "binary_exact"
    assert tiers["S2"] == "binary_exact"
    assert tiers["S3"] == "anchor_only"


def test_normalized_text_anchors():
    """归一化正文逐字锚点全部 grep-in-text 命中（证据链核心，不放水）。"""
    src = json.loads((BASE / "sources.json").read_text())
    s3 = next(e for e in src["sources"] if e["id"] == "S3")
    text = (ROOT / s3["path"]).read_text(encoding="utf-8")
    assert hashlib.sha256(text.encode()).hexdigest() == s3["sha256"]
    for anchor in s3["verbatim_anchors"]:
        assert anchor in text, anchor


# ── 守恒 ──────────────────────────────────────────────────────────────
def test_source_readonly_no_network_import():
    import ast
    tree = ast.parse((ROOT / "svagent" / "aqua_research_gate.py").read_text(encoding="utf-8"))
    banned = {"urllib", "socket", "http", "httpx", "requests", "subprocess"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for n in node.names:
                assert n.name.split(".")[0] not in banned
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
        assert hashlib.sha256((ROOT / rel).read_bytes()).hexdigest().startswith(prefix), rel


def test_lazy_count_unchanged():
    import svagent.remediation_convergence as rc
    assert len(rc._loading_tests_recomputed()) == 22


def test_ledger_prefix_2400_unchanged():
    with (ROOT / "SESSION_HANDOFF.md").open("rb") as fh:
        head = b"".join(fh.readline() for _ in range(2400))
    assert hashlib.sha256(head).hexdigest().startswith("b7a34ffd")
