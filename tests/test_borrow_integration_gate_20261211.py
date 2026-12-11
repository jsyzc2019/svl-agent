"""BIA 候选探针守卫测试（已覆盖项四环节增量处理，用户建议，§9c）。

覆盖：四环节可证伪反例必红、六字段真bool、受控枚举、只读无网络、
冻结面/_LAZY守恒、prereg SHA、sources 全文件 SHA、真实示范可复现。
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from svagent import borrow_integration_gate as b

ROOT = Path(__file__).resolve().parent.parent


# ── B1 比对 ───────────────────────────────────────────────────────────
def test_b1_fully_covered_ok():
    assert b.compare({"claims": ["a", "b"], "covered": ["a", "b"], "coverage": "fully_covered"})["ok"] is True


def test_b1_structural_gap_honest_ok():
    assert b.compare({"claims": ["a"], "covered": [], "coverage": "structural_gap"})["ok"] is True


@pytest.mark.parametrize("payload,code", [
    ({"claims": ["a", "b"], "covered": ["a"], "coverage": "fully_covered"}, b.BIA.COVERAGE_OVERCLAIM),
    ({"claims": ["a", "b"], "covered": ["a", "b"], "coverage": "partial_covered"}, b.BIA.PARTIAL_UNDISCLOSED),
])
def test_b1_breaches_red(payload, code):
    assert b.compare(payload)["code"] == code


# ── B2 融优 ───────────────────────────────────────────────────────────
def test_b2_absorb_support_ok():
    r = b.merge({"coverage": "partial_covered", "uncovered_dims": ["x"], "absorb": True,
                 "support_anchored": True, "changes_frozen": False})
    assert r["ok"] is True and r["action"] == "absorb_candidate_support"


def test_b2_preserve_full_ok():
    r = b.merge({"coverage": "fully_covered", "uncovered_dims": [], "absorb": False,
                 "support_anchored": False, "changes_frozen": False})
    assert r["ok"] is True and r["action"] == "preserve"


@pytest.mark.parametrize("payload,code", [
    ({"coverage": "partial_covered", "uncovered_dims": ["x"], "absorb": True,
      "support_anchored": True, "changes_frozen": True}, b.BIA.MERGE_TOUCHES_FROZEN),
    ({"coverage": "fully_covered", "uncovered_dims": [], "absorb": True,
      "support_anchored": True, "changes_frozen": False}, b.BIA.MERGE_UNNECESSARY),
    ({"coverage": "partial_covered", "uncovered_dims": ["x"], "absorb": True,
      "support_anchored": False, "changes_frozen": False}, b.BIA.MERGE_UNANCHORED),
    ({"coverage": "partial_covered", "uncovered_dims": ["x"], "absorb": False,
      "support_anchored": False, "changes_frozen": False}, b.BIA.MERGE_OPPORTUNITY_MISSED),
])
def test_b2_breaches_red(payload, code):
    assert b.merge(payload)["code"] == code


# ── B3 聚优 ───────────────────────────────────────────────────────────
def test_b3_meta_principle_ok():
    r = b.aggregate({"sources": [{"source_id": "a", "is_same_origin": False},
                                {"source_id": "b", "is_same_origin": False}],
                     "claim_independent": True, "orthogonal": False,
                     "aggregate_to": "meta_principle", "claim_enters_verdict": False})
    assert r["ok"] is True and r["action"] == "aggregated_meta_principle"


def test_b3_lineage_discount_ok():
    r = b.aggregate({"sources": [{"source_id": "a", "is_same_origin": True},
                                {"source_id": "b", "is_same_origin": True}],
                     "claim_independent": False, "orthogonal": False,
                     "aggregate_to": "lineage_discount", "claim_enters_verdict": False})
    assert r["ok"] is True and r["action"] == "discounted"


@pytest.mark.parametrize("payload,code", [
    ({"sources": [{"source_id": "a", "is_same_origin": True},
                  {"source_id": "b", "is_same_origin": True}],
      "claim_independent": True, "orthogonal": False,
      "aggregate_to": "meta_principle", "claim_enters_verdict": False}, b.BIA.LINEAGE_NOT_DISCOUNTED),
    ({"sources": [{"source_id": "a", "is_same_origin": False},
                  {"source_id": "b", "is_same_origin": False}],
      "claim_independent": True, "orthogonal": True,
      "aggregate_to": "meta_principle", "claim_enters_verdict": False}, b.BIA.ORTHOGONAL_FORCED_MERGE),
    ({"sources": [{"source_id": "a", "is_same_origin": False},
                  {"source_id": "b", "is_same_origin": False}],
      "claim_independent": True, "orthogonal": False,
      "aggregate_to": "meta_principle", "claim_enters_verdict": True}, b.BIA.AGGREGATE_ENTERS_VERDICT),
])
def test_b3_breaches_red(payload, code):
    assert b.aggregate(payload)["code"] == code


# ── B4 消融 ───────────────────────────────────────────────────────────
def test_b4_ablation_confirmed_ok():
    r = b.ablate({"merged": True, "ablation_run": True, "result": "degrades",
                  "writes_temp_copy": True, "claims_effective": True})
    assert r["ok"] is True and r["action"] == "ablation_confirmed"


def test_b4_inconclusive_honest_ok():
    r = b.ablate({"merged": True, "ablation_run": False, "result": "inconclusive",
                  "writes_temp_copy": False, "claims_effective": False})
    assert r["ok"] is True and r["action"] == "inconclusive_honest"


@pytest.mark.parametrize("payload,code", [
    ({"merged": True, "ablation_run": False, "result": "degrades",
      "writes_temp_copy": False, "claims_effective": True}, b.BIA.NO_ABLATION_EVIDENCE),
    ({"merged": True, "ablation_run": True, "result": "degrades",
      "writes_temp_copy": False, "claims_effective": True}, b.BIA.ABLATION_OUTSIDE_TEMP),
    ({"merged": True, "ablation_run": True, "result": "neutral",
      "writes_temp_copy": True, "claims_effective": True}, b.BIA.FALSE_EFFECTIVENESS_CLAIM),
])
def test_b4_breaches_red(payload, code):
    assert b.ablate(payload)["code"] == code


# ── 受控枚举 / 入参守卫 / 六字段 ──────────────────────────────────────
@pytest.mark.parametrize("fn,payload", [
    (b.compare, "not a dict"),
    (b.merge, "not a dict"),
    (b.aggregate, "not a dict"),
    (b.ablate, "not a dict"),
])
def test_non_dict_invalid(fn, payload):
    assert fn(payload)["code"] == b.BIA.INVALID_INPUT


@pytest.mark.parametrize("fn,dimension,field,val", [
    (b.compare, "compare", "coverage", "unknown"),
    (b.merge, "merge", "absorb", 1),
    (b.aggregate, "aggregate", "aggregate_to", "whatever"),
    (b.ablate, "ablate", "result", "maybe"),
])
def test_bad_enum_or_bool_invalid(fn, dimension, field, val):
    payload = b._mutate(dimension, **{field: val})
    assert fn(payload)["code"] == b.BIA.INVALID_INPUT


def test_audit_green_all_four():
    case = {d: b._mutate(d) for d in b.DIMENSIONS}
    assert b.audit(case)["verdict"] == "GREEN"


def test_audit_red_on_breach():
    case = {"compare": b._mutate("compare", covered=["a"])}
    r = b.audit(case)
    assert r["verdict"] == "RED"
    assert r["failed_dimensions"] == ["compare"]
    assert r["code"] == b.BIA.COVERAGE_OVERCLAIM


def test_six_fields_true_bool_and_invariant():
    assert set(b.SIX_FIELDS) == {
        "verdict_unchanged", "consumed", "is_gate_verdict",
        "ambient_still_zero", "enters_verdict", "never_self_declare_L5",
    }
    assert all(v is True or v is False for v in b.SIX_FIELDS.values())
    assert b._six_ok(b.SIX_FIELDS) is True


def test_selfcheck_and_live_green():
    sc = b._selfcheck(); lv = b._live()
    assert sc["clean"] is True and lv["clean"] is True
    assert all(sc["detail"].values())


# ── 只读 / 守恒 / 证据 ───────────────────────────────────────────────
def test_source_readonly_no_runtime_network_import():
    src = (ROOT / "svagent" / "borrow_integration_gate.py").read_text(encoding="utf-8")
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
    pre = json.loads((ROOT / "audit_borrow_integrate_20261211" / "prereg.json").read_text())
    raw = (ROOT / "audit_borrow_integrate_20261211" / "sources.json").read_bytes()
    assert pre["locked_sources_sha256"] == hashlib.sha256(raw).hexdigest()


def test_source_file_sha256_match_downloaded_bytes():
    src = json.loads((ROOT / "audit_borrow_integrate_20261211" / "sources.json").read_text())
    for entry in src["files"]:
        fp = ROOT / entry["path"]
        assert fp.exists(), entry["path"]
        text = fp.read_text(encoding="utf-8")
        # 逐字锚点对所有条目都必须命中（证据链核心，不放水）
        for anchor in entry["verbatim_anchors"]:
            assert anchor in text, (entry["path"], anchor)
        # 冻结取证源校验字节指纹；活规范文档(anchor_only)只锁锚点不锁字节
        if entry["provenance_tier"] == "anchor_only":
            assert "no_byte_lock_reason" in entry, entry["path"]
            continue
        assert hashlib.sha256(fp.read_bytes()).hexdigest() == entry["sha256"], entry["path"]


def test_real_demo_reproducible():
    """真实示范可复现：3 partial / 1 fully，align 既有去重判定。"""
    import subprocess
    cp = subprocess.run(["python3.11", "audit_borrow_integrate_20261211/demo_bia.py"],
                        cwd=ROOT, capture_output=True, text=True)
    assert cp.returncode == 0, cp.stderr
    d = json.loads(cp.stdout)
    assert d["diagnosis"]["partial_count"] == 3
    assert d["diagnosis"]["fully_count"] == 1
    assert "skill_lifecycle_honesty" in d["diagnosis"]["merge_opportunities"]
    assert d["B3_aggregate"]["claim_independent_same_origin"]["code"] == b.BIA.LINEAGE_NOT_DISCOUNTED
    assert d["B4_ablate"]["claims_effective_without_ablation"]["code"] == b.BIA.NO_ABLATION_EVIDENCE
