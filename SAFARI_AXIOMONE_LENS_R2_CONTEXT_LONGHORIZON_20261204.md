# Safari 轮2 · AxiomOne 架构透镜 × 上下文工程 / 多智能体长程自治

> 时间：2026-12-04 00:3x（夜间 Safari 4h 轮2）。透镜：AxiomOne 原则 03（可靠闭环）/ 04（持久智能）/ 08（复杂问题协同）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| A | Anthropic《Effective context engineering for AI agents》 | 2025-09-29 | context rot、attention budget、compaction、结构化笔记、sub-agent 隔离 |
| B | Anthropic《How we built our multi-agent research system》 | 2025-06-13 | orchestrator-worker、90.2% 提升、token 经济学、end-state 评估、resume/checkpoint |

## 1. A 核心命题（逐条）

- **Context engineering vs prompt engineering**：从「找对词句」进化到「什么上下文配置最可能产出期望行为」。Context = LLM 采样时纳入的 token 集合；engineering = 在 LLM 固有约束下优化这些 token 的效用。
- **Context rot（关键一手概念）**：随 context window token 数增加，模型从上下文中准确召回信息的能力下降——**所有模型都有，只是程度不同**。Context 必须当作**有限资源、边际收益递减**；LLM 有「attention budget」，每个新 token 都消耗预算。
- **好上下文 = 最小的高信号 token 集**（smallest possible set of high-signal tokens）最大化期望结果概率。目标不是塞满而是精选。
- **AGENTS.md / 指令**：few-shot 仍强烈推荐，但**不要塞一长串 edge case 试图描述每条规则**；应精选多样、典型（canonical）示例——「示例是值千言的图」。
- **检索与 agentic search**：让 agent 自主导航检索 → **progressive disclosure**（渐进式披露）：每次交互产生的信息指导下一次决策（文件大小→复杂度、命名→用途、时间戳→相关性），层层组装理解，只把必要内容留在 working memory，靠笔记策略持久化。混合策略：部分预取（快）+ 自主探索（Claude Code 用 CLAUDE.md 预置 + glob/grep just-in-time 检索，绕过陈旧索引）。**「do the simplest thing that works」**。
- **长程任务三技术**（明确点名）：compaction / structured note-taking / multi-agent。
  - **Compaction**：接近窗口上限时总结内容、用摘要重开新窗口。高保真提炼，保留架构决策/未解 bug/实现细节，丢弃冗余工具输出。Claude Code 保留 5 个最近访问文件。艺术在「留什么丢什么」：过度压缩会丢后来才显重要的微妙关键上下文；调 prompt 时**先最大化 recall 再迭代提升 precision**。最轻量的 compaction = 清除陈旧工具调用与结果。
  - **Structured note-taking**：agent 维护自己的笔记（ Claude 玩 Pokémon 用「记笔记」跨 context reset 续接多小时训练/探索），reset 后读自己的笔记继续，跨摘要连贯性支撑单独窗口无法做到的长程策略。
  - **Sub-agent 隔离**：专门 sub-agent 用干净窗口处理聚焦任务；每个可能消耗上万 token，但只回传 1,000–2,000 token 精炼摘要。主 agent 高级计划 + 综合，细节搜索上下文隔离在 sub-agent 内。

## 2. B 核心命题（逐条）

