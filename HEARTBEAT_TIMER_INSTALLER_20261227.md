# §4S819 自进化调度定时器安装器（`tools/install_heartbeat_timer.sh`）

> 用途：让「夜间窗口自动执行 + 每日配额 + 真实样本积累」在真实机器上持续运行，支撑 §4S818 的到期再判条件（真实配对 ≥24 ∧ 真实 False 字段 ≥30 ∧ 距上次判定 ≥3 夜）。
> 守卫：`tests/test_install_heartbeat_timer_20261227.py`（7 例）

## 一、为什么需要它

沙箱内的守护进程会随会话/沙箱回收终止（§4S818 实测：首启守护在轮次切换后消失）。要让真实夜数持续累积，必须在真实机器上挂一个**只负责唤醒**的定时器；窗口（22:00–06:00 Asia/Shanghai）、每日配额（2 次/夜）、allowlist、动作枚举与全部判据仍由 `tools/heartbeat_evolution.py` 自身判定。

## 二、用法

```bash
tools/install_heartbeat_timer.sh --dry-run        # 只读预演：打印将要写入的条目（不写 crontab）
tools/install_heartbeat_timer.sh --install         # 安装（默认动作；幂等，先备份 crontab）
tools/install_heartbeat_timer.sh --status          # 查看条目 + 程序侧只读状态（--plan）+ 日志尾部
tools/install_heartbeat_timer.sh --uninstall       # 卸载（只移除本工具 marker 行）
tools/install_heartbeat_timer.sh --print-systemd   # 无 crontab 环境：打印 systemd service+timer 等价单元
# 常用选项：--repo PATH --interval MIN --python BIN --state-dir DIR --log FILE
```

## 三、安全与幂等纪律

| 纪律 | 实现 |
|---|---|
| 只装唤醒器 | 脚本不触碰窗口/配额/allowlist/动作枚举（守卫断言脚本内无 `DAILY_QUOTA=`/`NIGHT_START_HOUR=`/`ACTION_KIND=` 等赋值） |
| 幂等 | 唯一 marker `# svl-agent-self-evolution`；安装前先 `grep -v -F "$MARKER"` 清除旧条目，不重复叠加 |
| 先备份 | 安装/卸载前 `mktemp` 备份当前 crontab，并在变更前打印 diff |
| 预演 | `--dry-run` 全程只读，绝不写 crontab |
| 无 crontab 不静默降级 | 明确报错并打印 systemd 等价片段（含 `ExecStart=`/`OnUnitActiveSec=`），供容器/minimal 镜像使用 |
| 解释器绝对路径 | cron 环境 PATH 极简 → 自动定位 `python3.11/python3` 并以绝对路径写入条目，且校验版本 ≥3.9 与 `import tools.heartbeat_evolution` 可用 |
| 不污染发布清单 | 日志默认写仓外状态目录；仓内路径必须 `.log` 结尾（`.log` 被发布清单排除） |
| 无危险操作 | 脚本不含 `rm -rf`/`eval`/`dd`/`chmod 777`/fork bomb；`set -euo pipefail` |
| 不绕过仓库逻辑 | 脚本不内嵌任何心跳/判据实现，只调用既有 `--run` / `--plan` 入口 |

## 四、诚实边界

- 本仓沙箱**没有 crontab**，因此安装动作无法在此环境实测（脚本在无 crontab 时给出预演条目与 systemd 片段并以非 0 退出）；真实机器上请先跑 `--dry-run` 确认条目再 `--install`。
- 定时器只保证"到点唤醒"；是否真的执行动作取决于程序自身的窗口与配额判定（窗口外/配额用尽即 no-op，不写台账）。
- 安装脚本属能力层运维工具，不改变任何判据或治理边界；终裁权在用户。
