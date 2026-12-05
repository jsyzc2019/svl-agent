# Safari 轮43 · AxiomOne 架构透镜 × Voyager 终身技能库与可验证自改进（原则03/04/07）

> 时间：2026-12-06 02:4x（夜间 Safari 2h 轮43）。透镜：原则 03（可靠自主闭环）+ 04（持久智能）+ 07（可验证执行）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| VY | Wang/Xie/Jiang/Mandlekar/Xiao/Zhu/Fan/Anandkumar《Voyager: An Open-Ended Embodied Agent with Large Language Models》(arXiv:2305.16291 v2) | 2023-05-25 提交 / 2023-10-19 修订 | 首个 LLM 驱动的 Minecraft 终身学习 agent：自动课程+技能库+迭代提示 |

> 一手经 arXiv abs 全文核实。数字为论文 self-reported，仅作背景不背书。

## 1. Voyager 核心命题（逐条）

- **定位**：*"the first LLM-powered embodied lifelong learning agent in Minecraft that continuously explores the world, acquires diverse skills, and makes novel discoveries without human intervention"*。
- **三组件**：
  1. *"an automatic curriculum that maximizes exploration"*（自动课程最大化探索）；
  2. *"an ever-growing skill library of executable code for storing and retrieving complex behaviors"*（不断增长的**可执行代码**技能库，存取复杂行为）；
  3. *"an iterative prompting mechanism that incorporates environment feedback, execution errors, and self-verification for program improvement"*（迭代提示：**环境反馈 + 执行错误 + 自验证**共同改进程序）。
- **黑箱查询**：*"interacts with GPT-4 via blackbox queries, which bypasses the need for model parameter fine-tuning"*——不微调权重。
- **技能特性**：*"temporally extended, interpretable, and compositional, which compounds the agent's abilities rapidly and alleviates catastrophic forgetting"*——时间延展、可解释、可组合，**能力复合增长 + 缓解灾难性遗忘**。
- **招牌数字**：3.3× unique items、2.3× travel distance、解锁 tech tree 里程碑快至 15.3×（对比 prior SOTA）。
- **迁移**：学到的技能库能在**新 Minecraft 世界**从零解新任务，其他技术难以泛化。
- **开源**：full codebase and prompts（voyager.minedojo.org）。

## 2. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 03 可靠自主闭环 | 迭代提示把"环境反馈+执行错误+自验证"纳入程序改进 = 持续纠正偏差的闭环 | 强命中 |
| 04 持久智能 | 可执行代码技能库 ever-growing + 可组合复合 → "每次成功执行成为未来能力基础"的最纯粹实例 | 强命中 |
| 07 可验证执行 | self-verification 作为程序改进的显式输入；技能是可执行代码（可跑可验）而非模糊记忆 | 命中 |

## 3. 本仓对照与 RD 判定

- **"技能库=可执行代码，可组合复合"≡ 本仓 skill 文件与探针库的分离**：Voyager 把能力沉淀为可执行 code skill（可复用/可组合/可解释）≡ 本仓 `skills/` 与只读探针模块（每个探针是独立的、可 selfcheck 的可执行声明）——**能力以可验证的显式单元沉淀，而非隐式权重**。这是"架构决定智能如何被应用"的强证据。
- **"迭代提示 = 环境反馈+执行错误+自验证"≡ 本仓反向注入+selfcheck+live_shots 三件套**：Voyager 靠三类信号改进程序 ≡ 本仓每轮探针要 selfcheck（自验）+ live_shots（现场景）+ 反向注入（错误信号）——**改进必须有多源反馈，单一自评不足**。
- **"alleviates catastrophic forgetting"≡ 本仓 append-only 不删改**：技能库只增不替换复合 ≡ 本仓账本 append-only、冻结锚点、历史不可篡改——**累积式而非覆盖式演进**。
- **"黑箱查询不微调"≡ 本仓不调模型改旁路**：Voyager 不碰 GPT-4 权重 ≡ 本仓不改权威内核、只加只读探针——范畴不同的同构纪律。
- **诚实边界（不可外推）**：3.3×/2.3×/15.3× 是 2023 Minecraft 特定任务 self-reported；技能库迁移泛化是受限世界结论；本仓不做 embodied agent、不改权威态（token 真值 0）→ **范畴外，不代码化**。
- **新记录缺口**：「持久可执行技能库 + 自验证改进」在本仓由 skill 体系 + `self_evolving`/`aei_verification`/`session_continuity` 以不同用途覆盖，Voyager 属架构先例，**非真缺项、不新增探针**。
- 范畴外（不代码化）：技能库 embedding 检索细节、自动课程算法、Minecraft 任务名与倍率数字。

## 4. 边界声明（固定六字段）

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。

全程：未装/执行外部代码、未改权威态、账本既有证据仅追加、未解锁 GATED、未注册 _LAZY、未改被评 judge、未自封 L3/L5、未开 WMA、未删仓；token 真值全 0 未外泄；遵用户"Safari 期间不推 GitHub"。终局裁定权在用户。
