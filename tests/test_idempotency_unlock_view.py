"""Takeover 幂等解锁方向只读探针测试（ARGUMENT_READY_NO_BYTE）。

纪律：只测只读视图的结构与边界字段，不执行 execute_takeover、不写业务盘。
"""
from __future__ import annotations

import hashlib
import json
import os

from svagent.idempotency_unlock_view import (
    all_views,
    lock_direction_view,
    live_regression,
    nonce_format_view,
    reexec_view,
    unlock_path_view,
    unlock_sop,
)

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_KERNEL = os.path.join(_ROOT, "life_kernel", "kernel.py")


def _boundary_ok(x: dict) -> bool:
    return (
        x.get("decision") == "ARGUMENT_READY_NO_BYTE"
        and x.get("verdict") == "GAP_INCONCLUSIVE"
        and x.get("verdict_unchanged") is True
        and x.get("consumed") is False
        and x.get("is_gate_verdict") is False
        and x.get("enters_verdict") is False
        and x.get("ambient_still_zero") is True
        and x.get("self_declare_L5") is False
        and x.get("executed") is False
    )


def test_kernel_reexec_sha_matched():
    """方案B/C接线后 kernel SHA == reexec 预注册 locked_post_wire_sha256；前两层锁为历史锚点。"""
    wire = json.load(open(os.path.join(_ROOT, "prereg_idempotency_unlock_wire_20261201.json"), encoding="utf-8"))
    arg = json.load(open(os.path.join(_ROOT, "prereg_idempotency_unlock_20261130.json"), encoding="utf-8"))
    reexec = json.load(open(os.path.join(_ROOT, "prereg_idempotency_reexec_20261204.json"), encoding="utf-8"))
    current = hashlib.sha256(open(_KERNEL, "rb").read()).hexdigest()
    assert current == reexec["locked_post_wire_sha256"]["life_kernel/kernel.py"]
    # 前两阶段锁的 SHA 与当前不同（证明两次接线确实发生，历史锚点可追溯）
    assert arg["locked_pre_sha256"]["life_kernel/kernel.py"] != current
    assert wire["locked_post_wire_sha256"]["life_kernel/kernel.py"] != current
    assert reexec["locked_pre_sha256"]["life_kernel/kernel.py"] == wire["locked_post_wire_sha256"]["life_kernel/kernel.py"]


def test_lock_direction_veto_gated():
    v = lock_direction_view()
    assert v["function_located"] is True
    assert v["has_ALREADY_EXECUTED"] is True
    assert v["idempotent_pair_check"] is True
    assert v["reads_executed_false"] is False  # 仍不读 executed=False 重放
    assert v["has_veto_gate"] is True
    assert v["veto_only_reject"] is True
    assert v["has_reexec_guard"] is True
    assert v["reads_invalidation_file"] is True
    assert v["lock_kind"] == "VETO_GATED_REEXEC_ISOLATED"
    assert _boundary_ok(v)


def test_unlock_path_connected_reject():
    v = unlock_path_view()
    assert v["takeover_body_mentions_revoked"] is True
    assert v["connected"] is True
    assert v["reject_not_reexec"] is True
    assert v["wiring_semantic"] == "VETO_REJECT_NOT_REEXEC"
    assert v["revoked_mechanism"] == "EXTERNAL_ATTENTION_POLICY"
    assert _boundary_ok(v)


def test_nonce_format_and_exec_log_readonly():
    v = nonce_format_view()
    assert v["takeover_nonce_optional"] is True
    assert v["empty_nonce_compatible"] is True
    assert v["idempotent_scan_guarded_by_nonempty"] is True
    assert v["no_format_validation"] is True
    assert v["executed_false"] == 0  # 历史仅 1 条成功回执
    assert all(isinstance(n, str) for n in v["nonces"])
    assert _boundary_ok(v)


def test_unlock_sop_not_executed():
    v = unlock_sop()
    assert v["executed"] is False
    assert len(v["sop"]) >= 8
    assert any("用户裁定" in s or "判定权归用户" in s for s in v["sop"])
    assert _boundary_ok(v)


def test_reexec_channel_isolated():
    v = reexec_view()
    assert v["has_invalidation_const"] is True
    assert v["separate_from_veto_policy"] is True
    assert v["exec_side_readonly"] is True
    assert v["idempotency_guard_skips_invalidated"] is True
    assert v["veto_precedes_reexec"] is True
    assert v["defaults_empty_on_error"] is True
    assert v["whitelist_intact"] is True
    assert v["wiring_semantic"] == "VETO_REJECT_REEXEC_ISOLATED"
    assert _boundary_ok(v)


def test_all_views_boundary_fields():
    v = all_views()
    assert set(v) == {"lock_direction", "unlock_path", "nonce_format", "reexec", "unlock_sop"}
    assert all(_boundary_ok(x) for x in v.values())


def test_live_regression_green():
    r = live_regression()
    assert r["ok"] is True
    assert r["flag"] == "IDEMPOTENCY_UNLOCK_READY"
    assert all(r["checks"].values())
    assert r["verdict_unchanged"] is True
    assert r["consumed"] is False
    assert r["ambient_still_zero"] is True


def test_no_side_effect_files():
    """探针只读：不新增 exec_log 行、不改 inbox。"""
    before = {}
    for p in ("takeover_exec_log.jsonl", "takeover_inbox.jsonl"):
        fp = os.path.join(_ROOT, "life_kernel", "data", p)
        before[p] = os.path.getsize(fp) if os.path.exists(fp) else None
    all_views()
    live_regression()
    for p, sz in before.items():
        fp = os.path.join(_ROOT, "life_kernel", "data", p)
        after = os.path.getsize(fp) if os.path.exists(fp) else None
        assert after == sz
