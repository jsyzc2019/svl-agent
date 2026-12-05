# Dex 轻量持久执行 — 一手精研与借鉴（2026-12-06）

> 任务：用户『请精研并借鉴: https://github.com/superdurable/dex ; 此条任务执行完毕后请 Safari 二小时』。
> 本文为一手精读 + 严格去重 + 三只读探针落点 + 诚实边界。**只借结构纪律，不采信、不映射任何数字到判定。**
> 终局裁定权在用户。

## 一、溯源链（一手/二手严格区分）

| 层级 | 来源 | 日期 | 性质 |
|---|---|---|---|
| 用户指定 | GitHub `superdurable/dex` 仓库 README | 首次公开 2026-12-01，3498 commits | **一手，README 全文 355 行逐段精读** |
| 仓库一手文档 | `docs.superdurable.io/evaluate-dex/dex-vs-temporal` | — | **一手，官方对比全文精读**（saved Step results / terms map / history limit / time travel） |
| 参考系 | Temporal 官方文档链接（Event History / Continue-As-New / sticky / limits） | — | 由 dex 对比页引用，未逐条追，仅采信 dex 页面的转述 |
| 未采信 | self-reported benchmark 数字、模型/性能代号 | — | 按 KB-RSI07 折价，不进判定 |

仓库自述：**"mcpfs 式 developer demo"**——实际 Dex README 明确其定位是轻量持久执行平台（非 demo 措辞），但 Apache/Sustainable Use License 1.0 双信息需区分：README 底部写 **"Dex is source-available under the Sustainable Use License 1.0"**，仓库 license 徽章显示 Sustainable Use License 1.0（非 OSI 标准许可）。**只借机制灵感，不复制任何代码。**

## 二、核心论点（一句话）

**Dex = 无重放（No Replay）+ 零依赖（Zero Dependencies）的持久执行**：把普通代码写成 Flow of Steps/RPCs，崩溃、部署、长等待中持续运行；每个 Step 的结果落盘，从下一步继续，而非从头重放代码。

它是 IndeedEng iWF 的 fork，作者 Quanzheng Long 是 Temporal/Cadence/LangGraph 核心贡献者。

## 三、机制解剖（逐字锚点）

### 3.1 无重放恢复（No Replay）

> "Temporal replays workflow code against an Event History kept in a database, while Dex saves each Step's result and runs as one binary on object storage."
>
> "Dex saves each finished Step's result, its Attribute writes, and the decision together. A Worker continues from that saved state with the next Step."
>
> "Without replay: no non-determinism errors / needs no continueAsNew / needs no sticky cache in Worker memory."
>
> "Work that was in progress may be retried under its retry policy, so each Step must be idempotent."

对比 Temporal：Workflow 是单个函数，server 记录 Event History（"a complete and durable log of everything that has happened"），worker 不在缓存里就从开头重跑函数，把记录的 Activity 结果返回而不真跑 Activity；代码产生的 command 与 history 不匹配即 nondeterminism error；时钟/随机/IO 必须走 Temporal API 或进 Activity。**Dex 的控制流是数据**（`GoTo`/`GoToMany`/`GracefulComplete`/`DeadEnd`），随每步一起保存。

### 3.2 零依赖架构

> "Dex needs only object storage, such as S3. No database, message queue, or coordination service: just one binary."

Rust 引擎 + RocksDB 本地缓存：每次写先以批量 **command log** 进对象存储，再进 RocksDB；快照后台上传，崩溃后加载最新快照重放日志；standby 11 秒内接管；run history 卸载到对象存储不占本地磁盘、可无限增长。

### 3.3 持久任务与 durable timer

> "Workers poll tasks from their task queue. If no Worker polls, tasks stay persisted until a Worker does."
>
> "Timers are durable. A run that waits on a Timer or a message holds no Worker."
>
> "The start request ID lets Dex recognize a retried start request."
>
> "A run has a business ID. At most one run with that ID is open at a time."
>
> "A unit of work can run more than once. Code that calls another system passes an idempotency key."

默认重试退避与 Temporal 相同（1 秒起翻倍到 100 秒、无次数上限），Dex 额外默认 4 小时后停重试某 Step。

### 3.4 时间旅行（Time Travel）

> "Temporal Reset terminates the current run and starts a new run with a new Run ID. Time Travel moves the same run back to an earlier point. The Run ID stays the same, and the run gets a new run attempt."
>
> "Cancel running Steps: Dex discards anything a canceled attempt returns later."

### 3.5 数字（如实转述，不采信）

- 16 vCPU 67.3k read Actions/s、10.1k Step Actions/s、p90 1.0ms @35k/s；22MB 二进制、12MB 内存启动。
- Worker 512MB 容器：Dex 峰值 85.5MiB 答完 3000 消息 vs Temporal OOM-killed、715 消息无应答。
- SYNC Step 2 vCPU 1772/s、16 vCPU 8403/s；history 无限制 vs Temporal 51200 events / 50MB。
- **全部 self-reported，仅作背景，不进入任何判定。**

