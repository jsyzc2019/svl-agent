# §4S820 三条定时任务系统性整合为一条：统一调度器

> 用户指令（2026-12-27 10:00 GMT+8）：平台上已有与本仓密切关联的两条定时任务（**心跳看门狗**每 3 小时、**夜间巩固轨道**每天 03:00），与本轮新增的调度守护三者关系如何？要求**系统性整合为一项任务，不要搞太多太滥**。
> 交付：`tools/unified_scheduler.py`（统一入口 + 角色注册表 + 幂等台账 + 串行互斥）

## 一、勘察结论：三者的真实关系（含此前未发现的重叠）

| 轨道 | 触发 | 仓内入口 | 副作用 | 与新守护的关系 |
|---|---|---|---|---|
| 心跳看门狗 | 每 3 小时 | 读状态巡检类入口 | 只读探测 | **不重叠**（巡检 vs 动作） |
| 夜间自进化 | 夜间 22:00–06:00，每夜配额 2 | `tools/heartbeat_evolution.py --run` | 真实动作（SAFARI + CRITERION_IMPROVE），写 `heartbeat_evolution_log.jsonl` | **与新守护完全重复**（同一入口、同一配额键） |
| 夜间巩固轨道 | 每天 03:00 | `tools/nightly_consolidation.py --persist` | 离线判据体检 + append `consolidation_log.jsonl` + 缺口诚实补记 | **不重叠**（固化 vs 动作），但落在夜窗内 |

**此前未发现的关键重叠**：云端 `circadian_beat.yml`（GitHub Actions，每小时 4 次 UTC 07/22/37/52 = 北京 XX:07/22/37/52）**早已在跑 `tools/heartbeat_evolution.py --run`**。因此 §4S816–§4S818 新增的"调度守护"在云端是**第四条重复链路**；而平台的看门狗(3h)与巩固(03:00)两条任务在仓内没有对应注册表 —— 三者各写各的、各判各的窗口，正是"定时任务泛滥"的典型形态。

## 二、整合后的形态：一个入口、一份注册表、一条幂等台账、一次串行

```
tools/unified_scheduler.py --once        ← 唯一的定时唤醒入口（cron 每 10 分钟 / 或平台任务）
   ├─ watchdog         每 3 小时      → tools/status.py --quick           （只读，不写盘）
   ├─ self_evolution  夜 22:00-06:00 → tools/heartbeat_evolution.py --run（窗口/配额由其自身判定）
   └─ consolidation   每天 03:00     → tools/nightly_consolidation.py --persist（append 台账）
```
- **幂等**：键 = `(角色, 周期键)`；看门狗 = 3 小时桶、自进化 = 夜归属日、巩固 = 日期。同一周期只执行一次 → 重复唤醒不会重复消耗配额、不会重复落账。
- **互斥**：一次调用内按 `watchdog → self_evolution → consolidation` **串行**执行，不并发（消除 03:00 巩固与夜窗内动作的并发写盘/抢资源）。
- **单一事实源**：角色注册表集中在 `unified_scheduler.py` 一处；统一状态台账 `life_kernel/data/unified_scheduler_log.jsonl`（与 LEDGER_RE 同源排除，不进 manifest/推送），每行带六字段。
- **不越界**：调度器只做编排，**不改**任何角色的语义（窗口/配额/allowlist/动作枚举/判据/冻结面/三值六字段一律不动；守卫断言脚本内无相关赋值）。
- **兼容层**：`tools/self_evolution_scheduler.py` 保留为薄 shim（转交统一调度器的 `self_evolution` 角色），既有引用与调用方式继续可用。
- **安装器**：`tools/install_heartbeat_timer.sh` 现在**只装一条** cron 条目（指向统一入口），systemd 片段同步指向统一入口。

## 三、平台侧迁移清单（我改不了平台配置，需你在云电胞上操作一次）

