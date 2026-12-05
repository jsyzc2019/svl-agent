# 《关于 Agent 记忆的苦涩的教训》一手精研与借鉴报告（2026-12-05）

## 0. 任务与裁定

用户给链接 `zhuanlan.zhihu.com/p/2112247590549038911`「请阅读」→ 完成阅读汇报 → 用户裁定「选 B，推送 github」。本轮按既有纪律：一手溯源 → 严格去重 → prereg 先锁后改 → 代码化只读探针 → 反向注入测试 → 深读文档 → 固定顺序收尾 → 推送。

## 1. 一手溯源链（严格区分一手/二手）

| 层级 | 来源 | 日期 | 性质 |
|---|---|---|---|
| 用户给的链接 | 知乎专栏《关于 Agent 记忆的苦涩的教训》 | 2026-12-04 18:13 北京 | **二手转述+解读**（全文 56 行） |
| 其依据的一手 | Hatchery 博客 Arjun Kumar《The bitter lesson for agent memory》 | 2026-12-02 | **一手（实验原文）**，WebFetch 全文 279 行逐段精读 |
| 一手引用的官方 | Anthropic《The components of agent memory》(Lance Martin 等) | 2026-11-06 | **一手（对照视角）**，WebFetch 全文 182 行逐段精读 |

全文数字均为特定 benchmark + 特定模型（GPT-6.x / Opus 5.5 等代号）下的值，按 KB-META01 / KB-RSI07 **一律不采信、不映射判定**，只借结构纪律。

## 2. 核心论点与逐字锚点

### 2.1 Bitter Lesson 套用到记忆

> "Allowing an agent to run SQL queries and FTS5 search over its own event log beats or matches specialised memory systems in all major memory benchmarks and scales with model intelligence."
> "We argue that memory systems lose valuable task-relevant information during compression. In contrast, agentic search over an event log **defers compression until query time**."
> "We propose a design for a memory system that's built as a **hierarchy of derived views over an immutable event log**."

写入时压缩 = 盲猜未来查询（"押题"），丢掉看似不重要、后续恰好用得上的细节；查询时压缩 = 无损保留 Event Log，问题到来后写 SQL/FTS5 现找现提炼。

### 2.2 三级派生视图（L0/L1/L2）

> "**L0 (Hot Cache)**: Materialised views, zero hop. Sized by access frequency.
> **L1 (Index)**: High scent pointers into the event log, one hop.
> **L2 (Event Log)**: Lossless source of truth, unlimited capacity."

每下一层多存一跳，类比 CPU cache → RAM → disk。

### 2.3 查询可预测性决定预计算价值

> "offline pre-computation of a memory store helped most **when queries were predictable from context**. When queries are hard to predict, they conclude that test-time compute is preferable."（引 Letta sleep-time compute paper）

- 可预测（用户"搬去里斯本"→时区）：提前提炼收益大；
- 难预测（DB 迁移后突然问价格平均偏差、漏记新列名 `prc_v2`）：押题压缩反而丢证据。Opus 5.5 用 raw log 一次 SQL 命中 `prc_v2`，Sonnet 5.5 靠笔记答错。

### 2.4 Information scent 降低检索跳数

> "Information scent refers to proximal cues that a searcher can use to find information they want. High information scent reduces the cost of information by reducing the number of hops it takes to reach it. Information scent also **prevents the class of problem where an agent gives up search too early**."
> "Without scent, the forager wanders eight hops and gives up (grey); with scent, it arrives in three (blue)."

FTS5 片段 / 查询结果 / 表名 / 情节摘要都是 scent。

### 2.5 缓存矛盾事件失效联动

> "the user's location could be cached **with reference to the events where this information was derived from** and stored within the context window."
> "When a new event contradicts something stored in cache (e.g., user moves to new location), it could be **invalidated and linked to the new event**... invalidating certain information when an event happens (e.g., invalidate after a certain time period)."

### 2.6 Anthropic 官方对照视角（张力）

- "**Dreaming can correct memory**" / "build new memory representations"（wiki）/ "promote notes up the memory hierarchy" / "focus memory on a specific goal"；
- salience 判断：Fable 5 写 9 个文件 vs Sonnet 3.7 写 413 个文件却只拿 1 badge；
- "tell Claude what memory is for, but not *how* to use it"；强制 "record only failures" 反而削弱强模型收益；
- wiki 增长到比原文还大时 "effectively abstracted nothing"（Borges 地图寓言）；
- 结论亦承认 "transcript search as the foundation of Claude's memory"，representation + search 结合有时更优。

