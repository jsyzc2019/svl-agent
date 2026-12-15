# 递归自我改进与 AI 进步节奏 — 一手精研与借鉴报告（2026-12-15）

## 0. 本轮性质与边界

用户指令："检索下载、解读研究并借鉴: Recursive Self-Improvement and the Pace of AI Progress, The Anthropic Institute Working Paper 2026-04, December 10, 2026"。本文是**一手精研 + 去重借鉴 + 候选探针代码化**报告。

- **一手源**：Anthropic 官方 PDF（Working Paper 2026-04，1.08MB，`pdftotext -layout` 解析 2002 行）+ 官方摘要页。PDF SHA256 `1794d91b…`，派生全文 SHA `d7258f33…`。
- **二手排除**：新闻站（aiproducthub/voc/sina）、博客（eimoon/learnblockchain/brocker/opentools/theterminal/aifrontierpost/rsi.watch）、百科（百度百科）、聚合站（casrai/mindpattern/ffoolabs/agentlenshq）仅作检索线索，**不入逐字锚点与结论证据**。
- **纪律**：prereg `a385d2ad…` 于 19:23:02 先于锚点分析锁定；gate prereg `bd236f91…` 于 19:24:34 先于探针编译锁定（曾误写未来时间 19:31，已按真实时钟修正并重算 SHA，如实记录）。
- **边界**：只借鉴"可代码化且不越界"的声明层/结构层判据；不碰冻结面、不翻 verdict、不进 verdict/门禁、不注册 `_LAZY`、不联网不 spawn、不自封等级；终裁权在用户。

## 1. 论文在说什么（一手逐字）

### 1.1 四股力与净反馈比（§1）

论文用经济增长模型解释 Anthropic 版 Epoch 能力指数（AECI）的近期加速。四个参数：

| 力 | 符号 | 方向 | 原文锚点 |
|---|---|---|---|
| 研究投入 | λ | 加速但有边际递减（λ≤1） | "doubling them can result in less than a doubling of AI progress" |
| 点子变难 | β | 减速（低垂果实先被摘） | "Progress tends to get harder over time as the low-hanging fruit is picked first" |
| 自动化 | s_K | 正反馈来源 | "as AI models become more capable, they do more of the work of building better AI" |
| 弱环节 | θ | 减速（受最难改进的任务限制） | "ultimately limited by the 'weakest link,' the research task that is hardest to improve" |

**净反馈比**（论文式 (1)）：`λ·s_K·θ / β`。原文逐字："This ratio is the net strength of feedback in the model. If the ratio is more than one, then feedback effects are so strong that there is an intelligence explosion. If the ratio is less than one, then growth does not explode, but the strength of this feedback effect still governs the rate of progress."

> 关键：**自动化本身不等于爆炸**——λ 的递减、θ 的弱环节会缩小反馈，β 的点子变难是反馈必须克服的独立阻力。这是本文对"有反馈闭环就叫 RSI"这类推理陷阱最直接的一击。

### 1.2 数字与口径（一手核对）

- AECI 约 186（2026），"exceeds 300 by the end of 2028 in 69 percent of the cases we examine"。
- 69% 的口径：主网格 216 个情景（常弹性 108 + 升弹性 108）+ 3 个不均匀进展示例 = 219 条路径；69% 只适用于前 216 例。常弹性 44%、升弹性 94%。
- **69% 不是概率**：原文逐字 "The bands and percentages in Figure 2 reflect our grid of parameter values and are not probabilities."；测量误差 95%CI 下 69% 落在 39%–96%。
- AECI=300 的两种解读：至少相当于今天前沿到 GPT-2 的差距；软件任务时长从约一周 → 10 万年（作者自承 "almost meaningless"）。

### 1.3 弱环节与节奏干预（§5/§6）

- **弱环节**：写代码/数学较易提升，"research taste"（判断哪些想法有前途）较难；不均匀进展路径下 AECI "surges and then slows"，2028 年底落在 260–335，最慢路径 2030 才到 300。
- **加速是选择**："Acceleration is a choice. It is an outcome of actions taken by frontier labs subject to rules and regulations."
- **冻结 vs 等待**：冻结研究投入使 AECI=300 中位延迟约 1 年，但**爆炸情形仅约 3 个月**；等待 1/2/3 个月再用新模型做研究，中位延迟 3.5/6.4/9.0 个月，2028 年底达 300 的比例从 69% 降到 57/47/39%。原因：冻结不削弱反馈（爆炸情形靠反馈维持），等待直接削弱反馈。

### 1.4 作者自设的诚实边界

- "All our numbers are uncertain, and our model could be wrong in [many] ways."
- "The views expressed in this paper are those of the authors and do not necessarily represent the views of Anthropic or The Anthropic Institute."
- 致谢："We used Claude extensively as a research and writing assistant."
- 论文区分能力指数与真实经济体：基准提升不等于机构生产率，编程/数学提升不必然迁移到其他领域，提出科学进展仍需真实实验验证。

## 2. 三自咬核验（可证伪）

| 自咬 | 断言 | 结果 | 反例注入 |
|---|---|---|---|
| S1 | 15 个逐字锚点全命中 | 15/15 ✅ | 改一字→未命中判红 ✅ |
| S2 | 13 个关键数字全命中 | 13/13 ✅ | 全量替换 69→70→判红 ✅ |
| S3 | 3 个边界锚点（非概率/可能错/观点属己）全在 | 全在 ✅ | 篡改"could be wrong"→判红 ✅ |

