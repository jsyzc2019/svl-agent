# Safari 轮52 · AxiomOne 架构透镜 × AgentBench 多维 agent 评测（原则03/08）

> 时间：2026-12-06（夜间 Safari 2h 轮52）。透镜：原则 03（可靠自主闭环）+ 08（复杂问题求解）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| AB | Liu/Yu/Zhang et al.《AgentBench: Evaluating LLMs as Agents》(arXiv:2308.03688 v3, ICLR'24) | 2023-08-07 / 2025-10-04 | 8 环境多维基准评测 LLM-as-Agent；识别失败主因 |

> 一手经 arXiv abs 核实。数字 self-reported 仅作背景。

## 1. AgentBench 核心命题（逐条）

- **需求**：*"an urgent need to quantitatively evaluate LLMs as agents on challenging tasks in interactive environments"*。
- **基准**：*"8 distinct environments to assess LLM-as-Agent's reasoning and decision-making abilities"*——8 个不同环境。
- **发现**：顶级商用 LLM 在复杂环境中 agent 能力强，但与 ≤70B 开源模型有**显著性能差距**。
- **失败主因**：*"poor long-term reasoning, decision-making, and instruction following abilities are the main obstacles for developing usable LLM agents"*——长程推理/决策/指令遵循差是主要障碍。
- **改善**：改善指令遵循 + 高质量多轮对齐数据训练可提升 agent 性能；**代码训练对不同 agent 任务影响矛盾**（ambivalent）——反直觉，非"代码训练一定好"。
- **边界**：ICLR'24；v3（2025-10 修订）；8 环境特定；开源模型差距是 2023-2025 时点结论。

## 2. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 03 可靠自主闭环 | "poor long-term reasoning/decision-making"是闭环失效的核心——长程纠偏能力不足 | 强命中（反面警示） |
| 08 复杂问题求解 | 8 环境覆盖多域复杂任务；分工≠正确（开源模型差距） | 命中 |

## 3. 本仓对照与 RD 判定

- **"长程推理/决策/指令遵循是主要障碍"≡ 本仓原则03 的核心命题**：AxiomOne 原则03"自治本质=持续纠正行动与目标偏差"——AgentBench 实证"长程能力差"正是**闭环在长时间跨度上失效**的表现 ≡ 本仓 §4S395 PD-1 长程心跳、`temporary_authorization_window`（授权窗口可日落）、账本 append-only 抗长程遗忘——**长程可靠性是架构问题，不是模型问题**。
- **"代码训练影响矛盾（ambivalent）"≡ 本仓"不预设单一机制必然有效"**：AgentBench 反直觉发现代码训练对不同任务影响相反 ≡ 本仓"机制增量隔离、等预算对照、不夸大单一机制"——**没有普适有益的机制，须逐场景实证**。呼应 R28（Goodhart/proxy-gold gap）、R32（分工≠正确）。
- **"开源 vs 闭源显著差距"≡ 本仓"不靠体量蛮力"的反面参照**：差距存在但本仓纪律是"最大化单位算力产出"（原则05）≠ 追模型规模 ≡ R49 phi-1（小模型胜大模型）、R33（test-time 效率）——**差距激励架构创新而非单纯堆规模**。
- **"高质量多轮对齐数据改善"≡ 本仓"输入质量决定输出可靠性"**：呼应 R49 教科书质量、R37 治理衰减、§4S501 保留原始日志——**喂什么决定守什么**。
- **诚实边界（不可外推）**：8 环境/开源差距是特定时点 self-reported；本仓不跑 agent benchmark、不改权威态（token 真值 0）→ **范畴外，不代码化**。
- **新记录缺口**：「长程 agent 可靠性评测」由 R53 WebArena + 本轮 Dex（持久执行）+ §4S395 PD-1 覆盖，AgentBench 属评测先例，**非真缺项、不新增探针**。
- 范畴外（不代码化）：8 环境清单、开源/闭源数字、多轮对齐数据细节。

## 4. 边界声明（固定六字段）

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。

全程：未装/执行外部代码、未改权威态、账本既有证据仅追加、未解锁 GATED、未注册 _LAZY、未改被评 judge、未自封 L3/L5、未开 WMA、未删仓；token 真值全 0 未外泄；遵用户"Safari 期间不推 GitHub"。终局裁定权在用户。
