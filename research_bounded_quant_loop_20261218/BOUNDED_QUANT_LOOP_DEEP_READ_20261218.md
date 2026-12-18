# arXiv:2611.06607 深读：有界 agentic 量化研究循环的证据纪律

> 用户"辛苦你 safari"→自主检索"量化投研方法论+证据诚实性"方向。命中 Henry Zhang《Hard to Fool: A Bounded LLM Research Loop for Quantitative Finance, and What Two Dozen Campaigns Found》(2026-11-04, q-fin.CP/TR)。**借鉴对象是证据纪律结构，不是任何交易策略或 finance 数字**。一手源经渲染通道落盘（curl 直连受限），SHA 见 sources.json；数字(Sharpe 2.94→0.26 等)按 KB-RSI07 折价不背书。

## 一手取证
| 源 | 说明 | SHA |
|---|---|---|
| ABS_2611.06607.txt | arXiv abs 全文（标题/作者/摘要） | `d589269199509f5a` |
| METHOD_2611.06607.txt | HTML 全文 §2.1–2.4 + §3.1 方法逐字 | `82cfe0df40bcb37d` |
| prereg.json | 编译前锁，10:50:01 CST | `83f31d47` |

站点/论文自述：让 LLM 提变更、跑固定实验、保留改善指标的方案，这类循环在 ML 有效，但在交易研究里是"制造假发现的机器"——"改善指标"的回测默认是过拟合/前视/多重比较假象/零成本/市场漂移。Autonomous Quant Researcher 反向立 premise：**"the model proposes, and only trusted code decides"**。引擎开源（github.com/henryzhangpku/autonomous-quant-researcher，网页未给 license 名）。

## 核心可借鉴机制（六维，只借结构）

### M1 声明式边界：移除可执行字段而非沙箱化
"the model emits data, not code"。schema v3 提案恰两字段 hypothesis+rationale；hypothesis 含 schema 版本、入场分钟、固定词表上的有界布尔信号表达式、恰一个定风险期权结构。"A response with extra fields, invalid JSON, unsupported vocabulary, malformed timing, excessive nesting or out-of-range parameters is rejected before any scientific evaluation." 早期设计让模型返回可执行 Python，需要沙箱（剥离凭证/禁 import/内容哈希 evaluator）且仍挡不住候选表达 evaluator 未预见的东西。"Removing the executable field removes the problem rather than containing it: there is nothing to sandbox."
> 与本仓共鸣：受控枚举 + 类型守卫 R0 在科学评估前拒非法输入；但本仓 IAP 判"权威倒向可执行实现"方向相反，M1 是真空。

### M2 一次性留出 + durable receipt
"opened exactly once, after a durable receipt is written"。每 stage store 带 content hash + manifest hash，每次访问 capability 只解析自己的 stage。"Freeze before the first result"：mission/policy/vocabulary/版本/manifest/成本/预算/gates 在首个提案评估前哈希进 campaign contract，改任一项=新 campaign。"Holdout access is resolved only after an irreversible receipt has been written durably; a crash after the receipt still consumes the holdout and cannot be retried." "Budget exhaustion is a pause, never a success." 只通过所有 discovery gate 者进 shortlist，coordinator 按最弱 gate 排序、偏好不同簇、冻结≤3 并哈希 shortlist，validation 把 5% 下尾概率除以 shortlist 大小。
> 真空：本仓 XDOM/ERP/DVE 只判 holdout 冻结/隔离/可迁移，无 receipt 一次性打开/崩溃消耗/预算 pause 判据。六字段 `consumed=False` 是探针不消耗判定预算的边界声明，字面巧合非同构。

### M3 门槛合取，非评分准入
"Acceptance is a conjunction of absolute gates ... never a single score." 每 stage 须过每适用 gate：base 成本后绝对 edge>0、base 成本 mean net P&L>0、weekly-cluster bootstrap 下界>0（2000 次确定性重采样按 ISO 周聚类）、高成本 mean net P&L>0、有限 metrics+priced rows、sample floors。"A ranking score ... chooses among candidates that passed; it cannot admit one." "A control-relative metric is computed but is diagnostic only, so a weak control cannot rescue a candidate."
> 真空：本仓 GSS 判门槛漂移、ERP 噪声带是 control-relative 诊断近亲但对象不同；无"绝对门槛合取准入+score 仅排序+control-relative 仅诊断"判据。

