# Safari 轮40 · AxiomOne 架构透镜 × 弱到强泛化与裁定权的可靠性边界（原则07）

> 时间：2026-12-04 03:4x（夜间 Safari 4h 轮40）。透镜：AxiomOne 原则 07（目标约束自治与可验证执行）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| W2S | Burns/Izmailov/Kirchner et al.《Weak-to-Strong Generalization: Eliciting Strong Capabilities With Weak Supervision》(arXiv:2312.09390, OpenAI) | 2023-12-14 | 弱模型监督强模型；强模型超弱监督者但远未恢复全部能力 |

> 一手经 arXiv abs + 检索直读 PDF 全文核实。论文自报数字仅作背景，不背书为本仓判据。
> 自纠：初记编号 2312.10093（实为德国健康数据 linked paper），经检索更正为 2312.09390——延续本仓"检查手段/事实自纠"纪律。

## 1. W2S 核心命题（逐条，硬事实 + 精确引文）

- **问题（superalignment 的类比）**：RLHF 依赖人类监督模型行为，但未来超人模型行为复杂到人类无法可靠评估——*"humans will only be able to weakly supervise superhuman models"*。用弱模型监督强模型作为今日可实验的类比。
- **实验**：GPT-4 系列预训练模型 × NLP / 国际象棋 / 奖励建模任务；用弱模型生成的标签微调强预训练模型。
- **核心发现**：naive finetune 下强模型**一致地超过其弱监督者**——命名 **weak-to-strong generalization**；但*"we are still far from recovering the full capabilities of strong models with naive finetuning alone"* → *"techniques like RLHF may scale poorly to superhuman models without further work"*。
- **改善方法**：简单方法可显著提升——GPT-4 由 GPT-2 级监督者 + 辅助置信损失（auxiliary confidence loss）微调，在 NLP 上恢复到接近 GPT-3.5 级表现。
- **机制层补充（检索到的后续理论）**：Moniri & Hassani（2505.18346）三机制（正则化互补、参数化区域、易特征从弱模型学 + 难特征靠强模型自身预训练）；Xue et al.（2502.00620）"表征决定 W2SG"——弱模型无法学但强模型可学的空间投影量化弱监督造成的潜力落差。**但 naive finetune 会让强模型学弱模型的错误**（Somerstep et al. 2405.16236 证 naive 精度受限于弱模型），refinement 类方法可克服。
- **边界**：全能力恢复仍远；超人模型监督是开放问题——作者谨慎表述"feasible to make empirical progress today"，非声称已解决。

## 2. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 07 目标约束+可验证执行 | 弱监督者（人）能否有效约束强模型（超人 AI）是"目标约束不可放弃"的极限情形 | 强命中且是边界警示 |

## 3. 本仓对照与 RD 判定（高价值）

- **"终局裁定权在用户"的可靠性边界（关键）**：本仓把裁定权交用户，但 W2S 警示——当被裁定系统远强于裁定者时，naive 裁定会让强系统"学会弱裁定者的错误"而非真正对齐。≡ 本仓"人不是可靠裁判者"宪法层论证 + MASTER 发现三"用户判断独立/技能保真"——**裁定权在用户是必要条件但非充分：还需裁定者具备独立判断与验证技能**。W2S 提供"弱监督极限"的技术类比支撑。
- **"naive 受限于弱模型、refinement 可克服"≡ 本仓"机制化抗偏向而非靠直觉"**：W2S 中辅助置信损失/表征 refinement 能把 weak→strong 从"学错误"变"超监督者"≡ 本仓"入口强制三件套、预注册、受控枚举、给对立面最佳论证"——**用结构化机制提升弱裁定者的有效性**，而非指望其天然正确。
- **"强模型超弱监督者但远未恢复全能力"≡ 本仓"不自封/证据强度分级"**：即便有正向泛化也不夸大，作者明言"far from full recovery"≡ 本仓"不夸大收益、诚实标注边界、假阴性自纠"。
- **"置信损失改善"≡ R39 行为校准**：W2S 的 auxiliary confidence loss ≡ R39「置信须 calibrated、proper scoring rule」——两源共同指向"校准的置信表达"是弱监督有效性的关键，支撑本仓"证据强度分级"。
- **编号自纠 ≡ 检查手段不自骗**：初记 2312.10093 错误，一手检索更正——延续 R27（SFT>RL 方向自纠）、R28（三假设撤回）同类纪律，如实留痕。
- **诚实边界（不可外推）**：W2S 是 2023 GPT-4 系列类比实验，非真实超人模型；机制理论仍在演进；本仓不调 LLM/不改权威态（token 真值 0）→ **范畴外，不代码化**，仅沉淀知识。
- **新记录缺口（不代码化）**：「弱裁定者有效性」已被本仓"人不是可靠裁判者 + 用户判断独立 + 机制化抗偏向"覆盖，W2S 属极限类比支撑，**非真缺项、不新增探针**。
- 范畴外（不代码化）：模型代号、置信损失/正则化/表征 kernel、arXiv 编号与机制论文编号、NLP/chess/RM 任务名。

## 4. 边界声明

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。未改权威态/未自封等级/未推 GitHub。终局裁定权在用户。
