"""arXiv:2611.20891 ConvRSI 一手精研后代码化缺项的反向用例(2026-12-05)。

一手：华为openJiuwen《From Recursion to Convolution: Parallel Self-Improvement for
Multi-Agent Systems》(ConvRSI,2611.20891,2026-11-16),arXiv HTML全文315行逐段精读。
严格去重后三个真空缺：
- PRG parallel_refinement_gate：空间并行精炼声明/特征初始化一次复用/隐空间不重复编解码/并行更新；
- TMI topology_matrix_integrity：邻接矩阵显式/自环/度由邻接派生/按拓扑聚合/有向非对称；
- RCG recurrence_contraction_guard：κ<1图消息收缩/有向谱风险/状态扰动有界/轮次递推。

已覆盖不重建：equal_budget_band/mechanism_increment_isolation(等预算对照)、
adaptive_compute_routing_probe(难度算力路由)、memory_native_evolution_probe(单agent记忆状态收缩)、
deliberation_engine(采样轨迹无自环)、responsibility_diffusion_probe(配置拓扑)、self_evolving(单调自进化)。

所有benchmark数字(MATH-500 +5.04%/成本-17.27%/延迟-45.11%/1.82×/token-17.3%/模型代号等)
全是self-reported toy值,不采信不映射判定。

验证：
1. 三探针 selfcheck 与 live_shots 全绿；
2. 每类注入被对应检查检出(反向用例,非同义反复)；
3. 字面串/整数伪装 → INVALID_INPUT；
4. 六字段边界恒定、flag 不自封 GREEN；
5. 三新模块不注册进 _LAZY、盲区 98/98/98、自检 100/6、冻结锚点、prereg 回读一致。
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import svagent as S
import svagent.parallel_refinement_gate as PRG
import svagent.topology_matrix_integrity as TMI
import svagent.recurrence_contraction_guard as RCG

MODS = (PRG, TMI, RCG)
BORDER = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False,
    "never_self_declare_L5": True,
}


# ---------- selfcheck / live ----------
def test_selfcheck_all_green():
    for mod in MODS:
        s = mod.selfcheck()
        assert s["passed"] == s["n"], (mod.__name__, [k for k, v in s["detected"].items() if not v])
        assert s["flag"].endswith("SCORED")


def test_live_shots_all_green():
    for mod in MODS:
        l = mod.live_shots()
        assert l["flag"].endswith("GREEN"), (mod.__name__, l)
        assert all(l["shots"].values())


# ---------- PRG 反向注入 ----------
def test_prg_no_spatial_detected():
    assert PRG.check_spatial_expansion("t", spatial_expansion_declared=False)["prg_code"] == "PRG.NO_SPATIAL_EXPANSION"
    assert PRG.check_spatial_expansion("t", style="sequential", spatial_expansion_declared=False)["prg_code"] == "PRG.REFINEMENT_OK"


def test_prg_reinit_detected():
    assert PRG.check_features_initialized_once("t", features_initialized_once=False)["prg_code"] == "PRG.FEATURES_REINITIALIZED"
    assert PRG.check_features_initialized_once("t", refined_in_place=False)["prg_code"] == "PRG.FEATURES_REINITIALIZED"


def test_prg_reencode_detected():
    assert PRG.check_latent_no_reencode("t", repeated_decode_encode=True)["prg_code"] == "PRG.REPEATED_DECODE_ENCODE"
    assert PRG.check_latent_no_reencode("t", operates_in_latent=False)["prg_code"] == "PRG.REPEATED_DECODE_ENCODE"


def test_prg_no_parallel_detected():
    assert PRG.check_parallel_declared("t", parallel_update_declared=False)["prg_code"] == "PRG.PARALLEL_NOT_DECLARED"
    assert PRG.check_parallel_declared("t", independent_inputs_concurrent=False)["prg_code"] == "PRG.PARALLEL_NOT_DECLARED"


def test_prg_enum_bool_guard():
    assert PRG.check_spatial_expansion("t", style="maybe")["prg_code"] == "PRG.INVALID_INPUT"
    assert PRG.check_features_initialized_once("t", features_initialized_once="yes")["prg_code"] == "PRG.INVALID_INPUT"


def test_prg_audit_clean():
    assert PRG.audit("t")["ok"] is True
    assert PRG.audit("t", spatial_expansion_declared=False)["ok"] is False
    assert PRG.audit("t", repeated_decode_encode=True)["ok"] is False
    assert PRG.audit("t", style="sequential", spatial_expansion_declared=False,
                     parallel_update_declared=False, independent_inputs_concurrent=False)["ok"] is True


# ---------- TMI 反向注入 ----------
def test_tmi_not_explicit_detected():
    assert TMI.check_topology_explicit("t", adjacency_declared=False)["tmi_code"] == "TMI.TOPOLOGY_NOT_EXPLICIT"
    assert TMI.check_topology_explicit("t", receiver_sender_convention=False)["tmi_code"] == "TMI.TOPOLOGY_NOT_EXPLICIT"


def test_tmi_no_self_loop_detected():
    assert TMI.check_self_loop("t", self_loop_added=False)["tmi_code"] == "TMI.NO_SELF_LOOP"
    assert TMI.check_self_loop("t", degree_includes_self=False)["tmi_code"] == "TMI.NO_SELF_LOOP"


def test_tmi_degree_undeclared_detected():
    assert TMI.check_degree_derived("t", degree_from_adjacency=False)["tmi_code"] == "TMI.DEGREE_NOT_DERIVED"
    assert TMI.check_degree_derived("t", normalization_declared=False)["tmi_code"] == "TMI.DEGREE_NOT_DERIVED"


def test_tmi_no_aggregate_detected():
    assert TMI.check_topology_aggregation("t", aggregates_by_topology=False)["tmi_code"] == "TMI.NOT_TOPOLOGY_AGGREGATED"
    assert TMI.check_topology_aggregation("t", synchronous_update=False)["tmi_code"] == "TMI.NOT_TOPOLOGY_AGGREGATED"


def test_tmi_symmetry_detected():
    assert TMI.check_symmetry("t", style="undirected", symmetric_normalization=False)["tmi_code"] == "TMI.SYMMETRY_MISMATCH"
    assert TMI.check_symmetry("t", style="directed", symmetric_normalization=False)["tmi_code"] == "TMI.TOPOLOGY_OK"


def test_tmi_enum_bool_guard():
    assert TMI.check_symmetry("t", style="maybe")["tmi_code"] == "TMI.INVALID_INPUT"
    assert TMI.check_topology_explicit("t", adjacency_declared=1)["tmi_code"] == "TMI.INVALID_INPUT"


def test_tmi_audit_clean():
    assert TMI.audit("t")["ok"] is True
    assert TMI.audit("t", self_loop_added=False)["ok"] is False
    assert TMI.audit("t", degree_from_adjacency=False)["ok"] is False
    assert TMI.audit("t", symmetric_normalization=False)["ok"] is False
    assert TMI.audit("t", style="directed", symmetric_normalization=False)["ok"] is True


# ---------- RCG 反向注入 ----------
def test_rcg_contraction_detected():
    assert RCG.check_contraction_condition("t", contraction_declared=False)["rcg_code"] == "RCG.CONTRACTION_UNDECLARED"
    assert RCG.check_contraction_condition("t", contraction_below_one=False)["rcg_code"] == "RCG.CONTRACTION_UNDECLARED"


def test_rcg_directed_spectral_detected():
    assert RCG.check_directed_spectral_risk("t", style="directed", directed_norm_risk_flagged=False)["rcg_code"] == "RCG.DIRECTED_SPECTRAL_RISK"
    assert RCG.check_directed_spectral_risk("t", style="directed", spectral_radius_acknowledged=False)["rcg_code"] == "RCG.DIRECTED_SPECTRAL_RISK"
    assert RCG.check_directed_spectral_risk("t", style="undirected", directed_norm_risk_flagged=False)["rcg_code"] == "RCG.CONTRACTION_OK"


def test_rcg_state_unbounded_detected():
    assert RCG.check_state_perturbation("t", state_bounded=False)["rcg_code"] == "RCG.STATE_PERTURBATION_UNBOUNDED"
    assert RCG.check_state_perturbation("t", max_kappa_b_below_one=False)["rcg_code"] == "RCG.STATE_PERTURBATION_UNBOUNDED"


def test_rcg_no_recurrence_detected():
    assert RCG.check_round_recurrence("t", round_recurrence_explicit=False)["rcg_code"] == "RCG.NO_ROUND_RECURRENCE"
    assert RCG.check_round_recurrence("t", previous_round_message_reused=False)["rcg_code"] == "RCG.NO_ROUND_RECURRENCE"


def test_rcg_enum_bool_guard():
    assert RCG.check_directed_spectral_risk("t", style="maybe")["rcg_code"] == "RCG.INVALID_INPUT"
    assert RCG.check_contraction_condition("t", contraction_declared=1)["rcg_code"] == "RCG.INVALID_INPUT"


def test_rcg_audit_clean():
    assert RCG.audit("t")["ok"] is True
    assert RCG.audit("t", contraction_declared=False)["ok"] is False
    assert RCG.audit("t", style="directed", directed_norm_risk_flagged=False)["ok"] is False
    assert RCG.audit("t", state_bounded=False)["ok"] is False
    assert RCG.audit("t", round_recurrence_explicit=False)["ok"] is False
    assert RCG.audit("t", style="directed")["ok"] is True


# ---------- 边界字段 ----------
@pytest.mark.parametrize("mod", MODS)
def test_boundary_fields_locked(mod):
    s = mod.selfcheck()
    for k, v in BORDER.items():
        assert s[k] is v
    assert "GREEN" not in s["flag"]  # scored flag 不自封 GREEN


@pytest.mark.parametrize("mod", MODS)
def test_check_result_has_boundary(mod):
    r = mod.audit("t")
    for k, v in BORDER.items():
        assert r[k] is v


# ---------- 注册/盲区/锚点/prereg ----------
def test_modules_not_registered():
    for name in ("parallel_refinement_gate", "topology_matrix_integrity", "recurrence_contraction_guard"):
        assert name not in S._LAZY
    assert len(S._LAZY) == 279


def test_no_live_regression_defined():
    for name in ("parallel_refinement_gate", "topology_matrix_integrity", "recurrence_contraction_guard"):
        src = (ROOT / "svagent" / f"{name}.py").read_text(encoding="utf-8")
        assert "def live_regression" not in src


def test_blindspot_and_selfcheck_unchanged():
    import svagent.mechanism_selfcheck as M
    b = M.detect_registration_blindspot()
    assert (b.defined_count, b.registered_count, b.covered_count) == (98, 98, 98)
    v = M.run_mechanism_selfcheck()
    assert (v.total, v.n_no_contract) == (100, 2)  # §4S855：4 例登记契约，2 例自指豁免保留
    assert tuple(v.boundary_violations) == ()


def test_frozen_anchors_unchanged():
    def sha8(p):
        return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()[:8]
    assert sha8("life_kernel/kernel.py") == "b030e858"
    assert sha8("life_kernel/baselines.json") == "e8c37e29"
    assert sha8("svagent/evidence_quality_audit.py") == "e456ef22"
    assert sha8("svagent/mechanism_selfcheck.py") == "38de9b64"


def test_prereg_locked_absent_before():
    d = json.loads((ROOT / "prereg_convrsi_parallel_rsi_20261205.json").read_text(encoding="utf-8"))
    assert all(d["new_modules_absent_before"].values())
    assert d["base_state_locked"]["lazy_count"] == 279
    assert d["base_state_locked"]["blindspot"] == [98, 98, 98]
    assert d["base_state_locked"]["tests_collected"] == 6890
    assert d["base_state_locked"]["prereg_integrity"] == [95, 95, 0]


def test_prereg_sha_lock():
    p = ROOT / "prereg_convrsi_parallel_rsi_20261205.json"
    want = (ROOT / "prereg_convrsi_parallel_rsi_20261205.json.sha256").read_text().strip().split()[0]
    assert hashlib.sha256(p.read_bytes()).hexdigest() == want
