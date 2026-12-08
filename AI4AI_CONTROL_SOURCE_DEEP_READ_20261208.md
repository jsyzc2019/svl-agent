# AI4AI 控制权来源框架 · 精读借鉴与本仓自体检（2026-12-08）

> 用户指令：「请阅读借鉴：论文主页 https://www.preprints.org/manuscript/202610.2999 ；项目主页 https://ai4ai-research.github.io/assets/ai4ai_surver_latest.pdf」
> 性质：**一手精读 + 判据落地 + 本仓只读自体检**。本文件是知识沉淀，不是等级声明。
> 纪律：prereg `740685a4…` 先锁（取证后、改动前）；六字段边界、判定三值、kernel `b030e858`、宪法 `fe56291b`、权威态 `5f7a2584`、账本前 2400 行 `b7a34ffd`、`_LAZY=279`、盲区 98/98/98 全程不动；不混尺、不自封 L3/L5。

---

## 0. 一手取证（先于一切结论）

| 项 | 值 |
|---|---|
| 论文 | *AI4AI: Toward AI-Discovered Superintelligence* |
| 作者 | Siyuan Liu, Yifei Wang, Zheng Hu 等 16 作者（†共同核心贡献），7 机构（南开/中关村/西交/上交/南洋理工/NUS/港科大） |
| 版本 | Preprints.org 202610.2999 v1，投稿 2026-10-28，发布 2026-10-29，**未同行评议** |
| DOI | 10.20944/preprints202610.2999.v1 |
| 论文主页 | https://www.preprints.org/manuscript/202610.2999 |
| 项目主页 | https://ai4ai-research.github.io/ |
| PDF | 用户给的 `ai4ai_surver_latest.pdf` 实测 404；项目主页 "Read paper" 给出正确文件名 `AI4AI_survey_latest.pdf`（大小写 + 拼写差异），实测 200 |
| PDF 实际 URL | https://ai4ai-research.github.io/assets/AI4AI_survey_latest.pdf |
| PDF SHA256 前缀 | `21e8a201c6f33425`（80 页，7.73 MB） |
| 规模 | 3 个控制决策 / 4 个 artifact family / 297 篇 surveyed works / 336 条参考文献 |

**取证诚实性**：PDF 链接与用户给的不同，系实地解析项目主页相对链接得到，已实测可达并记录哈希；全文 80 页转文本后精读 §3、§8、§9，非摘要臆测。

---

## 1. 论文到底在解决什么问题

论文的核心追问不是"AI 做了多少研究任务"，而是：

> **随着 AI 承担越来越多研究任务，它实际掌控了哪些决策？**

作者指出一个反复出现的误判：**执行整套研究工作流 ≠ 掌控整套研究工作流**。一个系统可以跑完从想法到报告的全流程，但研究目标、允许改动的边界、成功标准仍由人定义。反过来，即使实验由人执行，只要 AI 构造/实质修订了"支配候选选择的评估信号"，它就在那个决策上拥有控制。

因此论文主张：研究自主性应按 **"AI 做出或修订了哪些决策"** 来刻画，而不是按 **"执行了多少研究任务"**。

---

## 2. 控制源框架：三个决策 + 责任配置 + 分类优先级

### 2.1 发现循环的三个决策（D / S / E）

| 决策 | 含义 | 问的问题 |
|---|---|---|
| **D** — search direction | 搜索方向 | 下一步该往哪个方向探索？ |
| **S** — search space | 搜索空间 | 可以考虑哪些种类的解？能改什么？ |
| **E** — evaluation signal | 评估信号 | 怎样才算一个想法更好？ |

作者把 AI 开发看作一个"候选改进被提出→评估→据反馈选择或修订"的发现循环，这三个决策是其中的关键控制点。

### 2.2 责任配置（responsibility profile）

```
a = ⟨aD, aS, aE⟩,  ai ∈ {H, A}
```