### M4 近重复在消耗试验前拒绝
"Formulations and scientific trials are counted separately. Invalid documents are recorded but do not spend a trial. Semantic duplicates and near-duplicates (one numeric knob turned on the same idea) are refused, and a family quota admits at most two candidates per descriptor family. A 50-trial budget therefore buys 50 distinct ideas."
> 真空：本仓 VOG 是 8-gram 文本逐字抄袭尺，非 formulation 语义近重复 + family quota + 消耗 trial 前拒绝。

### M5 哈希链 append-only ledger + authority stamp
"Every event (formulation, admission decision, trial, crash, stage transition, holdout receipt) is appended to a ledger in which each record carries the hash of its predecessor. Editing, removing or reordering an event makes the campaign fail closed." surviving finding 导出为 portable JSON，含 contract/manifest 哈希、逐 stage 证据、limitations、invalidation conditions，及不可变 authority stamp "(research_only, execution_authorized: false)"。
> 本仓治理层 append-only 账本是实现本身、非被审查判据；无"前驱哈希/重排 fail closed/authority stamp"编译成探针。

### M6 spec+verdict 代码双 SHA 预注册
"pre-registration for campaigns whose data does not yet exist: a specification and the code that will compute its verdict are bound by SHA-256 into the ledger, typed data requirements refuse to run until met, and each campaign is judged once, with the receipt written before any data is read."
> 真空：各探针头 prereg SHA 是借鉴来源锁定、非判据；无"spec+verdict 代码双 SHA 绑定+receipt 先于读数据"判据。

## 关键失败案例（论文自称最能体现循环价值者）
QQQ 0DTE campaign，LLM 第 13 次提出"周一二在 credit>10% width 时卖 near-money put credit spread"，按本 campaign floors(40/15/15 trades)通过所有 discovery+validation gate。holdout 一次性打开后，9 个 gate 过 8 个（仍 net 正、扛住双倍成本与去掉最好一天），但 expectancy 降约 90%、Sharpe 2.94→0.26、一半窗口净负 → 规则被拒，holdout 永久标记 spent。Table 2：Net/trade +5.69/+4.82/+0.52，Net Sharpe 2.94/3.34/0.26，trades 221/43/72。论文点明两点：样本内数字并不边缘（"a loop that accepts on a validation Sharpe above 3 would have promoted this rule"）；且冻结 spec 曾写到临时路径、开 holdout 时不在盘上，系统选择重建并对齐已花掉的两个阶段（discovery Sharpe 六位小数吻合、dataset hash 匹配）后才读 holdout，随后把 contract 持久化入 ledger 防复发。

## BIA 去重与裁定
全仓 Grep svagent/*.py + tests + 治理工具多组中英文正则 + Explore 逐行核验 10 近亲（XDOM/ERP/RVEX/EVALIND/IAP/CAB/GSS/VOG/DVE/EVOFW）：M1 与 IAP（权威倒向可执行实现）方向相反；M2/M3/M4/M6 无同构（只主题近亲）；M5 治理层账本是实现非判据。**六维全部 genuine_gap → 编译 BQL**（bia.json）。

## 编译与三自咬
编译 `svagent/bounded_quant_loop_gate.py`（BQL）：六维受控枚举、R0 类型守卫（含真 bool 伪装）→R1–R6 短路、六字段固定、`BQL.EVIDENCE_DISCIPLINE_SCORED` 不自封 GREEN、纯内存 `live_checks`、不进 verdict、不注册 _LAZY。selfcheck 36/36、守卫测试 44/44 全绿（一次通过）。
- 自咬 S1：prereg SHA `83f31d47` 锁于 10:50:01 < 编译时刻；17/17 锚点逐字命中无改动。
- 自咬 S2：anchor miss 用短子串不放水判据；本轮 17 锚点一次全中。
- 自咬 S3：已覆盖维度如实降级（M1 方向相反、M5 治理层是实现）——如实记为近亲不重造。

## 借鉴边界
- 只判 agentic 研究循环的证据纪律结构诚实，不判任何交易策略真伪、不背书 finance 数字。
- 候选探针代码化 ≠ 落盘采用、不进 verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5。终裁权在用户。
