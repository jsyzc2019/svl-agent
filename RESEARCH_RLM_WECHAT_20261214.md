# RLM（递归语言模型）微信报道研究简报 · BIA 去重零真空缺判定

- 日期：2026-12-14
- 触发：用户「请阅读借鉴: https://mp.weixin.qq.com/s/QMRAh6gb2U3Xk5jCVPfIRQ」
- 证据目录：`research_rlm_wechat_20261214/`（非 `audit_` 前缀，避免污染 audit_dirs 计数）
- 判定：**零真空缺** → 按 BIA 去重律只出研究简报，**不新增 code / test probe / result.json**

---

## 1. 一手取证与证据等级

| 项 | 值 |
|---|---|
| 来源 | InfoQ 微信报道（编译 宇琪 / 策划 Tina），2026-12-14 14:43 北京 |
| 主题 | RLM（Recursive Language Model 递归语言模型），基于 Kevin Madura（AlixPartners 先进技术总监）工程师会议演讲 |
| 演讲原视频 | `https://www.youtube.com/watch?v=xo68uCibfm8`（**未逐帧取证**，如实标注） |
| 原文 HTML | HTTP 200，4,049,264 B，SHA256 `bdd7e6d3bffe04da27269481d6a41516c5231771546f336af6e7249332034edf` |
| 正文底本 | BeautifulSoup `#js_content` 纯文本 15,919 B，SHA256 `7d79387b11b71ea68175a78b4a689daa5e53162a46331d90bb74a0b815bb1efc` |
| prereg | `prereg.json` SHA256 `452f603710c51d0362c01ca20ffed92c8f0e74fb70aa56faf64c64dc48d8e207`，`captured_at=2026-12-14T12:13:01Z`，**早于**逐字锚点提取与 BIA 分析 |
| 逐字锚点 | 17/17 在正文底本连续命中（`anchors.json`） |

> **证据等级 SECONDARY_REPORT**：InfoQ 二手编译，底层是演讲视频（一手主张但未逐帧取证）。文章所有基准数字与性能曲线为 **speaker-reported**，按纪律 `STRUCTURAL_ONLY`——只作结构线索，不映射本仓判定、不作能力证据、不进 verdict。

## 2. 文章主张（逐字锚点为凭）

1. **符号环境直接操作**：锚点「它把上下文当成一个对象，在环境中以符号的方式和它交互」「RLM 则是在一个符号环境里完成这些动作，典型的就是 Python REPL」——LLM 在 REPL 里直接看到/操作变量，中间产物不以 JSON 字符串在模型与工具间搬运。
2. **递归分解 + 子 LM 委派**：「RLM 有能力委派给另一个 LM，很多时候就是它自己」「由此你获得了一种递归分解问题的能力」「主模型做的事情更像从子 LM 那里收割结果」。
3. **输入输出契约 + Bitter Lesson**：「越相信模型，它就越能自己搞定」；定义清输入/输出/意图，写什么代码、怎么分解、何时停交给模型。
4. **context rot / Dumb Zone 规避**：「上下文腐烂（context rot）」「一旦把上下文窗口填到一定程度，模型表现就开始断崖式下降」「大量子任务交给子 LM 处理，完整的上下文和输入并没有暴露给上下文窗口本身」。
5. **模型自决停止**：「什么时候停止，由 LLM 自己决定」。
6. **适用边界**：大/稠密输入、大规模结构化输出、可分解任务适用；小输入、低延迟、弱代码模型不适用。
7. **schema 强类型子 LM 返回**：「用 DSPy 来定义主 LM 和子 LM 调用之间的 schema」。
8. **Halo 式 harness 元优化**：「它不是去优化某个特定工作流或某个框架结构，而是在迭代 Harness 本身」。

性能声称（锚点命中但不采信为能力证据）：「整体准确率从 2.6% 跳到 45.4%」「50 万行代码」安全扫描、Oolong/BrowseComp 曲线、GPT-5 调 BM25 成本对比——全部 speaker-reported，STRUCTURAL_ONLY。

## 3. BIA 逐维去重融优覆盖地图（8/8 有归属，零真空缺）

