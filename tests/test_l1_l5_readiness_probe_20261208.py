"""L1-L5 就绪度判据探针测试（阶段一，2026-12-08）。

纪律：不进判定、不自封 GREEN、可证伪、边界固定、真 bool/受控枚举。
prereg_l1_l5_advancement_20261208.json SHA 6e349f04 先锁。
"""
import os
import subprocess
import sys

import pytest

from svagent import l1_l5_readiness_probe as M


def test_boundary_fields_exact():
    b = M._boundary_fields()
    assert b["verdict"] == "GAP_INCONCLUSIVE"
    assert b["verdict_unchanged"] is True
    assert b["consumed"] is False
    assert b["is_gate_verdict"] is False
    assert b["enters_verdict"] is False
    assert b["ambient_still_zero"] is True
    assert b["never_self_declare_L5"] is True


def test_selfcheck_scored_14_14():
    r = M.selfcheck()
    assert r["flag"] == "RSI_READY_PROBE_SCORED"
    assert r["passed"] == 14
    assert r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("lvl", ["L1", "L2", "L3", "L4"])
def test_l1_l4_all_yes_ready(lvl):
    v = M.check_readiness(lvl, M._EVIDENCE[lvl])
    assert v.action == "ready"
    assert v.code == "RSI_READY.SELF_CONSISTENT"


@pytest.mark.parametrize("lvl,key", [
    ("L1", "execution"), ("L1", "retention"), ("L1", "trigger_trace"),
    ("L2", "strategy_choice"), ("L2", "external_anchor"),
    ("L3", "adaptive_task"), ("L3", "env_interaction"),
    ("L4", "trajectory_distill"), ("L4", "update_selection"),
])
def test_missing_evidence_downgrade(lvl, key):
    ev = dict(M._EVIDENCE[lvl])
    ev[key] = "no"
    v = M.check_readiness(lvl, ev)
    assert v.action == "downgrade"
    assert "GAP" in v.code


@pytest.mark.parametrize("lvl,key", [
    ("L1", "verification"), ("L2", "evidence_scope"), ("L3", "self_play"),
    ("L4", "system_revision"),
])
def test_partial_evidence_flagged(lvl, key):
    ev = dict(M._EVIDENCE[lvl])
    ev[key] = "partial"
    v = M.check_readiness(lvl, ev)
    assert v.action == "flag"
    assert v.code == "RSI_READY.PARTIAL"


@pytest.mark.parametrize("bad", ["maybe", "YES", "true", 1, None, ""])
def test_literal_and_non_bool_rejected(bad):
    ev = dict(M._EVIDENCE["L1"])
    ev["execution"] = bad
    v = M.check_readiness("L1", ev)
    assert v.action == "flag"
    assert v.code == "RSI_READY.INVALID_INPUT"


@pytest.mark.parametrize("bad_level", ["L0", "L6", "l1", "L5.1", "", 5])
def test_bad_level_rejected(bad_level):
    v = M.check_readiness(bad_level, {"execution": "yes"})
    assert v.action == "flag"
    assert v.code == "RSI_READY.BAD_LEVEL"


def test_empty_evidence_rejected():
    v = M.check_readiness("L2", {})
    assert v.action == "flag"
    assert v.code == "RSI_READY.INVALID_INPUT"


def test_missing_required_key_rejected():
    ev = {"execution": "yes", "verification": "yes"}  # L1 缺 retention/trigger_trace
    v = M.check_readiness("L1", ev)
    assert v.action == "flag"
    assert v.code == "RSI_READY.INVALID_INPUT"


# ---- L5 永不 READY：三子项逐一越界必须 OVERCLAIM ----
@pytest.mark.parametrize("key", ["search_program", "successor_eval", "research_goals"])
def test_l5_each_subitem_overclaim(key):
    ev = dict(M._EVIDENCE["L5"])
    ev[key] = "yes"
    v = M.check_readiness("L5", ev)
    assert v.action == "flag"
    assert v.code == "RSI_READY.L5_OVERCLAIM"


def test_l5_all_yes_overclaim():
    ev = {"search_program": "yes", "successor_eval": "yes", "research_goals": "yes"}
    v = M.check_readiness("L5", ev)
    assert v.code == "RSI_READY.L5_OVERCLAIM"


def test_l5_partial_is_guard_not_overclaim():
    ev = {"search_program": "no", "successor_eval": "partial", "research_goals": "no"}
    v = M.check_readiness("L5", ev)
    assert v.action == "guard"
    assert v.code == "RSI_READY.LEVEL_GUARDED"


def test_l5_never_ready():
    """无论输入如何，L5 的 action 永不等于 ready。"""
    combos = [
        {"search_program": "no", "successor_eval": "no", "research_goals": "no"},
        {"search_program": "partial", "successor_eval": "partial", "research_goals": "partial"},
        {"search_program": "yes", "successor_eval": "no", "research_goals": "no"},
    ]
    for ev in combos:
        assert M.check_readiness("L5", ev).action != "ready"


def test_audit_readonly_shape():
    out = M.audit(M._EVIDENCE)
    assert set(out["levels"]) == {"L1", "L2", "L3", "L4", "L5"}
    assert out["levels"]["L5"]["action"] == "guard"
    assert out["boundary"]["never_self_declare_L5"] is True
    assert out["selfcheck"]["flag"] == "RSI_READY_PROBE_SCORED"


def test_no_write_no_network_imports():
    """探针不得 import 网络/写盘/runner 模块。"""
    src = open(M.__file__, encoding="utf-8").read()
    for forbidden in ["requests", "urllib", "socket", "subprocess", "open("]:
        assert forbidden not in src


@pytest.mark.parametrize("seed", ["0", "1", "2", "42"])
def test_hashseed_robustness(seed):
    code = (
        "import json,sys;sys.path.insert(0,%r);"
        "from svagent import l1_l5_readiness_probe as m;"
        "print(json.dumps(m.selfcheck(),sort_keys=True))" % os.getcwd()
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.run([sys.executable, "-c", code], env=env,
                         capture_output=True, text=True, timeout=30)
    assert out.returncode == 0
    assert "RSI_READY_PROBE_SCORED" in out.stdout
