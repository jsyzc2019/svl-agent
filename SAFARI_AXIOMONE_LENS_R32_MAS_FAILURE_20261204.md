# Safari 轮32 · AxiomOne 架构透镜 × 多智能体失败模式与"分工≠正确"（原则02/03）

> 时间：2026-12-04 03:0x（夜间 Safari 4h 轮32）。透镜：AxiomOne 原则 02（分层自治与任务治理）/ 03（可靠自主闭环）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| MS | Cemri/Pan/Yang et al.《Why Do Multi-Agent LLM Systems Fail?》(arXiv:2503.13657, UC Berkeley) | 2025-03-17 v1 / 10-26 v3 | MAST：14 失败模式/3 类，κ=0.88；MAS 增益常不及单 agent/best-of-N |

> 一手经 arXiv abs v2 + PDF 全文（检索直读）核实，含分类占比、失败率、标注方法。论文自报数字仅作背景，不背书为本仓判据。

## 1. MS 核心命题（逐条，硬事实 + 精确引文）

- **反直觉起点**：*"Despite enthusiasm for Multi-Agent LLM Systems (MAS), their performance gains on popular benchmarks are often minimal compared with single-agent frameworks or simple baselines like best-of-N sampling."*——与 R2（Anthropic orchestrator 90.2% 成功案例）形成对照：**成功案例不等于 MAS 普遍可靠**。
- **失败率**：7 个 SOTA 开源 MAS 上 **41%–86.7% 失败率**（MetaGPT 60%、ChatDev 66.7%、HyperAgent 74.7%、AppWorld 86.7%、AG2 41%、Magentic-One 62%——不同基准不可直接比较）。
- **MAST 分类法（首个实证基础）**：7 框架 / 200+ 任务 / 6 专家标注 → **14 失败模式 / 3 大类**，Cohen's κ=**0.88**（高一致性）。三类=① 系统设计问题（specification/system design）② 智能体间失配（inter-agent misalignment）③ 任务验证（task verification）。MAST-Data 1600+ 标注 trace。
- **具体失败模式（PDF 全文占比）**：step repetition 15.7%（重复步=原地打转，呼应 R/§4S452 SRI V3 去重）、unaware of termination conditions 12.4%、disobey task specification 11.8%、conversation reset 2.2%、loss of conversation history 2.8%、fail to ask for clarification 6.8%。系统设计类占 44.2%、智能体间失配类占 32.3%。
- **跨模型/任务**：分析 GPT-4、Claude 3、Qwen2.5、CodeLlama × coding/math/general agent 任务——失败模式跨模型存在。
- **验证类失败最关键（对本仓）**：第 3 类 "task verification" 失败指 agent 未正确验证/提前宣布完成——直接对应本仓"绿从 run 算、不自封、planted bug 证伪"纪律。
- **缓解需更复杂方案**：*"identified failures require more complex solutions"*——作者给 roadmap 而非银弹；LLM-as-a-Judge pipeline（与人工高一致）用于可扩展标注，但 judge 本身可靠性见 R29。
- **题记**：*"Successful systems all work alike; each failing system has its own problems."*（仿托尔斯泰）——失败模式多样，须分类治理而非一刀切。

## 2. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 02 分层自治与任务治理 | MAS 的"分工/编排"若规格不清、角色违抗、 terminates 不明 → 分层自治失效；"简单任务自动化，复杂任务受控自主"需受控机制落地 | 强命中：分层自治的失败面被实证分类 |
| 03 可靠自主闭环 | step repetition（无进展循环）、任务验证失败（未真验证就结束）直接破坏 Goal→Plan→Execute→Verify→Detect→Correct 闭环 | 强命中：闭环 Detect/Correct 环节失效是 MAS 主要失败源 |

## 3. 本仓对照与 RD 判定（高价值）

- **对照 R2 的成功案例，形成"成功-失败"双面证据**：R2 Anthropic orchestrator 90.2% 是精心设计的单案例；MS 显示一般 MAS 41%–86.7% 失败——**印证本仓"不凭单个漂亮数字下结论、须看失败模式与可复现性"**纪律。跨来源平衡。
- **MAST"任务验证失败类"≡ 本仓 PXE/RGI 核心**：*"task verification"* 失败≡ 本仓"灯从 run 算、holds 须 planted bug 失败过一次、finish 拒无法证明收尾"——多智能体最易在"没真验证就宣称完成"处崩，本仓探针族正是对此的制度化防御。
- **step repetition ≡ 本仓 SRI V3 去重 / 循环闭合性探针**：15.7% step repetition≡ 本仓"去重 cache 防原地打转"（§4S452）、"循环闭合性拆解探针"（§4S513）——同一失败模式的跨来源印证。
- **"unaware of termination conditions"≡ 本仓 stopped/abstain 边界**：12.4% 不知终止条件≡ 本仓受控枚举、abstain 回退、RECALL_PROBE 等"知道何时停"机制——终止条件是可靠闭环的必备件。
- **"LLM-as-a-Judge pipeline 标失败"但其可靠性见 R29**：MS 用 judge 扩展标注（κ 与人工高一致），而 R29 证 judge 有位置/冗长偏差——**工具的可靠性须被独立验证**，两层证据互相约束，支撑本仓"验证者可信度"意识。
- **"失败模式多样、需分类治理"≡ 本仓不追求单一银弹**：本仓以探针族逐维覆盖而非一个大分数，呼应 MAST"14 模式分类"——**分而治之优于笼统评分**。
- **诚实边界（不可外推）**：MS 是 2025 特定 7 框架/6 模型，失败率依基准不可直接比较；本仓不运行外部 MAS/不改权威态（token 真值 0）→ **范畴外，不代码化**，仅沉淀知识。
- **新记录缺口（不代码化）**：MAST 三类失败已被本仓 PXE（验证）、SRI（去重）、终止边界探针等覆盖，MS 属实证支撑，**非真缺项、不新增探针**。
- 范畴外（不代码化）：41%–86.7%/44.2%/32.3%/15.7%/12.4%/11.8%/κ=0.88/1600+ 等数字、框架名（MetaGPT/ChatDev/HyperAgent 等）、模型代号、LLM-as-a-Judge 流水线、arXiv:2503.13657 编号。

## 4. 边界声明

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。未改权威态/未自封等级/未推 GitHub。终局裁定权在用户。
