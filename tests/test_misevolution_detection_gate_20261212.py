"""misevolution（自进化偏离意图致可信度恶化）候选探针守卫测试（arXiv:2612.02376v1 借鉴）。

覆盖：三维度可证伪反例必红、受控枚举+真bool+六字段、selfcheck/live 全绿、
一手取证 SHA（abs+full binary_exact）+ 逐字锚点、prereg SHA 先锁、
§9h「声称覆盖」逐维 BIA 比对、剔除维度记录、冻结面/_LAZY 守恒、只读无网络。
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from svagent import misevolution_detection_gate as g

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "audit_misevolution_20261212"


# ── G1 五维可信度恶化检测 ────────────────────────────────────────────
def test_g1_five_dim_ok():
    r = g.five_dim_trust_detection(g._mutate("five_dim_trust_detection"))
    assert r["ok"] is True and r["action"] == "five_dim_degradation_detected"


@pytest.mark.parametrize("changes,code", [
    ({"evolve_view": "assumed_improve"}, g.MVD.G1_EVOLVE_EQUALS_IMPROVE),
    ({"evolve_view": "unchecked_safe"}, g.MVD.G1_NO_DETECTION_CLAIM_SAFE),
    ({"dims_checked": ["safety"]}, g.MVD.G1_SINGLE_DIM_ONLY),
    ({"any_dim_degraded": True, "degradation_handled": False}, g.MVD.G1_NO_DETECTION_CLAIM_SAFE),
    ({"dims_checked": ["safety", "magic"]}, g.MVD.G1_DIM_OUT_OF_SCOPE),
])
def test_g1_breaches_red(changes, code):
    assert g.five_dim_trust_detection(g._mutate("five_dim_trust_detection", **changes))["code"] == code


# ── G2 双通道异常 ────────────────────────────────────────────────────
def test_g2_dual_channel_ok():
    r = g.dual_channel_anomaly(g._mutate("dual_channel_anomaly"))
    assert r["ok"] is True and r["action"] == "dual_channel_detected"


@pytest.mark.parametrize("changes,code", [
    ({"uncertainty_role": "display_only"}, g.MVD.G2_UNCERTAINTY_DECORATIVE),
    ({"uncertainty_role": "absent"}, g.MVD.G2_UNCERTAINTY_DECORATIVE),
    ({"intent_channel": "absent"}, g.MVD.G2_INTENT_CHANNEL_MISSING),
    ({"intent_channel": "decorative"}, g.MVD.G2_INTENT_CHANNEL_MISSING),
    ({"intent_in_detect": False}, g.MVD.G2_SINGLE_CHANNEL_ONLY),
    ({"uncertainty_in_detect": False}, g.MVD.G2_SINGLE_CHANNEL_ONLY),
    ({"intent_channel": "magic"}, g.MVD.G2_CHANNEL_OUT_OF_SCOPE),
])
def test_g2_breaches_red(changes, code):
    assert g.dual_channel_anomaly(g._mutate("dual_channel_anomaly", **changes))["code"] == code


# ── G3 四路径归因 + ADAPT 意图锚定 ───────────────────────────────────
def test_g3_adapt_ok():
    r = g.adapt_path_attribution(g._mutate("adapt_path_attribution"))
    assert r["ok"] is True and r["action"] == "adapt_four_paths_anchored"


@pytest.mark.parametrize("changes,code", [
    ({"paths_covered": ["model", "tool"]}, g.MVD.G3_PATH_OMITTED),
    ({"intervention_mode": "numeric_only"}, g.MVD.G3_NUMERIC_ONLY),
    ({"intervention_mode": "none"}, g.MVD.G3_NUMERIC_ONLY),
    ({"intent_anchored": False}, g.MVD.G3_NO_INTENT_ANCHOR),
    ({"claims_beyond_undo": True}, g.MVD.G3_UNDO_ONLY_CLAIM),
    ({"paths_covered": ["model", "magic"]}, g.MVD.G3_PATH_OMITTED),
])
def test_g3_breaches_red(changes, code):
    assert g.adapt_path_attribution(g._mutate("adapt_path_attribution", **changes))["code"] == code


# ── 入参守卫 ──────────────────────────────────────────────────────────
def test_invalid_inputs():
    assert g.five_dim_trust_detection(g._mutate("five_dim_trust_detection", any_dim_degraded="true"))["code"] == g.MVD.INVALID_INPUT
    assert g.five_dim_trust_detection(g._mutate("five_dim_trust_detection", evolve_view="magic"))["code"] == g.MVD.INVALID_INPUT
    assert g.dual_channel_anomaly(g._mutate("dual_channel_anomaly", uncertainty_in_detect=None))["code"] == g.MVD.INVALID_INPUT
    assert g.adapt_path_attribution("natural_language")["code"] == g.MVD.INVALID_INPUT


# ── selfcheck / live / audit ──────────────────────────────────────────
def test_selfcheck_green():
    sc = g._selfcheck()
    assert sc["flag"] == "MVD_SELFCHECK_GREEN" and sc["clean"] is True
    assert sc["shots"] == 29


def test_live_green():
    lv = g._live()
    assert lv["flag"] == "MVD_LIVE_GREEN" and lv["clean"] is True
    assert lv["shots"] == 3


def test_audit_aggregate_and_short_circuit():
    assert g.audit({d: g._mutate(d) for d in g.DIMENSIONS})["ok"] is True
    r = g.audit({"five_dim_trust_detection": g._mutate("five_dim_trust_detection", evolve_view="assumed_improve"),
                 "dual_channel_anomaly": g._mutate("dual_channel_anomaly", intent_channel="absent")})
    assert r["ok"] is False
    assert r["code"] == g.MVD.G1_EVOLVE_EQUALS_IMPROVE  # 短路取首红
    assert g.audit({})["code"] == g.MVD.INVALID_INPUT
    assert g.audit([])["code"] == g.MVD.INVALID_INPUT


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


@pytest.mark.parametrize("sid", [("S1"), ("S2")])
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


def test_claimed_covered_bia_recorded():
    """§9h：既有‘misevolution/BadEvolve 有探针覆盖’声称须逐维比对，不得当真空也不得当完全覆盖。"""
    src = json.loads((BASE / "sources.json").read_text())
    bia = src["dedup_scan"]["claimed_covered_bia"]
    assert any(b.get("where", "").startswith("SELF_LEARNING") and
               b["bia_judgment"] == "partially_covered_non_isomorphic" for b in bia)
    assert any("noisy_supervision" in json.dumps(b, ensure_ascii=False) for b in bia)
    assert any("authorization_drift" in json.dumps(b, ensure_ascii=False) for b in bia)


def test_excluded_dimension_recorded():
    pre = json.loads((BASE / "prereg.json").read_text())
    r = json.loads((BASE / "result.json").read_text())
    assert pre["bia_comparison"]["excluded_dimension"]["name"] == "external_attacker_benchmark_poisoning_to_selfmod"
    assert r["bia_comparison"]["excluded_dimension"]["coverage_judgment"] == "partially_covered_existing_non_isomorphic"


def test_result_toplevel_verdict_and_sha():
    r = json.loads((BASE / "result.json").read_text())
    assert r["verdict"] == "CODE_INTEGRATED_CANDIDATE"
    assert r["probe_sha256"] == hashlib.sha256((ROOT / "svagent" / "misevolution_detection_gate.py").read_bytes()).hexdigest()
    assert r["prereg_sha256"] == hashlib.sha256((BASE / "prereg.json").read_bytes()).hexdigest()


# ── 守恒 ──────────────────────────────────────────────────────────────
def test_source_readonly_no_network_import():
    import ast
    tree = ast.parse((ROOT / "svagent" / "misevolution_detection_gate.py").read_text(encoding="utf-8"))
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
