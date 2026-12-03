"""memory_native_evolution_probe 只读探针回归测试（2026-12-03 arXiv:2610.26825 MemT-1.0 阅鉴借鉴）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import memory_native_evolution_probe as mne


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = mne.selfcheck()
    assert r["flag"] == "MNE_PROBE_SCORED"
    assert r["passed"] == r["n"] == 15
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = mne.selfcheck()
    assert r[key] is BOUNDARY[key]


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_audit_boundary(key):
    a = mne.audit("x")
    assert a[key] is BOUNDARY[key]


def test_audit_clean_and_flag():
    a = mne.audit("x")
    assert a["ok"] is True
    assert a["flag"] == "MNE_SCORED"
    assert a["gaps"] == []
    assert len(a["checks"]) == 7


# V1 有界递归
def test_v1_bounded():
    assert mne.check_bounded_update("x", True, True).mne_code == "MNE.BOUNDED_UPDATE"
    assert mne.check_bounded_update("x", True, False).mne_code == "MNE.UNBOUNDED_RECURSION"
    assert mne.check_bounded_update("x", False, False).mne_code == "MNE.BOUNDED_UPDATE"


# V2 固定状态守恒
def test_v2_constant_state():
    assert mne.check_constant_state("x", True, True).mne_code == "MNE.CONSTANT_STATE"
    assert mne.check_constant_state("x", True, False).mne_code == "MNE.STATE_GROWS_WITH_HISTORY"
    assert mne.check_constant_state("x", False, False).mne_code == "MNE.CONSTANT_STATE"


# V3 轨迹隔离
def test_v3_trajectory_isolation():
    assert mne.check_trajectory_isolation("x", True, True).mne_code == "MNE.TRAJECTORY_ISOLATED"
    assert mne.check_trajectory_isolation("x", True, False).mne_code == "MNE.CROSS_TRAJECTORY_CONTAMINATION"
    assert mne.check_trajectory_isolation("x", False, False).mne_code == "MNE.TRAJECTORY_ISOLATED"


# V4 全写+稠密读
def test_v4_dense_storage():
    assert mne.check_dense_storage("x", True, "yes").mne_code == "MNE.DENSE_WRITE_READ"
    assert mne.check_dense_storage("x", True, "no").mne_code == "MNE.SPARSE_SELECTIVE_WRITE"
    assert mne.check_dense_storage("x", False, "no").mne_code == "MNE.DENSE_WRITE_READ"


# V5 容量维度（非负 int）
def test_v5_capacity_dimension():
    assert mne.check_capacity_dimension("x", True, 2).mne_code == "MNE.CAPACITY_AS_DIMENSION"
    assert mne.check_capacity_dimension("x", True, 0).mne_code == "MNE.CAPACITY_UNEXAMINED"
    assert mne.check_capacity_dimension("x", False, 0).mne_code == "MNE.CAPACITY_AS_DIMENSION"


# V6 反事实经验 + 按任务划分
def test_v6_counterfactual_experience():
    assert mne.check_counterfactual_experience("x", True, True, True).mne_code == "MNE.COUNTERFACTUAL_EXPERIENCE"
    assert mne.check_counterfactual_experience("x", True, True, False).mne_code == "MNE.EXPERIENCE_UNVERIFIED"
    assert mne.check_counterfactual_experience("x", True, False, True).mne_code == "MNE.EXPERIENCE_UNVERIFIED"
    assert mne.check_counterfactual_experience("x", False, False, False).mne_code == "MNE.COUNTERFACTUAL_EXPERIENCE"


# V7 通用能力保真
def test_v7_general_preserved():
    assert mne.check_general_preserved("x", True, True).mne_code == "MNE.GENERAL_PRESERVED"
    assert mne.check_general_preserved("x", True, False).mne_code == "MNE.GENERAL_DEGRADED"
    assert mne.check_general_preserved("x", False, False).mne_code == "MNE.GENERAL_PRESERVED"


# 非法输入：字面串/整数伪装 bool、partial 枚举、负 int
def test_invalid_bool_and_enum():
    assert mne.check_bounded_update("x", 1, True).mne_code == "MNE.INVALID_INPUT"
    assert mne.check_constant_state("x", "yes", True).mne_code == "MNE.INVALID_INPUT"
    assert mne.check_dense_storage("x", True, "maybe").mne_code == "MNE.INVALID_INPUT"
    assert mne.check_dense_storage("x", True, "partial").mne_code == "MNE.INVALID_INPUT"
    assert mne.check_capacity_dimension("x", True, -1).mne_code == "MNE.INVALID_INPUT"
    assert mne.check_capacity_dimension("x", True, True).mne_code == "MNE.INVALID_INPUT"


def test_audit_detects_gaps():
    a = mne.audit("x", contraction_bound_declared=False, states_isolated=False,
                  general_capability_checked=False)
    assert a["ok"] is False
    assert "V1_bounded_update" in a["gaps"]
    assert "V3_trajectory_isolation" in a["gaps"]
    assert "V7_general_preserved" in a["gaps"]


def test_audit_invalid_inputs():
    a = mne.audit("x", write_scope="partial")
    assert a["ok"] is False
    assert a["checks"]["V4_dense_storage"]["mne_code"] == "MNE.INVALID_INPUT"
    # 仅受污染的维度为 INVALID_INPUT，其余维度仍按默认参数正常体检（短路不加权）
    assert a["checks"]["V1_bounded_update"]["mne_code"] == "MNE.BOUNDED_UPDATE"
