# Safari 轮45 · AxiomOne 架构透镜 × ReAct 推理-行动闭环（原则03/07）

> 时间：2026-12-06 03:0x（夜间 Safari 2h 轮45）。透镜：原则 03（可靠自主闭环）+ 07（可验证执行）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| RE | Yao/Zhao/Yu/Du/Shafran/Narasimhan/Cao《ReAct: Synergizing Reasoning and Acting in Language Models》(arXiv:2210.03629 v3, ICLR'23) | 2022-10-06 / 2023-03-10 | 推理轨迹与任务行动交错生成；thought/action/observation 循环 |

> 一手经 arXiv abs 核实。数字 self-reported 仅作背景。

## 1. ReAct 核心命题（逐条）

- **问题**：LLM 的 reasoning（CoT）与 acting（行动计划）此前是分开研究的两个主题。
- **方法**：*"generate both reasoning traces and task-specific actions in an interleaved manner"*——推理轨迹帮助模型 induce/track/update 行动计划并处理异常；行动让模型与外部源（知识库/环境）接口以收集更多信息。
- ** synergy 双向**：推理→更好的行动；行动→外部信息→反哺推理。
- **克服 CoT 缺陷**：*"ReAct overcomes issues of hallucination and error propagation prevalent in chain-of-thought reasoning by interacting with a simple Wikipedia API"*——通过外部 API 打破 CoT 的幻觉与错误传播。
- **数字**：ALFWorld 绝对成功率 +34%、WebShop +10%（对比 imitation/RL），仅用 1-2 个 in-context 示例；HotPotQA/Fever 用 Wikipedia API 克服幻觉；可解释性与可信度优于无推理/无行动基线。
- **边界**：ICLR'23 camera ready；特定环境/基准，非本仓判据。

## 2. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 03 可靠自主闭环 | thought→action→observation→thought 的显式循环，observation 来自真实外部反馈 = 纠偏闭环 | 强命中 |
| 07 可验证执行 | 行动接外部 API，推理可被 observation 校验，打破纯 CoT 的不可验证幻觉 | 命中 |

## 3. 本仓对照与 RD 判定

- **"外部 observation 打破 CoT 幻觉/错误传播"≡ 本仓"验证独立于生成 + 一手取证"**：ReAct 的关键不是"多想"，而是**让外部真实反馈介入打断错误链** ≡ 本仓"一手取证、验证者独立于生成、不采信 self-reported"——**闭环必须有外部锚点，否则推理自我强化错误**。这直接支撑本仓 KB-META01/KB-RSI07。
- **"reasoning+acting 交错"≡ 本仓"判据与动作分离"**：ReAct 把"想"（reasoning）与"做"（action）显式分轨 ≡ 本仓 gate 的判定（verdict）与执行（consumed=False）分离、六字段固定——**思考不自动等于执行、执行不自动等于判定**。
- **"1-2 in-context 示例即超越 imitation/RL"≡ 本仓原则05 混合计算效率**：用少量示例 + 外部工具达到超越专门训练方法的效果 ≡ 本仓"不最大化模型规模而最大化单位算力有效产出"——**架构（工具接口+闭环）放大了单模型产出**。
- **"错误传播"≡ 本仓 §4ge 群体误差相关 + R32 MAS 失败**：ReAct 指出 CoT 的错误传播问题，外部 observation 是解法之一 ≡ 本仓对"误差在链/群体中放大"的持续关注——**闭环接口的隔离价值**。
- **诚实边界（不可外推）**：+34%/+10% 是 2022-2023 特定基准 self-reported；本仓不跑 agent 环境、不改权威态（token 真值 0）→ **范畴外，不代码化**。
- **新记录缺口**：「推理-行动闭环 + 外部反馈打破错误链」已由 §4S497 VerifyMAS（三方验证）、`evaluator_independence_honesty`、本轮 Dex 持久化探针以不同用途覆盖，ReAct 属架构先例，**非真缺项、不新增探针**。
- 范畴外（不代码化）：+34%/+10% 数字、Wikipedia API/HotPotQA/ALFWorld/WebShop 任务名、prompt 模板。

## 4. 边界声明（固定六字段）

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。

全程：未装/执行外部代码、未改权威态、账本既有证据仅追加、未解锁 GATED、未注册 _LAZY、未改被评 judge、未自封 L3/L5、未开 WMA、未删仓；token 真值全 0 未外泄；遵用户"Safari 期间不推 GitHub"。终局裁定权在用户。
