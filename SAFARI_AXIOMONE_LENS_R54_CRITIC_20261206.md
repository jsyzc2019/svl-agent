# Safari 轮54 · AxiomOne 架构透镜 × CRITIC 工具交互自我修正（原则03/07）

> 时间：2026-12-06（夜间 Safari 2h 轮54）。透镜：原则 03（可靠自主闭环）+ 07（可验证执行）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| CR | Gou/Shao/Gong/Shen/Yang/Duan/Chen《CRITIC: Large Language Models Can Self-Correct with Tool-Interactive Critiquing》(arXiv:2305.11738 v4, ICLR'24) | 2023-05-19 / 2024-02-21 | 用外部工具验证并渐进修正自身输出；外部反馈对持续改进关键 |

> 一手经 arXiv abs 核实。结论为论文原文，仅作背景。

## 1. CRITIC 核心命题（逐条）

- **问题**：LLM 会幻觉事实、写错代码、生成有毒内容；人类则用外部工具交叉核对（搜索引擎 fact-check、代码解释器 debug）。
- **方法**：*"allows LLMs ... to validate and progressively amend their own outputs in a manner similar to human interaction with tools"*——LLM 作为"黑箱"与合适工具交互，评估输出某方面，据验证反馈修订输出。
- **循环**：初始输出 → 工具交互评估 → 据反馈修订 → 再评估（Reasoning/Acting/Feedback 循环）。
- **评估**：自由问答、数学程序合成、毒性降低三任务；*"CRITIC consistently enhances the performance"*；*"crucial importance of external feedback in promoting the ongoing self-improvement of LLMs"*——**外部反馈对持续改进至关重要**。
- **与 Self-Refine 区别**：Self-Refine（R46）是同一 LLM 自反馈无外部工具；CRITIC 引入**外部工具验证**，克服纯自反馈的自洽盲区。
- **边界**：ICLR'24；三任务；工具质量决定验证质量。

## 2. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 03 可靠自主闭环 | 输出→工具验证→修订→再验证的循环 = 带外部锚点的纠偏闭环 | 强命中 |
| 07 可验证执行 | 外部工具验证（搜索/解释器）为修订提供客观依据 | 强命中 |

## 3. 本仓对照与 RD 判定

- **"外部反馈 crucial，纯自反馈有自洽盲区"≡ 本仓"验证独立于生成"的决定性证据**：CRITIC 直接对比 Self-Refine（R46），论证**加入外部工具验证才可靠**——这是本节 R41-R55 最强的收敛：**自评有价值但不足以独立验证，必须外部锚点**。直接支撑本仓 `evaluator_independence_honesty`、R29 评审偏差、R13/R16 判断独立、KB-META01。
- **"黑箱 LLM + 外部工具交叉核对"≡ 本仓"检查手段不自骗"**：CRITIC 承认 LLM 是黑箱、需外部 cross-check ≡ 本仓"检查手段本身要先证明没骗人"（verify-before-claim 纪律）——**不能用自己的输出证明自己正确**。
- **"工具质量决定验证质量"≡ 本仓"验证者可信度分级"**：CRITIC 的验证依赖工具可靠性 ≡ 本仓证据强度分级、reference solution 元校验（R31）——**验证链的最弱环节决定整体可信度**。
- **诚实边界（不可外推）**：三任务 self-reported；工具验证依赖工具正确性；本仓不做 LLM 自修正、不改权威态（token 真值 0）→ **范畴外，不代码化**。
- **新记录缺口**：「工具交互外部验证自修正」由本轮 R45 ReAct/R50 LATS/R51 ToolLLM + `evaluator_independence_honesty`/`verification_harness_integrity` 覆盖，CRITIC 属外部验证先例，**非真缺项、不新增探针**。
- 范畴外（不代码化）：三任务清单、工具交互协议、ICLR'24 数字。

## 4. 边界声明（固定六字段）

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。

全程：未装/执行外部代码、未改权威态、账本既有证据仅追加、未解锁 GATED、未注册 _LAZY、未改被评 judge、未自封 L3/L5、未开 WMA、未删仓；token 真值全 0 未外泄；遵用户"Safari 期间不推 GitHub"。终局裁定权在用户。
