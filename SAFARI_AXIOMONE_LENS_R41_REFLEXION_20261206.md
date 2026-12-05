# Safari 轮41 · AxiomOne 架构透镜 × Reflexion 语言强化学习与持久经验（原则03/04）

> 时间：2026-12-06 02:2x（夜间 Safari 2h 轮41）。透镜：AxiomOne 原则 03（可靠自主闭环）+ 04（持久智能）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| RX | Shinn/Cassano/Berman/Gopinath/Narasimhan/Yao《Reflexion: Language Agents with Verbal Reinforcement Learning》(arXiv:2303.11366 v4) | 2023-03-20 提交 / 2023-10-10 修订 | 不用更新权重，用语言反馈强化 agent；episodic memory 存反思文本 |

> 一手经 arXiv abs 全文核实（摘要+提交历史+作者+数字）。论文自报数字仅作背景，不背书为本仓判据。

## 1. Reflexion 核心命题（逐条，硬事实 + 精确引文）

- **问题**：传统 RL 要大量训练样本 + 昂贵微调，语言 agent 难以从试错中快速学习。
- **方法**：*"reinforce language agents not by updating weights, but instead through linguistic feedback"*——agent 对任务反馈信号做语言反思，把反思文本存在 episodic memory buffer，诱导后续 trial 更好决策。
- **反馈灵活性**：*"various types (scalar values or free-form language) and sources (external or internally simulated) of feedback signals"*——标量或自由语言、外部或内部模拟信号皆可。
- **三组件**：actor（生成行动/文本）、evaluator（对轨迹打分）、self-reflection（生成语言反思存入记忆）。
- **招牌数字**：HumanEval 编码基准 **91% pass@1**，超过此前 SOTA GPT-4 的 80%。在序列决策（AlfWorld）、编码（MBPP/HumanEval）、语言推理（HotPotQA）多任务上显著超过 baseline agent。
- **消融**：不同反馈信号类型、反馈纳入方式、agent 类型对性能有影响（诚实标注为分析性结论，非普适定律）。
- **边界**：v4 增补实验；属特定任务/GPT-4 时代的 self-reported，非本仓判据。

## 2. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 03 可靠自主闭环 | "reflection on feedback → memory → better subsequent trial" 正是"持续纠正行动与目标偏差"的闭环：失败信号经语言反思转成下一轮改进 | 强命中 |
| 04 持久智能 | episodic memory 存反思文本跨 trial 复用——"每次成功/失败执行成为未来能力基础"（注意：这里连失败也成能力） | 强命中 |

## 3. 本仓对照与 RD 判定（高价值）

- **"不更新权重，只更新记忆/文本"≡ 本仓"只读声明自洽、不改权威口径"**：Reflexion 的突破是"能力增长不必动模型权重"≡ 本仓"探针只读、不进判定、不解锁 GATED、不改冻结锚点"——**能力/证据的增长通过旁路（文本记忆/投影视图）而非改内核**。结构同构，范畴不同（Reflexion 是 agent 学习，本仓是审计纪律），仅作类比支撑。
- **"episodic memory 存反思供后续复用"≡ 本仓 append-only 账本 + compounding_archive_view**：反思文本 = 可回源的失败/成功记录；episodic buffer 跨 trial 保留 ≡ 本仓账本 append-only + 从账本原子重建只读 lineage 视图（§4S249）。**但 Reflexion 是"改进决策"的记忆，本仓是"证据可追溯"的记忆**——用途不同，不混用。
- **"evaluator 独立于 actor 打分"≡ 本仓"验证者独立于生成"**：Reflexion 三组件里 evaluator 与 actor 分离，self-reflection 基于 evaluator 反馈——呼应本仓 evaluator_independence_honesty / "RGI verifier 不执行 solver 代码"。Reflexion 提供"闭环中验证者必须独立"的经典架构先例。
- **"失败信号也进记忆"≡ 本仓"负向注入探针 / 假阴性自纠"**：Reflexion 把失败轨迹的反思存下来改进 ≡ 本仓"每轮反向注入测试证明判据非空转、检查手段自纠留痕"——**失败是资产而非噪声**。
- **诚实边界（不可外推）**：91% pass@1 是 2023 GPT-4 时代特定编码基准 self-reported，非本仓任何判据；本仓不调 LLM、不改权威态（token 真值 0）→ **范畴外，不代码化**，仅沉淀知识。
- **新记录缺口（不代码化）**：「跨 trial 持久反思记忆」在本仓由 `session_continuity`/`compounding_archive_view`/`cache_invalidation_link` 以不同用途覆盖，Reflexion 属架构先例类比，**非真缺项、不新增探针**。
- 范畴外（不代码化）：pass@1 数字、AlfWorld/HotPotQA/MBPP 任务名、GPT-4 模型代号、三组件的具体 prompt 实现。

## 4. 边界声明（固定六字段）

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。

全程：未装/执行外部代码、未改权威态、账本既有证据仅追加、未解锁 GATED、未注册 _LAZY、未改被评 judge、未自封 L3/L5、未开 WMA、未删仓；token 真值全 0 未外泄；遵用户"Safari 期间不推 GitHub"。终局裁定权在用户。