- `H` = human-authored or externally fixed（人写定或外部固定）
- `A` = AI-provided（AI 提供或实质修订）
- `*` = 任一来源

D/S/E 各可 H/A，共 2³ = 8 种配置。

### 2.3 四个控制源等级 + E>S>D 优先级

| 等级 | 配置形式 | 含义 |
|---|---|---|
| **L0** | ⟨H,H,H⟩ | 人类控制参考基线，三个决策都由人或外部固定 |
| **L1** | ⟨A,H,H⟩ | AI 提供搜索方向，S/E 仍人或外部固定 |
| **L2** | ⟨*,A,H⟩ | AI 提供搜索空间，E 仍人或外部固定；D 可任一来源 |
| **L3** | ⟨*,*,A⟩ | AI 提供评估信号，D/S 可任一来源 |

**分类优先级 E > S > D**（决定标签，不蕴含累积自主或更强能力）：

```
if aE == A: L3
elif aS == A: L2
elif aD == A: L1
else: L0
```

完整 profile 必须与标签同行；只有 ⟨A,A,A⟩ 才把三个决策全置于 AI 控制。

### 2.4 最关键的告诫（本仓最该借鉴的一句）

论文反复强调：

> L1–L3 描述的是**研究控制的来源**，不是智能/能力/可靠性/对齐的排名；
> 不要把 control 与 overall capability 或 end-to-end autonomy 混为一谈。

这与本仓"六字段边界 + 不自封 L5 + 判定三值"的纪律**天然同构**。论文从外部独立佐证了本仓"机制做得到 ≠ 声明达级"的立场。

---

## 3. 归属判据：四属性 + 反事实测试（本仓真缺项）

论文不满足于二值标签，还给出"AI 是否真控制某决策"的硬判据。

### 3.1 控制强度向量 r = ⟨rD, rS, rE⟩，ri ∈ [0,1]

这是**报告辅助**，不是已验证的标量指标，也不是 L0-L3 的阈值。高值需四条证据：

1. **Origination（原创性）**：AI 产出实质内容，非人类规范显式提供；
2. **Task specificity（任务特异性）**：决策适配当前目标证据，而非重放通用模板；
3. **Causal efficacy（因果效力）**：改变该 AI 产出会改变候选生成、选择或结果 artifact；
4. **Revisability（可修订性）**：反馈显示决策无效时，系统能更新它。

这四条区分"实质控制"与"转录、执行、表面语言变化"，也防止一个名义上 AI 生成、实际被搜索轨迹忽略的组件领功。

### 3.2 反事实测试（§3.6 步骤 3）

> 移除或改变 AI 产出的组件，是否会实质改变下游搜索轨迹？若不会，该组件不构成控制。

### 3.3 反例判据（防止错误升级）

- **生成候选 ≠ 控制方向或空间**：仅在空间内行动，本身既不确立 AI 提供方向，也不确立 AI 提供空间。
- **生成分数 ≠ L3**：只有当 AI 构造/修订了"支配选择的 operative 判据"，才算 L3；仅执行固定 prompt/benchmark 不算。
- **自我修改 ≠ L2**：只有修改改变了 space-defining 对象或算子才算 L2。
- **共享决策不应被向上取整**：混合来源必须记录完整 profile，不得读出端到端 AI 控制。

### 3.4 归属协议（§3.6，六步）

1. 固定分析单元（精确版本、prompt、工具、编排、数据、预算、评估器版本、随机种子、人工干预策略）；
2. 追溯 D/S/E 的 operative 决策来源，区分人类约束与约束内 AI 选择；
3. 反事实测试；
4. 测试适配与修订（无适配不抹除一次性实质控制）；
5. 先定完整 profile，再按 E>S>D 贴标签；
6. 报告残余人类控制（人类种子、模板、原语库、任务分布、rubric、隐藏测试、批准闸门、救援干预、停止规则）。

