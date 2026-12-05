# AxiomOne：Agent 8 项核心架构原则（一手检索与架构对照）

> 检索缘起：用户 2026-12-04 00:02 给出知乎 pin `2110764898720413499`，强调「架构很重要」。
> 一手纪律：只认原 pin 的 6 张长图正文；不以同题二手文章替代。

## 0. 来源与取证链

| 项 | 值 |
|---|---|
| 载体 | 知乎想法（pin），非文章 |
| pin id | `2110764898720413499` |
| 作者 | AxiomOne Familia（`obhoemsy`），署名 AxiomOne / AxiomOne.xin |
| 发布时间 | 2026-11-30 16:09（IP 属地四川） |
| 正文形态 | **仅标题文字 + 6 张 1440×1919 长图**；正文全部在图内 |
| 一手取证 | `api.zhihu.com/pins/<id>` 取回 content_html → 6 个 `original_url` → 下载 PNG → 逐张识读 |
| 图片 SHA256（截断 16） | img1 `f744a9b08dafa4bc`（封面）/ img2 `8b4787d330757047`（01-02）/ img3 `b14e41fe87048418`（03-04）/ img4 `cd44bc9709589092`（05-06）/ img5 `bfbc33e9f319cd8b`（07-08）/ img6 `bfe29a23cd13d84c`（结论），本地留存于 artifact/a8/ |

**重要判别**：标题中的「Agent8项核心架构原则」在中文网络上另有同题二手文章（掘金《Agent架构10——八条穿越模型迭代的设计原则》，米小虾，2026-10-22，八条为「保持简单/保持透明/设计好接口/渐进式披露/只增不改/边界集+保留集/最小diff/提议者—审核者」）。经一手比对，该文与 AxiomOne 原图八条**完全不同**，不可混用、不可互相佐证。本文件只承载 AxiomOne 原图八条。

## 1. 封面命题（原图逐字）

- 页眉：`AXIOMONE / SUPER PERSONAL AGENT` — `ARCHITECTURE 2026`
- 中文题记：**「在模型与系统之间，构建真正的智能」**
- 大字：`AI Agent Era`；副标：`A SYSTEMS VIEW OF THE AI AGENT ERA` / `BETWEEN MODELS AND SYSTEMS`
- 标题：**AxiomOne: 8 Core Architectural Principles for the AI Agent Era**
- 英文导语（逐字）：

> Artificial intelligence is evolving from large-model-driven content generation toward autonomous systems capable of decision-making, continuous execution, experience accumulation, and complex problem-solving.
>
> However, improvements in model capabilities do not automatically translate into more capable AI agents. A mature Agent system requires sound system architecture, task governance, long-term memory, computational resource allocation, and reliable decision-making and verification mechanisms.

- 页脚维度：`FORM / MEMORY / EXECUTION / VALUE / VERIFICATION`

## 2. 八项原则（英文逐字 + 中文译注）

### 01 From Knowledge Reproduction to Exploratory Intelligence
**从知识复现到探索性智能**（页脚：`EXPLORATION / GOVERNANCE`）

原文要点：AI 不应被局限在检索、复述、重组既有知识，应发展探索未知问题、发现隐藏联系、构建新解法的能力。传统自动化靠预定义规则处理确定性任务；高级 Agent 必须在信息不完整、变量未知、条件变化的环境下运行。这需要假设生成、路径探索、结果验证、持续推理精修。真正的突破常出现在既有知识无法直接解释问题时。

加粗句（逐字）：**The boundaries of intelligence should not be defined by the boundaries of existing knowledge.**
（智能的边界不应由既有知识的边界来定义。）

### 02 Hierarchical Autonomy & Task Governance
**分层自治与任务治理**

原文要点：自治不等于无限授权或把一切责任交给 AI。Agent 应按任务复杂度、可预测性、风险动态调整自治级别。可重复、定义清晰、结果可验证的任务应自动化；复杂任务需要动态判断、自适应规划、异常处置、持续纠错。分层授权、任务状态管理、执行约束、结果验证共同构成受控自治运行系统。

加粗句（逐字）：**Automate simple tasks. Enable controlled autonomous decision-making for complex ones.**
（简单任务自动化；复杂任务启用受控的自主决策。）

