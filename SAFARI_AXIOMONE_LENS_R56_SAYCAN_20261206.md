# Safari 轮56 · AxiomOne 架构透镜 × SayCan 可供性接地（原则02/05/07）

> 时间：2026-12-06（夜间 Safari 2h 轮56）。透镜：原则 02（分层自治）+ 05（混合计算）+ 07（可验证执行）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| SC | Ahn/Brohan/Brown et al.《Do As I Can, Not As I Say: Grounding Language in Robotic Affordances》(arXiv:2204.01691 v2, Google) | 2022-04-04 / 2022-08-16 | LLM 提供高层语义 + 预训练技能价值函数接地可行性；brain-hands 解耦经典一手 |

> 一手经 arXiv abs 核实。结论为论文原文，仅作背景。

## 1. SayCan 核心命题（逐条）

- **问题**：LLM 编码丰富语义知识，但*"lack real-world experience"*——让 LLM 描述"如何清理溢出"叙述合理，但对特定 robot 在特定环境未必可执行。
- **方法**：*"provide real-world grounding by means of pretrained skills, which are used to constrain the model to propose natural language actions that are both feasible and contextually appropriate"*——用预训练技能接地，约束 LLM 只提出**可行且情境适当**的动作。
- **brain-hands 分工**：*"The robot can act as the language model's 'hands and eyes,' while the language model supplies high-level semantic knowledge"*——机器人做手脚眼，LLM 供高层语义。
- **价值函数接地**：*"value functions associated with these skills provide the grounding necessary to connect this knowledge to a particular physical environment"*——技能的价值函数把知识连到具体环境。
- **标题命题**：*"Do As I Can, Not As I Say"*——做我能做的，非我说的（可行性约束高于语言意愿）。
- **验证**：真实机器人任务，能完成长程、抽象、自然语言指令；含 LM size 消融、CoT prompting、多语言。
- **边界**：v2；机器人具身域；依赖预训练技能质量。

## 2. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 02 分层自治 | LLM 高层规划 + 技能层执行 = 明确的分层，复杂任务受控 | 强命中 |
| 05 混合计算 | LLM（语义）+ 价值函数（可行性）两类计算各司其职，非单一模型包办 | 强命中 |
| 07 可验证执行 | 价值函数对每步动作打分=可行性验证，不可行提案被约束掉 | 强命中 |

## 3. 本仓对照与 RD 判定

- **"brain-hands 解耦"≡ 本仓 `brain_hands_decoupling` 探针的一手源头**：SayCan 正是该探针借鉴的 Anthropic managed-agents  decoupling 思想的机器人先例——**规划者不接触凭证/执行细节，执行者不自行决策目标**。这是本仓探针的直接一手支撑，属"已覆盖"的确证，非新探针。
- **"Do As I Can, Not As I Say"≡ 本仓"存在≠有效性、声明不可自证"**：LLM 说能做 ≠ 真能做，须价值函数验证 ≡ 本仓 KB-META01——**语言声明与真实能力解耦，验证必须独立于声明**。这句标题是本仓纪律的绝佳一句话注脚。
- **"价值函数约束可行提案"≡ 本仓 gate 短路门禁**：affordance 价值函数对每步打分、过滤不可行动作 ≡ 本仓各 gate 的 `blocked_at` 短路——**在动作进入执行前用独立信号拦截**。
- **"LLM size 消融"≡ 本仓"不靠体量蛮力"**：消融显示并非越大越好 ≡ R49 phi-1/R33 test-time——**架构接地比模型规模更关键**。
- **诚实边界（不可外推）**：机器人具身结论；价值函数依赖预训练技能；本仓不做机器人、不改权威态（token 真值 0）→ **范畴外，不代码化**。
- **新记录缺口**：brain-hands 解耦已由 `brain_hands_decoupling`、`credential_boundary_integrity` 覆盖，SayCan 属一手确证，**非真缺项、不新增探针**。
- 范畴外（不代码化）：价值函数公式、机器人任务清单、PaLM 结果、多语言实验。

## 4. 边界声明（固定六字段）

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。

全程：未装/执行外部代码、未改权威态、账本既有证据仅追加、未解锁 GATED、未注册 _LAZY、未改被评 judge、未自封 L3/L5、未开 WMA、未删仓；token 真值全 0 未外泄；遵用户"Safari 期间不推 GitHub"。终局裁定权在用户。
