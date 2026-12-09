# 困惑度 0.73 能否作为本仓宪法裁定权判据 · 严肃论证（2026-12-07）

> 用户提问：①困惑度曲线是统计出来的还是公式计算的？②能否把文中 0.73 作为本仓划出宪法裁定权的判据——困惑度低于该值时裁判权归人类？③请检索并严肃论证。
> 取证方式：**一手原文**（openai.com 两篇全文，非二手转载）+ 本仓既有 factcheck（§4S43）/V8 纪律/宪法立场。所有英文引文为原文逐字。
> 固定六字段：`verdict_unchanged=True` / `consumed=False` / `is_gate_verdict=False` / `ambient_still_zero=True` / `enters_verdict=False` / `never_self_declare_L5=True`。**本论证不改任何判据、宪法、门禁、权威态；不把任何外部指标升格为裁定开关。终局裁定权在用户。**

---

## 0. 结论摘要（先给答案）

| 问题 | 结论 |
|---|---|
| 困惑度曲线怎么来的？ | **公式定义指标，统计产生数值。** 定义是数学公式（困惑度 = e^交叉熵），曲线上每个点是**实测**：在固定留出集上逐 token 算预测概率、累加负对数、取平均。不是理论推导曲线，也不是回归拟合曲线。 |
| 0.73 是 Astra 的值吗？ | **不是。** GPT-6.2 Astra 是 **0.761**；0.73/0.732 是图上**另一个未发布内部模型**的点，且来自图表内嵌数据，非正文断言。 |
| Pachocki / Altman 把它设为门槛了吗？ | **没有。** 两篇都提议"困惑度等共同上限"的方向，但**均未给出任何数值门槛**，且明确说"阈值解除条件"须是具体里程碑（如 CoT 监控器的后继者）、"超人类超出人类多少"是社会要回答的规范问题。 |
| 能作为本仓宪法裁定权判据吗？ | **不能。** 技术不可测、数字归属错误、is→ought 逻辑断裂、作者自承四大挑战、与本仓 V8/多口径/用户终裁公理冲突。**但它作为"研究预警输入"可以引用，且须带 as-of 与不可复现声明。** |

一句话：**你的直觉内核是对的（能力越强越要把终裁权锁在人类手里，这正是 OpenAI 两篇文的共同主张），但"用 0.73 做一个自动触发的裁定权开关"在事实、技术与纪律三个层面都不成立。**

---

## 1. 你引用的消息：逐条核实（哪些对、哪些要纠正）

一手来源：
- Jakub Pachocki, *Perplexity and Intelligence*, 2026-11-22, openai.com/index/perplexity-and-intelligence/
- Sam Altman, Greg Brockman & OpenAI, *People must remain in control of the future*, 2026-11-30, openai.com/index/people-must-remain-in-control-of-the-future/

| 你的表述 | 核实结果 | 一手依据 |
|---|---|---|
| "11 月 22 日 Pachocki 公开 GPT-3.5 至 GPT-6.2 Astra 困惑度曲线" | ✅ 属实 | 原文署名日期 2026-11-22，作者 Chief Scientist；正文确列 GPT-3.5→GPT-6.2 Astra 曲线。 |
| "曲线从 0.99 降至 0.73" | ⚠️ **需纠正** | 正文数字为 ~0.99（GPT-3.5）/ ~0.91（GPT-4）/ below 0.8 / ~0.76（数学突破）；**GPT-6.2 Astra = 0.761**；0.73/0.732 是图上**未发布内部模型**的内嵌数据点，正文未提。 |
| "提议用该指标作为测量超人类 AI 智商的统一标尺" | ⚠️ **部分属实、措辞需收窄** | 原文说 "a shared benchmark for **general intelligence**"（通用智能共享基准）；Altman/Brockman 说 perplexity 是 "our closest approximation of model IQ — **used alongside other evaluations**"（与其他评估**并用**）。非"超人类智商统一标尺"，原文反而强调多指标并用。 |
| "11 月 30 日 Altman 与 Brockman 提出针对该指标的'相对能力上限'" | ✅ 属实但需补边界 | 原文第二条原则："there should be evolving limits on how smart superintelligence becomes relative to people"，并称 perplexity 是 "most promising basis for establishing shared standards based on capability thresholds"。但同段紧接着："determining how far superintelligence should exceed human intelligence is one of the most consequential questions of our time, and **one that society must answer**." |