- **为何多 agent**：搜索本质是压缩；subagent 并行 + 各自窗口 → 独立轨迹降低 path dependency。内部 eval：Opus 4 主 + Sonnet 4 sub 比单 Opus 4 高 **90.2%**。BrowseComp 分析中三因素解释 95% 方差：**token 用量单独解释 80%**，工具调用数与模型选择为另两因素。多 agent 本质是「花足够 token 解题」， distributing across windows 扩容并行推理。
- **代价（诚实边界）**：agent 约用 4× chat token，多 agent 约 15×。需任务价值足以支付。要求共享同一 context 或多依赖的任务不适合；编码任务并行度低于研究，agent 尚不擅长实时协调委派。适合：重并行、信息超单窗口、多复杂工具。
- **架构**：orchestrator-worker。lead 分析→策略→并行 spawn subagents。LeadResearcher 把计划存 Memory 持久化（超 200,000 token 会截断，计划必须留）→ subagents 独立搜索 + interleaved thinking 评估结果 → 回传 → lead 综合，决定追加研究或细化 → 出循环交 CitationAgent 逐条定位引用 → 返回带引用结果。**引用定位独立成 agent = 外部验证的架构化**。
- **Prompt 工程教训（早期失败）**：简单查询 spawn 50 个 subagent、无休止搜不存在来源、互相用更新干扰。修正：① 教 orchestrator 委派（每个 subagent 要 objective+output format+工具来源指南+清晰边界，否则重复/遗漏/同搜）；② **按查询复杂度缩放投入**（简单事实 1 agent/3-10 调用；直接比较 2-4 sub/10-15；复杂研究 >10 sub）——直接对应 AxiomOne 原则02「分层自治」；③ 工具设计与选择关键（agent-tool interface 类比 HCI，坏描述把 agent 带偏）；④ 引导思考（extended thinking 作可控 scratchpad，subagent 工具结果后 interleaved thinking 评估质量/找缺口/优化下个查询）；⑤ 并行工具调用使复杂查询提速达 90%。
- **评估**：多 agent 无「正确步骤」，需灵活评估「结果对 + 过程合理」。LLM-as-judge 用 rubric（factual accuracy/citation accuracy/completeness/source quality/tool efficiency），单次调用输出 0.0-1.0 + pass/fail 最一致、最贴人类判断。人工评估捕获自动化漏项（早期 agent 偏爱 SEO 内容农场而忽略学术 PDF/个人博客 → 加 source quality 启发式）。**涌现行为**：lead 小改动会不可预测改变 subagent 行为，需理解交互模式而非单 agent 行为。
- **生产可靠性**：agent 有状态、错误复合；不能从头重启（贵且用户挫败）→ 建**从出错点恢复**的系统；让 agent 知道工具在失败并自适应；AI 适应性 + 确定性保障（retry logic、regular checkpoints）结合。同步执行瓶颈（lead 不能实时引导 subagent），异步增加协调/状态/错误传播挑战。
- **附录（一手精华）**：
  - **End-state 评估**：对跨轮改状态的 agent，不判「是否走指定步骤」而判**是否达到正确终态**；复杂流程拆成离散 checkpoint 判特定状态变更，不验证每中间步。
  - **长程对话管理**：数百轮对话 → 把已完成阶段总结 + 关键信息存外部记忆再进新任务；近上限时 spawn 干净上下文新 subagent 靠 carefully handoffs 保持连续；从记忆取回研究计划而非丢失。分布式防溢出保连贯。
  - **Subagent 输出到文件系统减少「传话游戏」**：subagent 把工作存外部系统、只传轻量引用回 coordinator，防多阶段信息丢失、降 token 开销。**artifact 系统** 对代码/报告/可视化等结构化输出尤佳。

## 3. AxiomOne 透镜对照

| 原则 | Anthropic 材料对应 | 判断 |
|---|---|---|
| 03 可靠闭环 | 每步 ground truth、interleaved thinking 评估工具结果、resume-from-error、retry/checkpoint、end-state 评估、CitationAgent 独立核验 | **强命中**：A/B 提供「验证—偏差检测—路径纠正」在长程/多 agent 场景的完整工程化，含错误复合的诚实代价 |
| 04 持久智能 | compaction、结构化笔记、外部记忆、跨 reset 读笔记续接、subagent 干净上下文 handoff | **强命中且补空白**：本仓 MSI/MNE 覆盖快照完整性与容量 scaling，A 的「错误经验识别/过时纠正/无关剔除」仍需负向记忆治理（A 的 compaction 先 recall 后 precision 提供方法） |
| 08 复杂问题协同 | orchestrator-worker、90.2%、token 经济学、按复杂度缩放、并行提速 90%、来源质量启发式 | **强命中**：直接对应「跨模型多工具协同 + 复杂任务独立验证」，且给出经济边界（15× token） |
| 07 目标约束 | 计划存 Memory 防截断丢失、rubric 外部验收、引用定位独立 agent | 同向：目标/计划在上下文之外持久化 + 外部验收 |

## 4. 本仓对照与 RD 判定

- 本仓 `SESSION_HANDOFF.md` append-only + sha/pre_digest 回源，本质就是 A 所说「结构化笔记 + compaction 保留架构决策」的长期实例；`artifact/` 目录 = subagent 输出文件系统的轻量版。
- 本仓已有探针族不覆盖：context rot 的 attention-budget 判据、compaction 的「先 recall 后 precision」可证伪检查、end-state vs turn-by-step 评估选择判据。按用户「夜间 Safari 不推 GitHub」指令本轮只沉淀不代码化；后续若用户授权借鉴再走 RD 落地。
- 范畴外（不代码化）：90.2% / 15× / 200,000 token / 1,000–2,000 token 等实测数字、Claude Code 产品细节、Pokémon 例子、MCP/产品名。

## 5. 边界声明

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。未改权威态/未自封等级/未推 GitHub。终局裁定权在用户。
