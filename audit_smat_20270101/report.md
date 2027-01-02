# SMAT（arXiv:2612.34628）精研消融报告

> prereg sha8 `7cae7014`（分析前锁）。一手：arXiv 全文 PDF 952,099 B（sha8 f7cf99cd，pdftotext 2,763 行）+ export.arxiv.org 摘要页 + 项目页 delicatenorman.github.io/SMAT；项目页媒体如实声明排除。

## 对象画像

**Self-Managing Agent Teams Achieve Collective Intelligence**：把「组织」从单点（预设设计者或 orchestrator）下放到团队每个成员。四结构操作 recruit/retire + wait/wake，四上下文操作 post/search/edit/delete（共享板就地修订）。每成员与招募者完全等权，新 recruit 也自带组织权——团队扩容同时扩展执行与组织容量。

## 核心结果（一手）

- **ProgramBench**（5 个最难从零重建任务，紧耦合）：同成本内单 SMAT 程序全 5 任务超 Best@16、4/5 超 **Union@16**（池化上界）平均 +8.36pp、成本 -35.1%；对 orchestrator-led（Native Subagents）领先 11.94pp、成本 -44.1%；对 24h 单 agent 75 分钟内反超 +16.12pp。
- **SMT solver 案例**：单 agent 起步，19 分钟自组织至 147 活跃成员，3 小时完成的 solver 在同机同输入评测超越 SMT-COMP 2026 全部五赛道人类冠军；150 成员全员贡献、50/150 招募他人。
- **消融（Table 4）**：去掉上下文自管理掉分最多（Pandoc -22.39pp）> 去结构自管理——**共享上下文策展比结构自管理贡献更大**。
- **策展定量化（Table 5）**：每任务仅改 2.0–6.7% 笔记（集中于 task claim 类）→ 过时 claim 误召回 484→0、PR 冲突率约减半（8.7%→3.6%）、修复时间缩短。

## 与本仓的对照（RQ1–RQ5 摘要）

1. **组织权威（structural_gap → KB-EXT-SMAT-01）**：本仓是 orchestrator-led 路线（调度沙箱 + ops_orchestrator）。谱系诚实定位：这是治理层**有意设计**（判定主权隔离/防自封/裁定权归用户），SMAT 数据不构成翻案理由。可借鉴的是能力层操作原语：dispatch 工单带 handoff note + 上下文继承选择；月度 plan 加「随进度漂移重排」复审点；wait/wake 与本仓 watch/retired 队列同构印证。
2. **评测口径（structural_gap → KB-EXT-SMAT-02）**：Union@k 池化上界口径补强 gain_curve——Δ>0 的三轴分离（采样运气 / 指令跟随 KB-EXT-FLE-01 / 真机制增益），多臂评测应并报 Best@k 与 Union@k。
3. **定向策展经济学（并入 KB-EXT-SMAT-02）**：2–6.7% 定向维护清零过时召回——本仓 dormant 月度复活 50 条是全量节奏，可按流转率定向（高流转优先，archive 级零流转不占额度）。
4. **fully_covered（不造卡）**：共享上下文「保持新鲜」≈ 本仓 KB 消费观 + IMC-02 召回元数据；成本同约束评估 ≈ KB-EXT-CCBP-01 评估纪律；结构自管理的生命周期 ≈ 本仓 watch/retired。

## 消融结论

- BIA：fully_covered 4 / partial 1 / structural_gap 2 → **KB 652→654**（KB-EXT-SMAT-01 分布式组织权威 + 谱系定位；KB-EXT-SMAT-02 Union@k 口径 + 定向策展经济学）。
- 判定边界：三值 GAP_INCONCLUSIVE / l3=false / absolute=false 零接触；六字段恒定；冻结面零接触；advisor-only 不进判定链；采纳须真实差分验证。
