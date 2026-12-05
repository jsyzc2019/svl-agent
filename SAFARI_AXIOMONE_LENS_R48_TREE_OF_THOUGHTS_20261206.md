# Safari 轮48 · AxiomOne 架构透镜 × Tree of Thoughts 搜索回溯（原则08/07）

> 时间：2026-12-06 03:3x（夜间 Safari 2h 轮48）。透镜：原则 08（复杂问题求解）+ 07（可验证执行）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| TT | Yao/Yu/Zhao/Shafran/Griffiths/Cao/Narasimhan《Tree of Thoughts: Deliberate Problem Solving with Large Language Models》(arXiv:2305.10601 v2, NeurIPS'23) | 2023-05-17 / 2023-12-03 | 思维树：多路径探索+自评估+前瞻/回溯 |

> 一手经 arXiv abs 核实。数字 self-reported 仅作背景。

## 1. Tree of Thoughts 核心命题（逐条）

- **问题**：LLM 推理受限于 token-level、left-to-right 决策，在需探索/战略前瞻/初始决策关键的任务上不足。
- **方法**：*"generalizes over Chain of Thought ... enables exploration over coherent units of text (thoughts) that serve as intermediate steps"*——把 CoT 推广到对"思维"单元的探索（树结构）。
- **机制**：*"considering multiple different reasoning paths and self-evaluating choices to decide the next course of action, as well as looking ahead or backtracking when necessary to make global choices"*——多路径 + 自评估 + 前瞻 + 回溯。
- **招牌数字**：Game of 24 中 GPT-4 + CoT 仅解 **4%**，ToT 达 **74%**；另在 Creative Writing、Mini Crosswords 上显著提升。
- **边界**：NeurIPS'23 camera ready；三任务需规划/搜索；自评估依赖模型自身判断（局限）。

## 2. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 08 复杂问题求解 | 从线性 CoT 到树搜索，专门攻击"初始决策 pivotal / 需回溯"的难题——"解他人不能解之题" | 强命中 |
| 07 可验证执行 | 每步 self-evaluating choices + 前瞻/回溯 = 对中间状态的评估与纠错（但评估者是模型自身，独立性有限） | 部分命中 |

## 3. 本仓对照与 RD 判定

- **"回溯 when necessary"≡ 本轮 Dex Time Travel（TTR）与记忆版本可逆**：ToT 的 backtracking 在同一推理树内回退到早期 thought 换路径 ≡ 本轮 Dex `time_travel_rerun`（同一 Run ID 回退早期点开新 attempt）+ `memory_provenance_honesty`（版本可逆）——**"回退不重建、保留历史"的架构同构**。ToT 提供"搜索式回溯"的经典先例。
- **"self-evaluating choices"≡ 本仓"验证者独立性"的边界警示**：ToT 的自评估由模型自己做 → 评估独立性与校验能力受限（这也正是 CoT 自洽偏差来源）≡ 本仓坚持 `evaluator_independence_honesty`/R29 评审偏差——**搜索中的自评估有价值但不能替代独立验证**。
- **"多路径探索 vs 线性 CoT"≡ 本仓"给对立面最佳论证/多候选"**：ToT 保留多条推理路径而非一条走到底 ≡ 本仓"只给证据和选项、不替用户预设立场、给对立面最佳论证"——**探索广度是避免过早收敛到单一（可能错）路径的关键**。
- **"4%→74%"≡ 本仓"不夸大、标注 self-reported"**：巨大提升是特定任务（Game of 24）+ 搜索预算下的结果，非普适 ≡ 本仓"数字折价、不映射判定、macro 平均不替代逐项"。
- **诚实边界（不可外推）**：ToT 自评估依赖模型自身，计算开销大；本仓不做搜索式推理、不改权威态（token 真值 0）→ **范畴外，不代码化**。
- **新记录缺口**：「多路径探索+回溯+自评估」已由本轮 Dex TTR + §4ge 群体误差 + R32 MAS 失败覆盖，ToT 属搜索先例，**非真缺项、不新增探针**。
- 范畴外（不代码化）：4%/74% 数字、Game of 24/Creative Writing/Mini Crosswords、BFS/DFS 参数、prompt。

## 4. 边界声明（固定六字段）

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。

全程：未装/执行外部代码、未改权威态、账本既有证据仅追加、未解锁 GATED、未注册 _LAZY、未改被评 judge、未自封 L3/L5、未开 WMA、未删仓；token 真值全 0 未外泄；遵用户"Safari 期间不推 GitHub"。终局裁定权在用户。