| 平台现有任务 | 建议动作 |
|---|---|
| 心跳看门狗（每 3 小时） | **停用**，由统一入口的 `watchdog` 角色承担（3 小时桶到期才真跑，其余唤醒为幂等 no-op） |
| 夜间巩固轨道（每天 03:00） | **停用**，由统一入口的 `consolidation` 角色承担（03:00 后首次唤醒时真跑一次） |
| 云端 `circadian_beat.yml` | **保留不动**。它承载权威态七件套自检 + 心跳写回 + §4S563 平台降频教训，不属于可合并的那两条；其夜间实质步骤已改走 `unified_scheduler.py --role self_evolution`（幂等键与配额键双重去重，不会双花） |

若平台侧只能留**一条**任务：留 `circadian_beat.yml`（它频率更高、覆盖更全），把平台两条旧的停用后改由统一入口在本机承担。

## 四、首次真实执行结果（整合即验证）

一次 `unified_scheduler.py --once` 的真实结果：
- `watchdog` → **FAILED rc=1「QUICK RED」**：如实报出当时 manifest 因本轮改动失配 —— **看门狗当场发挥了价值**（没有它，这次失配会静默到下一次发版）；重建 manifest 后复跑转 **QUICK GREEN**。
- `self_evolution` → `SKIPPED / OUTSIDE_NIGHT_WINDOW`（窗口外正确不动作、不占配额）。
- `consolidation` → `OK`：真跑一次巩固轨道（`cover_date=2026-12-27 replay=LIVE`），台账增至 11 行。

## 五、诚实边界

1. **平台侧两条旧任务的停用/改指向我做不到**（不在仓内、也无平台 API 授权），必须由你在云电胞上操作一次；仓内已备好统一入口与迁移清单。
2. 云端 `circadian_beat.yml` 的改动仅一行命令（改为统一入口），语义等价且幂等，但**它会在下次触发时立即生效**（云端跑共享仓库）—— 已用本地 `--dry-run` 与 `--role self_evolution` 验证等价与幂等后才落。
3. 统一调度器不新增窗口/配额/动作枚举，不改判据，不编译门禁，不进 verdict；六字段守恒、冻结五件套与判定三值零漂移；终裁权在用户。

## 六、整合触发暴露的三处既有约束（已依法修正，未放宽判据）

整合后首次真跑巩固轨道，立刻暴露三处**既有**约束问题；均按本仓惯例做**真值同步 / 语义修正**处理，并在注释与真值登记中留痕：

| 约束 | 暴露方式 | 修正 |
|---|---|---|
| 云端 workflow 字节锁（§4S109→§4S809 一路真值同步，锁 `b36ecde3`） | 夜间步骤改走统一入口 → SHA 失配 | 真值同步到新 SHA `3ed85784`，注释追加 §4S820 行（cron 仍 4 错峰、判据不放宽） |
| 核心术语真空律（`sleep_consolidation_gate`：既有语料不得出现"夜间巩固"等术语，防判据自证） | 新增统一调度器引用了该术语 | 按既有**豁免机制**（skip 清单 + 逐条理由）纳入 `unified_scheduler` / `self_evolution_scheduler`：二者是既有轨道的**整合对象**，非判据自证用语 |
| 强制成员门禁把运行期台账 `consolidation_log.jsonl` 当"前锁源"锁字节 | 首次真实巩固即 append 一行 → 字节必变 → 门禁必红 | 判定为**伪冻结缺陷**（append-only 台账字节必然随每晚真实运行增长）：该源降级为 `runtime_artifact`，改为"存在 + 行 schema 合法（ts/probe 恒在，cover_date 为后加字段）+ 行数单调"校验；其余三源**仍逐字节等式**，判据未放宽 |

三处修正均由本轮真实执行触发，非预防性改动；每处的原值、现值与理由均已落盘（`current_source_sha.json` 的 evolved 机制 + 测试注释 + 本报告）。