## 四、严格去重（诚实划界）

| 候选机制 | 全仓 grep 命中 | 去重判定 |
|---|---|---|
| ① 无重放恢复 | `session_continuity`（Anthropic always-on inbox event 重拾+会话续跑）、`brain_hands_decoupling.no_replay_interface`（harness 无状态接口）、`idempotency_unlock_view`（nonce 拒绝重放）、`overview_delivery_integrity`（cursor 精确重放幂等）、`aei_verification`（验证 replay） | **均非**"保存每步结果+Attribute+decision 从下一步继续、不重跑代码、不需确定性"。真缺项。 |
| ② 持久任务等待 | `session_continuity` 的 `source_of_truth`/`single_consumer`/`nonblocking_defer` 是 inbox event 幂等重拾（对象=agent 会话）；Dex 对象=workflow task queue 无 worker 持久化 + start ID 去重 + 单 run ID 并发上限 | **对象不同**，重叠仅在"幂等/去重"抽象层；文档写清。真缺项。 |
| ③ 时间旅行重跑 | `memory_provenance_honesty` 的 checkpoint/earlier version 是记忆版本可逆；`online_repair_honesty` 的 no_rerun 是服务修复诚实；Temporal Reset vs Dex 同 Run ID 新 attempt | 零直接命中。真缺项。 |

已覆盖不重建：`session_continuity`、`brain_hands_decoupling`、`idempotency_unlock_view`、`overview_delivery_integrity`、`aei_verification`、`memory_provenance_honesty`、`online_repair_honesty`。

## 五、三只读探针落点

| 探针 | 判据 | selfcheck | live |
|---|---|---|---|
| `no_replay_recovery.py`（NRR） | 保存 Step 结果+Attribute 写入 / 从下一步继续非从头重放 / 无 continueAsNew 且 history 无界 / 无 sticky 缓存依赖 / 每步幂等 | 24/24 | GREEN |
| `durable_task_persistence.py`（DTP） | 无 worker 时任务持久化 / durable timer 不占 worker / start request ID 去重 / 每工作单元幂等且带幂等键 / 单业务 ID 至多一个 open run | 25/25 | GREEN |
| `time_travel_rerun.py`（TTR） | 同一 Run ID 回退早期点 / 开新 run attempt 而非终止重建 / 取消 attempt 的迟到结果丢弃 / 回退点可追溯 | 21/21 | GREEN |

三探针均：受控枚举 mode + 真 bool、字面串/整数伪装 → `INVALID_INPUT`、中文锚点集中 `_A`、短路返回、`flag` 不自封 GREEN、六字段边界固定、**不注册 `_LAZY`**、不定义 `live_regression`（用 `live_shots`）。

## 六、可迁移借鉴（结构纪律，非数字）

1. **恢复依据应是保存的结果，而非重跑代码**：把控制流当数据保存（`GoTo`/决策），恢复点锚定在"下一步"，从根上消除 nondeterminism。对本仓的启发=审计链/投影视图应从冻结单一源重建（本仓 `compounding_archive_view` 已是此形态），而非依赖"重跑当初过程"。
2. **幂等是持久执行的地基**：任何可能重跑的单元（Step/工作单元/外部调用）必须幂等且带幂等键；取消后的迟到结果必须丢弃，不能污染后续状态。
3. **无消费者时任务不丢**：task queue 在无 worker 时持久化、timer 不占 worker、start request ID 去重、单业务 ID 单 open run——四者共同构成"不会被并发/重试撕裂"的声明。
4. **时间旅行≠终止重建**：同一 Run ID 回退开新 attempt，保留可追溯回退点与迟到结果隔离，避免"重置=丢历史"。

## 七、诚实边界

- 只借结构纪律；**不映射任何 self-reported 数字**（67.3k/10.1k/85.5MiB/1772/8403/11s/4h 等）到判定；benchmark 是厂商自测、特定硬件/workload，按 KB-RSI07 折价。
- 本仓不做 durable execution 产品探针，只判声明自洽，不承诺真有 workflow/task queue/object storage 在跑（**存在 ≠ 有效性**，KB-RSI07 / KB-META01）；工程系统类比不证成 AI 设计（KB-STRUCT05）。
- 未装/执行仓库任何代码（仅 WebFetch 抓 README/文档文本）；未改权威口径/门禁/判定；四冻结锚点全等（`2cd9fdbe`/`46a99d2c`/`fadd8e7b`/`38de9b64`）；盲区 98/98/98、自检 100/6/0、`_LAZY` 279；token 敏感 0。
- 生产级复审未重跑，不宣布生产放行；终局裁定权在用户。

## 八、固定六字段边界声明

```
verdict_unchanged=True, consumed=False, is_gate_verdict=False,
ambient_still_zero=True, enters_verdict=False, never_self_declare_L5=True
```