**知乎作者调停**：本质就是 sleep-time compute（离线预计算）vs test-time compute（在线检索）的权衡——只有 queries predictable from context 时押题式预计算划算，历史杂乱难预测时把算力留到提问当下。

## 3. 严格去重对照（全仓 grep 实证）

| 候选机制 | 最接近既有 | 判定 |
|---|---|---|
| 压缩时机依查询可预测性 | `adaptive_compute_routing_probe` 判按 prompt 难度分配推理算力；`memory_lifecycle_probe` 判压缩前 judge 筛查；`memory_provenance_honesty` 判抽象记忆溯源 | **真空缺**：均非"写入时压缩 vs 查询时检索的时机二选一依查询可预测性 + 难预测保留无损日志 + 预计算带源引用" |
| information scent / 检索跳数 / 防过早放弃 | 全仓 grep `information scent/信息气味/检索跳数/give up search/scent` 零命中（仅 Workshop 含 shop 噪声） | **真空缺** |
| L0 缓存矛盾事件失效联动 | `memory_provenance_honesty` 的 "or invalidated" 是抽象记忆证据源失效；其余 invalidation 命中是授权失效/跨代证据失效 | **真空缺**：无物化缓存携带源事件引用 + 矛盾触发失效 + 链接新事件的判据 |

已覆盖不重建（见 prereg `dedup_rationale`）：`append_only_integrity`（日志完整性）、`compounding_archive_view`（派生视图重建）、`memory_curation`/`memory_consolidation_governance_honesty`（内容质量/巩固决策可信性）。

## 4. 三探针落点

| 模块 | 文件 | 判据 | selfcheck | live |
|---|---|---|---|---|
| CTG | `svagent/compression_timing_gate.py` | 压缩时机声明 + 查询可预测性匹配 + 预计算源引用 | 17/17 | GREEN |
| ISG | `svagent/information_scent_gate.py` | 高 scent 索引 + 降跳数 + 防过早放弃 + scent 锚定原始日志 | 19/19 | GREEN |
| CIL | `svagent/cache_invalidation_link.py` | 缓存源事件引用 + 矛盾触发失效 + 链接新事件 + 失效模式声明 | 20/20 | GREEN |

纪律：受控枚举 + 真 bool，字面串/整数伪装 → `INVALID_INPUT`；中文锚点集中；短路返回；六字段固定（`verdict_unchanged=True`/`consumed=False`/`is_gate_verdict=False`/`ambient_still_zero=True`/`enters_verdict=False`/`never_self_declare_L5=True`）；flag `*_SCORED` 不自封 GREEN；不注册 `_LAZY`；无 `live_regression`，用 `live_shots`；终局裁定权在用户。

测试 `tests/test_agent_memory_bitter_lesson_20261205.py`：31 项，逐类反向注入 + 守卫 + 六字段 + 不注册 + 盲区/自检 + 四锚点 + prereg 回读 SHA 锁，全过。

## 5. 诚实边界

- 只借结构纪律，**不映射文章任何 benchmark 数字**（85.7% / 94.6% / 0.422→0.768 / +0.227→-0.011 / 模型代号）到判定；
- 本仓不做 memory 产品探针，**只判声明自洽**，不承诺真有不可变日志 / L0-L1-L2 / 缓存在跑（存在≠有效性 KB-RSI07 / KB-META01）；
- 生物记忆类比不证成 AI 设计（KB-STRUCT05 主体错位）；
- 未改权威口径 / 门禁 / 判定；四冻结锚点全等（`2cd9fdbe`/`46a99d2c`/`fadd8e7b`/`38de9b64`）；盲区 98/98/98、自检 100/6/0、`_LAZY=279`；token 敏感 0；
- 生产级复审未重跑，**不宣布生产放行**。

固定六字段：`verdict_unchanged=True` / `consumed=False` / `is_gate_verdict=False` / `ambient_still_zero=True` / `enters_verdict=False` / `never_self_declare_L5=True`。
