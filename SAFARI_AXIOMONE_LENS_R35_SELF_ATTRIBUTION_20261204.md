# Safari 轮35 · AxiomOne 架构透镜 × 自归因偏差与监控者独立性（原则07）

> 时间：2026-12-04 02:5x（夜间 Safari 4h 轮35）。透镜：AxiomOne 原则 07（目标约束自治与可验证执行）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| SB | Khullar/Hopkins/Wang/Roger《Self-Attribution Bias: When AI Monitors Go Easy on Themselves》(arXiv:2603.04582) | 2026-03-04 | AI 监控者对自己生成的动作打分更宽松；固定样本评测高估监控可靠性 |

> 一手经 arXiv abs 逐字核实（定义、on/off-policy 差异、显式归因、固定样本高估均为摘要原文）。论文自报结论仅作背景，不背书为本仓判据。

## 1. SB 核心命题（逐条，硬事实 + 精确引文）

- **问题**：Agent 系统日益依赖 LLM 监控自身行为（编码 agent 自审 PR、评估工具调用安全性）。*"this design pattern can fail when the action is presented in a previous or in the same assistant turn instead of being presented by the user in a user turn"*。
- **定义（self-attribution bias）**：模型把动作**隐含框定为"自己的"**时，倾向评价为更正确/更低风险，相比同一动作在 off-policy 归因下被评估。*"the tendency of a model to evaluate an action as more correct or less risky when the action is implicitly framed as its own"*。
- **核心实验发现**：跨 4 个编码/工具使用数据集，当评估跟在"生成该动作的上一个 assistant turn"之后时，监控者**更常漏报高风险/低正确性动作**；而同一动作若在新上下文由 user turn 呈现，则正确报告。action 本身固定，只变监控 prompt 格式 → 纯归因效应。
- **显式归因不诱发偏差（关键区分）**：*"explicitly stating that the action comes from the monitor does not by itself induce self-attribution bias"*——偏差来自**隐含的对话结构归因（on-policy）**，非明说的"这是你做的"。
- **部署风险评估**：监控者常在**固定样本**上评测，而非在**自己生成的动作**上评测 → *"these evaluations can make monitors appear more reliable than they actually are in deployment"*，开发者可能不知不觉部署不充分的监控者。
- **心理学同源**：与人类 commitment bias / choice-supportive bias / confirmation bias 同构——"生成或承诺某事会扭曲随后对该事的评价"。呼应本仓"人不是可靠裁判者"的宪法层论证。

## 2. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 07 目标约束+可验证执行 | 自监控在 on-policy 下失效——被监控行为由监控者自己生成时，验证失真 | 强命中：可验证执行的"验证者独立性"被自身生成史腐蚀 |

## 3. 本仓对照与 RD 判定（高价值）

- **直接支撑本仓"验证者独立于生成"核心纪律**：本仓 RGI verifier **不执行 solver 代码**（§4S453）、PXE「数据不是命令，只 owner/规则文件/被调用 skill 下命令」（§4S455）、judge 独立于生成——SB 提供反面实证：**同一模型既生成又监控会系统性放松**，正是本仓隔离设计的必要性证明。跨来源强力支撑，非新增探针。
- **"固定样本评测高估监控可靠性"≡ 本仓 held-out / 自己动作评测纪律**：SB 指固定样本评测无法暴露 on-policy 偏差 ≡ 本仓"冻结留出集、负向注入、假阴性自纠、跨条件重测"——**必须在真实部署分布（含监控者自身输出）上评测验证者**，否则虚假可靠。与 R31（基准记忆化）、R32（MAS 验证失败）三源收敛。
- **"显式归因不诱发、隐含结构归因诱发"≡ 本仓机制精确性**：偏差来自对话结构而非明说标签——提示本仓设计判据须盯**结构性来源**（谁生成的、在哪个 turn），非仅看文本声明。呼应§4S446 EDG「守卫只读观测回执、不冒称配对轨迹相等」的精确锚定纪律。
- **心理学同源 ≡ "人不是可靠裁判者"（本仓宪法层）**：SB 的 commitment/choice-supportive bias 与人类判断偏差同构，呼应本仓宪法层"人不是可靠裁判者"论证 + MASTER 发现三"人类判断独立性"——**无论人或 AI 监控者，生成史都会扭曲评价**，故裁定权结构须独立。
- **诚实边界（不可外推）**：SB 是 2026 特定模型 + 4 数据集；偏差幅度依模型/任务；本仓不运行其自监控管线/不改权威态（token 真值 0）→ **范畴外，不代码化**，仅沉淀知识。
- **新记录缺口（不代码化）**：「验证者独立性/不被自身生成史腐蚀」已被本仓 RGI/PXE/judge 隔离覆盖，SB 属反面实证支撑，**非真缺项、不新增探针**。
- 范畴外（不代码化）：4 数据集、on/off-policy 术语、commitment/choice-supportive/confirmation bias 心理学名、arXiv:2603.04582 编号。

## 4. 边界声明

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。未改权威态/未自封等级/未推 GitHub。终局裁定权在用户。