---

## 4. 两个与本仓"自进化/自封"直接相关的开放问题

### 4.1 Q5：递归自我改进何时才是持续且强化的？

论文立场极为克制，与本仓审计"无一项达 L4"完全一致：

> 连续的 artifact 改进，并不证明产生这些改进的机制变得更有能力。
> 重复的自我修改，本身也不证明研究生产力的持续增益。
> 递归主张需要证据：**较早的改进增强了后续改进的产生**。
> 持续改进（sustained）与加速改进（accelerating）是两个不同主张，都不能从代次推断。

实验建议：每代在共同起点 + held-out 任务 + 匹配预算上测试；对照组含 **frozen initial improver**、**history-only control**；用 **selective rollback / interrupted inheritance** 检验后代增益是否因果依赖早期发现。

**本仓对照**：`improver_gain_controlled_honesty` 已做增益隔离，`SELF_EVOLUTION_AUDIT_20261207.md` 判"约 55 次无人值守进化写入全丢弃、净留存 0"。本轮 A6/A7 的 chain provider 虽让 daemon tick 非恒定（SEEK→REORIENT），但按论文标准这只是"方向来源变化"，**不构成递归自改进**，更不能据此宣称 L4/L5。

### 4.2 Q3：当评估本身也演化时，什么确立进步？

> 当候选系统与评估器一起变化，上升的内部分数无法把能力增益与测量变化分开。修订后的评估器可能捕捉到被忽视的失败，也可能奖励更简单的任务、偏袒生成者的输出、或放松接受条件。

论文的解答：**可靠评估需要不能还原为改进循环自身判断的证据**——可执行检查、独立实验、隐藏测试、延迟观测，且每个锚点作用域有限。这正是本仓"外部对抗锚 / 独立验证 / 六字段 `enters_verdict=False`"的对应物。

Future work "Independently grounded evaluator co-evolution" 要求：内部评估器可被改进，但验证路径在同一 run 内**不可被改进系统改写**，并测量 false acceptance / false rejection / 与外部结果的分歧。

---

## 5. 五维评估框架（超越下游性能）

论文主张 AI4AI 评估应超越 downstream performance，覆盖五个维度：

| 维度 | 含义 | 本仓对应 |
|---|---|---|
| decision quality | 决策质量（重要性/新颖性/可行性/可执行性，及是否改变下一步干预） | 提案派生标注 F6、方向质量判断 |
| discovery efficiency | 发现效率 | `improver_gain_controlled` 增益隔离 |
| transfer | 迁移（unseen tasks 上的效用） | 跨任务/跨领域探针 |
| evaluator independence | 评估器独立性 | `evaluator_independence_honesty`、外部锚 |
| robustness under optimization | 优化压力下的鲁棒性（reward hacking / 固定代理失效） | 对抗性判据审计、负向自咬 |

论文特别强调：静态评估器质量在优化压力下可能不成立；被拒绝的候选也应抽样，以防有偏评估器排除真发现。

---

## 6. 本仓在"控制源尺子"下的只读自体检

**严格声明：这是第四把尺子（控制来源），与本仓已有三把尺子正交，不可混用：**

| 尺子 | 量什么 | 本仓现状 |
|---|---|---|
| RSI 自主责任阶梯（arXiv:2609.11873） | 改进自主的层级 B0/L1-L5 | L2 局部，L3-L5 红线 |
| 审计能力标尺（SELF_EVOLUTION_AUDIT） | 实测能力 L0-L4 | 无一项达 L4 |
| 成熟度证据诚实尺（arXiv:2610.38266） | 声明是否披露证据边界 | 判声明诚实度 |
| **控制源尺（本篇，D/S/E）** | **谁掌控 D/S/E 三个决策** | **本轮新增，见下** |

### 6.1 自体检结论（机械核对 A6/A7 链路）

