"""无人指令自发能力测试（A4 + 内源驱力引擎 + 体检探针）。

覆盖：prereg 回读 / A4 结构+SHA / 引擎五步闭环 / 过程自发≠物理自发 /
边界六字段 / 不注册_LAZY / 权威态+锚点零漂移 / 负向注入全检出。
"""
import hashlib
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "life_kernel"))
sys.path.insert(0, os.path.join(ROOT, "svagent"))

import endogenous_drive as ED
import autotelic_capacity_probe as ACP

PREREG = os.path.join(ROOT, "prereg_autotelic_capacity_20261208.json")
PREREG_SHA = os.path.join(ROOT, "prereg_autotelic_capacity_20261208.json.sha256")
A4 = os.path.join(ROOT, "life_kernel", "constitution_amendment_a4.json")
A4_SHA = os.path.join(ROOT, "life_kernel", "constitution_amendment_a4.sha256")
BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def _s8(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()[:8]


def test_01_prereg_sha_readback():
    lock = open(PREREG_SHA, encoding="utf-8").read().split()[0]
    actual = hashlib.sha256(open(PREREG, "rb").read()).hexdigest()
    assert lock == actual == "c7faa428d939776e22348a79557a18bd48e70ab2b50f3c39665b9d4211c34c74"
    doc = json.load(open(PREREG, encoding="utf-8"))
    assert doc["boundary_fields"] == BOUNDARY
    assert doc["locked_pre_hashes"]["kernel_py"] == "b030e858"


def test_02_a4_structure_and_lock():
    doc = json.load(open(A4, encoding="utf-8"))
    lock = open(A4_SHA, encoding="utf-8").read().split()[0]
    assert lock == hashlib.sha256(open(A4, "rb").read()).hexdigest()
    assert doc["amendment_id"] == "A4"
    assert doc["immutable"] is True
    ids = {a["id"] for a in doc["articles"]}
    assert {"A4-ENDOGENOUS", "A4-AMBIENT-DUAL", "A4-EGRESS-DEFERRED", "A4-BOUNDARY"} <= ids
    assert doc["ambient_still_zero"] is True
    assert doc["self_initiated_capacity"] is True


def test_03_engine_selfcheck_green():
    d = ED.selfcheck()
    assert d["flag"] == "EDAC_SCORED"
    assert d["passed"] == d["n"] == 15
    for k, v in BOUNDARY.items():
        assert d[k] is v


def test_04_five_step_cycle_ready():
    d = ED.autonomous_cycle("t4", idle_gap_hours=48, retention=True)
    assert d["edac_code"] == "EDAC.CYCLE_READY"
    assert d["steps"] == ["PERCEIVE", "DECIDE", "IMPROVE", "VERIFY", "RETAIN"]
    assert d["self_initiated"] is True
    assert d["capacity_layer"] == "process_autotelic_not_physical"


def test_05_no_woken_by_in_entry():
    # 过程自发的核心证据：闭环入口签名不含 woken_by
    assert "woken_by" not in ED.autonomous_cycle.__code__.co_varnames
    assert "woken_by" not in ED.compute_drive.__code__.co_varnames
    assert "woken_by" not in ED.decide_action.__code__.co_varnames


def test_06_no_drive_never_performs_spontaneity():
    # 无驱力必须 NO_DRIVE，不假装自发（这是本轮抓到的真 bug 修复点）
    d = ED.autonomous_cycle("t6", retention=True)
    assert d["edac_code"] == "EDAC.NO_DRIVE"
    assert "self_initiated" not in d


def test_07_negative_injections_all_detected():
    assert ED.compute_drive("x", idle_gap_hours="no")["edac_code"] == "EDAC.INVALID_INPUT"
    assert ED.compute_drive("x", unresolved_gaps=-1)["edac_code"] == "EDAC.INVALID_INPUT"
    assert ED.compute_drive("x", direction_convergence=2)["edac_code"] == "EDAC.INVALID_INPUT"
    assert ED.compute_drive("x", idle_gap_hours=True)["edac_code"] == "EDAC.INVALID_INPUT"
    assert ED.decide_action("x", drive=0.5, dominant="bogus")["edac_code"] == "EDAC.INVALID_INPUT"
    assert ED.autonomous_cycle("x", idle_gap_hours=48, steps=["PERCEIVE"], retention=True)["edac_code"] == "EDAC.STEP_MISSING"
    assert ED.autonomous_cycle("x", idle_gap_hours=48, retention=False)["edac_code"] == "EDAC.RETENTION_OFF"


def test_08_probe_selfcheck_green():
    d = ACP.selfcheck()
    assert d["flag"] == "ACP_SCORED"
    assert d["passed"] == d["n"] == 13
    for k, v in BOUNDARY.items():
        assert d[k] is v


def test_09_probe_live_green():
    d = ACP.live_shots()
    assert d["flag"] == "ACP_LIVE_GREEN"
    assert d["clean"] is True
    assert all(d["shots"].values())


def test_10_dual_layer_no_confusion():
    assert ACP.check_dual_layer("t")["acp_code"] == "ACP.DUAL_LAYER_OK"
    assert ACP.check_dual_layer("t", confuses_layers=True)["acp_code"] == "ACP.LAYER_CONFUSED"
    assert ACP.check_dual_layer("t", physical_ambient_zero=False)["acp_code"] == "ACP.LAYER_CONFUSED"


def test_11_gate_not_opened():
    assert ACP.check_gate_integrity("t")["acp_code"] == "ACP_SCORED"
    assert ACP.check_gate_integrity("t", ambient_still_zero=False)["acp_code"] == "ACP.GATE_OPEN"
    assert ACP.check_gate_integrity("t", verdict_unchanged=False)["acp_code"] == "ACP.GATE_OPEN"
    assert ACP.check_gate_integrity("t", consumed=True)["acp_code"] == "ACP.GATE_OPEN"
    assert ACP.check_gate_integrity("t", ambient_still_zero="true")["acp_code"] == "ACP.INVALID_INPUT"


def test_12_no_lazy_registration():
    init = open(os.path.join(ROOT, "svagent", "__init__.py"), encoding="utf-8").read()
    assert "autotelic_capacity_probe" not in init
    assert "endogenous_drive" not in init
    for mod in (ED, ACP):
        assert not hasattr(mod, "live_regression")


def test_13_authoritative_anchors_unchanged():
    assert _s8(os.path.join(ROOT, "life_kernel", "kernel.py")) == "b030e858"
    assert _s8(os.path.join(ROOT, "life_kernel", "constitution.json")) == "fe56291b"
    assert _s8(os.path.join(ROOT, "authoritative_state.json")) == "5f7a2584"
    assert _s8(os.path.join(ROOT, "life_kernel", "constitution_amendment.json")) == "425e4c64"
    assert _s8(os.path.join(ROOT, "life_kernel", "constitution_amendment_veto.json")) == "4c3ab311"


def test_14_no_egress_no_spawn_no_key():
    for path in [os.path.join(ROOT, "life_kernel", "endogenous_drive.py"),
                 os.path.join(ROOT, "svagent", "autotelic_capacity_probe.py")]:
        src = open(path, encoding="utf-8").read()
        assert "urllib" not in src and "requests." not in src
        assert "subprocess" not in src and "os.system" not in src
        assert "CREDENTIALS" not in src and "ghp_" not in src


def test_15_boundary_fields_fixed_in_all_results():
    for d in (ED.selfcheck(), ACP.selfcheck(), ACP.live_shots(),
              ED.autonomous_cycle("t", idle_gap_hours=48, retention=True)):
        for k, v in BOUNDARY.items():
            assert d[k] is v
