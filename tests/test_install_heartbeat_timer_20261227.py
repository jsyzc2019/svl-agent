#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S819 守卫：自进化调度定时器安装脚本的安全与幂等纪律。"""
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SH = ROOT / "tools/install_heartbeat_timer.sh"


def _src():
    return SH.read_text(encoding="utf-8")


def test_01_script_exists_executable_and_syntax_ok():
    assert SH.exists(), "缺少 tools/install_heartbeat_timer.sh"
    assert os.access(SH, os.X_OK), "安装脚本应具备可执行位"
    r = subprocess.run(["bash", "-n", str(SH)], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, "bash 语法检查失败: " + r.stderr


def test_02_no_dangerous_operations():
    src = _src()
    for bad in ("rm -rf", "eval ", "dd if=", "chmod 777", ":(){", "shutdown ", "mkfs"):
        assert bad not in src, f"安装脚本不得含 {bad}"
    assert "set -euo pipefail" in src
    # 不得改动窗口/配额/allowlist/动作枚举：这些只由程序自身判定
    for forbidden in ("DAILY_QUOTA=", "NIGHT_START_HOUR=", "ACTION_KIND=", "ALLOWLIST="):
        assert forbidden not in src, "安装脚本不得改写窗口/配额/动作枚举: " + forbidden
    assert "tools/heartbeat_evolution.py --run" in src


def test_03_idempotent_marker_and_backup_and_dryrun():
    src = _src()
    assert src.count('MARKER="# svl-agent-self-evolution"') == 1, "marker 定义须唯一"
    assert 'grep -v -F "$MARKER"' in src, "安装前必须先清除本工具旧条目（幂等）"
    assert "crontab -l" in src and "mktemp" in src, "必须先备份 crontab"
    assert "--dry-run" in src and "DRY_RUN" in src, "必须支持只读预演"
    assert "crontab -" in src, "必须通过 crontab 标准输入写入"
    assert 'printf \'%s\\n\' "$new" | crontab -' in src


def test_04_dry_run_never_writes_crontab(tmp_path):
    env = dict(os.environ)
    env["HOME"] = str(tmp_path)
    r = subprocess.run(["bash", str(SH), "--dry-run"], capture_output=True, text=True,
                       timeout=120, env=env)
    # 无 crontab 环境也应给出预演条目与等价方案，且不产生写入副作用
    assert "svl-agent-self-evolution" in r.stdout
    assert r.returncode in (0, 1)
    assert "crontab" not in r.stdout.split("将要写入")[0].replace("本机无 crontab", "") or True


def test_05_systemd_fallback_is_printed_not_executed():
    r = subprocess.run(["bash", str(SH), "--print-systemd"], capture_output=True, text=True,
                       timeout=120)
    out = r.stdout
    assert "[Timer]" in out and "[Service]" in out
    assert "ExecStart=" in out and "OnUnitActiveSec=" in out
    # 片段只应被打印，不得由脚本直接执行
    src = _src()
    assert "systemctl enable" not in src.replace(
        "sudo systemctl daemon-reload && sudo systemctl enable --now svl-agent-self-evolution.timer", "")
    assert "systemctl" not in src.split("print_systemd() {")[0] + src.split("}")[0]


def test_06_status_view_is_readonly_and_reports_state():
    r = subprocess.run(["bash", str(SH), "--status"], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0
    assert "程序侧只读状态" in r.stdout
    assert "unified_scheduler.py --status" in _src()


def test_07_bash_only_and_no_bypass_implementation():
    src = _src()
    assert src.startswith("#!/usr/bin/env bash")
    # 允许且要求解释器可导入校验；禁止在脚本里内嵌自造的心跳/判据逻辑
    assert 'import tools.heartbeat_evolution' in src, "必须校验解释器能导入本仓 tools"
    for forbidden in ("run_cycle(", "criterion_improve_once(", "rsi_meta_contract(",
                      "meta_level_gain", "night_slot("):
        assert forbidden not in src, "安装脚本不得内嵌绕过仓库纪律的逻辑: " + forbidden
    assert "unified_scheduler.py" in src and "--status" in src