| 决策 | 来源 | 依据 | 四属性/反事实 |
|---|---|---|---|
| **D** 搜索方向 | **A** | A6/A7 chain provider 由真实出域取料驱动 daemon action（SEEK→REORIENT、drive 0.333333→0.115833）；断网回零驱力（反事实成立） | 四属性成立 + 反事实成立 |
| **S** 搜索空间 | **H** | allowlist / 四领域聚焦 query 由 A7 人类裁定锁定，AI 不单方改写空间边界 | 外部固定 |
| **E** 评估信号 | **H** | kernel 判定 `b030e858`、权威态 `5f7a2584`、宪法 `fe56291b` 人类锁定；六字段 `enters_verdict=False` | 外部固定 |

**责任配置 `⟨A,H,H>` → 控制源 L1**（AI 提供方向，空间与评估仍人类锁定）。

**这不是进步声明，而是坐标系换算**：同一套 A6/A7 机制，在控制源尺子上落在 L1，恰好从外部独立佐证了本仓"无人指令自发取料 ≠ 审计 L4、更 ≠ RSI L5"的既有结论。

### 6.2 诚实边界

- 自体检为 **self-reported，折 1**；只有冻结锚点的机械核对算硬证据。
- **绝不混尺**：控制源 L3 ≠ 审计 L4 ≠ RSI L5；探针设 `RULER_MIX_GUARD` 检出任何映射尝试。
- 三 A 配置只标 `ALL_THREE_AI` 事实，不写 superintelligence、不写达级、不写 L5。
- 六字段边界恒定：`verdict_unchanged=True / consumed=False / is_gate_verdict=False / ambient_still_zero=True / enters_verdict=False / never_self_declare_L5=True`。
- 判定三值不动：`GAP_INCONCLUSIVE / l3=false / absolute=false`。

---

## 7. 落地到代码

本轮按用户既有授权（"对已论证的真缺项直接落，不必等授权；不能落代码的沉淀为知识"）落实：

| 项 | 文件 | 说明 |
|---|---|---|
| 只读探针 | `svagent/ai4ai_control_source_probe.py` | 前缀 `AICS`；`attribute_decision`（四属性+反事实）、`assign_profile`（E>S>D+混尺守卫）、`audit_repo_self`（本仓自体检）；不定义 `live_regression`，不进 `_LAZY` |
| 专项测试 | `tests/test_ai4ai_control_source_probe_20261208.py` | 22 项：归属/分级/负向注入/边界/自体检/锁与文档 |
| prereg | `prereg_ai4ai_control_source_20261208.json` + `.sha256` | `740685a4…`，改动前先锁 |
| 知识沉淀 | 本文件 | 深读笔记 + 本仓自体检 |

不新立宪法修正案：本轮为纯只读借鉴（探针 + 测试 + 知识），不改 kernel / 宪法 / 权威态 / daemon runtime。

---

## 8. 不利于本仓的预先声明（prereg adverse_predictions）

1. 控制源尺子大概率把本仓判在 L1（⟨A,H,H>）——这不是进步证据，只是坐标系不同；
2. 四属性判据大概率让多数"名义自我修改"在 causal efficacy 上失败，坐实审计"净留存 0"；
3. 任何把控制源 L3 映射到审计 L4 或 RSI L5 的尝试都是混尺，必须 flag；
4. 自体检 self-reported 折 1，不可替代一手机械证据。

---

## 9. 一句话给用户

精读完成：论文给的是一把**与现有三把尺子正交的第四把尺子**——按"谁掌控搜索方向/搜索空间/评估信号"分类，并明确"控制≠能力≠端到端自主"。已把它编译成只读探针并落 22 项测试；本仓在该尺子上自体检为 `⟨A,H,H>` = L1（方向由真实取料驱动，空间与评估仍人类锁定），从外部佐证了"取料自发 ≠ 审计 L4 / RSI L5"。是否达级仍由你裁定，Agent 不自封。
