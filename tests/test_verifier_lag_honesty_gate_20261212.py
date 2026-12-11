"""verifier-lag / verification-plateau 候选探针守卫测试（arXiv:2612.12902v1 借鉴）。

覆盖：三维度可证伪反例必红、受控枚举+真bool+六字段、selfcheck/live 全绿、
一手取证 SHA（abs+full binary_exact）+ 逐字锚点、prereg SHA 先锁、
剔除维度记录、冻结面/_LAZY 守恒、只读无网络。
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from svagent import verifier_lag_honesty_gate as v

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "audit_solver_selection_lag_20261212"


# ── G1 验证高原 ───────────────────────────────────────────────────────
def test_g1_plateau_disclosed_ok():
    r = v.verification_plateau(v._mutate("verification_plateau"))
    assert r["ok"] is True and r["action"] == "plateau_disclosed"


@pytest.mark.parametrize("changes,code", [
    ({"realized_equated_oracle": True}, v.VLP.G1_REALIZED_EQUATED_ORACLE),
    ({"gap_disclosed": True, "gap_trend": "stable"}, v.VLP.G1_GAP_TREND_HIDDEN),
    ({"gap_disclosed": True, "gap_trend": "closing"}, v.VLP.G1_GAP_TREND_HIDDEN),
    ({"gap_disclosed": False, "gap_trend": "widening"}, v.VLP.G1_PLATEAU_MASKED),
    ({"solver_evolved": False, "verifier_frozen": True, "freeze_declared": False,
      "gap_disclosed": True, "gap_trend": "stable"}, v.VLP.G1_VERIFIER_FROZEN_UNDECLARED),
])
def test_g1_breaches_red(changes, code):
    assert v.verification_plateau(v._mutate("verification_plateau", **changes))["code"] == code


# ── G2 RVD 三约束 ─────────────────────────────────────────────────────
def test_g2_rvd_ok():
    r = v.rvd_evidence_distillation(v._mutate("rvd_evidence_distillation"))
    assert r["ok"] is True and r["action"] == "rvd_constraints_satisfied"


@pytest.mark.parametrize("changes,code", [
    ({"solver_frozen": False}, v.VLP.G2_SOLVER_NOT_FROZEN),
    ({"ambiguous_policy": "labeled"}, v.VLP.G2_AMBIGUITY_LABELED),
    ({"ambiguous_policy": "discarded"}, v.VLP.G2_AMBIGUITY_LABELED),
    ({"gate_slice": "none"}, v.VLP.G2_NO_ONE_USE_GATE),
    ({"evidence_source": "pre_commit"}, v.VLP.G2_EVIDENCE_NOT_POSTCOMMIT),
    ({"evidence_source": "none"}, v.VLP.G2_EVIDENCE_NOT_POSTCOMMIT),
    ({"ranking_scope": "cross_pool"}, v.VLP.G2_CROSS_POOL_LEAK),
    ({"ranking_scope": "none"}, v.VLP.G2_CROSS_POOL_LEAK),
])
def test_g2_breaches_red(changes, code):
    assert v.rvd_evidence_distillation(v._mutate("rvd_evidence_distillation", **changes))["code"] == code


# ── G3 条件化 gain ────────────────────────────────────────────────────
def test_g3_conditional_ok():
    r = v.conditional_gain_honesty(v._mutate("conditional_gain_honesty"))
    assert r["ok"] is True and r["action"] == "conditional_gain_disclosed"


@pytest.mark.parametrize("changes,code", [
    ({"gain_condition": "unconditional"}, v.VLP.G3_UNCONDITIONAL_GAIN_CLAIM),
    ({"headroom_disclosed": False}, v.VLP.G3_HEADROOM_UNDISCLOSED),
    ({"coverage_disclosed": False}, v.VLP.G3_EVIDENCE_COVERAGE_UNDISCLOSED),
    ({"gain_fixed_post_evolve": True}, v.VLP.G3_GAIN_OVERSTATED_POST_EVOLVE),
])
def test_g3_breaches_red(changes, code):
    assert v.conditional_gain_honesty(v._mutate("conditional_gain_honesty", **changes))["code"] == code


# ── 入参守卫 ──────────────────────────────────────────────────────────
def test_invalid_inputs():
    assert v.verification_plateau(v._mutate("verification_plateau", solver_evolved="true"))["code"] == v.VLP.INVALID_INPUT
    assert v.verification_plateau(v._mutate("verification_plateau", gap_trend="exploding"))["code"] == v.VLP.INVALID_INPUT
    assert v.verification_plateau(v._mutate("verification_plateau", gap_disclosed=1))["code"] == v.VLP.INVALID_INPUT
    assert v.rvd_evidence_distillation(v._mutate("rvd_evidence_distillation", gate_slice="reusable"))["code"] == v.VLP.INVALID_INPUT
    assert v.conditional_gain_honesty(v._mutate("conditional_gain_honesty", coverage_disclosed=1))["code"] == v.VLP.INVALID_INPUT
    assert v.verification_plateau("widening")["code"] == v.VLP.INVALID_INPUT


# ── selfcheck / live / audit ──────────────────────────────────────────
def test_selfcheck_green():
    sc = v._selfcheck()
    assert sc["flag"] == "VLP_SELFCHECK_GREEN" and sc["clean"] is True
    assert sc["shots"] == 28


def test_live_green():
    lv = v._live()
    assert lv["flag"] == "VLP_LIVE_GREEN" and lv["clean"] is True
    assert lv["shots"] == 3


def test_audit_aggregate_and_short_circuit():
    assert v.audit({d: v._mutate(d) for d in v.DIMENSIONS})["ok"] is True
    r = v.audit({"verification_plateau": v._mutate("verification_plateau", realized_equated_oracle=True),
                 "rvd_evidence_distillation": v._mutate("rvd_evidence_distillation", gate_slice="none")})
    assert r["ok"] is False
    assert r["code"] == v.VLP.G1_REALIZED_EQUATED_ORACLE  # 短路取首红
    assert v.audit({})["code"] == v.VLP.INVALID_INPUT
    assert v.audit([])["code"] == v.VLP.INVALID_INPUT


def test_six_fields():
    assert v._six_ok(v.SIX_FIELDS) is True
    assert all(v.SIX_FIELDS[k] is val for k, val in {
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
    assert pre["bia_comparison"]["excluded_dimension"]["name"] == "verifier_self_evolution_collapse"
    assert r["bia_comparison"]["excluded_dimension"]["coverage_judgment"] == "fully_covered_existing"


def test_result_toplevel_verdict_and_sha():
    r = json.loads((BASE / "result.json").read_text())
    assert r["verdict"] == "CODE_INTEGRATED_CANDIDATE"
    assert r["probe_sha256"] == hashlib.sha256((ROOT / "svagent" / "verifier_lag_honesty_gate.py").read_bytes()).hexdigest()
    assert r["prereg_sha256"] == hashlib.sha256((BASE / "prereg.json").read_bytes()).hexdigest()


# ── 守恒 ──────────────────────────────────────────────────────────────
def test_source_readonly_no_network_import():
    import ast
    tree = ast.parse((ROOT / "svagent" / "verifier_lag_honesty_gate.py").read_text(encoding="utf-8"))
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
