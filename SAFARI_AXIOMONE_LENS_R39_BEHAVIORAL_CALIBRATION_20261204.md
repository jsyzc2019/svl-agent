# Safari 轮39 · AxiomOne 架构透镜 × 行为校准与"知道何时说不知道"（原则07）

> 时间：2026-12-04 03:3x（夜间 Safari 4h 轮39）。透镜：AxiomOne 原则 07（目标约束自治与可验证执行）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| BC | Wu/Liu/Zeng/Zhan/Cai/Huang《Mitigating LLM Hallucination via Behaviorally Calibrated Reinforcement Learning》(arXiv:2512.19920) | 2025-12-22 v1 / 2026-01-28 v3 | 行为校准：按风险阈值答/拒；准确性奖励激励猜测；4B 不确定性量化超前沿 |
| CA | 《Geometry-Calibrated Conformal Abstention for Language Models》(arXiv:2604.27914) | 2026-04 | Conformal Abstention 有限样本保证；过度拒绝的脆弱性 |

> 一手经 arXiv abs（BC）+ 检索直读 PDF/HTML（BC/CA）核实，含策略、奖励式、数字。论文自报数字仅作背景，不背书为本仓判据。

## 1. BC 核心命题（逐条，硬事实 + 精确引文）

- **根源诊断（关键）**：幻觉*"not merely stochastic error but a predictable statistical consequence of training objectives prioritizing mimicking data distribution over epistemic honesty"*；标准 RLVR 二值奖励*"inadvertently incentivize models as good test-takers rather than honest communicators, encouraging guessing whenever correctness probability exceeds zero"*——**只要答对概率非零，效用最大化模型就会答而非弃答**。与 R31（基准记忆化）、R28（Goodhart）同源：评价指标塑造行为偏差。
- **行为校准框架（Kalai et al.）**：可信模型应按用户指定风险阈值 t 动态调整——置信 p≥t 才给实质回答，否则输出弃答 token（"I don't know"）。
- **三策略**：① **Explicit Risk Thresholding**：训练时随机变化 t 并告知模型，奖励=正确 +1 / IDK 0 / 错误 −t/(1−t)（随风险自适应）→ 理想贝叶斯模型当且仅当正确概率超 t 才答；② **Verbalized Confidence**：输出标量置信 p，跨阈值平均奖励构成 **strictly proper scoring rule**，激励报告真实概率；③ **Critic Value**：用 PPO critic 价值函数作隐式置信估计（最小化 Brier score 自然收敛到成功概率），无 token 开销。
- **核心数字**：Qwen3-4B 训练后，在 BeyondAIME 上 log-scale Accuracy-to-Hallucination Ratio 增益 **0.806**，超过 GPT-5 的 **0.207**；SimpleQA 跨域零样本校准误差与 Grok-4、Gemini-2.5-Pro 相当，尽管理实准确率低得多。*"behavior-calibrated RL allows smaller models to surpass frontier models in uncertainty quantification—a transferable meta-skill decouplable from raw predictive accuracy"*。
- **CA 补充与警示**：Conformal Abstention 从 conformal prediction 迁移，给"参与率"与"条件正确率"有限样本保证（75% conditional correctness）；但作者警示**过度奖励拒绝会导致 indiscriminate abstention、过拟合、泛化变差**——弃答本身也需校准，不是越多越好。

## 2. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 07 目标约束+可验证执行 | "知道何时说不知道"是可验证执行的核心：不确定的断言不应冒充确定结论；弃答须被正确激励 | 强命中 |

## 3. 本仓对照与 RD 判定（高价值）

- **直接支撑本仓 abstain 回退 / 受控枚举 / 不自封纪律**：本仓 EDG 探针 V4「selector 受界 abstain 回退」（§4S446）、PXE `_LEVEL={exhaustive,bounded,sampled}` 与 unproven/unchecked（不硬凑 green）、会话"无法判定不强迫二选一"——BC 提供机制层实证：**弃答/低置信声明须被制度激励，而非被二值准确率惩罚**。跨来源支撑，非新增探针。
- **"准确性奖励激励猜测"≡ 本仓"不自封/不夸大/假阴性自纠"红线**：BC 证二值奖励把模型变成"好考生而非诚实沟通者"≡ 本仓警惕"为达标而达标"——**若判据只奖励通过，就会激励虚报通过**；本仓的六字段边界、token 真值 0、诚实封顶正是对此的结构性防御。
- **"4B 在不确定性量化上超前沿、与原始正确率解耦"≡ 本仓"元技能与能力分离"**：meta-skill 可与 raw accuracy 解耦——映射本仓"判据质量 ≠ 模型规模/资源堆砌"，呼应 R33（单位算力产出）、R35（小模型也可被更好治理）。
- **"过度弃答亦有害"≡ 本仓"平衡/不过度保守"**：CA 警示 indiscriminate abstention ≡ 本仓"不因噎废食、不把 fail-closed 变成全面否决"——弃答与回答需按阈值校准，正如本仓 abstain 是**受界回退**而非默认拒绝。
- **"置信须 calibrated（proper scoring rule）"≡ 本仓证据强度分级**：BC 要求报告的置信匹配真实正确概率 ≡ 本仓"一手取证、证据强度分级、不臆造、假阴性自纠"——**对自身判断的置信须诚实标注**。
- **诚实边界（不可外推）**：BC/CA 是 2025–2026 特定模型/任务；收益依设定；本仓不调 LLM/不改权威态（token 真值 0）→ **范畴外，不代码化**，仅沉淀知识。
- **新记录缺口（不代码化）**：「知道何时说不知道/弃答校准」已被本仓 abstain 回退 + 受控枚举 + 不自封覆盖，BC/CA 属机制层支撑，**非真缺项、不新增探针**。
- 范畴外（不代码化）：0.806/0.207/75% 数字、模型代号、t/(1−t) 奖励式、Brier score、proper scoring rule、conformal prediction、arXiv 编号。

## 4. 边界声明

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。未改权威态/未自封等级/未推 GitHub。终局裁定权在用户。
