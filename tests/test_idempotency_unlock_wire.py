"""§4S222 方案A『否决→显式拒绝』接线行为测试（WIRED_VETO_REJECT）。

纪律：全部用隔离 tmp_path + policy 注入 + three_lock_check mock，不污染生产
exec_log/inbox/权威态；不联网、不自封 L5、不进判定。测的是 execute_takeover
真实行为（只读白名单动作 status 的回执），非伪造。
"""
from __future__ import annotations

import json
import os

from life_kernel.kernel import (
    EXTERNAL_ATTENTION_POLICY,
    execute_takeover,
    takeover_request,
)


def _ok():
    return {"ok": True}


def _req(nonce, log_path):
    return takeover_request("status", nonce=nonce, log_path=log_path, record=True)


def _nlines(p):
    return sum(1 for line in open(p, encoding="utf-8") if line.strip()) if os.path.exists(p) else 0


def test_veto_nonce_explicit_reject_no_execute(tmp_path):
    """被否决 nonce → NONCE_REVOKED / executed=False / 不写成功回执。"""
    log = str(tmp_path / "exec.jsonl")
    pol = str(tmp_path / EXTERNAL_ATTENTION_POLICY)
    json.dump({"enabled": True, "revoked_nonces": ["VETO-001"]}, open(pol, "w", encoding="utf-8"))
    _req("VETO-001", log)
    r = execute_takeover(now=None, log_path=log, record=True, three_lock_check=_ok)
    assert r["reason"] == "NONCE_REVOKED"
    assert r["executed"] is False
    assert r["source_nonce"] == "VETO-001"
    assert r["consumed"] is False
    assert r["is_gate_verdict"] is False
    assert r["verdict_unchanged"] is True
    assert r["ambient_still_zero"] is True
    exec_log = str(tmp_path / "takeover_exec_log.jsonl")
    assert _nlines(exec_log) == 0  # 否决不写回执


def test_non_veto_nonce_executes_normally(tmp_path):
    """未否决 nonce → 走原白名单执行路径，不被误伤。"""
    log = str(tmp_path / "exec.jsonl")
    _req("NORMAL-002", log)
    r = execute_takeover(now=None, log_path=log, record=True, three_lock_check=_ok)
    assert r["executed"] is True
    assert r.get("reason") != "NONCE_REVOKED"
    assert _nlines(str(tmp_path / "takeover_exec_log.jsonl")) == 1


def test_policy_missing_defaults_empty(tmp_path):
    """策略文件不存在=默认空集合，零副作用，正常执行。"""
    log = str(tmp_path / "exec.jsonl")
    _req("ANY-003", log)
    r = execute_takeover(now=None, log_path=log, record=True, three_lock_check=_ok)
    assert r["executed"] is True
    assert not (tmp_path / EXTERNAL_ATTENTION_POLICY).exists()  # 探针未写策略文件


def test_veto_precedes_idempotent_dedup(tmp_path):
    """同 nonce 已有成功回执 + 后被否决 → 返回 NONCE_REVOKED（否决早退优先于幂等去重）。"""
    exec_log = str(tmp_path / "takeover_exec_log.jsonl")
    json.dump({"source_nonce": "NORM-004", "executed": True, "action": "status"},
              open(exec_log, "w", encoding="utf-8"))
    pol = str(tmp_path / EXTERNAL_ATTENTION_POLICY)
    json.dump({"revoked_nonces": ["NORM-004"]}, open(pol, "w", encoding="utf-8"))
    _req("NORM-004", exec_log)
    r = execute_takeover(now=None, log_path=exec_log, record=True, three_lock_check=_ok)
    assert r["reason"] == "NONCE_REVOKED"  # 不是 ALREADY_EXECUTED


def test_already_executed_still_works_without_veto(tmp_path):
    """未否决 + 已有成功回执 → 仍 ALREADY_EXECUTED（幂等去重逐字节未改）。"""
    exec_log = str(tmp_path / "takeover_exec_log.jsonl")
    json.dump({"source_nonce": "DUP-005", "executed": True, "action": "status"},
              open(exec_log, "w", encoding="utf-8"))
    _req("DUP-005", exec_log)
    r = execute_takeover(now=None, log_path=exec_log, record=True, three_lock_check=_ok)
    assert r["reason"] == "ALREADY_EXECUTED"
    assert r["executed"] is False


def test_empty_nonce_compatible(tmp_path):
    """空 nonce 历史兼容：不触发否决（也不触发幂等扫描），走原路径。"""
    inbox = str(tmp_path / "takeover_inbox.jsonl")
    log = str(tmp_path / "takeover_exec_log.jsonl")
    pol = str(tmp_path / EXTERNAL_ATTENTION_POLICY)
    json.dump({"revoked_nonces": [""], "enabled": True}, open(pol, "w", encoding="utf-8"))
    with open(inbox, "w", encoding="utf-8") as f:
        f.write(json.dumps({"executable": True, "nonce": "", "action": "status"}) + "\n")
    r = execute_takeover(now=None, log_path=log, record=True, three_lock_check=_ok)
    assert r["executed"] is True  # 空 nonce 的守卫 veto_nonce and ... 为 False


def test_three_lock_halt_still_precedes_veto(tmp_path):
    """三锁不符→CONSTITUTION_TAMPERED 停机，仍在否决检查之前（宪法优先）。"""
    log = str(tmp_path / "takeover_exec_log.jsonl")
    pol = str(tmp_path / EXTERNAL_ATTENTION_POLICY)
    json.dump({"revoked_nonces": ["X"]}, open(pol, "w", encoding="utf-8"))
    _req("X", log)
    r = execute_takeover(now=None, log_path=log, record=True,
                         three_lock_check=lambda: {"ok": False, "broken": ["body"]})
    assert r.get("error") == "CONSTITUTION_TAMPERED"
    assert r.get("halted") is True
    assert r.get("reason") != "NONCE_REVOKED"


def test_production_exec_log_untouched(tmp_path):
    """生产 exec_log 历史锚点不被测试污染（始终 1 行成功回执）。"""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    prod = os.path.join(root, "life_kernel", "data", "takeover_exec_log.jsonl")
    assert _nlines(prod) == 1
