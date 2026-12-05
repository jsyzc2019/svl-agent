# Safari 轮50 · AxiomOne 架构透镜 × LATS 搜索-推理-行动统一（原则03/08/07）

> 时间：2026-12-06 03:5x（夜间 Safari 2h 轮50）。透镜：原则 03（可靠自主闭环）+ 08（复杂问题求解）+ 07（可验证执行）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| LA | Zhou/Yan/Shlapentokh-Rothman/Wang/Wang《Language Agent Tree Search Unifies Reasoning Acting and Planning in Language Models》(arXiv:2310.04406 v3) | 2023-10-06 / 2024-06-06 | 首个统一 reasoning/acting/planning 的通用框架：MCTS + 价值函数 + 反思 + 外部环境反馈 |

> 一手经 arXiv abs 核实。数字 self-reported 仅作背景。

## 1. LATS 核心命题（逐条）

- **问题**：LM 作为自主 agent 依赖简单 acting 过程，限制广泛部署。
- **方法**：*"the first general framework that synergizes the capabilities of LMs in reasoning, acting, and planning"*——把 MCTS 集成进 LATS，配 LM 驱动的价值函数（value functions）与自反思（self-reflections）实现探索与决策。
- **关键特征**：*"incorporation of an environment for external feedback, which offers a more deliberate and adaptive problem-solving mechanism that surpasses the constraints of existing techniques"*——引入**外部环境反馈**，超越 ReAct/Reflexion/ToT 的约束。
- **统一性**：把 ReAct（acting+reasoning）、Reflexion（verbal RL + 记忆）、ToT（树搜索）三条线统一到一个框架。
- **数字**：HumanEval pass@1 **92.7%**（GPT-4，编程 SOTA）；WebShop 平均分 **75.9**（GPT-3.5，无梯度，匹敌基于梯度的微调）；覆盖编程/交互式 QA/网页导航/数学。
- **边界**：v3；环境反馈依赖可自动评估的 benchmark；自反思与价值函数由 LM 自身驱动（独立性有限）。

## 2. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 03 可靠自主闭环 | MCTS 探索 + 环境外部反馈 + 反思反哺 = 多层纠偏闭环 | 强命中 |
| 08 复杂问题求解 | 统一三大能力攻编程/QA/网页/数学多域难题 | 强命中 |
| 07 可验证执行 | 外部环境反馈为决策提供客观锚点（优于纯自评），但价值函数仍是 LM 自评 | 部分命中 |

## 3. 本仓对照与 RD 判定

- **"外部环境反馈超越纯自评"≡ 本仓"验证独立于生成"的又一强证据**：LATS 明确引入 environment for external feedback 作为区别于 ReAct/ToT 的关键——**闭环必须有客观外部锚点**，与 R45 ReAct（Wikipedia API 破幻觉）、R44 GA（observation）、本轮 Dex（外部对象存储落地）同向。这一节 R41-R50 多源收敛到同一架构纪律：**自评不够，必须外部验证**。
- **"统一 reasoning/acting/planning"≡ 本仓"判定/执行/规划分离又协同"**：LATS 把三能力统一在一个框架但各司其职 ≡ 本仓六字段把 verdict/execution/consumption 分离、gate 各判据短路——**统一框架下的职责分离**，而非混成一团。
- **"MCTS 系统探索 vs 贪心"≡ 本仓"给对立面最佳论证/多候选"**：MCTS 用价值函数引导多路径探索 ≡ 本仓不早收敛单一立场、保留候选——**探索预算是复杂决策的质量来源**。
- **"无梯度匹敌微调（75.9）"≡ 本仓原则05（不靠蛮力训练）**：LATS 梯度-free 达到微调水平 ≡ 本轮 phi-1（数据策展）、Reflexion/Voyager（不动权重）——**架构与闭环设计是算力效率的杠杆**。
- **诚实边界（不可外推）**：92.7%/75.9% 是 GPT-3.5/4 特定 benchmark self-reported；环境反馈依赖可自动打分环境；本仓不跑 agent 搜索、不改权威态（token 真值 0）→ **范畴外，不代码化**。
- **新记录缺口**：「搜索+外部反馈+反思统一闭环」由本轮 R41/R43/R45/R48 + §4S497 VerifyMAS + 本轮 Dex 探针覆盖，LATS 属集大成先例，**非真缺项、不新增探针**。
- 范畴外（不代码化）：92.7%/75.9% 数字、MCTS 超参、价值函数实现、benchmark 清单。

## 4. 边界声明（固定六字段）

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。

全程：未装/执行外部代码、未改权威态、账本既有证据仅追加、未解锁 GATED、未注册 _LAZY、未改被评 judge、未自封 L3/L5、未开 WMA、未删仓；token 真值全 0 未外泄；遵用户"Safari 期间不推 GitHub"。终局裁定权在用户。