| # | RLM 维度 | 本仓已有判据/机制 | BIA 判定 |
|---|---|---|---|
| 1 | 符号环境 REPL 直接操作变量 vs 字符串搬运 | `harness_agent_native_contract`(HAC) Typed actions + `interface_contract_honesty`；**但无真实 REPL 执行** | `partially_covered_non_isomorphic` + 执行层红线（内核不联网不 spawn、探针只读声明体检）→ 判据层零命中非"缺牙"，是执行层与本仓架构不同构 |
| 2 | 递归分解 + 子 LM 委派 + 只回收相关结果 | `multi_agent_orchestration_gate`(MAO M2 orchestration / M6 只共享校验后摘要+路径)、`async_delegation_lifecycle`(提交/收集解耦、完成通知)、`recursive_gain_probe` | `fully_covered_existing` → 不重造 |
| 3 | 输入输出契约 / 意图定义 | HAC 六元组契约 H=(S,C,I,R,V,D)、`criterion_origin_honesty` | `fully_covered_existing` → 不重造 |
| 4 | context rot / Dumb Zone 规避（上下文不全暴露给主窗口） | `context_collapse_guard`(CCG 上下文有界防 collapse)、`incremental_context_merge_gate`(ICMG 条目增量+去重)、`SAFARI_AXIOMONE_LENS_R2/R37`（已记 context rot attention-budget 判据为缺项、按前序裁定只沉淀不代码化） | `partially_covered_non_isomorphic` → 纪律层已覆盖，执行层规避不同构；不翻前序"只沉淀"裁定 |
| 5 | schema 强类型子 LM 返回 | HAC Typed actions + `interface_contract_honesty`（动作/接口强类型约束） | `fully_covered_existing` → 不重造 |
| 6 | Halo 式 harness 元优化 | `policy_harness_coevo_gate`、`recursive_gain_probe`、`RECURRENT_HARNESS_MEMRSI`(ReHarness)、`harness.py` 生成→判据→定位→修复→重试环 | `fully_covered_existing` → 不重造 |
| 7 | 适用边界（大输入/低延迟/弱代码模型） | 工程使用建议，非可判定机制语义 | `not_applicable`（无机械三态语义，强编只产玩具） |
| 8 | "何时停止交给模型" + Bitter Lesson 放权 | `OPERATING_AUTHORITY` 终裁权在用户 + 六字段 `never_self_declare_L5` + MAO M8 boundary(input-required 暂停等用户) | `partially_covered_non_isomorphic`——**价值分歧：本仓刻意把终裁权留在用户、不自封 L5，与"模型自决停止/放权"路线相反**，不是覆盖，不采纳放权 |

## 4. 诚实边界（价值分歧不掩盖）

- **最大分歧须点明**：RLM 的 Bitter Lesson 内核是"越相信模型、决定权越交给模型"（含"何时停止由 LLM 自己决定"）。本仓治理恰恰相反——**终裁权始终在用户、六字段 `never_self_declare_L5`、不自封 L3/L5、判据外置、flag 非裁决**。这不是"本仓已覆盖所以不做"，而是**路线选择不同**：本仓只借用 RLM 的结构性观察（上下文作为对象、增量收割相关结果、harness 元优化），**不采纳终局放权**。
- 维度 1 的判据层零命中不等于"真空缺"：符号 REPL 操作是执行层能力，本仓是只读体检探针库 + 内核不联网不 spawn，强行代码化只会造不可证伪的玩具判据（违反"尺子非重复/可证伪"原则）。
- 维度 4 前序 Safari（§R2/R37）已把 context rot attention-budget 判据列为"本仓缺项但只沉淀不代码化"，本轮不翻案、不重复立项。
- 自洽≠有效（KB-R07）：本仓已有探针 selfcheck 全绿只证明可证伪守卫在场，不等于 RLM 机制已在本仓生产运行。
- 演讲数字（2.6%→45.4% / 50 万行 / 价格曲线）未复现，不背书、不作能力证据。

## 5. 判定与不变项

- **判定**：按 BIA 去重律，8 维全部有归属（6 covered / 2 non-isomorphic 含价值分歧 / 1 判据层零命中属执行层不同构 / 1 not_applicable），**零真空缺 → 本轮不新增任何 code / test probe / result.json**，只出本简报。
- **不变**：未改冻结面四件套（`b030e858` / `fe56291b` / `5f7a2584` / `0f3ccb13`）与账本前 2400 行 `b7a34ffd`；判定三值 `GAP_INCONCLUSIVE/false/false` 未动；计数不变（audit_dirs 120 / unresolved-gap 27 / total_decisions 29 / probes 414）；不进 verdict、不自封、不联网写外部、不触碰任何凭据、**不推送**。
- 终裁权在用户。
