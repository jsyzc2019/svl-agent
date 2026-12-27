#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S822 守卫：一键整合脚本（停用旧两条 + 唯一条目就位 + 验证）的安全与诚实纪律。"""
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SH = ROOT / "tools/apply_scheduler_consolidation.sh"


def _src():
    return SH.read_text(encoding="utf-8")


def _run(args, timeout=240):
    return subprocess.run(["bash", str(SH)] + args, cwd=str(ROOT),
                          capture_output=True, text=True, timeout=timeout)


def test_01_exists_executable_syntax_ok():
    assert SH.exists(), "缺少 tools/apply_scheduler_consolidation.sh"
    assert os.access(SH, os.X_OK), "一键脚本应具备可执行位"
    r = subprocess.run(["bash", "-n", str(SH)], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, "bash 语法检查失败: " + r.stderr


def test_02_default_is_dry_run_and_apply_is_explicit():
    src = _src()
    assert 'MODE="dry-run"' in src
    assert "--apply" in src and "--dry-run" in src
    r = _run(["--dry-run"])
    assert r.returncode == 0
    assert "dry-run 结束，未做任何变更" in r.stdout


def test_03_no_dangerous_operations():
    src = _src()
    for bad in ("rm -rf", "eval ", "dd if=", "chmod 777", ":(){", "mkfs"):
        assert bad not in src, f"一键脚本不得含 {bad}"
    # 清空 crontab 必须走「写入空」而非 crontab -r（避免误删整个 crontab 文件）；只查可执行行（忽略注释）
    exec_lines = [ln for ln in src.splitlines()
                  if ln.strip() and not ln.strip().startswith("#")]
    assert not any("crontab -r" in ln for ln in exec_lines), "不得使用 crontab -r 清空"
    assert "mktemp" in src, "变更前必须备份 crontab"
    assert "set -euo pipefail" in src


def test_04_does_not_delete_capability_modules():
    src = _src()
    for mod in ("tools/status.py", "tools/nightly_consolidation.py",
                "tools/heartbeat_evolution.py"):
        assert mod not in src or ("rm" not in src.split(mod)[0][-200:]), \
            "一键脚本不得删除能力本体: " + mod
    # 只允许停用「旧调度器」，能力本体保留
    assert "self_evolution_scheduler.py" in src


def test_05_old_patterns_cover_three_legacy_triggers():
    src = _src()
    for pat in ("heartbeat_evolution.py --run", "nightly_consolidation.py",
                "status.py --quick"):
        assert pat in src, "旧调度指纹缺失: " + pat
    # 新条目不得被当成旧条目（唯一条目靠 NEW_ENTRY_CMD 排除）
    assert "NEW_ENTRY_CMD" in src and "unified_scheduler.py --once" in src


def test_06_platform_tasks_reported_honestly_not_claimed_done():
    """§4S824 起：平台两条旧任务已由 Agent 授权代为停用（PAUSED，可回滚）。

    纪律不变的是「不得虚假宣称」：脚本只陈述已发生的事实（已停用 + 唯一 ACTIVE 统一调度），
    不得出现「已删除平台任务」这类超出实际的断言（实际是 PAUSED 而非删除）。
    """
    r = _run(["--dry-run"])
    out = r.stdout
    assert "心跳看门狗" in out and "夜间巩固轨道" in out
    assert "已停用" in out and "PAUSED" in out
    assert "统一调度" in out
    # 不得出现超出实际的断言（实际为 PAUSED 而非删除）
    for fake in ("平台任务已删除", "面板任务已删除", "永久删除"):
        assert fake not in out, "不得虚假宣称已删除平台任务: " + fake


def test_07_selfcheck_list_present():
    r = _run(["--dry-run"])
    for item in ("QUICK GREEN", "consolidation_log.jsonl", "quota_consumed=true",
                 "self_evolution_scheduler.py", "period_key"):
        assert item in r.stdout, "自证清单缺项: " + item


def test_08_idempotent_when_nothing_to_remove():
    r = _run(["--dry-run"])
    assert "幂等" in r.stdout, "无可停用项时应显式说明幂等（而非静默）"


def test_09_single_entry_installed_and_status_view():
    src = _src()
    assert "install_heartbeat_timer.sh" in src, "必须复用既有安装器（只装一条）"
    assert "unified_scheduler.py --status" in src
    r = _run(["--status"])
    assert r.returncode == 0
    assert "统一调度器状态" in r.stdout
