# §4S821 旧两条定时任务停用清单（云电胞平台侧）

> 依据：用户指令「把旧的两条定时任务彻底停用，先列出要删的」（2026-12-27 11:20 GMT+8）
> 前置整合：§4S820 三条定时任务已收敛为一条（`tools/unified_scheduler.py`，唯一唤醒入口 + 角色注册表 + 幂等台账 + 串行互斥）

## 零、仓内已核实：没有可删的"旧定时任务"定义

现场穷举结果（只读、可复核）：
- 仓内**唯一**的定时点是 `.github/workflows/circadian_beat.yml` 的 4 条每小时 cron（`7/22/37/52 * * * *`）；
- 仓内**不存在**任何 3 小时 cron、任何 03:00 cron、任何其他 workflow 的 schedule，也**不存在** crontab 条目（本环境无 crontab 命令）；
- 沙箱内旧守护进程（§4S816 起的 `self_evolution_scheduler.py --daemon`）**无残留**（已核实进程表）。

→ 结论：**"旧的两条"是纯平台侧对象，其定义不在本仓文件里**。本仓能做的是把"谁负责"收敛到统一入口（已完成），把"停用动作"留在平台面板（需你操作）。

## 一、要停用的（平台面板上的两条）

| # | 任务 | 触发 | 它调用的命令（**需你在面板核对**） | 停用后由谁接手 | 停用动作 |
|---|---|---|---|---|---|
| 1 | **心跳看门狗** | 每 3 小时 | **推定** `python3.11 tools/status.py --quick`（只读巡检：冻结面字节 + 判定三值 + 权威态 + manifest）；若面板上写的是别的命令，请把原命令告诉我，我把统一入口注册表那一行改掉（1 行改动） | 统一入口 `watchdog` 角色：3 小时桶到期才真跑，其余唤醒幂等 no-op | 云电胞定时任务面板 → 停用/删除该任务 |
| 2 | **夜间巩固轨道** | 每天 03:00 | 仓内对应本体为 `python3.11 tools/nightly_consolidation.py --persist`（另有 `--catchup` 补跑）。**若面板上的命令与之一致**，停用后完全等价由统一入口 `consolidation` 角色承担（03:00 后首次唤醒时真跑一次） | 统一入口 `consolidation` 角色（日期键幂等） | 云电胞定时任务面板 → 停用/删除该任务 |

**停用前必须先就位**（否则等于停掉后无人承担）：
```bash
tools/install_heartbeat_timer.sh --dry-run     # 看条目
tools/install_heartbeat_timer.sh --install      # 只装这一条 → 统一入口
# 或在云电胞上把保留的那一条定时任务改成调用：
#   python3.11 tools/unified_scheduler.py --once
```
统一入口已在本仓验证：watchdog 角色真跑（先报 QUICK RED、重建后转 QUICK GREEN）、consolidation 角色真跑（`cover_date=2026-12-27 replay=LIVE`）、self_evolution 角色窗口外正确 SKIPPED。

## 二、明确**不删**的（防误伤）

| 对象 | 为什么必须保留 |
|---|---|
| `tools/nightly_consolidation.py` | 它是巩固轨道**能力本体**，统一入口 `consolidation` 角色仍调用它；删了能力就没了（停用的是"定时任务"，不是"能力模块"） |
| `tools/status.py` | 巡检能力本体，统一入口 `watchdog` 角色调用它 |
| `tools/heartbeat_evolution.py` | 自进化动作本体，统一入口 `self_evolution` 角色调用它（窗口/配额/allowlist 都在它里面，删了配额与窗口语义一起消失） |
| `tools/unified_scheduler.py` | 新的唯一入口 |
| `.github/workflows/circadian_beat.yml` | 云端心跳**基座层**（权威态七件套自检 + 心跳写回 + §4S563 平台降频教训），不属于可合并的那两条；其夜间实质步骤已改走统一入口（双重幂等，不双花） |
| `ci.yml` / `clean_checkout_locks.yml` / `external_*.yml` | 门禁与外部证明，与本轮无关 |
| `tools/install_heartbeat_timer.sh` | 唯一安装器（只装一条条目；marker `# svl-agent-self-evolution` 便于幂等重装与卸载） |

## 三、停用是"减法"，不是正确性前提

即使**还没停用**，两者并行也是安全的：统一入口对三角色都做了幂等（键 = 角色+周期键），且自进化动作本身还有 `night_key` 配额键二次去重 —— 同一个周期只会有一次真实执行，不会双花配额、不会重复落账。停用的收益是**减少重复唤醒、减少噪音与重复落账**，不是"否则会出错"。

## 四、停用后的自证清单（你在面板停完，可逐条核对）

1. **看门狗**：停用后 3 小时内，`life_kernel/data/unified_scheduler_log.jsonl` 应出现一条 `role=watchdog, status=OK, detail 含 QUICK GREEN`；此后每 3 小时桶一条，无其他来源。
2. **夜间巩固**：次日 03:00–03:30，`life_kernel/data/consolidation_log.jsonl` 应**只新增 1 行**（`cover_date` = 当日、`replay_mode=LIVE`）；若出现同日多行，说明旧任务仍在跑 → 说明第 2 条尚未真正停用。
3. **夜间自进化**：当夜 `life_kernel/data/heartbeat_evolution_log.jsonl` 中 `trigger_source=SCHEDULED` 且 `quota_consumed=true` 的行应 ≤ 2（配额上限）；同一 `night_key` 只应有一组。
4. **无残留进程**：`ps -eo cmd | grep -c "[s]elf_evolution_scheduler"` 应为 0（本环境已核实为 0）。
5. **无重复落账**：统一台账每行带 `role + period_key`，同一周期键不应出现两条 `status=OK`。

## 五、诚实边界

1. **平台面板我无法操作**：无平台 API 授权、也无面板访问能力 → 第 1、2 条的停用动作必须由你在云电胞上执行；本仓只能把接手方准备好并给出验证清单。
2. **看门狗的实际命令未经证实**：仓内无其定义，§一 的命令是**推定**；若不同，告诉我原命令，我只改统一入口注册表的那一行（不改任何判据）。
3. 停用不改变任何判据、窗口、配额、冻结面与判定三值；六字段守恒；终裁权在用户。
