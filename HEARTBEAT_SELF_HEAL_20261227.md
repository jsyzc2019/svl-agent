# §4S823 心跳链自愈：看门狗真实职责内化 + 两次真实自愈跑通

> 触发：用户提供「心跳看门狗 · §4S110 档3（自愈版）」提示词原文 → 证实我此前"看门狗 = 只读巡检 `status.py --quick`"的**推定有误**，据此重做整合。

## 一、更正与关键现场事实

- **看门狗真实职责**：探测心跳链停滞 >3h → 多路径探测 token → dispatch `circadian_beat.yml`（workflow id `429714564`）唤醒云端心跳 → 轮询 run 至 success → 验证 HEAD 前进/七件套/nonce → 留痕闭环。**不是**只读巡检。
- **现场一手证据（与「都在正常运行」不一致，如实记录）**：`life_kernel/data/base_beat_log.jsonl` 末条 `at=2026-11-30T16:08:58Z` → 云端心跳链**已停滞 635.8h ≈ 26.5 天**；平台看门狗本应每 3h 自愈，但链未前进 → 其自愈**要么未执行、要么执行失败**。
- **停摆期冻结面未漂移**：七件套本地 **7/7 与基线全等**（`5f7a2584 / 2ad148c7 / ea749f76 / 8806b248 / 91114955 / d73bfef5 / 0938b3df`）。

## 二、结论：先接手能力，再停用旧任务

若直接停用看门狗，等于拆掉唯一的自愈兜底（§4S110 记录 GitHub schedule 曾停摆 26h、间隔退化 6h→24h）。故把其机械可执行部分**内化**为统一调度器第 4 个角色：

| 角色 | 周期 | 职责 |
|---|---|---|
| `watchdog` | 3h | 只读健康巡检 |
| **`self_heal`** | **1h 检测 / >3h 才动作** | **停滞自愈：探测→token→dispatch→轮询→验证→闭环留痕** |
| `self_evolution` | 夜窗内 | 按配额执行真实动作 |
| `consolidation` | 每天 03:00 | 离线体检 + append 台账 |

实现 `tools/heartbeat_self_heal.py`（纪律逐条对齐看门狗提示词）：环境探针 4 项只报可达/不可达不回显；token 仅内存、不落盘、不留指纹；不改权威态/不翻 verdict/不自封 L3/L5/不创建或修改其它定时任务/不删仓库内容；Ambient 恒 0、verdict 恒 GAP_INCONCLUSIVE；失败如实标阶段，重试 ≤3；远端大文件无法取内容者标 `unverified` 而非判不一致。

## 三、两次真实自愈（已跑通）

| 次 | dispatch | run | 云端 HEAD | 远端七件套 |
|---|---|---|---|---|
| 1 | HTTP **204** | `52053523645` completed/**success** | `b8ef8abf7ccc → 39eff96def99` | 5/7 |
| 2 | HTTP **204** | `52053909588` completed/**success** | `39eff96def99 → 524086c6278f` | 5/7 |

- 闭环台账 `life_kernel/data/heartbeat_self_heal_log.jsonl` 已落行（nonce `HEARTBEAT-WATCHDOG-20261227T040009Z`、run_id、conclusion、head_advanced、七件套 matched/total、六字段 + verdict=GAP_INCONCLUSIVE）。
- 远端 5/7 的两处差异是**运行期台账自然增长**（云端本次 run 追加了 `base_beat_log / circadian_log / heartbeat_log / recovery_selfcheck_log` 四个台账；`heartbeat_log.jsonl` 因此与 12-03 静态基线不符）—— 如实标注，非冻结面漂移。
- **已知局限**：本地工作区尚未收到云端写回（未 pull），故本地 `base_beat_log` 仍显示 635.8h 停滞、`base_beat_nonce_matches=false` → 下次 `self_heal` 可能**重复 dispatch**（幂等无害：云端 workflow 再跑一次、HEAD 再前进）。修正方式：先同步本地台账（`git pull`）或让自愈判定改读远端末条（待做）。

## 四、停用清单（最终版）

| # | 任务 | 处置 |
|---|---|---|
| 1 | 心跳看门狗（每 3h 平台提示词任务） | **可停用** —— 能力已由 `self_heal` 接手并**真实跑通**，不再是能力真空 |
| 2 | 夜间巩固轨道（每天 03:00） | **可停用** —— 由 `consolidation` 角色接手（日期键幂等） |

停用后唯一一条定时任务：`tools/unified_scheduler.py --once`（内部按角色到期执行）。能力本体一律不删。

## 五、诚实边界

1. 「看门狗在正常运行」与现场证据不一致（链停滞 26.5 天）—— 本报告以一手证据为准，不沿用该表述。
2. 平台面板动作仍须你在云电胞执行（无平台 API 授权）；脚本与本报告只保证"能力已接手、不再真空"。
3. 本地台账未同步导致的自愈重复 dispatch 属已知局限，已如实记录，未掩盖。
4. 不编译门禁、不进 verdict、不 consumed、不自封 L3/L5；冻结五件套与判定三值零漂移；终裁权在用户。
