"""§4S223 方案B/C『失效→可重执行』接线行为测试（WIRED_REEXEC_ISOLATED）。

纪律：全部用隔离 tmp_path + invalidation/policy 注入 + 三锁 mock，不污染生产
exec_log/inbox/权威态；不联网、不自封 L5、不进判定。测 execute_takeover 真实行为。
"""
from __future__ import annotations

import json
import os

from life_kernel.kernel import (
    EXTERNAL_ATTENTION_POLICY,
    TAKEOVER_INVALIDATION,
    execute_takeover,
    takeover_request,
)


def _ok():
    return {"ok": True}


def _elog(d):
    return os.path.join(str(d), "takeover_exec_log.jsonl")


def _nl(p):
    return sum(1 for line in open(p, encoding="utf-8") if line.strip()) if os.path.exists(p) else 0


def _req(nonce, d):
    takeover_request("status", nonce=nonce, log_path=_elog(d), record=True)


def _run(d, locks=_ok):
    return execute_takeover(now=None, log_path=_elog(d), record=True, three_lock_check=locks)


def _put_exec(d, nonce):
    with open(_elog(d), "w", encoding="utf-8") as f:
        f.write(json.dumps({"source_nonce": nonce, "executed": True, "action": "status"}) + "\n")


def _put(d, fn, key, vals):
    with open(os.path.join(str(d), fn), "w", encoding="utf-8") as f:
        f.write(json.dumps({key: vals}) + "\n")


def test_invalidated_nonce_reexecutes_past_idempotency(tmp_path):
    """失效 nonce + 已有成功回执 → 跳过 ALREADY_EXECUTED、真重执行（回执 +1）。"""
    _req("R1", tmp_path)
    _put_exec(tmp_path, "R1")
    _put(tmp_path, TAKEOVER_INVALIDATION, "invalidated_nonces", ["R1"])
    r = _run(tmp_path)
    assert r["executed"] is True
    assert r.get("reason") != "ALREADY_EXECUTED"
    assert _nl(_elog(tmp_path)) == 2
    assert r["ambient_still_zero"] is True
    assert r["verdict_unchanged"] is True


def test_non_invalidated_nonce_still_idempotent(tmp_path):
    """未失效 nonce + 已有成功回执 → 仍 ALREADY_EXECUTED（幂等逐字节未改）。"""
    _req("R2", tmp_path)
    _put_exec(tmp_path, "R2")
    r = _run(tmp_path)
    assert r.get("reason") == "ALREADY_EXECUTED"
    assert _nl(_elog(tmp_path)) == 1


def test_veto_precedes_reexec(tmp_path):
    """同时被否决+失效 → NONCE_REVOKED（否决优先，绝不重执行）。"""
    _req("R3", tmp_path)
    _put_exec(tmp_path, "R3")
    _put(tmp_path, TAKEOVER_INVALIDATION, "invalidated_nonces", ["R3"])
    _put(tmp_path, EXTERNAL_ATTENTION_POLICY, "revoked_nonces", ["R3"])
    r = _run(tmp_path)
    assert r.get("reason") == "NONCE_REVOKED"
    assert r["executed"] is False
    assert _nl(_elog(tmp_path)) == 1


def test_corrupt_invalidation_defaults_empty(tmp_path):
    """失效文件损坏 → 默认空集合，不重执行。"""
    _req("R4", tmp_path)
    _put_exec(tmp_path, "R4")
    open(os.path.join(str(tmp_path), TAKEOVER_INVALIDATION), "w", encoding="utf-8").write("{bad")
    r = _run(tmp_path)
    assert r.get("reason") == "ALREADY_EXECUTED"


def test_missing_invalidation_no_side_effect(tmp_path):
    """失效文件缺失 → 正常幂等，零副作用。"""
    _req("R5", tmp_path)
    _put_exec(tmp_path, "R5")
    r = _run(tmp_path)
    assert r.get("reason") == "ALREADY_EXECUTED"
    assert not (tmp_path / TAKEOVER_INVALIDATION).exists()


def test_three_lock_halt_still_precedes_reexec(tmp_path):
    """三锁不符 → CONSTITUTION_TAMPERED 停机，仍在失效读取之前（宪法优先）。"""
    _req("R6", tmp_path)
    _put(tmp_path, TAKEOVER_INVALIDATION, "invalidated_nonces", ["R6"])
    r = _run(tmp_path, locks=lambda: {"ok": False, "broken": ["body"]})
    assert r.get("error") == "CONSTITUTION_TAMPERED"
    assert r.get("halted") is True
    assert r.get("reason") != "NONCE_REVOKED"


def test_empty_nonce_not_affected(tmp_path):
    """空 nonce 历史兼容：不触发失效路径，走原路径执行。"""
    _put(tmp_path, TAKEOVER_INVALIDATION, "invalidated_nonces", [""])
    with open(os.path.join(str(tmp_path), "takeover_inbox.jsonl"), "w", encoding="utf-8") as f:
        f.write(json.dumps({"executable": True, "nonce": "", "action": "status"}) + "\n")
    r = execute_takeover(now=None, log_path=_elog(tmp_path), record=True, three_lock_check=_ok)
    assert r["executed"] is True


def test_exec_side_never_writes_invalidation(tmp_path):
    """防伪造：执行全过程中失效文件不被 EXEC 侧写入/创建（用户写、执行只读）。"""
    _req("R8", tmp_path)
    inval = os.path.join(str(tmp_path), TAKEOVER_INVALIDATION)
    before = open(inval, "rb").read() if os.path.exists(inval) else None
    _run(tmp_path)
    after = open(inval, "rb").read() if os.path.exists(inval) else None
    assert after == before  # 未创建也未改写


def test_production_exec_log_untouched():
    """生产 exec_log 历史锚点不被测试污染（始终 1 行成功回执）。"""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    prod = os.path.join(root, "life_kernel", "data", "takeover_exec_log.jsonl")
    assert _nl(prod) == 1