> 本仓早在 2026-11-28（§4S43）已对 Pachocki 文做过一手回源查证（`OPENAI_PERPLEXITY_INTELLIGENCE_FACTCHECK_20261128.html`），当时逐字坐实的五个数字是 0.99 / 0.91 / <0.8 / 0.76 / **0.68-0.7 预期窗口**——**没有 0.73**。0.73 是后续二手转载从图表内嵌数据放大出来的数字，本仓一手记录从未把它当作门槛。

---

## 2. 困惑度曲线：统计出来的，还是公式算出来的？

**精确回答：两者兼有，但要分清"定义"与"数值"。**

### 2.1 定义层：是公式

一手脚注 2 逐字："*In practice, we generally track the **log** of perplexity, also called **cross-entropy loss**.*"

数学定义（对一段留出集 token 序列 $x_1,\dots,x_N$）：

- 交叉熵损失：$H = -\frac{1}{N}\sum_{i=1}^{N}\log P(x_i\mid x_{<i})$（单位 nats/token）
- 困惑度：$\mathrm{PPL} = e^{H}$（或 $2^{H/\ln 2}$）
- Pachocki 曲线画的是 **$\log \mathrm{PPL} = H$**，即交叉熵损失本身

换算参照（本轮精确计算）：0.99→PPL 2.69｜0.91→2.48｜0.761→2.14｜**0.73→2.08**｜0.68→1.97。可见"0.73"是**对数**尺度上的损失，不是传统意义的困惑度倍数。

### 2.2 数值层：是统计测量

一手正文逐字："*we have been tracking the **perplexity** of the models on a **held-out dataset**.*"；脚注 3："*The primary held-out datasets we've been using since GPT-3.5 are sourced from our **internal codebase**, and those are the numbers reported here (**for a fixed snapshot**).*"

所以每个数据点的产生过程是：
1. 固定一个**内部代码库留出集快照**；
2. 让某个模型逐 token 预测，代入公式累加负对数概率、取平均 → 得该模型的交叉熵损失；
3. 对一系列模型（按时间/版本）分别测，把结果连成曲线。

**结论**：这是**逐点实测的经验曲线**——公式定义"测什么"，统计决定"测出来是多少"。它既不是纯理论推导的函数曲线，也不是对散点做回归拟合的曲线。

### 2.3 一个致命限定： proprietary + 不可复现

数据集是 **OpenAI 内部代码库的固定快照**，不公开。这意味着：**外部无法独立复现 0.99/0.761/0.73 任何一个数字**。这一点直接决定了它不能做本仓判据（见 §3.2）。

---

## 3. 为什么 0.73 不能作为本仓宪法裁定权判据（七条论证）

### 3.1 概念错位：描述性指标 ≠ 规范性权力安排（is → ought）

困惑度回答"模型预测下一个 token 有多准"（**是**）；宪法裁定权安排回答"谁有权做最终裁决"（**应当**）。从"损失低于 0.73"推不出"裁判权应归人类"——这是经典的**是-应当鸿沟**。Pachocki 自己只把它当"通用智能的共享基准"，Altman/Brockman 明说"超人类应超出人类多少"是**社会必须回答的规范问题**，不是某个数值能自动裁定的。把经验指标直接接成权力开关，是范畴错误。

### 3.2 不可测、不可复现：本仓根本没有"自己的困惑度"

本仓不是预训练基座模型，而是"离线判据体检体系 + 会话内调用 LLM 的编排层"。它没有可测的困惑度；要测就得训练/访问一个基座并在固定留出集上跑——这超出本仓能力，也依赖 OpenAI 专有数据集。本仓既有判据（selfcheck、盲区、prereg、地基锚）全部**可本地真跑、可证伪**；困惑度不满足"可执行、可复现、跨运行稳定"这条判据底线。一个测不了的量，不能当门禁。

### 3.3 数字归属错误：0.73 不是门槛，也不是 Astra

如 §1 所示，0.73/0.732 是图上未发布内部模型的内嵌数据点，正文从未把它设为任何阈值；预警窗口原文说的是 **~0.68-0.7**（"we should expect further transformative capabilities as we enter the ~0.68-0.7 log-perplexity window"）。用一个"作者没设为门槛、且归属存疑"的数字去锁宪法，事实基础不成立。

### 3.4 作者本人列出四大挑战，逐条否定"单指标当治理开关"