### 03 From Continuous Execution to Reliable Autonomous Loops
**从持续执行到可靠自主闭环**（页脚：`CORRECTION / ACCUMULATION`）

原文要点：持续运行不必然产生持续价值。缺少目标约束、状态追踪、反馈验证、失败恢复，长时间执行只会累积错误。可靠自主 Agent 需要完整闭环控制：

> Goal Definition → Task Planning → Execution → Result Verification → Deviation Detection → Path Correction
> （目标定义 → 任务规划 → 执行 → 结果验证 → 偏差检测 → 路径纠正）

Agent 不仅决定下一步做什么，还必须验证先前行动是否真正达成预期结果。执行必须可观测、可追溯、可恢复。

加粗句（逐字）：**The essence of autonomy is not continuous action, but continuous correction of deviations between actions and objectives.**
（自治的本质不是持续行动，而是持续纠正行动与目标之间的偏差。）

### 04 From Single-Turn Reasoning to Persistent Intelligence
**从单轮推理到持久智能**

原文要点：单实例推理能力不决定 Agent 的长期能力。真正优势来自持续积累知识、经验与有效决策模式。需要：长期记忆、经验累积、按需检索。Agent 应从既往任务中萃取有价值知识，转成可检索可复用单元，需要时召回；同时识别错误经验、纠正过时信息、剔除无关记忆。

加粗句（逐字）：**Every successful execution should become a foundation for future capability, not a one-time expenditure of intelligence.**
（每一次成功执行都应成为未来能力的基础，而非智能的一次性支出。）

### 05 Hybrid Computing Architecture: Local and Cloud Collaboration
**混合计算架构：本地与云协同**（页脚：`COMPUTE / JUDGMENT`）

原文要点：不应盲目追求无限算力，应优化既有算力分配。不同任务对模型能力、延迟、隐私、算力要求不同。混合架构应结合本地与云端模型：

- Local Inference：低延迟、常规、隐私敏感任务
- Cloud Inference：需要高级推理的复杂任务
- Dynamic Routing：按任务难度、风险、成本、延迟动态路由模型
- Data Classification：按数据敏感度确定处理边界
- Resource Scheduling：按实际任务需求动态分配算力

加粗句（逐字）：**The objective is not to maximize model size, but to maximize the effective output of every unit of computing power.**
（目标不是最大化模型规模，而是最大化每单位算力的有效产出。）

续句（逐字）：**Computational scale determines resource capacity. Scheduling efficiency determines its actual value.**
（算力规模决定资源容量；调度效率决定其实际价值。）

### 06 From Content Generation to Value-Oriented Intelligence
**从内容生成到价值导向智能**

原文要点：文本、代码、图像、数字产品的大规模生成日趋廉价，单纯内容生成的竞争力下降。竞争中心将从生产能力转向价值判断。最重要能力包括：需求识别、机会发现、质量评估、产品定义、价值验证。随着生成成本下降，高质量的问题定义、独立判断、产品决策将愈发稀缺。

加粗句（逐字）：**The democratization of production does not mean the democratization of value creation.**
（生产平民化不等于价值创造平民化。）

### 07 Goal-Constrained Autonomy and Verifiable Execution
**目标约束自治与可验证执行**（页脚：`GOALS / DELIVERY`）

原文要点：给 AI 探索与执行自由，不等于放弃对原始目标的控制。Agent 可自主选工具、调执行序列、重规划方法，但不得任意重定义原始目标或自行判定成功。可靠自治执行需要：

- Goal Constraints：明确定义的目标与不可变要求
- Dynamic Planning：基于实际条件调整执行路径
- State Tracking：可追溯的任务进展与关键决策
- Evidence Mechanisms：关键操作的可验证证据
- Independent Validation：最终结果对照外部验收标准评估

复杂任务中，执行与验证应保持足够功能独立性，以避免自执行、自判断、自批准造成系统性错误。

加粗句（逐字）：**Autonomy can be delegated to AI. Goal constraints and outcome verification cannot be abandoned.**
（自治可以委托给 AI；目标约束与结果验证不可放弃。）

