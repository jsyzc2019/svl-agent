#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""工具链充分性根治守卫（prereg fbc1c196，audit_toolchain_sufficiency_20261229）。

根治对象（引用面实测，机制空转类阻碍，AGENTS §7）：
  T1 记忆蒸馏（永久项目，AGENTS §9）零调度驱动 → 新角色 memory_cycle（只读欠账可视）
  T2 验证样本库无周期收割可视 → 同角色并入 harvest(write=False) 候选计数
  T3 推送账期守卫不在巡检面 → 新角色 push_watch（push_due --check，exit 1=应推未推）
边界：advisor-only；KB/样本库写入仍须各自授权闸门（TRUST_ROOT_ACK / V4），调度只读报告。
"""
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import unified_scheduler as US  # noqa: E402


# ── R1/R2：调度注册表（未接线时真实失败）──

def test_01_roles_registered():
    assert "memory_cycle" in US.ROLES
    assert "push_watch" in US.ROLES
    # §4S859：新增 proposal_adjudicate / push_execute（角色数 6→8，判据同步非放宽）
    assert "proposal_adjudicate" in US.ROLES
    assert "push_execute" in US.ROLES
    # §4S893（§17/§18 改进计划机制化后续）：+credential_probe/order_dispatch/change_eval，
    # 角色数 8→11（判据同步非放宽，原有八角色逐字保留）
    assert "credential_probe" in US.ROLES
    assert "order_dispatch" in US.ROLES
    assert "change_eval" in US.ROLES
    assert US.ROLE_ORDER == ("watchdog", "self_heal", "self_evolution",
                             "consolidation", "memory_cycle", "credential_probe",
                             "push_watch", "proposal_adjudicate", "push_execute",
                             "order_dispatch", "change_eval")
    # memory_cycle：只读报告，包装器命令
    mc = US.ROLES["memory_cycle"]
    assert mc["period"] == "daily"
    assert mc["command"][1:] == ["tools/memory_cycle.py"]
    assert mc["side_effect"] == "readonly_report"
    # push_watch：只读告警，复用 push_due --check
    pw = US.ROLES["push_watch"]
    assert pw["period"] == "daily"
    assert pw["command"][1:] == ["tools/push_due.py", "--check"]
    assert pw["side_effect"] == "readonly"
    # proposal_adjudicate：append 决策台账（事实核验，非自动采纳判定链）
    pa = US.ROLES["proposal_adjudicate"]
    assert pa["period"] == "daily"
    assert pa["command"][1:] == ["tools/autonomous_ops.py", "adjudicate"]
    # push_execute：条件推送（到期才推，双闸门内建）
    pe = US.ROLES["push_execute"]
    assert pe["period"] == "daily"
    assert pe["command"][1:] == ["tools/autonomous_ops.py", "push"]
    assert pe["side_effect"] == "conditional_push_via_double_gate"


def test_02_period_key_and_due_offpeak():
    bj = lambda s: US.now_bj(s)  # noqa: E731
    d = "2026-12-29"
    assert US.period_key("memory_cycle", bj(f"{d}T05:00:00")) == d
    assert US.period_key("push_watch", bj(f"{d}T10:00:00")) == d
    # 错峰：04:00 前 / 09:00 前未到期
    assert US.due("memory_cycle", bj(f"{d}T03:59:00"))[0] is False
    assert US.due("memory_cycle", bj(f"{d}T04:01:00"))[0] is True
    assert US.due("push_watch", bj(f"{d}T08:59:00"))[0] is False
    assert US.due("push_watch", bj(f"{d}T09:01:00"))[0] is True


def test_03_run_once_covers_all_roles_dry_run():
    out = US.run_once(dry_run=True, now="2026-12-29T10:00:00+08:00")
    assert set(out["roles"]) == set(US.ROLE_ORDER)
    # 10:00 全部到期（night 窗口外 self_evolution 除外）
    assert out["roles"]["memory_cycle"]["due"] is True
    assert out["roles"]["push_watch"]["due"] is True


# ── R1：memory_cycle 包装器语义 ──

def _import_mc():
    import memory_cycle as MC
    return MC


def test_04_memory_cycle_readonly_witness():
    """只读见证：现场跑一遍，KB/bank/distillation_log/调度台账四文件字节零变化。"""
    MC = _import_mc()
    watched = [ROOT / "knowledge_base_store.json",
               ROOT / "life_kernel/data/validation_sample_bank.jsonl",
               ROOT / "life_kernel/data/distillation_log.jsonl",
               ROOT / "life_kernel/data/unified_scheduler_log.jsonl"]
    before = {p: hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
              for p in watched}
    out = MC.run()
    after = {p: hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
             for p in watched}
    assert before == after
    assert out["schema"] == "memory-cycle-watch/v1"
    assert out["status"] == "OK"
    assert out["auto_adopt_allowed"] is False
    for k in ("kb_count", "distill_digest8", "distill_candidates",
              "bank_total", "harvest_candidates", "schema_drift"):
        assert k in out, k


def test_05_memory_cycle_failure_honest(monkeypatch):
    """依赖异常时如实 FAILED 退出码 1，不伪造成功。"""
    MC = _import_mc()
    def boom(root="ROOT"):
        raise RuntimeError("simulated")
    monkeypatch.setattr(MC, "_distill_snapshot", boom)
    out = MC.run()
    assert out["status"] == "FAILED"
    assert "RuntimeError" in out.get("error", "")


# ── R2：push_watch 告警语义（复用既有 CLI，注册即守卫）──

def test_06_push_watch_command_semantics():
    """push_watch 命令必须带 --check：退出码 1 承载告警，调度器据此如实上报。"""
    pw = US.ROLES["push_watch"]
    assert "--check" in pw["command"]
    assert pw["purpose"] and "如实" in pw["purpose"]