一手原文（逐字要点）：
- **Difficulty of comparison across labs**："Different developers use different evaluation datasets and train on different data mixtures." → 不可比。
- **Detachment from actionable evaluations**："Perplexity does not directly correspond to a task we care about." → 不对应任何具体任务。
- **Not accounting for advances outside of pretraining**："chain-of-thought reasoning does not reduce perplexity ... even though it leads to a drastic increase in capabilities." → **能力大涨而困惑度不动**，开关会失灵。
- **Unknown floor**：接近数据固有熵时"smaller gains on perplexity will correspond to larger leaps in model intelligence" → 数值的边际含义不稳定。

四条中任意一条都足以否决"单一数值作硬阈值"。

### 3.5 对称后果会削弱本仓红线

本仓宪法 A2 / START_HERE 已把用户终裁权设为**不依赖任何数值的公理**。若设"困惑度 < 0.73 → 裁判权归人类"，其对称命题即"困惑度 ≥ 0.73 → 裁判权不归人类（归 Agent？）"——这反而给 Agent 自主裁定开了口子，与 `never_self_declare_L5`、六字段边界、"终局裁定权在用户"直接冲突。**裁判权本就归人类，不需要一个外部数字来触发。**

### 3.6 与本仓既有哲学立场对立

§4S43/§4S44 已把"OpenAI 单一 perplexity 标尺"明确标为本仓的**哲学对立面**：本仓刻意选择"拒绝单一总分 + 三口径/coverage·original 双口径 + GAP_INCONCLUSIVE"。V8 纪律："被审对象越懂评测判据，越要放在它够不到的地方。"把外部不可测、作者自承有四大缺陷的单指标升格为宪法开关，正是 V8 要防的情形。

### 3.7 Goodhart 化风险

一旦困惑度成为权力开关，就有动机去"调测量方式"（换数据集/换快照）来触发或不触发开关。本仓地基锚纪律明令禁止"改基准迎合改动"。把判据建在一个可被外部测量方操纵的量上，等于把裁定权间接让渡给测量方。

---

## 4. 建设性替代：如果要纳入治理，怎样才符合本仓纪律

不否定你的问题价值——"能力阈值触发治理收紧"是严肃方向。可行的做法是：

1. **定位为预警/研究输入，不是裁定开关**。与原文一致：困惑度作为 "shared benchmark for general intelligence"，用于 pacing 与行业共同标准，而非单个仓库的权力触发。
2. **引用即标注不可复现**。任何引用须带：as-of 日期、指明"OpenAI 内部代码库自测、无第二方复算"、区分正文数字与图表内嵌数字。
3. **若坚持做成探针**，走本仓 §4S44 的先例：`gate_readiness_probe` 模式——全量 `DIAGNOSTIC_ONLY`、`escalation_requires_user=True`、`is_gate_verdict=False`，只报警不生效；任何升格须用户裁定 + prereg 先锁。
4. **多口径交叉，不采单指标**。能力判断至少叠加本仓已有的盲区/套现/独立裁定者等口径，维持 `GAP_INCONCLUSIVE` 的诚实档位。
5. **终裁权保持公理**。用户裁定权不因任何外部数值条件化；这才是与 Altman/Brockman "人类掌控未来"主张真正同构的落法。

---

## 5. 边界声明

- 本论证**未**新增/修改判据、宪法、门禁、权威态、地基锚；**未**把困惑度接入任何 verdict。
- 判定三值保持 `GAP_INCONCLUSIVE` / `l3=false` / `absolute=false`；六字段固定边界不变；Ambient 仍 0。
- 本文件是**论证与建议**，不是裁定；是否采纳、是否立项单独立项，由用户决定。

---

## 6. 一句话给用户

困惑度曲线是"公式定义 + 在专有留出集上逐点实测"的经验曲线（0.73 实为图上未发布内部模型、Astra 是 0.761，且原文从未把 0.73 设为门槛）；它测的是基座预测能力，既不可在本仓复现，也与"裁判权归属"分属 is/ought 两层——**不能**作为宪法裁定权开关。但你的方向直觉（能力越强越要锁死人类终裁）与 OpenAI 两篇文一致；本仓的做法应是把它当带不可复现声明的研究预警、维持用户终裁权为不依赖数值的公理，若要立探针须走预注册 + 只读诊断 + 用户裁定。终局裁定权在你。
