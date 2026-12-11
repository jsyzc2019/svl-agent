"""AIG 候选探针守卫测试（Tencent/AI-Infra-Guard 规则治理借鉴）。

覆盖：三维度可证伪反例必红、受控枚举+真bool、六字段、selfcheck/live 全绿、
一手取证 SHA（README/架构演进文档 git blob + snapshot 字节）+ 逐字锚点、prereg SHA、
冻结面/_LAZY 守恒、只读无网络。
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from svagent import aig_rule_governance_gate as a

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "audit_aig_20261211"


# ── G1 判据外置 ───────────────────────────────────────────────────────
def test_g1_externalized_ok():
    r = a.rule_externalization(a._mutate("rule_externalization"))
    assert r["ok"] is True and r["action"] == "data_as_source_of_truth"


@pytest.mark.parametrize("changes,code", [
    ({"rule_source": "embedded_in_engine"}, a.AIG.G1_RULE_EMBEDDED_IN_ENGINE),
    ({"rule_source": "runtime_env"}, a.AIG.G1_RULE_NOT_VERSIONED),
    ({"version_controlled": False}, a.AIG.G1_RULE_NOT_VERSIONED),
    ({"auditable": False}, a.AIG.G1_RULE_NOT_AUDITABLE),
    ({"source_declared": False}, a.AIG.G1_RULE_SOURCE_UNDECLARED),
])
def test_g1_breaches_red(changes, code):
    assert a.rule_externalization(a._mutate("rule_externalization", **changes))["code"] == code


# ── G2 带外更新 ───────────────────────────────────────────────────────
def test_g2_out_of_band_ok():
    r = a.out_of_band_update(a._mutate("out_of_band_update"))
    assert r["ok"] is True and r["action"] == "out_of_band_with_ci_validation"


@pytest.mark.parametrize("changes,code", [
    ({"recompile_required": True}, a.AIG.G2_RULE_CHANGE_REQUIRES_RECOMPILE),
    ({"validator": "none"}, a.AIG.G2_NO_VALIDATION_GATE),
    ({"validator": "rule_author_self"}, a.AIG.G2_VALIDATION_NOT_INDEPENDENT),
    ({"validation_independent": False}, a.AIG.G2_VALIDATION_NOT_INDEPENDENT),
    ({"update_tracked": False}, a.AIG.G2_UPDATE_UNTRACKED),
])
def test_g2_breaches_red(changes, code):
    assert a.out_of_band_update(a._mutate("out_of_band_update", **changes))["code"] == code


# ── G3 边界诚实 ───────────────────────────────────────────────────────
def test_g3_boundary_ok():
    r = a.deployment_boundary_honesty(a._mutate("deployment_boundary_honesty"))
    assert r["ok"] is True and r["action"] == "boundary_declared_and_consistent"


@pytest.mark.parametrize("changes,code", [
    ({"boundary_stance": "undeclared"}, a.AIG.G3_BOUNDARY_UNDECLARED),
    ({"boundary_stance": "overstated"}, a.AIG.G3_CAPABILITY_OVERSTATED),
    ({"capability_overstated": True}, a.AIG.G3_CAPABILITY_OVERSTATED),
    ({"inapplicable_declared": False}, a.AIG.G3_INAPPLICABLE_SCENARIO_CLAIMED),
    ({"boundary_consistent": False}, a.AIG.G3_BOUNDARY_CONTRADICTED),
])
def test_g3_breaches_red(changes, code):
    assert a.deployment_boundary_honesty(a._mutate("deployment_boundary_honesty", **changes))["code"] == code


# ── 入参守卫（字面串/整数/None 伪装）─────────────────────────────────
def test_invalid_inputs():
    assert a.rule_externalization("data_yaml")["code"] == a.AIG.INVALID_INPUT
    assert a.rule_externalization({"rule_source": "data_yaml", "version_controlled": "true",
                                   "auditable": True, "source_declared": True})["code"] == a.AIG.INVALID_INPUT
    assert a.rule_externalization({"rule_source": "free_text", "version_controlled": True,
                                   "auditable": True, "source_declared": True})["code"] == a.AIG.INVALID_INPUT
    assert a.out_of_band_update({"recompile_required": 0, "validator": "independent_ci",
                                 "validation_independent": True, "update_tracked": True})["code"] == a.AIG.INVALID_INPUT
    assert a.deployment_boundary_honesty({"boundary_stance": "declared_consistent",
                                          "capability_overstated": None, "inapplicable_declared": True,
                                          "boundary_consistent": True})["code"] == a.AIG.INVALID_INPUT


# ── selfcheck / live / audit ──────────────────────────────────────────
def test_selfcheck_green():
    sc = a._selfcheck()
    assert sc["flag"] == "AIG_SELFCHECK_GREEN" and sc["clean"] is True
    assert sc["shots"] == 28


def test_live_green():
    lv = a._live()
    assert lv["flag"] == "AIG_LIVE_GREEN" and lv["clean"] is True
    assert lv["shots"] == 3


def test_audit_aggregate_and_short_circuit():
    assert a.audit({d: a._mutate(d) for d in a.DIMENSIONS})["ok"] is True
    r = a.audit({"rule_externalization": a._mutate("rule_externalization", rule_source="embedded_in_engine"),
                 "out_of_band_update": a._mutate("out_of_band_update", recompile_required=True)})
    assert r["ok"] is False
    assert r["code"] == a.AIG.G1_RULE_EMBEDDED_IN_ENGINE  # 短路取首红，不聚合
    assert a.audit({})["code"] == a.AIG.INVALID_INPUT
    assert a.audit([])["code"] == a.AIG.INVALID_INPUT


def test_six_fields():
    assert a._six_ok(a.SIX_FIELDS) is True
    assert all(a.SIX_FIELDS[k] is v for k, v in {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }.items())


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
    assert r["probe_sha256"] == hashlib.sha256((ROOT / "svagent" / "aig_rule_governance_gate.py").read_bytes()).hexdigest()
    assert r["prereg_sha256"] == hashlib.sha256((BASE / "prereg.json").read_bytes()).hexdigest()


@pytest.mark.parametrize("sid,tier", [("S1", "binary_exact"), ("S2", "binary_exact")])
def test_source_tiered_provenance(sid, tier):
    src = json.loads((BASE / "sources.json").read_text())
    entry = next(e for e in src["sources"] if e["id"] == sid)
    assert entry["provenance_tier"] == tier


@pytest.mark.parametrize("sid", ["S1", "S2"])
def test_source_snapshot_sha_and_anchors(sid):
    """逐字锚点必须真的在 snapshot 字节中命中；snapshot SHA 与 sources 一致（不放水）。"""
    src = json.loads((BASE / "sources.json").read_text())
    entry = next(e for e in src["sources"] if e["id"] == sid)
    raw = (ROOT / entry["path"]).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == entry["sha256"]
    text = raw.decode("utf-8")
    for anchor in entry["verbatim_anchors"]:
        assert anchor in text, anchor


def test_excluded_dimension_recorded():
    """rule-first 已覆盖维度必须在 prereg/result 如实记录为剔除，不落重复探针。"""
    pre = json.loads((BASE / "prereg.json").read_text())
    r = json.loads((BASE / "result.json").read_text())
    assert pre["excluded_dimension"]["name"] == "rule_first_llm_augmented"
    assert r["excluded_dimension"]["coverage_judgment"] == "fully_covered_existing"


# ── 守恒 ──────────────────────────────────────────────────────────────
def test_source_readonly_no_network_import():
    import ast
    tree = ast.parse((ROOT / "svagent" / "aig_rule_governance_gate.py").read_text(encoding="utf-8"))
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
