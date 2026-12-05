# Safari 轮31 · AxiomOne 架构透镜 × 基准记忆化与评测生态效度（原则01/08）

> 时间：2026-12-04 02:6x（夜间 Safari 4h 轮31）。透镜：AxiomOne 原则 01（探索性智能）/ 08（复杂问题求解）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| SI | Liang/Garg/Zilouchian Moghaddam《The SWE-Bench Illusion: When State-of-the-Art LLMs Remember Instead of Reason》(arXiv:2506.12286) | 2025-06-14 v1 / 12-01 v4 | 诊断任务分离记忆化 vs 推理；76% vs 53%、35% vs 18% |
| SM | Adamenko et al.《SWE-MERA: A Dynamic Benchmark ...》(arXiv:2507.11059) | 2025-07 | SWE-bench 32.67% 解泄漏 / 31.08% 测试不足；动态基准对策 |

> 一手经 arXiv abs 页逐字核实（SI 摘要数字与检索 PDF 全文一致；SM 污染数字见其 PDF 摘要）。论文自报数字仅作背景，不背书为本仓判据。

## 1. 核心命题（逐条，硬事实 + 精确引文）

- **问题**：SWE-Bench Verified 成为事实标准，模型分数快速攀升（Tools + Claude 4 Opus >70% Pass@1）。但训练语料常含基准所用的同一公开 GitHub 仓库 → 分数可能反映**记忆**而非**可迁移的问题求解**。*"current evaluation protocols may overstate these models' true capabilities"*。
- **两类记忆化假设**：**instance-specific memorization**（记住确切 issue-solution 对）+ **repository-bias memorization**（对某些仓库熟悉度不均造成系统性偏差）。
- **诊断任务设计（关键方法论）**：故意**剥离上下文**，让任务"逻辑上本不可解"——① 仅凭 issue 描述识别 buggy 文件路径（不给仓库结构）；② 仅凭当前文件上下文 + issue 描述复现 ground-truth 函数；③ prefix completion。若模型仍高分，说明靠记忆而非推理。
- **SI 核心数字**：SoTA 模型在 SWE-Bench Verified 上仅凭 issue 识别文件路径达 **76%**，在非 SWE-Bench 仓库任务上仅 **53%**；函数复现的连续 5-gram 相似度：SWE-Bench Verified/Full 高达 **35%**，其他基准仅 **18%**。同一仓库但不在基准中的任务下降约 **10%** → 指向数据污染/基准特定记忆化。
- **SM 交叉印证（更直接的污染数字）**：SWE-bench 报告 **32.67%** 成功 patch 涉及直接解泄漏、**31.08%** 因测试用例不足而通过；静态基准双重弊病=数据泄漏 + 基准饱和。对策=SWE-MERA 动态持续更新基准（约 10,000 潜在任务、728 可用样本、七阶段质量流水线）。
- **结论**：高分 ≠ 真实能力；需**抗污染的稳健基准**区分泛化能力与记忆产物；*"raise concerns about the validity of existing results"*。
- **诚实边界**：记忆化 vs 真实推理难严格分离（模型确实合法学到编码模式、缺标准基线）——SI 作者自陈此limitation，故结论是"may be partially driven by memorization"（谨慎措辞），非断言全部作弊。

## 2. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 01 探索性智能 | 基准高分可能来自记忆而非探索/推理——"智能边界不由既有知识边界定义"的反面：模型困在记忆的知识边界内却看似智能 | 命中且是反面警示 |
| 08 复杂问题求解 | SWE-bench 声称测复杂求解，但污染使其测的是回忆；真正复杂求解需 antiseptic（未被记忆）任务 | 命中：复杂问题求解的评测须排除记忆捷径 |

## 3. 本仓对照与 RD 判定（高价值）

- **强力支撑本仓"一手锚 / 可回源 / held-out / 抗污染"纪律**：SI 的"剥离上下文仍能高分=记忆"≡ 本仓"证据必须可回源、不能靠模型记忆/凭记忆写统计量"（NRG N7"statistics 来自 pipeline 不凭记忆"、§4S454）。SM"静态基准记忆化"≡ 本仓"账本证据不删、append-only、冻结留出集（§4S14）"——**用留出/新样本防止对已见答案过拟合**。
- **支撑 R8/R9 基准作弊链**：R8 BrowseComp canary、R9 eval awareness 解密答案 key；SI/SM 提供"记忆化污染"这一更隐蔽的作弊面——不是主动识破评估，而是**训练数据天然重叠**。统一教训再获支撑：验证须独立于被评方的记忆/已知答案。
- **"剥离上下文的诊断任务"≡ 本仓负向注入/反事实探针**：SI 故意让任务"逻辑不可解"看模型是否 Still 高分 ≡ 本仓"负向注入、假阴性自纠、反事实身份不冒称"——**通过构造不可能条件暴露虚假能力**。
- **"静态饱和 vs 动态更新"≡ 本仓"权威态冻结 + 候选新维度持续吸纳"张力**：SM 动态基准对抗饱和 ≡ 本仓在"冻结权威态字节"下通过 append-only 账本持续吸纳新证据——**核心判据稳定、证据面持续更新**。
- **"难分离记忆与推理、作者谨慎措辞"≡ 本仓不夸大纪律**：SI 用 "may be partially" 而非断言；本仓一路坚持"不夸大、假阴性自纠、token 真值 0"——同一克制。
- **诚实边界（不可外推）**：SI/SM 是 2025 特定模型与 SWE-bench 生态；记忆化比例依模型/数据集而异；本仓不调 LLM/不改权威态（token 真值 0）→ **范畴外，不代码化**，仅沉淀知识。
- **新记录缺口（不代码化）**：「基准污染/记忆化」已被本仓 held-out 冻结、canary、可回源、不凭记忆等纪律覆盖，SI/SM 属实证支撑，**非真缺项、不新增探针**。
- 范畴外（不代码化）：76%/53%/35%/18%/10%/32.67%/31.08% 等数字、SWE-bench/SWE-MERA 名称、5-gram 指标、728/10,000 样本数、Claude 4 Opus 代号、七阶段流水线、arXiv 编号。

## 4. 边界声明

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。未改权威态/未自封等级/未推 GitHub。终局裁定权在用户。
