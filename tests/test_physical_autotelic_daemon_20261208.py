"""物理自发 daemon runtime（A5）专项验收测试。

一手授权：用户 2026-12-08"我要的是 7x24 常驻 daemon 那种物理自发，现授权生产 runtime 重构"。
覆盖：prereg SHA 回读、A5 结构完整性、双层语义不混淆、daemon 常驻自洽、
六字段固定、负向注入、托管配置存在、改动前锚点零漂移、新模块不注册 _LAZY。
"""
import hashlib
import importlib.util
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "life_kernel"))
sys.path.insert(0, os.path.join(ROOT, "svagent"))

import perpetual_daemon as P
import physical_autotelic_probe as PAP

BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def s8(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:8]


def l8(path, n=2400):
    with open(path, encoding="utf-8") as f:
        return hashlib.sha256("".join(f.readlines()[:n]).encode()).hexdigest()[:8]


# ---- 1. prereg 与改动前锚点 ----
def test_01_prereg_sha_readback():
    with open(os.path.join(ROOT, "prereg_physical_autotelic_daemon_20261208.json.sha256")) as f:
        expected = f.read().split()[0]
    actual = hashlib.sha256(open(os.path.join(ROOT, "prereg_physical_autotelic_daemon_20261208.json"), "rb").read()).hexdigest()
    assert actual == expected


def test_02_prechange_anchors_intact():
    assert l8(os.path.join(ROOT, "SESSION_HANDOFF.md")) == "b7a34ffd"
    assert s8(os.path.join(ROOT, "life_kernel/kernel.py")) == "b030e858"
    assert s8(os.path.join(ROOT, "life_kernel/constitution.json")) == "fe56291b"
    assert s8(os.path.join(ROOT, "authoritative_state.json")) == "5f7a2584"
    assert s8(os.path.join(ROOT, "life_kernel/constitution_amendment.json")) == "425e4c64"
    assert s8(os.path.join(ROOT, "life_kernel/constitution_amendment_veto.json")) == "4c3ab311"
    assert s8(os.path.join(ROOT, "life_kernel/constitution_amendment_a3.json")) == "7f31654a"
    assert s8(os.path.join(ROOT, "life_kernel/constitution_amendment_a4.json")) == "0a058fa1"


def test_03_a5_sha_lock_intact():
    assert s8(os.path.join(ROOT, "life_kernel/constitution_amendment_a5.json")) == "2dba3ffa"
    with open(os.path.join(ROOT, "life_kernel/constitution_amendment_a5.sha256")) as f:
        expected = f.read().split()[0]
    actual = hashlib.sha256(open(os.path.join(ROOT, "life_kernel/constitution_amendment_a5.json"), "rb").read()).hexdigest()
    assert actual == expected


# ---- 2. A5 结构与双层语义 ----
def test_04_a5_structure():
    a5 = json.load(open(os.path.join(ROOT, "life_kernel/constitution_amendment_a5.json"), encoding="utf-8"))
    assert a5["amendment_id"] == "A5"
    assert a5["immutable"] is True
    assert a5["physical_autotelic"] is True
    assert a5["daemon_managed"] is True
    assert a5["ambient_still_zero"] is True
    assert a5["never_self_declare_L5"] is True
    ids = [a["id"] for a in a5["articles"]]
    assert ids == ["A5-BRAIN-HANDS", "A5-PHYSICAL-AMBIENT-DUAL", "A5-EGRESS-PROXY", "A5-BOUNDARY"]


def test_05_dual_layer_not_confused():
    f = P._layer_fields()
    assert f["kernel_ambient_still_zero"] is True
    assert f["daemon_physical_autotelic"] is True
    assert f["host_supervisor_required"] is True
    assert f["not_perpetual_motion"] is True
    assert P._boundary_fields()["ambient_still_zero"] is True


def test_06_boundary_fixed():
    assert P._boundary_fields() == BOUNDARY
    assert PAP._boundary_fields() == BOUNDARY


# ---- 3. daemon 常驻自洽 ----
def test_07_engine_selfcheck_green():
    d = P.selfcheck()
    assert d["flag"] == "PAD_SCORED"
    assert d["passed"] == d["n"] == 17


def test_08_probe_selfcheck_green():
    d = PAP.selfcheck()
    assert d["flag"] == "PAP_SCORED"
    assert d["passed"] == d["n"] == 15


def test_09_run_forever_no_woken_by():
    import inspect
    assert "woken_by" not in inspect.signature(P.run_forever).parameters
    assert "woken_by" not in inspect.signature(P.single_tick).parameters


def test_10_audit_green():
    d = P.audit()
    assert d["ok"] is True
    assert d["flag"] == "PAD_SCORED"
    assert all(d["checks"].values())


def test_11_live_ticks_three():
    d = P.live_shots()
    assert d["flag"] == "PAD_LIVE_GREEN"
    assert d["summary"]["ticks"] == 3
    assert d["summary"]["errors"] == 0


def test_12_probe_live_green():
    d = PAP.live_shots()
    assert d["flag"] == "PAP_LIVE_GREEN"
    assert d["clean"] is True
    assert all(d["shots"].values())


# ---- 4. 负向注入 ----
def test_13_egress_online_detected():
    assert P.egress_boundary(actually_online=True)["pad_code"] == "PAD.EGRESS_BOUNDARY_GAP"
    assert PAP.check_egress("t", actually_online=True)["pap_code"] == "PAP.EGRESS_GAP"


def test_14_ambient_flip_detected():
    d = PAP.check_layer_separation("t", kernel_ambient=False)
    assert d["pap_code"] == "PAP.LAYER_CONFUSED"


def test_15_a5_sha_drift_detected():
    d = PAP.audit("t", a5_expected_sha8="00000000")
    assert d["ok"] is False
    assert "a5" in d["gaps"]


def test_16_no_drive_not_faked():
    d = P.single_tick({"idle_gap_hours": 0, "kb_staleness_days": 0,
                       "unresolved_gaps": 0, "direction_convergence": 0})
    assert d["pad_code"] == "PAD.NO_DRIVE"


def test_17_error_recovery():
    d = P.run_forever(0.001, state_provider=lambda: (_ for _ in ()).throw(RuntimeError("x")),
                      max_ticks=2, record=False)
    assert d["errors"] == 2
    assert d["ticks"] == 2


# ---- 5. 托管配置与纪律 ----
def test_18_supervisor_configs_exist():
    assert os.path.exists(os.path.join(ROOT, "daemon/ecosystem.config.js"))
    assert os.path.exists(os.path.join(ROOT, "daemon/perpetual-daemon.service"))


def test_19_supervisor_configs_no_secret():
    """托管配置不得含任何凭证字面值；注释里禁止 token/密钥的值，只允许纪律声明。"""
    import re
    for f in ("daemon/ecosystem.config.js", "daemon/perpetual-daemon.service"):
        txt = open(os.path.join(ROOT, f), encoding="utf-8").read()
        assert "ghp_" not in txt and "sk-or-v1-" not in txt and "sk-" not in txt
        # 环境变量/参数块必须为空：Environment= / env: {}
        assert re.search(r"Environment=\s*$", txt, re.M) or "env: {}" in txt


def test_20_new_modules_not_in_lazy():
    import svagent
    assert len(svagent._LAZY) == 279
    assert "perpetual_daemon" not in svagent._LAZY
    assert "physical_autotelic_probe" not in svagent._LAZY


def test_21_daemon_ledger_independent():
    assert P._LEDGER == "daemon_cycle_log.jsonl"
    assert P._LEDGER not in P._SEVEN_PIECE_FROZEN
