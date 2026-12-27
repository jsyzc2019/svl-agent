# §4S822 一键脚本：`tools/apply_scheduler_consolidation.sh`

> 用户指令（2026-12-27 11:33 GMT+8）：「编制一个我能一键执行这些任务的脚本」
> 守卫：`tests/test_apply_scheduler_consolidation_20261227.py`（9 例）

## 一、用法

```bash
tools/apply_scheduler_consolidation.sh --dry-run    # 只读预演（默认）
tools/apply_scheduler_consolidation.sh --apply      # 真正执行
tools/apply_scheduler_consolidation.sh --status     # 只看当前状态与差距
# 可选：--repo PATH --interval MIN --python BIN
```

## 二、它一键做完的事

| 步骤 | 动作 | 幂等 | 备份 |
|---|---|---|---|
| ① 停用旧 crontab 条目 | 匹配三种旧调度指纹并移除：`heartbeat_evolution.py --run`（旧夜间自进化）、`nightly_consolidation.py`（旧夜间巩固）、`status.py --quick`（旧看门狗）；**统一条目 `unified_scheduler.py --once` 不算旧** | 无旧条目时显式提示「幂等」 | `mktemp` 备份当前 crontab，变更前打印 diff |
| ② 停旧常驻守护 | 停 `self_evolution_scheduler.py` 进程（TERM→KILL），**不动**统一入口进程 | 无进程时提示幂等 | — |
| ③ 停旧 systemd timer | 列出并 `disable --now` 本仓相关 timer（无权限则如实报告需人工处理） | 重复执行无副作用 | 不删除 unit 文件，仅 disable |
| ④ 安装唯一条目 | 复用 `tools/install_heartbeat_timer.sh`（只装一条 → 统一入口）；无 crontab 环境给出 systemd 等价片段 | 安装器自带 marker 幂等 | 安装器负责备份 |
| ⑤ 验证 + 自证清单 | 打印 crontab 旧条目计数、新条目计数、旧进程、systemd、统一调度器 `--status`，以及 5 条停用后核对方法 | 只读 | — |
| ⑥ 平台面板交底 | 明确输出**需你人工停用**的两条（心跳看门狗 3h / 夜间巩固 03:00）及各自接手方与核对点 | — | — |

## 三、安全与诚实边界

- **默认只读**：`--apply` 才动手；`--dry-run` 结尾明确打印「未做任何变更」。
- **不删能力本体**：`tools/status.py`、`tools/nightly_consolidation.py`、`tools/heartbeat_evolution.py` 一律保留（统一入口仍调用）；脚本只停「旧调度器」。
- **不误删 crontab**：清空走「写入空 crontab」而非 `crontab -r`（避免整文件误删）。
- **无危险操作**：无 `rm -rf`/`eval`/`dd`/`chmod 777`/fork bomb；`set -euo pipefail`；临时文件用后即删。
- **不虚假宣称**：平台面板类任务无命令行接口 → 脚本**如实交底**并给出人工停用指引，输出中禁止出现「平台任务已停用」类表述（守卫断言）。
- **不改判据**：窗口、配额、allowlist、动作枚举、冻结面、判定三值与六字段一律不动。

## 四、你在云电胞上的执行顺序

1. `tools/apply_scheduler_consolidation.sh --dry-run` → 看它识别到哪些旧条目、将要做什么；
2. `tools/apply_scheduler_consolidation.sh --apply` → 本机/云电胞侧全部自动化动作完成（crontab/进程/systemd/唯一条目/验证）；
3. 按脚本末尾「平台面板人工停用」块，在云电胞面板停用**心跳看门狗（每 3 小时）**与**夜间巩固轨道（每天 03:00）**；
4. 次日按 5 条自证清单逐条核对（watchdog OK 行、巩固当日只增 1 行、SCHEDULED ≤2、无残留进程、同周期键不重复）。
