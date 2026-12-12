"""assumption-lineage / scoped-validity 候选探针守卫测试（arXiv:2612.13350v2 借鉴）。

覆盖：三维度可证伪反例必红、受控枚举+真bool+六字段、selfcheck/live 全绿、
一手取证 SHA（abs+full binary_exact）+ 逐字锚点、prereg SHA 先锁、
剔除维度记录、冻结面/_LAZY 守恒、只读无网络。
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from svagent import assumption_lineage_gate as g

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "audit_assumption_lineage_20261212"


# ── G1 有效域收窄 ─────────────────────────────────────────────────────
def test_g1_scoped_validity_ok():
    r = g.scoped_validity(g._mutate("scoped_validity"))
    assert r["ok"] is True and r["action"] == "scoped_validity_retained"


@pytest.mark.parametrize("changes,code", [
    ({"anomaly_action": "latest_winner_only"}, g.ALG.G1_LATEST_WINNER_ONLY),
    ({"anomaly_action": "discard_old"}, g.ALG.G1_OLD_LAW_DISCARDED),
    ({"old_law_retained": False}, g.ALG.G1_OLD_LAW_DISCARDED),
    ({"anomaly_action": "append_raw"}, g.ALG.G1_NO_VALIDITY_SCOPE),
    ({"validity_scope_declared": False}, g.ALG.G1_NO_VALIDITY_SCOPE),
    ({"shared_struct_lifted": False}, g.ALG.G1_SHARED_STRUCTURE_LOST),
])
def test_g1_breaches_red(changes, code):
    assert g.scoped_validity(g._mutate("scoped_validity", **changes))["code"] == code


# ── G2 分支 vs 重加权 ─────────────────────────────────────────────────
def test_g2_branch_reweight_ok():
    r = g.branch_vs_reweight(g._mutate("branch_vs_reweight"))
    assert r["ok"] is True and r["action"] == "drift_structure_separated"


@pytest.mark.parametrize("changes,code", [
    ({"drift_kind": "parameter", "revision_action": "branch"}, g.ALG.G2_DRIFT_AS_STRUCTURE),
    ({"revision_action": "overwrite"}, g.ALG.G2_DRIFT_AS_STRUCTURE),
    ({"drift_kind": "structural", "revision_action": "reweight"}, g.ALG.G2_STRUCTURE_AS_DRIFT),
    ({"disagreement_probe": False}, g.ALG.G2_NO_DISAGREEMENT_PROBE),
    ({"drift_kind": "unknown"}, g.ALG.G2_PHANTOM_IDENTIFIABILITY),
    ({"schur_screened": False}, g.ALG.G2_PHANTOM_IDENTIFIABILITY),
])
def test_g2_breaches_red(changes, code):
    assert g.branch_vs_reweight(g._mutate("branch_vs_reweight", **changes))["code"] == code


# ── G3 闭环修订 ───────────────────────────────────────────────────────
def test_g3_closed_loop_ok():
    r = g.closed_loop_revision(g._mutate("closed_loop_revision"))
    assert r["ok"] is True and r["action"] == "closed_loop_verified"


@pytest.mark.parametrize("changes,code", [
    ({"verification_mode": "fused"}, g.ALG.G3_PROPOSAL_VERIFICATION_FUSED),
    ({"verification_mode": "stochastic"}, g.ALG.G3_PROPOSAL_VERIFICATION_FUSED),
    ({"revision_policy": False}, g.ALG.G3_NO_REVISION_POLICY),
    ({"history_treatment": "silent_overwrite"}, g.ALG.G3_SILENT_HISTORY_OVERWRITE),
    ({"history_treatment": "raw_append"}, g.ALG.G3_SILENT_HISTORY_OVERWRITE),
    ({"fault_audit": False}, g.ALG.G3_NO_FAULT_AUDIT),
])
def test_g3_breaches_red(changes, code):
    assert g.closed_loop_revision(g._mutate("closed_loop_revision", **changes))["code"] == code


# ── 入参守卫 ──────────────────────────────────────────────────────────
def test_invalid_inputs():
    assert g.scoped_validity(g._mutate("scoped_validity", old_law_retained="true"))["code"] == g.ALG.INVALID_INPUT
    assert g.branch_vs_reweight(g._mutate("branch_vs_reweight", drift_kind="magic"))["code"] == g.ALG.INVALID_INPUT
    assert g.closed_loop_revision(g._mutate("closed_loop_revision", fault_audit=None))["code"] == g.ALG.INVALID_INPUT
    assert g.scoped_validity("narrow_and_retain")["code"] == g.ALG.INVALID_INPUT


# ── selfcheck / live / audit ──────────────────────────────────────────
def test_selfcheck_green():
    sc = g._selfcheck()
    assert sc["flag"] == "ALG_SELFCHECK_GREEN" and sc["clean"] is True
    assert sc["shots"] == 30


def test_live_green():
    lv = g._live()
    assert lv["flag"] == "ALG_LIVE_GREEN" and lv["clean"] is True
    assert lv["shots"] == 3


def test_audit_aggregate_and_short_circuit():
    assert g.audit({d: g._mutate(d) for d in g.DIMENSIONS})["ok"] is True
    r = g.audit({"scoped_validity": g._mutate("scoped_validity", anomaly_action="latest_winner_only"),
                 "branch_vs_reweight": g._mutate("branch_vs_reweight", disagreement_probe=False)})
    assert r["ok"] is False
    assert r["code"] == g.ALG.G1_LATEST_WINNER_ONLY  # 短路取首红
    assert g.audit({})["code"] == g.ALG.INVALID_INPUT
    assert g.audit([])["code"] == g.ALG.INVALID_INPUT


def test_six_fields():
    assert g._six_ok(g.SIX_FIELDS) is True
    assert all(g.SIX_FIELDS[k] is v for k, v in {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }.items())


# ── 取证完整性 ────────────────────────────────────────────────────────
def test_prereg_sha_locked():
    pre = json.loads((BASE / "prereg.json").read_text())
    raw = (BASE / "sources.json").read_bytes()
    assert pre["locked_before_code"] is True
    assert pre["locked_sources_sha256"] == hashlib.sha256(raw).hexdigest()


@pytest.mark.parametrize("sid,tier", [("S1", "binary_exact"), ("S2", "binary_exact")])
def test_source_tiered_provenance(sid, tier):
    src = json.loads((BASE / "sources.json").read_text())
    entry = next(e for e in src["sources"] if e["id"] == sid)
    assert entry["provenance_tier"] == tier


@pytest.mark.parametrize("sid", ["S1", "S2"])
def test_source_snapshot_sha_and_anchors(sid):
    src = json.loads((BASE / "sources.json").read_text())
    entry = next(e for e in src["sources"] if e["id"] == sid)
    raw = (ROOT / entry["path"]).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == entry["sha256"]
    text = raw.decode("utf-8")
    for anchor in entry["verbatim_anchors"]:
        assert anchor in text, anchor


def test_excluded_dimension_recorded():
    pre = json.loads((BASE / "prereg.json").read_text())
    r = json.loads((BASE / "result.json").read_text())
    assert pre["bia_comparison"]["excluded_dimension"]["name"] == "single_run_failure_causal_attribution"
    assert r["bia_comparison"]["excluded_dimension"]["coverage_judgment"] == "fully_covered_existing"


def test_result_toplevel_verdict_and_sha():
    r = json.loads((BASE / "result.json").read_text())
    assert r["verdict"] == "CODE_INTEGRATED_CANDIDATE"
    assert r["probe_sha256"] == hashlib.sha256((ROOT / "svagent" / "assumption_lineage_gate.py").read_bytes()).hexdigest()
    assert r["prereg_sha256"] == hashlib.sha256((BASE / "prereg.json").read_bytes()).hexdigest()


# ── 守恒 ──────────────────────────────────────────────────────────────
def test_source_readonly_no_network_import():
    import ast
    tree = ast.parse((ROOT / "svagent" / "assumption_lineage_gate.py").read_text(encoding="utf-8"))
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
