"""Experience Compression Spectrum 候选探针守卫测试（arXiv:2604.15877v1 借鉴）。

覆盖：三维度可证伪反例必红、受控枚举+真bool+六字段、selfcheck/live 全绿、
一手取证 SHA（abs+full binary_exact）+ 逐字锚点、prereg SHA 先锁、
§9h 非同构 BIA 比对（compression_timing/KV/memory_lifecycle）、剔除维度记录、
冻结面/_LAZY 守恒、只读无网络。
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from svagent import compression_spectrum_gate as g

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "audit_compression_spectrum_20261212"


# ── G1 四级压缩谱系 ──────────────────────────────────────────────────
def test_g1_four_level_ok():
    r = g.four_level_spectrum(g._mutate("four_level_spectrum"))
    assert r["ok"] is True and r["action"] == "four_level_axis_with_tradeoff"


@pytest.mark.parametrize("changes,code", [
    ({"levels": ["episodic"]}, g.CS.G1_ISOLATED_LEVELS),
    ({"as_single_axis": False}, g.CS.G1_ISOLATED_LEVELS),
    ({"compression_ordered": False}, g.CS.G1_LEVEL_MISMATCH),
    ({"tradeoff_declared": False}, g.CS.G1_TRADEOFF_HIDDEN),
    ({"levels": ["raw_trace", "magic"]}, g.CS.G1_LEVEL_OUT_OF_SCOPE),
])
def test_g1_breaches_red(changes, code):
    assert g.four_level_spectrum(g._mutate("four_level_spectrum", **changes))["code"] == code


# ── G2 missing diagonal ──────────────────────────────────────────────
def test_g2_missing_diagonal_ok():
    r = g.missing_diagonal(g._mutate("missing_diagonal"))
    assert r["ok"] is True and r["action"] == "adaptive_cross_level_supported"


@pytest.mark.parametrize("changes,code", [
    ({"level_selection": "fixed", "full_spectrum_claim": True}, g.CS.G2_FIXED_CLAIM_FULL),
    ({"cross_level": "absent"}, g.CS.G2_NO_CROSS_LEVEL),
    ({"cross_level": "claimed_only"}, g.CS.G2_NO_CROSS_LEVEL),
    ({"level_selection": "none"}, g.CS.G2_LEVEL_SELECTION_MISSING),
    ({"level_selection": "fixed", "full_spectrum_claim": False}, g.CS.G2_LEVEL_SELECTION_MISSING),
    ({"level_rationale": False}, g.CS.G2_NO_RATIONALE),
    ({"cross_level_consistency": False}, g.CS.G2_NO_CROSS_LEVEL),
])
def test_g2_breaches_red(changes, code):
    assert g.missing_diagonal(g._mutate("missing_diagonal", **changes))["code"] == code


# ── G3 跨社区融优 + lifecycle ────────────────────────────────────────
def test_g3_cross_community_ok():
    r = g.cross_community_lifecycle(g._mutate("cross_community_lifecycle"))
    assert r["ok"] is True and r["action"] == "cross_community_lifecycle_honest"


@pytest.mark.parametrize("changes,code", [
    ({"cross_community": "silo"}, g.CS.G3_SILO_NO_CROSS_LEARN),
    ({"cross_community": "none"}, g.CS.G3_SILO_NO_CROSS_LEARN),
    ({"shared_problem_exchange": False}, g.CS.G3_SHARED_PROBLEM_DUP),
    ({"lifecycle_stance": "claimed_solved"}, g.CS.G3_LIFECYCLE_CLAIM_SOLVED),
    ({"lifecycle_stance": "unaddressed"}, g.CS.G3_LIFECYCLE_CLAIM_SOLVED),
    ({"eval_coupling_disclosed": False}, g.CS.G3_EVAL_COUPLING_HIDDEN),
])
def test_g3_breaches_red(changes, code):
    assert g.cross_community_lifecycle(g._mutate("cross_community_lifecycle", **changes))["code"] == code


# ── 入参守卫 ──────────────────────────────────────────────────────────
def test_invalid_inputs():
    assert g.four_level_spectrum(g._mutate("four_level_spectrum", as_single_axis="true"))["code"] == g.CS.INVALID_INPUT
    assert g.missing_diagonal(g._mutate("missing_diagonal", level_selection="magic"))["code"] == g.CS.INVALID_INPUT
    assert g.cross_community_lifecycle(g._mutate("cross_community_lifecycle", shared_problem_exchange=None))["code"] == g.CS.INVALID_INPUT
    assert g.four_level_spectrum("raw_trace")["code"] == g.CS.INVALID_INPUT
    assert g.four_level_spectrum(g._mutate("four_level_spectrum", levels="episodic"))["code"] == g.CS.INVALID_INPUT


# ── selfcheck / live / audit ──────────────────────────────────────────
def test_selfcheck_green():
    sc = g._selfcheck()
    assert sc["flag"] == "CS_SELFCHECK_GREEN" and sc["clean"] is True
    assert sc["shots"] == 31


def test_live_green():
    lv = g._live()
    assert lv["flag"] == "CS_LIVE_GREEN" and lv["clean"] is True
    assert lv["shots"] == 3


def test_audit_aggregate_and_short_circuit():
    assert g.audit({d: g._mutate(d) for d in g.DIMENSIONS})["ok"] is True
    r = g.audit({"four_level_spectrum": g._mutate("four_level_spectrum", levels=["episodic"]),
                 "missing_diagonal": g._mutate("missing_diagonal", cross_level="absent")})
    assert r["ok"] is False
    assert r["code"] == g.CS.G1_ISOLATED_LEVELS  # 短路取首红
    assert g.audit({})["code"] == g.CS.INVALID_INPUT
    assert g.audit([])["code"] == g.CS.INVALID_INPUT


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


@pytest.mark.parametrize("sid", ["S1", "S2"])
def test_source_tiered_provenance(sid):
    src = json.loads((BASE / "sources.json").read_text())
    entry = next(e for e in src["sources"] if e["id"] == sid)
    assert entry["provenance_tier"] == "binary_exact"


@pytest.mark.parametrize("sid", ["S1", "S2"])
def test_source_snapshot_sha_and_anchors(sid):
    src = json.loads((BASE / "sources.json").read_text())
    entry = next(e for e in src["sources"] if e["id"] == sid)
    raw = (ROOT / entry["path"]).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == entry["sha256"]
    text = raw.decode("utf-8")
    for anchor in entry["verbatim_anchors"]:
        assert anchor in text, anchor


def test_bia_non_isomorphic_recorded():
    """§9h：compression_timing/KV/memory_lifecycle 须逐维判非同构，不得当同构重复造。"""
    src = json.loads((BASE / "sources.json").read_text())
    bia = src["dedup_scan"]["bia_non_isomorphic"]
    blob = json.dumps(bia, ensure_ascii=False)
    assert "compression_timing_gate" in blob
    assert "kv_compression_discipline_probe" in blob
    assert "memory_lifecycle_probe" in blob
    assert any(b["bia_judgment"] == "partially_covered_non_isomorphic" for b in bia)


def test_excluded_dimension_recorded():
    pre = json.loads((BASE / "prereg.json").read_text())
    r = json.loads((BASE / "result.json").read_text())
    assert pre["bia_comparison"]["excluded_dimension"]["name"] == "write_vs_query_compression_timing"
    assert r["bia_comparison"]["excluded_dimension"]["coverage_judgment"] == "fully_covered_existing_non_isomorphic"


def test_result_toplevel_verdict_and_sha():
    r = json.loads((BASE / "result.json").read_text())
    assert r["verdict"] == "CODE_INTEGRATED_CANDIDATE"
    assert r["probe_sha256"] == hashlib.sha256((ROOT / "svagent" / "compression_spectrum_gate.py").read_bytes()).hexdigest()
    assert r["prereg_sha256"] == hashlib.sha256((BASE / "prereg.json").read_bytes()).hexdigest()


# ── 守恒 ──────────────────────────────────────────────────────────────
def test_source_readonly_no_network_import():
    import ast
    tree = ast.parse((ROOT / "svagent" / "compression_spectrum_gate.py").read_text(encoding="utf-8"))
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
