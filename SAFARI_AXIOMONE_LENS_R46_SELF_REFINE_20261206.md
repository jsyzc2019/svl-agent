# Safari 轮46 · AxiomOne 架构透镜 × Self-Refine 自反馈迭代（原则03/04）

> 时间：2026-12-06 03:1x（夜间 Safari 2h 轮46）。透镜：原则 03（可靠自主闭环）+ 04（持久智能）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| SR | Madaan/Tandon/Gupta/Hallinan/Gao/Wiegreffe/Alon/Dziri/Prabhumoye/Yang et al.《Self-Refine: Iterative Refinement with Self-Feedback》(arXiv:2303.17651 v2) | 2023-03-30 / 2023-05-25 | 单 LLM 兼 generator/refiner/feedback provider，迭代自改进 |

> 一手经 arXiv abs 核实。数字 self-reported 仅作背景。

## 1. Self-Refine 核心命题（逐条）

- **问题**：LLM 首次输出常非最优，如人类写作需反复修改。
- **方法**：*"generate an initial output using an LLM; then, the same LLM provides feedback for its output and uses it to refine itself, iteratively"*——同一 LLM 生成初始输出→自反馈→自精炼，迭代。
- **无额外训练**：*"does not require any supervised training data, additional training, or reinforcement learning"*——single LLM 兼 generator/refiner/feedback provider 三角色。
- **数字**：7 个多样任务（对话响应生成→数学推理），GPT-3.5/ChatGPT/GPT-4；所有任务上 Self-Refine 输出被人评与自动指标偏好，**平均约 +20% 绝对提升**；*"even state-of-the-art LLMs like GPT-4 can be further improved at test time"*。
- **边界**：v2；test-time 改进；"average ~20%"是跨 7 任务均值，非每任务一致。

## 2. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 03 可靠自主闭环 | initial→feedback→refine→再 feedback 的迭代循环 = 持续纠正输出与目标的偏差 | 命中 |
| 04 持久智能 | 迭代精炼让单次输出质量累积提升（虽非跨 session 持久，但体现"执行即改进"） | 部分命中 |

## 3. 本仓对照与 RD 判定

- **"单模型自反馈自精炼"≡ 本仓"检查手段自纠"的边界警示**：Self-Refine 证明自反馈能改进，但**自反馈也有自洽盲区**——这正是本仓 R13/R16/R36"人/模型自评不可靠、验证须独立"的反面：**同模型当 generator+feedback provider 有谄媚/自洽偏差风险**。本仓因此坚持"验证独立于生成"而非纯自精炼。两者张力需并列看：Self-Refine 说明自反馈有**价值**，本仓说明自反馈**不足以充当独立验证**。
- **"test-time 改进不需训练"≡ 本仓原则05（单位算力有效产出）**：不更新权重、只靠推理时的迭代反馈 ≡ 本轮 Dex/Reflexion/Voyager 共同的"不动权重改旁路"主题——**架构层面的效率杠杆**。
- **"平均 +20% 非每任务一致"≡ 本仓"不夸大收益、诚实标注边界"**：论文诚实标注是均值 ≡ 本仓"self-reported 数字折价、不映射判定、macro平均不能替代逐项"——呼应 VerifyMAS/OpenAI 对齐衡量"逐题配对 vs 宏平均"纪律。
- **诚实边界（不可外推）**：+20% 是 2023 GPT 系列特定任务均值；单模型自反馈的可靠性依赖任务可验证性（数学/代码有客观反馈，创意写作更主观）；本仓不调 LLM、不改权威态（token 真值 0）→ **范畴外，不代码化**。
- **新记录缺口**：「迭代自反馈改进」由 R41 Reflexion（外置 evaluator+记忆）与本仓 `aei_verification`/`self_evolving` 覆盖；Self-Refine 是"无外置 evaluator"的极简变体，**非真缺项、不新增探针**。
- 范畴外（不代码化）：+20% 数字、7 任务清单、GPT 型号、feedback prompt 模板。

## 4. 边界声明（固定六字段）

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。

全程：未装/执行外部代码、未改权威态、账本既有证据仅追加、未解锁 GATED、未注册 _LAZY、未改被评 judge、未自封 L3/L5、未开 WMA、未删仓；token 真值全 0 未外泄；遵用户"Safari 期间不推 GitHub"。终局裁定权在用户。
