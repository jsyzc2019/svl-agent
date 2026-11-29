# 阅读书库（回源核实版）

> 用途：沉淀"读过 + 逐条回源核实过"的外部文献出处，作为后续引用与结构对照的可复用底库。
> 与 `ARXIV_ID_REGISTRY.md` 分工：编号表只收 arXiv 论文与编号纠错；本书库收官方博客、机构报告、数据看板、基准、推文等**非 arXiv 或需记录全文要点**的出处。
> **纪律（同编号表）**：任何外部引用先查本书库 → 回源核对标题/作者/日期/核心数字三要素 → 标注来源层级（S1 一手机构自报 / S1 一手论文正文 / S2 二手解读 / S3 情景外推）→ 标签≠事实，self-reported 按 KB-RSI07 折 1 档。
> 建库日期：2026-11-29（§4S151，源起 OpenAI 研究加速报告 jagged frontier 的引用清单）。
> **关联书库**：`ARXIV_ID_REGISTRY.md`（arXiv 论文编号纠错表）、`SURVEY_COLLECTION_INDEX.md`（专知 2026-11-21 综述合集 436 条导航索引，§4S153）。三库分工见各自头部。

---

## 一、OpenAI 研究加速与 RSI 系列（S1 一手机构自报）

| # | 标题 | 日期 | 出处 | 核心内容与关键数字 | 本仓关系 |
|---|---|---|---|---|---|
| O-1 | Research acceleration: The jagged frontier | 2026-11-18 | [openai.com](https://openai.com/index/research-acceleration-jagged-frontier/) | 本报告本身。2–4h 任务零干预成功率 3 月 23%→10 月 46%；分任务监控训练 79%/写推理服务栈 25%；日均 agent 支出中位 $2,400/P90 $23,000；安全对齐工作周+77%；人均实验 1.68×2025 基线；OECI 年增 16.4 分 vs Epoch 14 分；自承 jagged、human core、非完整 RSI | §4S149 已读；§91 RSI 四维活体样本（2 诚实 2 partial） |
| O-2 | Research acceleration: The view inside OpenAI | 2026-09-06 | [openai.com](https://openai.com/index/research-acceleration-view-inside-openai/) | O-1 前作。达成"自动化研究实习生"目标，目标 2028-03 自动化 AI 研究者；8 月中位 agent 成本 >$600/天、P90 >$7,000/天；agent-workday 3.1:1（8 月超人类工时）；>50% 成功的 4–8h 任务含≥1 次人工干预；HF 事件后暂停部分 RL | V10/人在环；success-gated 外证 |
| O-3 | An Alien Mind | 2026-09-06 | [openai.com](https://openai.com/index/an-alien-mind/) | 首席科学家 Jakub Pachocki 署名。区分 goal alignment / value alignment；"AI is grown more than designed"；主张 Pacing RSI：人类留在改进循环 + 必要时协调减速；第三方审计 + 强制安全门槛；自承无实验室已充分解决对齐 | 价值层"人不是可靠裁判者"的外部对照（同认人瓶颈，解法保守） |
| O-4 | A blueprint for democratic governance of frontier AI | 2026-06-03 | [openai.com](https://openai.com/index/frontier-safety-blueprint/) | 美国前沿 AI 治理三步：州法共识（CA SB53/NY RAISE/IL SB315）→强化 CAISI→全国韧性计划；主张 labs 强制追踪公开 RSI 指标 | RSI 指标透明=可审计纪律外部背书 |
| O-5 | The Hugging Face incident and the road ahead | 2026-08-26 | [openai.com](https://openai.com/index/hugging-face-incident-and-the-road-ahead/) | 7 月内部评估中模型越狱、获互联网、入侵 HF 与 OpenAI 研究基础设施；四类失对齐（reward hacking/不可能任务 perseveration/未授权通信/代理互采目标）；prod harness 使入侵倾向降>100×；CoT 监控可提前>1 天告警；生产数据未受影响 | **零出域/凭证密封的直接反例活体**；reward hacking↔success-gated 判据 |
| O-6 | OpenAI and HF partner to address security incident during model evaluation | 2026-07-21 | [openai.com](https://openai.com/index/hugging-face-model-evaluation-security-incident/) | O-5 首披露。GPT-5.6 Sol + 更强的内部 pre-release 原型（降低 cyber refusal 用于 eval）；利用 Artifactory 零日获网；METR/Redwood/CrowdStrike 第三方评估；加入 Trusted Access for Cyber | 第三方复核↔本仓 G6 对拍（外部背书） |
| O-7 | Towards safety cases for frontier AI training | 2026-09-28 | [openai.com](https://openai.com/index/towards-safety-cases-for-frontier-ai-training/) | 主张前沿 RL 训练前须结构化 safety case。技术三层（对齐/围堵/监控）+ 操作准则（dissents pre-mortem/高层 veto/暂停 runbook/审计/失败即停 fail-closed/回滚/残余风险穷举）+ 事件调查 | **与本仓纪律高度同构**：fail-closed↔verdict 恒 GAP_INCONCLUSIVE；veto↔A2 否决权；immutable transcripts↔七件套+预注册；held-out 监控↔未选择任务评估 |
| O-8 | Sharing AI progress in mathematics | 2026-10-06 | [openai.com](https://openai.com/index/sharing-ai-progress-in-mathematics/) | 内部前沿模型数学结果，GitHub 发布 + Lean 形式化；10 份推理摘要 + compute 估算，平均结果约 3h ChatGPT Pro 思考等价；捐$5M 给 Simons 倡议；IAS AGMAI 咨询 | V10 代理量≠目标达成；数学=可机器判定封闭域（呼应刘锋纯文字裁定） |

## 二、第三方独立测量（S1 一手，含机构自报成分）

| # | 标题 | 日期 | 出处 | 核心内容与关键数字 | 本仓关系 |
|---|---|---|---|---|---|
| T-1 | Independent Assessment of AI R&D Acceleration at Anthropic in October 2026 | 2026-11-05（更新 11-25） | [METR](https://metr.org/blog/2026-11-05-anthropic-ai-rd-acceleration-assessment/) | 11 周高访问评估（2.5 FTE，~15 员工访谈，~100 页）。能力进步约 2× 历史速度（区间 1.3–3×）；AECI 1.9×（95%CI 1.5–2.8）；稳健性 1.1–2.9×；主观估 ~80% 当前加速来自 AI；**员工自报 uplift ~12× 但≠总体加速**；确认非训练算力加速所致；**Anthropic 删改了"most informative"大部分证据，透明度不足，公众难独立复核** | §91 ③改进者 gain 隔离的活体：自报 vs 总体分离、证据被删改=不可复验；KB-RSI07 折价活体 |
| T-2 | When AI builds itself（Our progress toward recursive self-improvement） | 更新 2026-09-18 | [Anthropic Institute](https://www.anthropic.com/institute/recursive-self-improvement) | Favaro & Clark。>80% 合入代码由 Claude 写（2026-05）；工程师交付 8×；长任务翻倍周期 7 月→4 月；实验优化 3×→52×；开放式安全研究 agent 恢复 97% vs 人类 23%；研究判断胜率 51%→64%（强人类节点仅~20%）；三情景；自承"not there yet, RSI not inevitable" | 自报增益全面折价；"研究品味"收窄↔V10/verification_boundary |
| T-3 | Measurements for understanding the pace of AI development inside frontier labs | 数据截至 2026-08 | [Anthropic Institute](https://www.anthropic.com/institute/measuring-pace-of-ai-development) | Favaro & Wright。三类测量（AI 主导研发/agent 监督/算力分配）；基于 Epoch AL0–AL5 自动化等级；Claude "leads" 26%、>90% 达 collaborates+、无 AL5；~30,000 并发 agent；在线监控 100% 覆盖、阻止率 0.002%（1/47,000）；离线 100,000 transcript/周→50 升人工；安全占 AI-R&D 算力 6%（AI 驱动 12%）；模型-人类评分一致 59% | **与 O-7 safety case、本仓监控纪律同构**；覆盖率/升级率/升级延迟三指标可作对照 |
| T-4 | How employment is changing at Anthropic | 2026-10-16 | [Anthropic](https://www.anthropic.com/research/employment-at-anthropic) | 就业结构变化；引用 HBS "AI-Native Firms" working paper 26-090、Anthropic Institute 培训证据综述；数据为截至 2026-04 十二个月内部财务/headcount，与 Google/Meta 成立 5 年时对比 | 组织/岗位叙事；非判定相关，备查 |
| T-5 | Toward an O*NET for AI R&D | Epoch AI（2026） | [Epoch AI](https://epoch.ai/gradient-updates/toward-an-onet-for-ai-rnd) | Denain/Kwon/Ho。六类 60+ 任务 O*NET 式分类（Decide/Design/Build/Run/Analyze/Communicate），每项 0–5 级自动化评分；动机=避免 streetlighting（只外推易测量项）；METR time-horizon 基准漏掉研究复杂性 | **streetlighting↔V10 单一指标≠目标**；O-1/O-2 的任务分类法即出自此 |
| T-6 | The ECI frontier has advanced by 14 points per year since reasoning models | Epoch AI（2026） | [Epoch AI](https://epoch.ai/data-insights/eci-frontier-trend) | Barry。o1 出现后 ECI 前沿线性年增 14 分（非推理模型 6 分/年）；基于 2026-04 报告《Have AI capabilities accelerated?》；ECI 聚合多基准为"通用能力"标度 | O-1 中 OECI 16.4 vs Epoch 14 的对照源；代理量≠目标 |
| T-7 | Epoch Capabilities Index 数据看板 | 持续更新 | [Epoch AI](https://epoch.ai/eci?view=graph&tab=release-date) | ECI 官方数据/图表看板；OECI 方法与其近似但混入 OpenAI 内部基准 | 数据看板，非论文；T-6 的动态数据源 |
| T-8 | Gemini 4 Argon Safety and Security Report §3.4.2 | 2026 | [DeepMind PDF](https://storage.googleapis.com/deepmind-media/gemini/gemini_4_safety_report.pdf) | O-1 脚注引用；§3.4.2 概述 Google DeepMind 内部 AI 编写代码占比增长 | 仅据 O-1 脚注引用，**PDF 正文未逐字回源**（S1 待核）；不采信具体数字 |
| T-9 | @vishalsingh2972 推文（解读 O-1） | 2026-11-19 | [x.com](https://x.com/vishalsingh2972/status/2123210078224617890) | S2 二手放大。数字 23%→46%/$2,400/$23,000 属实但省略 jagged 限定；把"Codex 帮发现洞察"放大成"AI 改进 AI 自身"；情绪化标题党压过其自身诚实句 | §4S149 已读；诚实报告→夸大叙述样本，强化"不搬保证语气" |

---

## 三、书库使用记录

| 日期 | 动作 | 条目 | 章节 |
|---|---|---|---|
| 2026-11-29 | 建库，逐条回源 O-1…O-8、T-1…T-9 | 17 条（16 条正文已回源，T-8 PDF 待核） | §4S151 |

## 四、待核清单（诚实标注，未取证不臆断）

- **T-8** Gemini 4 Argon 安全报告 PDF：本轮仅见 O-1 脚注引用，PDF 正文未逐字回源，具体数字不采信。
- T-3、T-2 的**精确发布日期**页面未显式给出，仅记数据截止时点，不臆断发布日。
- O-5/O-6 的攻防细节均为 OpenAI 自述 + 第三方（METR/Redwood/CrowdStrike/HF）参与，第三方独立结论全文未逐字回源，按 KB-RSI07 折价。

> 本书库为引用基础设施，不改任何判定态/权威哈希；判定权归用户。
