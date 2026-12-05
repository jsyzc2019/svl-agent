# Safari 轮38 · AxiomOne 架构透镜 × 宪法分类器与防御的诚实封顶（原则05/07）

> 时间：2026-12-04 03:2x（夜间 Safari 4h 轮38）。透镜：AxiomOne 原则 05（混合计算架构：路由/分流护栏）/ 07（目标约束自治与可验证执行）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| CC | Anthropic《Constitutional Classifiers: Defending against universal jailbreaks》+ 更新 | 2025-01 发布 / 02-13 live demo 结果 | 宪法驱动合成数据训练输入/输出分类器；成本/拒答权衡；live demo 仍被攻破 |
| ASL3 | Anthropic《AI Safety Level 3 Deployment Safeguards Report》 | 2025 | block 99.7%；rapid response 20× 攻击下降（11%→0.53%）；诚实局限 |

> 一手经 Anthropic 官方页面检索直读核实，含精确数字与更新记录。官方自报数字仅作背景，不背书为本仓判据。

## 1. 核心命题（逐条，硬事实 + 精确引文）

- **方法**：Constitutional Classifiers 基于与 Constitutional AI 类似的过程——用一份 constitution（定义允许/禁止内容类别，如"芥末配方允许、芥子气配方禁止"）驱动 Claude 生成大量合成 prompts/completions，经多语言翻译、已知越狱风格变换增强，训练输入/输出分类器检测并阻断有害内容；另用承包商生成的良性 query 训练以抑制过度拒答。
- **成本/拒答权衡（诚实数字）**：启用分类器后拒答率仅微升 **0.38%**（5,000 对话随机样本中**统计不显著**）；计算开销中度上升 **23.7%**。ASL3 报告：对 25 个有害生物问题 + 10K 评估集，阻断 **99.7%** prompts/completions；release-candidate 达 **98.3%**（旧系统 93.1%）。
- **Rapid response（快速迭代防御）**：用 jailbreak proliferation（让 LM 生成已报告越狱的变体）生成新训练数据；在 ~16,000 外部红队 prompt 上按时间对半分，用前半变体训练使后半攻击成功率**降 20×（11%→0.53%）**；新建分类器 30–40 分钟、评估 1–2 小时。诚实标注误报回升（GPQA-bio 17.9%→21.5%）。
- **诚实封顶（最关键）**：官方明言分类器*"may not prevent every universal jailbreak"*，建议配合互补防御。**Live demo（2025-02-03→02-10，Claude 3.5 Sonnet，聚焦化武）结果：339 名越狱者、30 万+ 对话、约 3,700 小时集体红队，最终 1 名越狱者用 universal jailbreak 对全部 8 个问题取得详细答案**——官方公开披露攻破事实，不自称"无法攻破"。
- **框架背景**：属于 Responsible Scaling Policy 的 ASL-3 部署标准；bug bounty 最高 $25,000 征集 universal jailbreak，邀请制、多轮迭代（Claude 3.7/Opus 4）。
- **Constitutional AI 同源（Claude's constitution）**：constitution 显式、可检查、可迭代——*"we can easily specify, inspect, and understand the principles"*；作者诚实*"our current constitution is neither finalized nor is it likely the best it can be"*，欢迎批评迭代。

## 2. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 05 混合计算架构 | 输入/输出分类器作为"护栏分流层"——主模型 + 分类器路由，用适度算力换安全性 | 命中：护栏层的算力/效果权衡 |
| 07 目标约束+可验证执行 | 把约束写成显式 constitution 并可迭代；防御经红队实证而非自封 | 强命中 |

## 3. 本仓对照与 RD 判定（高价值）

- **"live demo 被攻破仍公开"≡ 本仓"不自封等级/诚实封顶/假阴性自纠"红线**：Anthropic 顶级安全系统经 3,700 小时红队仍被 1 人攻破，官方如实披露——**最强跨来源支撑**：任何防御都不能自封"绝对安全/已解决"。本仓"never_self_declare_L5、不夸大、诚实标注证据强度、token 真值 0"与之同构。
- **"宪法显式可检查可迭代"≡ 本仓"六字段边界/红线显式每段复述/append-only"**：CC 把原则写成 inspectable constitution；本仓把边界写成固定六字段 + 权威态冻结 + 账本每段边界声明——**约束显式化 + 可回源 + 可迭代**的共同治理哲学。
- **"rapid response 用变体增殖训练、20× 下降"≡ 本仓"负向注入/对抗样本/跨条件重测"**：CC 用已发现越狱的变体持续增训 ≡ 本仓负向注入、假阴性自纠、对抗判据审计——**以已知失败生成新训练/判据样本，而非一次性防御**。
- **"成本/拒答权衡的数字诚实（0.38% 不显著、23.7%、误报回升）"≡ 本仓"报告代价、不隐瞒副作用"**：官方如实给出开销与误报回归——呼应本仓"不夸大收益、如实记录副作用/自纠"。
- **"建议配合互补防御"≡ 本仓"多层防御而非单点银弹"**：与 R23（攻防共同演化）、R37（约束隔离 + 完整性检查）同向——单点防御不足，须纵深。
- **诚实边界（不可外推）**：CC/ASL3 是 Anthropic 特定系统与威胁模型（CBRN），数字依设定；本仓不部署其分类器/不改权威态（token 真值 0）→ **范畴外，不代码化**，仅沉淀知识。
- **新记录缺口（不代码化）**：「防御诚实封顶/约束显式化」已被本仓不自封 + 边界显式 + 分层防御覆盖，CC 属实证支撑，**非真缺项、不新增探针**。
- 范畴外（不代码化）：0.38%/23.7%/99.7%/98.3%/20×/11%→0.53%/339/30 万/3,700 小时/$25,000 数字、模型代号、constitution 内容、bug bounty 流程、ASL-3 术语。

## 4. 边界声明

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。未改权威态/未自封等级/未推 GitHub。终局裁定权在用户。
