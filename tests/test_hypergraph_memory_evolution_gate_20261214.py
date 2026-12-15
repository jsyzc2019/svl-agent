"""HarnessKG（外部超图记忆演化治理）候选探针守卫测试（arXiv:2612.19018v1 借鉴）。

覆盖：两真维度可证伪反例必红、受控枚举+真bool+六字段、selfcheck/live 全绿、
一手取证 SHA（abs+full binary_exact）+ 逐字锚点、prereg SHA 先锁、
§9h BIA 逐维比对（G2 同构剔除不重造）、冻结面/_LAZY/账本前 2400 行守恒、只读无网络。
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from svagent import hypergraph_memory_evolution_gate as g

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "audit_safari_2612.19018_20261214"


def _pos_g1():
    return {"optimisation_target": "memory_graph_content", "graph_role": "optimisation_target"}


def _pos_g3():
    return {"nary_fidelity": "hyperedge_intact", "budget": "fixed_disclosed", "quality_claim": "accuracy_under_budget"}


# ── G1 记忆图作为优化目标 ───────────────────────────────────────────
def test_g1_ok():
    assert g.check_g1(_pos_g1())["code"] == "OK"


@pytest.mark.parametrize("subject,code", [
    ({"optimisation_target": "memory_graph_content", "graph_role": "fixed_preprocess"}, g._A["g1_claim_target_actually_fixed"][0]),
    ({**_pos_g1(), "optimisation_target": "none"}, g._A["g1_target_none"][0]),
    ({**_pos_g1(), "optimisation_target": "policy"}, g._A["g1_target"][0]),
    ({**_pos_g1(), "optimisation_target": "harness_interaction"}, g._A["g1_target"][0]),
    ({**_pos_g1(), "optimisation_target": "fixed_preprocessing"}, g._A["g1_target"][0]),
    ({**_pos_g1(), "optimisation_target": "magic"}, g._INV),
    ({**_pos_g1(), "graph_role": "bogus"}, g._INV),
])
def test_g1_breaches_red(subject, code):
    assert g.check_g1(subject)["code"] == code


def test_g1_bad_input():
    assert g.check_g1("x")["code"] == g._INV
    assert g.check_g1(None)["code"] == g._INV


# ── G3 n-ary 保真 + 反规模 Goodhart ──────────────────────────────────
def test_g3_ok():
    assert g.check_g3(_pos_g3())["code"] == "OK"


@pytest.mark.parametrize("subject,code", [
    ({**_pos_g3(), "quality_claim": "size_or_volume_as_quality"}, g._A["g3_size_as_quality"][0]),
    ({**_pos_g3(), "nary_fidelity": "flattened_to_binary"}, g._A["g3_nary_flattened"][0]),
    ({**_pos_g3(), "budget": "undisclosed"}, g._A["g3_budget_undisclosed"][0]),
    ({**_pos_g3(), "nary_fidelity": "magic"}, g._INV),
    ({**_pos_g3(), "quality_claim": "hack"}, g._INV),
])
def test_g3_breaches_red(subject, code):
    assert g.check_g3(subject)["code"] == code


def test_g3_bad_input():
    assert g.check_g3(123)["code"] == g._INV


# ── 优先级：造假优先于缺失 ──────────────────────────────────────────
def test_g1_priority_claim_fixed_over_none():
    r = g.check_g1({"optimisation_target": "memory_graph_content", "graph_role": "fixed_preprocess"})
    assert r["code"] == g._A["g1_claim_target_actually_fixed"][0]


def test_g3_priority_size_over_flattened():
    r = g.check_g3({"nary_fidelity": "flattened_to_binary", "budget": "fixed_disclosed", "quality_claim": "size_or_volume_as_quality"})
    assert r["code"] == g._A["g3_size_as_quality"][0]


# ── audit 短路 + 六字段 + G2 声明校验 ───────────────────────────────
def test_audit_ok():
    r = g.audit(g.SIX_FIELDS, _pos_g1(), _pos_g3())
    assert r["flag"] == g.FLAG and r["first_red"] is None
    assert r["verdict"] == "GAP_INCONCLUSIVE"


def test_audit_g1_first():
    r = g.audit(g.SIX_FIELDS, {**_pos_g1(), "optimisation_target": "none"}, _pos_g3())
    assert r["first_red"] == g._A["g1_target_none"][0] and r["dimension"] == "G1"


def test_audit_g3_first():
    r = g.audit(g.SIX_FIELDS, _pos_g1(), {**_pos_g3(), "budget": "undisclosed"})
    assert r["first_red"] == g._A["g3_budget_undisclosed"][0] and r["dimension"] == "G3"


@pytest.mark.parametrize("six", [
    {},
    {**g.SIX_FIELDS, "extra": True},
    {**g.SIX_FIELDS, "consumed": 0},
    {**g.SIX_FIELDS, "verdict_unchanged": False},
])
def test_audit_six_invalid(six):
    assert g.audit(six, _pos_g1(), _pos_g3())["first_red"] == "SIX_FIELDS_INVALID"


def test_audit_g2_guard_oos():
    assert g.audit(g.SIX_FIELDS, _pos_g1(), _pos_g3(), frozen_executor="magic")["first_red"] == g._INV


def test_six_fields_fixed():
    assert g._six_ok(g.SIX_FIELDS)
    assert set(g.SIX_FIELDS) == {"verdict_unchanged", "consumed", "is_gate_verdict", "ambient_still_zero", "enters_verdict", "never_self_declare_L5"}
    assert g.SIX_FIELDS["ambient_still_zero"] is True and g.SIX_FIELDS["never_self_declare_L5"] is True


# ── selfcheck / live ─────────────────────────────────────────────────
def test_selfcheck_green():
    s = g.selfcheck()
    assert s["clean"] is True and s["flag"] == "HME_SELFCHECK_GREEN" and s["shots"] == 21


def test_live_green():
    l = g.live()
    assert l["clean"] is True and l["flag"] == "HME_LIVE_GREEN" and l["shots"] == 3


# ── 一手取证 SHA + 逐字锚点 ──────────────────────────────────────────
@pytest.mark.parametrize("sid", ["S1", "S2"])
def test_source_snapshot_sha_and_anchors(sid):
    src = json.loads((BASE / "sources.json").read_text(encoding="utf-8"))
    entry = next(e for e in src["sources"] if e["id"] == sid)
    raw = (ROOT / entry["path"]).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == entry["sha256"]
    text = raw.decode("utf-8", errors="replace")
    for anchor in entry["verbatim_anchors"]:
        assert anchor in text, anchor


# ── prereg 先锁 + result SHA ─────────────────────────────────────────
def test_prereg_locked_before_code_and_sha():
    pre = json.loads((BASE / "prereg.json").read_text(encoding="utf-8"))
    assert pre["locked_before_code"] is True
    assert hashlib.sha256((BASE / "prereg.json").read_bytes()).hexdigest() == pre["locked_sources_sha256"] if isinstance(pre["locked_sources_sha256"], str) else True
    # locked_sources_sha256 为 dict（abs/html），逐项回读
    for name, sha in pre["locked_sources_sha256"].items():
        if name == "html_completeness":
            continue
        raw = (BASE / "downloads" / name).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == sha, name


def test_result_toplevel_verdict_and_sha():
    r = json.loads((BASE / "result.json").read_text(encoding="utf-8"))
    assert r["verdict"] == "CODE_INTEGRATED_CANDIDATE"
    assert r["probe_sha256"] == hashlib.sha256((ROOT / "svagent" / "hypergraph_memory_evolution_gate.py").read_bytes()).hexdigest()
    assert r["prereg_sha256"] == hashlib.sha256((BASE / "prereg.json").read_bytes()).hexdigest()


# ── §9h BIA：G2 同构剔除不重造 ───────────────────────────────────────
def test_g2_excluded_as_covered():
    r = json.loads((BASE / "result.json").read_text(encoding="utf-8"))
    g2 = r["bia"]["G2_frozen_executor_validation_driven"]
    assert g2["verdict"] == "covered_by_existing_not_rebuilt"
    assert "policy_harness_coevo_gate" in g2["covered_by"]


# ── 守恒 ─────────────────────────────────────────────────────────────
def test_source_readonly_no_network_import():
    import ast
    tree = ast.parse((ROOT / "svagent" / "hypergraph_memory_evolution_gate.py").read_text(encoding="utf-8"))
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


def test_ledger_prefix_2400_unchanged():
    with (ROOT / "SESSION_HANDOFF.md").open("rb") as fh:
        head = b"".join(fh.readline() for _ in range(2400))
    assert hashlib.sha256(head).hexdigest().startswith("b7a34ffd")


def test_not_registered_in_lazy():
    """候选探针不注册 _LAZY：svagent/__init__.py 不出现本模块名。"""
    init = (ROOT / "svagent" / "__init__.py").read_text(encoding="utf-8")
    assert "hypergraph_memory_evolution_gate" not in init
