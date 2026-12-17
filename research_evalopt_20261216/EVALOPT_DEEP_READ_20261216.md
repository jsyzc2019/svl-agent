# EvalOpt 深度研读报告（2026-12-16）

> 文献：EvalOpt: Evolving Evaluators for Open-Ended Tasks with Human Feedback
> arXiv:2612.02431v1（v1 2026-12-01），cs.AI
> 作者：Muzhao Tian, Anzhe Cheng, Zezi Zeng, Yifan Yang, Yan Li, Xin Gao, Zisu Huang, Jingwen Xu, Mingxi Cheng, Bei Liu, Kai Qiu, Qi Dai, Dong Chen, Yue Dong, Xiaoqing Zheng, Chong Luo
> 一手源：arXiv HTML v1 全文 606038B（SHA256 `cd44887d…`），抽取纯文本 122700B，逐节精读。未 clone 代码/权重/数据/key。
> 纪律：只借判据诚实语义，不背书任何系统分数（KB-RSI07 折价）；benchmark 数字按经验证据折价；不进 verdict/门禁、不碰冻结面、不自封 L3/L5；终裁权在用户。

---

## 1. 这篇论文解决什么

开放式输出的评测需要跨多个质量维度做依任务而变的判断，且这些判断须在上下文中权衡（摘要可要完整或简洁；直播讨论的幻灯片重清晰甚于细节）。代理指标和模型评测器不能稳定对齐人类偏好；人类常能判断两个输出哪个更好，却难以把判断表达成**可执行的评测程序**。EvalOpt 在**固定基座权重**下用人类反馈演化开放式任务的评测器（改其 prompts / 工具使用 / 组件连接 / 评分规则），不更新模型权重。

两个挑战：① 有限反馈预算下选哪些比较来标注；② 如何把成对偏好转成对评测程序的真正改进。

## 2. 方法

### 2.1 分歧偏好挖掘（disagreement-based preference mining）—— 对付"选哪些反馈"
- 每个信号 j 对比较对 r=(x,y_a,y_b) 给出 u_j(r) ∈ {−1,0,+1,⊥}（偏好 b/平局/偏好 a/无证据）。**评分方向、平局边界、到评测维度的映射在人类偏好揭晓前固定**。
- **source group**：共享同一模型或底层度量的信号归为一组，每组在每个维度至多贡献一票；组内反对则弃权（"signals sharing a model or underlying metric form a source group … internal opposition yields abstention"）。这避免把相关信号当独立投票。
- **冲突只在同维度内计**：P(r)=Σ_q I_within,q(r)，即不同 source group 在同一质量维度 q 上偏好相反输出时记 1。平局与缺失信号不算反对；**不同维度之间、整体 vs 某维度之间不比较冲突**。
- **随机锚点**：原始输入哈希在排序前选 random anchor，保持同输入的输出在一起；保留锚点用于暴露这些信号**共同的错误**（"retains a random anchor to check for errors shared by the available signals"）。注意：分歧只决定**查什么**，不决定正确偏好是什么。
- 标签复用要求 same task/output pair + matching criteria/protocol，或显式审计过的 harmonization；保留 provenance 与缺失字段，未选标签保持隐藏。

### 2.2 深度优先评估器演化（depth-first evaluator evolution）—— 对付"怎么改进"
核心创新：**把"这一次候选的命运"与"这个修正方向是否继续"两件事分开**。

- **方向 d** = 目标失败模式 + 提出的修正；历史 H 保留诊断、解释、未解问题。
- **三态评估器**：
  - working W：试探态，可含临时改动，决定下一步试什么；
  - reference R：方向内比较与回滚点，由 Train 本地确认更新；
  - best B：Val 选出的跨方向保留态，搜索结束返回。
  - 每个新方向 `R←B, W←B`；跨方向只经 Val 保留传递。
