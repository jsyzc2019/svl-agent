# Safari 轮42 · AxiomOne 架构透镜 × AutoGen 多智能体对话基础设施（原则02/08）

> 时间：2026-12-06 02:3x（夜间 Safari 2h 轮42）。透镜：AxiomOne 原则 02（分层自治与任务治理）+ 08（复杂问题求解）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源与自纠

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| AG | Wu/Bansal/Zhang et al.《AutoGen: Enabling Next-Gen LLM Applications via Multi-Agent Conversation》(arXiv:2308.08155 v2) | 2023-08-16 提交 / 2023-10-03 修订 | 多 agent 对话框架；可定制/可对话、LLM+人+工具混合模式 |

> **自纠留痕**：初查时把 arXiv:2308.08155 误记为 Voyager，实取回 AutoGen；Voyager 正确编号 2305.16291（见 R43）。延续 R27/R28/R40 的"检查手段事实自纠"纪律，如实记录不掩盖。

## 1. AutoGen 核心命题（逐条）

- **定位**：*"an open-source framework that allows developers to build LLM applications via multiple agents that can converse with each other to accomplish tasks"*。
- **agent 特性**：customizable（可定制）、conversable（可对话）、*"operate in various modes that employ combinations of LLMs, human inputs, and tools"*——LLM/人类输入/工具可组合进不同模式。
- **可编程对话**：开发者可灵活定义 agent 交互行为；**自然语言和计算机代码都可用于编程对话模式**——"用代码编排对话"是关键架构选择。
- **通用基础设施**：服务多种复杂度、多种 LLM 能力的应用；实证覆盖数学、编码、问答、运筹、在线决策、娱乐等。
- **规模**：43 页（正文 10 页、附录 30 页）。
- **边界**：框架论文，效果是"many example applications"的有效性论证，非统一 benchmark 排名。

## 2. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 02 分层自治与任务治理 | 多 agent 各司其职 + 人类输入可嵌入回路 + 对话模式可编程 = "复杂任务受控自治"的一种实现 | 命中 |
| 08 复杂问题求解 | 多 agent 对话协作解"数学/编码/运筹/在线决策"等非单模型易解之题 | 命中 |

## 3. 本仓对照与 RD 判定

- **"用代码编排对话模式"≡ 本仓"控制流即数据/可执行决策图"**：AutoGen 把 agent 交互写成代码（conversation program）≡ 本轮 Dex 的 Step decision 即数据（`GoTo`）+ 本仓 `executable_decision_graph_probe`——**编排逻辑显式化、可审计**，是"架构决定智能如何被应用"（AxiomOne 总命题）的具体形态。
- **"人类输入可嵌入 agent 模式"≡ 本仓"终局裁定权在用户"需结构化接口**：AutoGen 的 human-in-the-loop 是对话模式的一等公民 ≡ 本仓用户裁定作为一等入参（`ruling_intake`/`human_gated_coordination`）——**人类介入必须被架构显式支持，而非事后补**。
- **"多 agent 对话可能放大误差"≡ 本仓 §4ge 群体误差相关实证**：本仓 §4ge 已立"LLM 群体误差高度相关、neff≪N、无验证器时聚合放大误解"——AutoGen 这类多 agent 框架的有效性前提是**有独立验证**，否则对话只是放大共同偏差。呼应 R32 MAST"分工≠正确"。
- **诚实边界（不可外推）**：框架论文无统一 SOTA 数字；本仓不做 MAS 产品探针、不改权威态（token 真值 0）→ **范畴外，不代码化**。
- **新记录缺口**：多 agent 对话的"失败模式/验证前置"已由 §4ge、`deliberation_engine`、`human_gated_coordination` 覆盖，AutoGen 属架构先例，**非真缺项、不新增探针**。
- 范畴外（不代码化）：43 页论文的应用清单、对话 programming 具体 API、agent 类型名。

## 4. 边界声明（固定六字段）

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。

全程：未装/执行外部代码、未改权威态、账本既有证据仅追加、未解锁 GATED、未注册 _LAZY、未改被评 judge、未自封 L3/L5、未开 WMA、未删仓；token 真值全 0 未外泄；遵用户"Safari 期间不推 GitHub"。终局裁定权在用户。
