# Safari 轮44 · AxiomOne 架构透镜 × Generative Agents 记忆-反思-规划架构（原则04/03）

> 时间：2026-12-06 02:5x（夜间 Safari 2h 轮44）。透镜：原则 04（持久智能）+ 03（可靠自主闭环）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| GA | Park/O'Brien/Cai/Morris/Liang/Bernstein《Generative Agents: Interactive Simulacra of Human Behavior》(arXiv:2304.03442 v2) | 2023-04-07 提交 / 2023-08-06 修订 | 记忆流+反思+规划架构；25 agent 小镇涌现社会行为 |

> 一手经 arXiv abs 全文核实。评估数字为论文 self-reported，仅作背景。

## 1. Generative Agents 核心命题（逐条）

- **定位**：*"computational software agents that simulate believable human behavior"*——晨起、做早餐、上班；艺术家画画、作家写作；形成观点、互相注意、发起对话；*"remember and reflect on days past as they plan the next day"*。
- **架构**：*"store a complete record of the agent's experiences using natural language, synthesize those memories over time into higher-level reflections, and retrieve them dynamically to plan behavior"*——自然语言存完整经历记录 → 随时间综合成高层反思 → 动态检索以规划行为。
- **三组件消融**：*"observation, planning, and reflection—each contribute critically to the believability"*——观察/规划/反思三组件各自对可信度关键贡献。
- **涌现案例**：仅一个用户指定"某 agent 想办情人节派对"，接下来两天 agent 自主传播邀请、结识新朋友、互相约会被问、协调按时到场。
- **规模**：25 个 agent 的交互 sandbox（受 The Sims 启发）。
- **边界**：评估是"believable"主观可信度 + 消融 + 信息扩散/协调案例，非客观正确率 benchmark。

## 2. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 04 持久智能 | 完整经历记录 + 随时间综合成高层反思 + 动态检索 → 记忆不是静态存取而是持续升华 | 强命中 |
| 03 可靠自主闭环 | observe→plan→reflect→再 observe 的循环；反思反哺规划，构成持续的纠偏行为闭环 | 命中 |

## 3. 本仓对照与 RD 判定

- **"记忆随时间综合成高层反思"≡ 本仓 compounding_archive_view 但从账本重建（关键差异）**：Generative Agents 把经历**压缩成反思**再存取；本仓 `compounding_archive_view` 是**从账本原子重建只读 lineage 视图**、不丢原始证据。→ 张力正是上轮 §4S501 "Agent Memory Bitter Lesson" 的核心：**强模型下写入时压缩（押题）可能丢证据，不如保留原始日志、查询时现提炼**。GA 是"压缩派"先例，本仓纪律偏"保留派"。**两者不可混用，本仓保持保留派**。
- **"retrieve dynamically to plan"≡ 本仓信息气味/检索跳数纪律**：动态检索质量决定规划质量 ≡ §4S501 `information_scent_gate`（高信息气味指针、防过早放弃搜索）——**检索是记忆价值的实现环节，不是存取的附属**。
- **"三组件消融各自关键"≡ 本仓机制增量隔离**：GA 用消融证明 observation/planning/reflection 各自贡献 ≡ 本仓 `mechanism_increment_isolation`/`equal_budget_band`（等预算对照隔离机制净贡献）——**单变量消融是证明组件必要性的标准方法**。
- **"believable ≠ correct"≡ 本仓存在≠有效性**：GA 评估的是"行为可信度"而非"事实正确性"——可信的行为模拟不等于正确决策 ≡ 本仓 KB-META01/KB-RSI07"存在≠有效性、声明不可自证"——**表象可信度不能当验证通过**。
- **诚实边界（不可外推）**：25 agent sandbox 的涌现社会行为是模拟、self-reported 可信度评估；本仓不做社会模拟、不改权威态（token 真值 0）→ **范畴外，不代码化**。
- **新记录缺口**：「记忆-反思-规划闭环」在本仓由 §4S501 三探针 + `compounding_archive_view`/`session_continuity` 以保留派纪律覆盖，GA 属压缩派先例对照，**非真缺项、不新增探针**。
- 范畴外（不代码化）：反思树结构、retrieval 打分公式、情人节派对案例细节、25 agent 数。

## 4. 边界声明（固定六字段）

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。

全程：未装/执行外部代码、未改权威态、账本既有证据仅追加、未解锁 GATED、未注册 _LAZY、未改被评 judge、未自封 L3/L5、未开 WMA、未删仓；token 真值全 0 未外泄；遵用户"Safari 期间不推 GitHub"。终局裁定权在用户。
