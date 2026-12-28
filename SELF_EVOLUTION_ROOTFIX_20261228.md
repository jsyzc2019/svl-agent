# §4S835-rootfix 自进化运行自检问题根治报告（2026-12-28）

> 分析前锁：`audit_self_evolution_rootfix_20261228/prereg.json`（SHA256 `69a7d40e2c7c…`，锁定时点在所有机制修正之前）。全程未碰冻结五件套、判定三值 `GAP_INCONCLUSIVE / l3=false / absolute=false`、六字段、推送双闸门与凭据边界；终裁权在用户。

## 1. 自检发现与根因重定性

| 编号 | 自检初判 | 一手取证后的真实根因 | 可否本仓根治 |
|---|---|---|---|
| RC-1 | （自检未列出，深挖时发现） | **凭据越权漏洞**：`tools/heartbeat_self_heal.py` 的 `find_token()` / `find_token_candidates()` 枚举 `/root/uploads/*github*.txt` + env + `gh auth token` + `git credential fill`，任一候选均可用于 `remote_head` 与 `dispatch_workflow`；而 `unified_scheduler.py` 每小时到期调用它。其中包含「仅本地内存校验不出域」的全权限 PAT 与「不猜不试」的未登记候选，直接违反 2026-12-28 用户凭据裁定 | **是（最高优先级）** |
| RC-2 | 后台驱动缺位 | 本沙箱无 crontab、无常驻进程（仅覆盖本沙箱进程表与用户 crontab，不覆盖平台侧云端 workflow）；`unified_scheduler --status` 显示三个角色 `due=true / already_done=false`，但到期未执行此前只在独立命令可见，开局一屏看不到 | 可见性**是**；平台侧常驻触发**否**（需用户裁定） |
| RC-3 | 平台心跳链判据失真（初判需更正） | **判据未失真**：`read_stall()` 读 `base_beat_log.jsonl`（末条 2026-11-30T16:08:58Z，停摆 665.87h）正确反映云端 `circadian_beat.yml` 链已停摆；`heartbeat_evolution_log.jsonl` 是另一条夜间自进化动作链（12-27 仍活跃），不能拿它冒充心跳链已恢复。真问题是自愈执行链在凭据边界下未授权 dispatch | 判据保持不动；dispatch 授权**需用户裁定** |
| RC-4 | 看板 7 项 `NO_LIVE_INPUT` | 真实输入缺失，非判据 bug：M2/M3/M4/M5/M8 无结构化作业源；M9 并行门无真实并行云会话；M10 缺 `M10_MAINTENANCE_RESULT` 维护合同结果。M9 交接包门已由真实推送回执派生 `READY` | **不可靠改规则根治**（放宽即伪造），保持 fail-closed |
| RC-5 | 全量回归滞后 | 最近全量 pytest 证据停在 §4S834 的 13300 collected，现场 13310（后又新增 6 例至 13316） | **是** |

## 2. 机制修正与验证

### RC-1 · 凭据越权根治（`tools/heartbeat_self_heal.py`）

- 新增 `AUTHORIZED_TOKEN_FILE` / `AUTHORIZED_TOKEN_SHA12 = "b37508a257f5"`，`_authorized_token()` 单次读取并按 SHA12 校验，指纹不符即拒。
- `find_token()` / `find_token_candidates()` 改为 **默认拒绝**：无显式授权返回 `(None, "credential_boundary_default_denied")` / `[]`；仅在 `allow_authorized_probe=True` 时返回已登记小权限 PAT，**彻底删除**通配、环境变量、`gh auth token`、`git credential fill` 多路径枚举。
- `self_heal_once()` 默认 `allow_remote_probe=False, allow_dispatch=False`：**零凭据读取、零远端请求、零自动 dispatch**；超阈值时转 `ALERT_ONLY` / `dispatch_not_authorized`，给出 dispatch 指令请主会话裁定，六字段守恒。
- `probe_environment()` 只报目录可达与总文件数，不再筛选凭据文件；`gh auth status` 调用移除。
- 现场复现：`tools/heartbeat_self_heal.py --dry-run --json` → `action=ALERT_ONLY, stage=dispatch_not_authorized, allow_remote_probe=False, allow_dispatch=False, stall=665.87`。
- 覆盖律声明：用 Grep 检索 `/workspace/**/*.py` 的三类枚举字面（`glob("*github*.txt")`、`git credential fill`、`gh auth token`），除新守卫测试与源码说明注释外**零命中**；覆盖 Python 源码，不覆盖 shell 脚本或其它扩展名。