- **候选判定 ∈ {confirm, stage, roll back}**，**方向判定 ∈ {continue, end}**，两者独立；诊断在两者间持久，包括候选被回滚后。
- **声明式对照 + 机制检查（可借鉴）**：修订前声明对照案例（其排序准确率不应下降）、声明对中间输出的预测；预测在**执行前记录**，作为 mechanism checks 对照 traces 校验。诊断把"意图修正→执行→证据用于评分→观察到的排序变化"串起来：未实现则修实现，实现了但证据没被评分用则改评分消费方式。
- **拒绝优先**：完整测量下 rejection checks 先于 confirm/stage。"Zero or uncertain gain alone does not trigger rejection"。**空操作拒绝（可借鉴）**："An edit that leaves the scoring computation unchanged is rejected unless predeclared as scaffolding and validated by a separate execution preflight"——声称改进但评分计算根本没变的编辑必须拒绝，除非预先声明为 scaffolding 并经独立 preflight 验证。
- **拒绝保留诊断**："Rollback alone neither ends the direction nor erases H"；"reaching a limit does not establish that the correction is ineffective"。"an unsuccessful revision can still guide the next attempt at the same correction"。方向只在记录的结束决策/连续拒绝上限/资源耗尽时终止。
- **Val 封存（可借鉴）**："Val cases and traces remain sealed; the evolution agent receives only the promotion indicator and retained best score"——演化 agent 拿不到 Val 逐案诊断，只收到晋升指示与最佳分数，限制自适应选择风险（但不消除）。buffer 是决策启发非显著性检验。

## 3. 实验要点（数字按 KB-RSI07 折价，只取结构含义）

- C1：19 域（四任务族）等权，独立 held-out decisive-pair accuracy。EvalOpt 69.6%，超 Seed 8.0pp、超最强基线 GEPA 5.5pp。
- 诊断延续 vs 固定 patience：四分析域上 72.1% vs 68.2%（history-based 67.4%）；两者平均 3.8/3.6 revisions per direction——**平均深度相近说明收益来自诊断引导的延续，但作者明确"不确立因果"**（诚实表述）。
- 挖掘效率：同 100 组反馈预算，mined 70.3%→72.1%，成本 106 vs 102 单位。
- 下游独立性：C2 critique 引导精修 60.8%、C3 reward 引导训练 59.1%（tie-aware 人类偏好），均用独立盲评、固定模型配置，作者注明**只在四域、不确立跨 19 域的生成改进**。
- 作者自陈局限：诊断延续依赖能解释"为何失败"的记录；演化 agent 的解释可能错，需独立轨迹复核；不评估跨域迁移；更高评测器-人类一致不必然改善下游输出（尤其 reward 优化会放大评测器残余误差）。

## 4. 可借鉴判据与 BIA 去重结论

编译了只读探针 `svagent/evaluator_evolution_honesty_gate.py`（EVEO，三维），守卫 16/16：

| 维度 | 判据语义 | BIA 分类 | 处理 |
|---|---|---|---|
| C1 declared_mechanism_check | 执行前声明对照/中间预测 + traces 机制检查 + scoring-unchanged no-op 拒绝 | genuine_gap（全仓 scoring-unchanged 零同构） | 编译 |
| C2 decision_continuation_split | 候选判定⊥方向延续 + rollback 留诊断 H 不弃方向 + 拒绝优先 | partial（pdca/NRP/GMDR 三片散落无单一探针） | 编译 |
| C3 three_state_sealed | W/R/B 三态分离 + R←B/W←B + Val 逐案诊断封存 | partial（winners_curse 覆盖 val 封存但无三态） | 编译 |
| C4 disagreement mining + source group + 随机锚 + harmonization | 同维度内反对比、相关信号非独立票、随机锚检共同盲区 | partial（group_reliability_probe 仅覆盖"相关信号非独立票"） | 不纳入 |
| C5 buffer 非显著 + 零点不单独拒绝 | inconclusive 诚实 | fully_covered（evaluation_rigor_probe 等已覆盖） | 不重造 |

负面断言覆盖律：Grep 覆盖全部 445 个 svagent/*.py + Explore 只读调查 + 全仓 scoring-unchanged/no-op 零同构复核，详见 `bia.json`。

## 5. 与北极星的关系

WORK_ITEMS 北极星为自学习/自组织/自进化 Agent。EvalOpt 同构「自进化」：修订须先声明应改变/保持什么并用机制检查验证、拒绝空操作；「自组织」：撤销一次改动不等于放弃整个方向、失败诊断留存；「自学习」：探索/参照/最佳三态分离 + 验证集封存防自适应过拟合。本借鉴只承袭判据语义，不证明任何方法真提升评测器或下游输出。
