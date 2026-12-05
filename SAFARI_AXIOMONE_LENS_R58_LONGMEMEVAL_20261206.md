# Safari 轮58 · AxiomOne 架构透镜 × LongMemEval 长程记忆五能力（原则04/01）

> 时间：2026-12-06（夜间 Safari 2h 轮58）。透镜：原则 04（持久智能）+ 01（探索性智能）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| LME | Wu/Wang/Yu/Zhang/Chang/Yu《LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory》(arXiv:2410.10813 v2, ICLR'25) | 2024-10-14 / 2025-03-04 | 五类长程记忆能力；三阶段框架 index-retrieve-read；30% 准确率下降 |

> 一手经 arXiv abs 核实。数字 self-reported 仅作背景。

## 1. LongMemEval 核心命题（逐条）

- **问题**：chat assistant 集成 memory 组件，但长程记忆能力*"remain underexplored"*。
- **五类核心能力**：*"information extraction, multi-session reasoning, temporal reasoning, knowledge updates, and abstention"*——信息提取、多会话推理、时序推理、知识更新、弃权（知道何时不说）。
- **规模**：500 精心策划问题，嵌入可自由扩展的 user-assistant 聊天历史。
- **招牌发现**：*"commercial chat assistants and long-context LLMs showing a 30% accuracy drop on memorizing information across sustained interactions"*——跨持续交互记忆信息有 30% 准确率下降。
- **三阶段框架**：*"indexing, retrieval, and reading"*——把长程记忆设计拆成索引/检索/阅读三阶段。
- **优化**：session decomposition（value granularity）、fact-augmented key expansion（索引）、time-aware query expansion（缩小搜索范围）——显著提升 recall 与 QA。
- **边界**：ICLR'25；五能力/500 问题；优化是自述。

## 2. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 04 持久智能 | 长程记忆五能力直接定义"持久智能"的可测维度；30% 下降暴露当前系统短板 | 强命中 |
| 01 探索性智能 | knowledge updates + abstention = 不被既有知识困住、知道边界 | 命中 |

## 3. 本仓对照与 RD 判定

- **"三阶段 index-retrieve-read"≡ 本轮 Dex MCPFS + §4S501 记忆三探针**：LongMemEval 的三阶段 ≡ 本轮 Dex discovery/catalog/snapshot + §4S501 `information_scent_gate`（检索）+ `cache_invalidation_link`（知识更新/失效）+ 本仓 append-only（index）——**长程记忆的可观测分解与本仓探针族结构同构**。
- **"knowledge updates + abstention"≡ 本仓"知识更新失效联动 + 不自封/知道边界"**：知识更新 ≡ §4S501 `cache_invalidation_link`（矛盾事件失效）；abstention ≡ 本仓"不自封 L5、生产级复审未重跑不宣布放行、ABSTAIN/NEEDS_HUMAN_JUDGMENT"（`boundary_attestation` R3）——**"知道何时不说"是本仓核心纪律**。
- **"30% accuracy drop"≡ 本仓"长程可靠性是架构问题"**：呼应 R52 AgentBench（长程推理障碍）、R53 WebArena（长程任务）、本轮 Dex（长等待持久执行）——四源共同指向**长程能力是当前 agent 系统瓶颈**。
- **"time-aware query expansion"≡ 本仓时序锚**：时序推理/时间感知查询 ≡ 本仓 §4gi 外部时间锚、append-only 时间戳——**时间是记忆可靠性的关键维度**。
- **诚实边界（不可外推）**：30% 下降/500 问题是 2024-2025 特定 benchmark self-reported；本仓不做 chat memory 产品、不改权威态（token 真值 0）→ **范畴外，不代码化**。
- **新记录缺口**：「长程记忆五能力 + 三阶段」由 §4S501 三探针 + `session_continuity`/`compounding_archive_view` + R14/R15 覆盖，LongMemEval 属评测先例，**非真缺项、不新增探针**。
- 范畴外（不代码化）：30%/500 数字、五能力英文术语、三优化算法细节。

## 4. 边界声明（固定六字段）

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。

全程：未装/执行外部代码、未改权威态、账本既有证据仅追加、未解锁 GATED、未注册 _LAZY、未改被评 judge、未自封 L3/L5、未开 WMA、未删仓；token 真值全 0 未外泄；遵用户"Safari 期间不推 GitHub"。终局裁定权在用户。
