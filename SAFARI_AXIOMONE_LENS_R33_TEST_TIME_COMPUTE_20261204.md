# Safari 轮33 · AxiomOne 架构透镜 × 测试时计算扩展与单位算力产出（原则05/08）

> 时间：2026-12-04 02:4x（夜间 Safari 4h 轮33）。透镜：AxiomOne 原则 05（混合计算架构：不最大化模型规模而最大化单位算力有效产出）/ 08（复杂问题求解）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| TC | Snell/Lee/Xu/Kumar《Scaling LLM Test-Time Compute Optimally can be More Effective than Scaling Model Parameters》(arXiv:2408.03314) | 2024-08-06 | 测试时算力两机制；compute-optimal 策略 4× 效率；FLOPs 匹配下小模型超越 14× 大模型 |

> 一手经 arXiv abs 逐字核实（两机制、4×、14× 数字均为摘要原文）。论文自报数字仅作背景，不背书为本仓判据。

## 1. TC 核心命题（逐条，硬事实 + 精确引文）

- **问题**：给定固定但非零的推理时算力，模型能在多难的请求上提升多少？这关系到"预训练 vs 推理算力"的权衡，以及自改进 agent 的可行性。*"Enabling LLMs to improve their outputs by using more test-time computation is a critical step towards building generally self-improving agents"*。
- **两种扩展机制**：
  - ① **搜索 against 密集的 process-based verifier reward model（PRM）**——用过程奖励模型引导搜索。
  - ② **自适应更新模型对回答的分布**（adaptive distribution updates）——给定 prompt 在测试时调整响应分布。
- **难度依赖（关键）**：*"the effectiveness of different approaches to scaling test-time compute critically varies depending on the difficulty of the prompt"*——不同难度的问题适配不同策略，故需 **compute-optimal** 策略按 prompt 自适应分配测试时算力。
- **核心数字**：compute-optimal 策略相较 best-of-N 基线，测试时算力效率提升 **>4×**；在 FLOPs 匹配的评测中，**当较小 base 模型已有一定非平凡成功率时，测试时计算可使其超越 14× 更大的模型**。
- **边界**：作者诚实限定——超越发生在"小模型已具非平凡成功率"的问题上；对完全不会的问题，测试时算力无法凭空创造能力（呼应 R6 TTS"知道何时反思比每步反思重要"）。

## 2. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 05 混合计算架构 | 同一固定算力预算下，靠"调度/分配"（compute-optimal）而非堆模型规模，取得 4× 效率、以小胜大——正是"不最大化模型规模，而最大化单位算力有效产出" | **强命中，直接实证** |
| 08 复杂问题求解 | 难题用搜索/验证、易题用采样——按问题复杂度分配算力求解 | 命中 |

## 3. 本仓对照与 RD 判定（高价值）

- **为 AxiomOne 原则 05 补上定量一手支撑（本仓架构空白，仅沉淀）**：MASTER §0 定位原则 05 混合计算是本仓最明显三处空白之一；TC 给出"调度效率定价值"的硬实证——与 R4（code execution MCP）、R11/R12（大小模型分流）同向，构成"路由/分配优于堆规模"的完整证据链。仍**范畴外不代码化**（本仓不调 LLM、token 真值 0）。
- **"compute-optimal 按难度自适应"≡ 原则 02 分层自治**：简单任务自动化（易题采样）、复杂任务受控自主（难题搜索+验证）——TC 从算力分配层印证分层治理的合理性。
- **process verifier reward model ≡ 本仓"验证者可信度"意识**：TC 机制①依赖 PRM 引导搜索，其效果取决于 verifier 质量——与 R28（proxy 可被 Goodhart 腐蚀）、R29（judge 有偏差）呼应：**验证驱动的方法，验证者本身须可信**。TC 提供正面用例（PRM 有效），R28/R29 提供反面警示（verifier 可被攻击）。
- **"4× 效率、以小胜大"≡ 本仓"克制/不堆砌"纪律**：单位算力产出最大化 ≡ 本仓"token 真值 0、不堆砌资源、只保留可回源证据"—— Efficiency 与诚实性的双重克制。
- **"小模型已具非平凡成功率才有效"≡ 本仓"基线诚实"纪律**：不夸大适用范围、明确前提条件——与本仓"假阴性自纠、不夸大、判据适用边界"一致。
- **诚实边界（不可外推）**：TC 是 2024 特定 base 模型 + PRM 实验；4×/14× 依具体设定；本仓不调 LLM/不改权威态（token 真值 0）→ **范畴外，不代码化**，仅沉淀知识。
- **新记录缺口（不代码化）**：原则 05 混合计算仍为本仓架构空白，TC 强化其"值得未来授权借鉴"的证据，但本轮不代码化、不推 GitHub。
- 范畴外（不代码化）：4×/14× 数字、FLOPs 匹配、best-of-N 基线、PRM、模型代号、arXiv:2408.03314 编号。

## 4. 边界声明

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。未改权威态/未自封等级/未推 GitHub。终局裁定权在用户。
