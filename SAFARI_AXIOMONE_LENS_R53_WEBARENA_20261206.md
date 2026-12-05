# Safari 轮53 · AxiomOne 架构透镜 × WebArena 真实网页长程任务（原则08/07）

> 时间：2026-12-06（夜间 Safari 2h 轮53）。透镜：原则 08（复杂问题求解）+ 07（可验证执行）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| WA | Zhou/Xu/Zhu et al.《WebArena: A Realistic Web Environment for Building Autonomous Agents》(arXiv:2307.13854 v4) | 2023-07-25 / 2024-04-16 | 真实可复现网页环境；GPT-4 端到端成功率 14.41% vs 人类 78.24% |

> 一手经 arXiv abs 核实。数字 self-reported 仅作背景。

## 1. WebArena 核心命题（逐条）

- **问题**：当前 agent 在简化合成环境中测试，与真实世界脱节（disconnect with real-world scenarios）。
- **环境**：*"fully functional websites from four common domains: e-commerce, social forum discussions, collaborative software development, and content management"*——四个真实域（电商/社交论坛/协作开发/内容管理），配工具（地图）+ 外部知识库（用户手册）。
- **任务**：*"diverse, long-horizon, and designed to emulate tasks that humans routinely perform on the internet"*——多样、长程、模拟人类日常上网任务；评测**功能正确性**（functional correctness）。
- **招牌数字**：最佳 GPT-4 agent 端到端成功率 **14.41%**，远低于人类 **78.24%**。
- **结论**：*"current state-of-the-art large language models are far from perfect performance in these real-life tasks"*——SOTA 远不完美，需更鲁棒 agent。
- **边界**：v4；四个特定域；功能正确性评测（非主观）；GPT-4 特定时点。

## 2. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 08 复杂问题求解 | 真实长程网页任务是"解他人不能解之题"的硬测试；14.41% 暴露巨大差距 | 强命中（反面警示） |
| 07 可验证执行 | 功能正确性可自动判定（任务完成与否）——真实环境的客观验证锚点 | 命中 |

## 3. 本仓对照与 RD 判定

- **"合成环境 vs 真实世界的 disconnect"≡ 本仓"存在≠有效性、声明不可自证"**：WebArena 揭示"在简化环境表现好 ≠ 真实任务能成"≡ 本仓 KB-META01/KB-RSI07——**代理指标（proxy）与实际目标（gold）之间有 gap**。呼应 R28（reward model overoptimization 的 proxy-gold gap）、R31（benchmark 记忆化高分≠能力）。
- **"14.41% vs 78.24% 巨大差距"≡ 本仓"不自封 L5、生产级复审不重跑不放行"**：SOTA 在真实任务远不完美 ≡ 本仓"声明自洽 ≠ 真有能力、存在 ≠ 有效性"——**坚决不把 benchmark/声明当生产放行依据**。
- **"功能正确性可自动判定"≡ 本仓"验证须客观锚点"**：WebArena 用功能正确性做客观验证 ≡ 本轮 R51 ToolEval/R50 LATS 外部环境反馈/R45 ReAct 外部 API——**一节多源收敛到"验证要客观可判定"**。
- **"长程任务"≡ 本轮 Dex 持久执行 + R52 AgentBench 长程障碍**：长程可靠性三源（WebArena 长程任务/AgentBench 长程推理障碍/Dex 长等待持久执行）共同指向**架构层的长程能力是瓶颈**。
- **诚实边界（不可外推）**：14.41%/78.24% 是 2023-2024 特定网页环境 self-reported；本仓不做网页 agent、不改权威态（token 真值 0）→ **范畴外，不代码化**。
- **新记录缺口**：「真实环境长程任务 + 功能正确性验证」由 R52 AgentBench + 本轮 Dex + R28/R31 覆盖，WebArena 属真实环境先例，**非真缺项、不新增探针**。
- 范畴外（不代码化）：14.41%/78.24% 数字、四域清单、功能正确性判定实现。

## 4. 边界声明（固定六字段）

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。

全程：未装/执行外部代码、未改权威态、账本既有证据仅追加、未解锁 GATED、未注册 _LAZY、未改被评 judge、未自封 L3/L5、未开 WMA、未删仓；token 真值全 0 未外泄；遵用户"Safari 期间不推 GitHub"。终局裁定权在用户。