两处诚实自咬修正（非放水）：
1. 数字断言 `44 percent` 未命中——查 PDF 原文写作 `44%`（图表 L181、注 L1428），按一手修正措辞。
2. S2 反例注入只替换首处 `69 percent`（文中 5 处）致 falsifier 未红——修正为全量替换，注入逻辑本身缺陷。

## 3. BIA 严格去重（§9c/§9h）

| 论文维度 | 判定 | 依据 |
|---|---|---|
| A1 反馈复利 | `fully_covered_existing` | `feedback_compounding_probe` 已判"反馈≠加速度/验证改进成下一轮起点" |
| A7 自报折价 | `fully_covered_existing` | `rsi_claim_audit_honesty` + KB-RSI07 已覆盖 RSI 声称证据阶梯与自报折价 |
| A2 净反馈比阈值 | `genuine_gap` → P1 | 全仓 grep `ratio.*more than one` / `net strength of feedback` 零命中 |
| A4 弱环节限速 | `genuine_gap` → P2 | 全仓 grep `surge.*slow` / `weakest link` 零命中 |
| A5 节奏干预口径 | `genuine_gap` → P3 | 全仓 grep `waiting period` / `freeze.*input` / `postpone.*threshold` 零命中 |

命中项不重造；三项真空按 §9c 编译为可运行可证伪机制。

## 4. 机制代码化：`svagent/rsi_pace_gate.py`（候选探针）

按 gate prereg `bd236f91…` 三维编译，R0-R5 优先级短路：

| 维度 | 判据 | 失败码（downgrade） |
|---|---|---|
| P1 净反馈比 | 四力显式区分、净比阈值诚实表述；不把"有自动化反馈"说成"必然爆炸" | `RSI_PACE.FEEDBACK_AS_INEVITABLE` |
| P2 弱环节限速 | 承认任务异质+先冲高后放缓；不只报提速 | `RSI_PACE.NO_WEAK_LINK` |
| P3 节奏干预口径 | 等待期≠冻结投入、情景占比≠概率、模型可能错 | `RSI_PACE.PACING_MISSTATED` |

- 语义枚举 `yes/no/partial`；字面串/整数伪装 → `RSI_PACE.INVALID_INPUT`（flag）；任一 partial → flag。
- 六字段边界固定：`verdict_unchanged=True / consumed=False / is_gate_verdict=False / ambient_still_zero=True / enters_verdict=False / never_self_declare_L5=True`。
- `selfcheck()` 注入 8 类反例（含整数伪装、混合 no+partial）**8/8 判对**，非橡皮图章。
- 守卫 `tests/test_rsi_pace_gate_20261215.py` **29 项全绿**（含不注册 `_LAZY`、不进 `run_loop`、AST 静态查无网络/spawn、BIA 真空关键词不复发）。
- 候选探针**不进 verdict/门禁、不注册 `_LAZY`**——符合 §9c"机制代码化≠落盘采用"。
- **盲区自咬**：初版定义了 `live_regression` 但不注册 `_LAZY`，被 `detect_registration_blindspot` 列为 unregistered 盲区（defined 98→99）。按"不留定义了却从未被跑到的死入口"纪律删除该入口，自咬由 `selfcheck()` + 守卫测试直接调用完成；盲区恢复 98/98/98、unregistered=0，零漂移。判据/枚举/六字段未改，非放水。

## 5. 对本仓"自学习→自进化→自组织"的借鉴意义

论文的治理洞察与本仓纪律结构同构，但**只作元层语言增量，不声称本仓存在对应缺陷**：

1. **净反馈比思维**：本仓每轮"读文献→代码化→机制增量"是正反馈，但受冻结面/判据/KB-RSI 等"β 类阻力"与"弱环节 θ"（如改进真实有效性验证）约束。反馈强不等于能力真提升——与 KB-R07（自洽≠有效）一致。
2. **弱环节识别**：本仓自组织治理 L3 强、结构 L1 弱（内视结论）；"先冲高后放缓"提醒：机制数量增长（已 429 探针）不等于整体能力提速，瓶颈可能在"真实有效性验证"这一最弱环节（独立复现域 IRD 正在补）。
3. **节奏干预口径**：等待/冻结的差异化效果提示"限速"要针对反馈本身（如设置采纳冷却期）而非单纯减少投入；情景≠概率提醒本仓任何"69% 类数字"都按 KB-RSI07 折价、不进能力证据。

## 6. 结论

- 一手 PDF 全文解析成功、标题作者机构日期吻合、标题编号 2026-04 与用户指定一致；去重确认为**本仓真空**（已有 RSI 借鉴均为不同文献）。
- 三自咬全绿、两处自咬修正如实记录；BIA 三真缺项编译为可证伪候选探针并 29 项守卫全绿。
- **边界**：论文数字为自报情景、非概率、作者自承可能错；本探针只判声明结构诚实，**不证明 RSI 节奏模型真实有效，不背书 2028 预测，不判本仓，不进 verdict/门禁，不自封等级**。终裁权在用户。