### RC-2 · 到期未执行可见性（`tools/unified_scheduler.py`、`tools/status.py`）

- `status_view()` 新增 `overdue_not_executed` 与 `last_state_ts` 显式字段，列出 `due=true` 且本周期未执行的角色。
- `status.py --quick` 的 `detail` 新增只读 `scheduler_overdue`，verbose 一屏打印；**不并入 `all_ok`、不伪造执行、不建定时任务**。
- 现场复现：`roles=watchdog,self_heal,consolidation last_state_ts=2026-12-27T04:53:32Z`。

### RC-4 · 反馈稀疏边界

- 看板维持 `PASS=5 / GAP=0 / NO_LIVE_INPUT=7`，事件 9 条、`integrity=True`、`auto_adopt_allowed=False`，无伪造事件、无放宽门判据。
- `M10_SCHEDULED_RUN` 的真实发射点在 `unified_scheduler.run_role()` 已就位；只要真实调度执行即自动落账，但 `M10_MAINTENANCE_RESULT` 需真实维护合同结果，不能凭空生成。

### 守卫新增

`tests/test_heartbeat_self_heal_boundary_20261228.py`（6 例）：默认拒绝、授权指纹白名单与全权限/未登记拒绝、默认不联网不 dispatch、AST 代码行无多路径枚举、调度到期可见性、quick 只读暴露。

## 3. 验收

- 相关守卫 50 例全绿；`status --quick` **QUICK GREEN**，看板 `PASS=5 / GAP=0 / NO_LIVE_INPUT=7`，冻结五件套与判定三值六字段零漂移。
- **最终全量 pytest：13314 passed + 2 skipped + 0 failed（13316 collected，13 subtests passed，8m42s）**，回执 `/tmp/rootfix_final_full_pytest.txt`。

### 3.1 全量回归暴露的 12 例漂移及其处理（不放宽判据）

| 类别 | 例数 | 根因 | 处理 |
|---|---|---|---|
| audit 目录精确计数 168→169 / Tier-2 147→148 | 10 | 新增 `audit_self_evolution_rootfix_20261228/` 独立审计目录 | 按 §4S834 既有机制走 `evolution_cycle.build_plan` → `sync(dry_run=False)` 完成 168→169 精确同步（RDB-33 / E1-34、E1 验收通过、治理收口）；同步 6 个测试文件的精确断言，历史断言逐字保留；`CURRENT_PLAN` 按 §4S832 惯例轮换至本轮计划（两处测试），旧计划原位不动；补齐 `sync_plan.json.sha256` 旁车使 `_attest_scan` 零缺失 |
| 陈旧信号 13/13 STALE | 1 | 纯日历推进：11-28 两批心跳与 inbox 两批 age 30.268–30.331 跨过 30 天阈值 | 分析前锁 `prereg_staleness_calendar_advance_20261228.json`（SHA256 `cfa466c90a9f…`），精确同步 STALE 集合 13 条与 `stale_rate=1.0`，阈值/公式/台账均未改；13/13 STALE 与 `base_beat_log` 停摆 665h 同源，如实表达心跳链欠缺 |
| README 现场测试数竞态 | 1 | 全量运行期间 README 由 13310 刷新至 13316，`test_p22` 先于刷新执行 | 先运行 `build_readme_stats.py --write` 同步 4 份文档再跑全量，测试判据未改 |

上述 12 例全部按「锚点 miss 改工具/分级，不放水、不改规则、如实记录」处理，最终全量 0 failed。

## 4. 仍受边界约束、未自行处置的部分

1. **云端 dispatch 与常驻触发**：自愈链要真正唤醒云端 `circadian_beat.yml` 需用户裁定是否授权小权限 PAT 用于 workflow dispatch；且已知该 PAT scope 为 `repo, write:packages`（缺 `workflow`），实际 dispatch 大概率 403，需另行裁定凭证范围或平台侧操作。本轮不擅自请求、不换凭证。
2. **看板 7 项 `NO_LIVE_INPUT`**：属真实输入缺失，只能由对应真实作业经 collector 落结构化事件，不能靠改判据「根治」。
3. **平台侧旧定时任务停用/改指向**：无平台 API 授权，维持 `PLATFORM_TASKS_RETIREMENT_20261227.md` 记录的原边界。