### 08 From Model Competition to Complex Problem-Solving Capability
**从模型竞赛到复杂问题解决能力**（页脚：`CONSTRAINTS / COMPLEXITY`）

原文要点：基础模型日趋普及，自动化简单任务的成本持续下降。模型参数、API 调用、生成速度、工具数量只是系统能力的组件。真正技术壁垒将更多落在复杂问题解决：跨领域知识整合、多步任务持续执行、动态环境决策与纠错、长期经验积累与复用、多模型多工具协同、复杂任务的独立验证与可靠交付。复杂问题少有预设执行路径；Agent 必须持续理解环境、识别变量、调整策略、根据实际结果修订决策。

加粗句（逐字）：**The future belongs not to those who can call the most models, but to those who can solve the problems others cannot.**
（未来属于能解决他人所不能解之问题的人，而非能调用最多模型的人。）

## 3. 结论页（原图逐字）

标题：**The Evolution of Systems**；小节：**Conclusion: The Next Stage of Intelligence Is the Evolution of System Capabilities**

超大加粗命题：

> **Models provide intelligence. Architecture determines how it is applied.**
> （模型提供智能；架构决定智能如何被应用。）

正文要点：基础模型建立了机器理解、生成、推理的基础，但不等于复杂智能已经实现。从模型到 Agent、从单轮推理到持久记忆、从工具调用到自主执行、从任务执行到复杂问题解决，仍是根本性的系统工程挑战。最重要的问题不再是能获得多少模型能力，而是如何把有限的模型能力组织进一个稳定、持久、可累积、可验证的智能系统。模型能力可复制，系统经验必须积累。

加粗句（逐字）：**This is the critical evolution from AI applications toward truly intelligent systems.**
（这是从 AI 应用迈向真正智能系统的关键演进。）

## 4. 与本仓长期判据范式的架构对照

> 对照目的：不是求同，而是定位「架构层」缺口——哪些是 AxiomOne 强调、而本仓既有探针族尚未显性覆盖的。

| AxiomOne 原则 | 与本仓既有能力的对应 | 架构层缺口 / 可借鉴点 |
|---|---|---|
| 01 探索性智能 | 六探针、Safari 自主检索 | 已有「探索行为」，缺**把探索结果转成假设—验证闭环**的显性判据 |
| 02 分层自治 | GATED/LAZY 门控、六字段边界 | 自治级别按**复杂度/风险**动态调整的显式刻度尚未入探针 |
| 03 可靠闭环 | PXE 灯从 run 算、JSEN 自评非结论 | Goal→Plan→Exec→Verify→Detect→Correct 六环**完整闭环**未整体判据化 |
| 04 持久智能 | MSI 快照身份、MNE 记忆进化 | 已覆盖完整性与容量 scaling，缺**错误经验识别/过时纠正/无关剔除**的负向记忆治理 |
| 05 混合计算 | 尚未覆盖 | 本地/云路由、数据敏感度边界、算力调度**全仓零机制** |
| 06 价值导向 | 事实核查、证据完整性 | 需求识别→机会发现→质量评估→产品定义→价值验证**价值链**未判据化 |
| 07 可控执行 | RGI 同契约异数据、NRG 状态膨胀 | Goal Constraints 不可变 + Independent Validation 外部验收**独立性**可强化 |
| 08 复杂问题 | 多探针协作 | 跨模型多工具协同、复杂任务独立验证尚未成族 |

**总判断**：AxiomOne 八条落在「系统形状」而非「模型能力」，与本仓「判据范式/外部验证不依赖模型更聪明」高度同向。其中 05（混合计算）、06（价值导向）、03（完整闭环）是本仓最明显的架构层空白。

## 5. 范畴与后续

- 本文件只做**检索与架构对照**，不就地新增探针、不改权威态、不自封任何等级；符合 RD-5「范畴外沉淀知识」。
- 八条原文与译注为一手取证记录，可用于后续 Safari 的架构透镜（以八条为评估框架扫视外部仓库/文献）。
- 一手图片本地留存：`/root/.codebuddy/artifact/2f8a7d30-9c21-4f0b-1d81-a542e3f19000/a8/img1..6.png`。
- 终局裁定权在用户。
