# Safari 轮12 · AxiomOne 架构透镜 × Google Agents 白皮书（三厂商对照收官）

> 时间：2026-12-04 01:2x（夜间 Safari 4h 轮12）。透镜：AxiomOne 八原则三厂商对照收官。
> 纪律：一手取证优先，本轮一手 PDF 不可达→用高质量译文并诚实标注；不新增探针、不改权威态、不推 GitHub。

## 0. 来源与取证诚实边界

| # | 来源 | 性质 | 取证状态 |
|---|---|---|---|
| U | Google《Agents》白皮书（Kaggle whitepaper-agents） | **官方一手** | ❌ 沙箱网络不可达：services.google.com / cloud.google.com / archive.org 三条独立路径均超时 |
| U' | CSDN DevPress《如何构建你的Agents｜谷歌Agents白皮书》译文 | **二手译文**（含白皮书工具对比表原文） | ✅ 可访问，逐字提取 |

**诚实声明**：本轮基于二手译文，非一手 PDF。严格说不能与 R1-R11 的一手材料同等对待；三厂商对照中 Google 一栏的证据强度低于 Anthropic/OpenAI（后两者为一手）。留此缺口，不冒充一手。

## 1. U' 核心命题（逐条，白皮书译文要点）

- **Agent 定义**：通过执行已知工具获取外界信息、完成特定目标的应用。无人为干预时也能基于目标决策下一步动作（如搜索关键信息）。
- **三核心组件（认知架构）**：模型（有决策能力的 LM，通用/多模态/微调，遵循 ReAct/CoT/ToT 指令式推理框架）、工具（弥补模型缺实时/私有数据的不足，多遵循 Web API）、编排层（定义循环：接收信息→内部推理→行动决策→接收结果→直至达标或触发终止条件；复杂度随任务变化）。
- **Agent vs 模型**：模型=静态训练数据、单次查询、无工具、无逻辑；Agent=工具调用外部数据、编排层多轮对话、架构层集成工具、原生 CoT/ReAct 认知框架。
- **主厨类比**：收集信息→内部推理→执行动作→据反馈调整，直到完成——信息获取/推理/执行/反馈的认知框架。
- **编排层推理技术**：ReAct（推理→行动思考模式）、CoT（中间步骤推理，含 self-consistency/active prompt/多模态 CoT）、**ToT（适合探索与战略规划，中间步骤多路径探索）**。ReAct 序列：用户咨询→启动→提示词+问题→思考→行动（是否用工具）→行动输入（工具名+参数）→观察（结果回灌再思考）→多轮→最终输出或达循环阈值。
- **三类工具（含白皮书原表）**：
  - **Extensions（扩展）**：agent 端，标准化桥接 agent 与 API，通过示例指导调用与参数，可动态选择工具；适用「需 agent 控制 API 端点 / 连续 API 调用和规划 / 原生预构建扩展」。译文作者注「类似 MCP」。
  - **Functions（函数）**：客户端执行，模型输出函数与参数但不直接调用，为开发者提供更高控制权与数据流向控制；适用「时序/操作顺序限制无法实时调用 / API 不开放或系统无法直接调用 / 敏感凭证 / 外设调用」。
  - **Data Stores（数据存储）**：agent 端，文档转向量存向量库，按输入相似度检索最新动态数据，RAG 典型场景，确保回答建立在准确事实上。
- **提升质量三方式**：上下文学习（推理时给提示/工具/少样本）、检索式上下文学习（外部检索动态构建提示，如 RAG）、基于微调的学习（预训练掌握工具规则）。
- **展望**：agent chaining、mixture of agent experts；复杂架构需迭代实验优化；「没有两个智能体完全相同」（生成特性）。

## 2. 三厂商对照（AxiomOne 八原则）

| 原则 | Anthropic（一手） | OpenAI（一手 PDF） | Google（二手译文） | 一致性 |
|---|---|---|---|---|
| 01 探索性 | agent 用于开放式不可硬编码 | 复杂判断/非结构化 | ToT「探索与战略规划」 | 三家一致 |
| 02 分层自治 | workflow/agent 二分、缩放投入 | 小模型/大模型、单→多渐进 | 编排层复杂度随任务变化 | 三家一致 |
| 03 可靠闭环 | ground truth 每步、resume | 护栏 tripwire、失败阈值 | ReAct 循环+终止条件 | 三家一致 |
| 04 持久智能 | memory tool/compaction（详） | 较少（入门指南） | 编排层维持记忆/状态（略） | Anthropic 最详 |
| 05 混合计算 | Routing+defer_loading（详） | 复杂大模型/简单小模型 | 按场景选模型（略） | 三家一致 |
| 06 价值导向 | 评产物非路径、outcome 终态 | 护栏品牌对齐/相关性 | grounding 建立在事实 | 视角互补 |
| 07 目标约束+可验证 | 沙箱双隔离、抗篡改 eval | 分层护栏、高风险人工 | 终止条件、函数客户端控制 | 三家一致 |
| 08 复杂问题协同 | orchestrator-worker 90.2% | Manager/Decentralized handoff | agent chaining/MoA | 三家一致 |

**三厂商收敛结论**：八原则中 01/02/03/05/07/08 六项被三家独立共同支持（Google 证据强度较弱但方向一致）——**AxiomOne「架构决定智能如何被应用」的命题在三大厂商官方材料中得到跨来源收敛佐证**。差异集中在 04（持久智能）：Anthropic 深入、OpenAI/Google 入门指南略过——印证本仓 MSI/MNE 探针族聚焦记忆是有价值的前瞻。

## 3. 本仓对照与 RD 判定

- Google「ToT 适合探索与战略规划、多路径探索」≡ AxiomOne 原则01 探索性 + 本仓 Safari 多轮并行探索策略。
- Google「Extensions 在 agent 端 / Functions 在客户端」的**执行位置分离**≡ 本仓「权威态/工作区分离」「token 仅内存读取」的边界思想。
- Google「Data Stores 确保回答建立在事实上（RAG/grounding）」≡ 本仓 COMMODITY_SUPERCYCLE 事实核查、NRG 证据完整性。
- 新记录缺口（不代码化）：Google 的「Extensions/Functions/Data Stores 按执行位置分类」是本仓工具分类未显式采用的维度；若授权借鉴可作候选。
- 范畴外（不代码化）：主厨类比、Kaggle/LangChain/Vertex 产品名、工具对比表具体措辞。

## 4. 边界声明

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。未改权威态/未自封等级/未推 GitHub。**本轮证据强度：二手译文，一手 PDF 不可达，已诚实标注**。终局裁定权在用户。
