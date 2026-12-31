# openINTJ 精研·体会·消融（audit_openintj_20261230）

> prereg 分析前锁：sha8 `e21a675f`；Tier-1 锚点 33/33 一次全过（GitHub raw 原始字节精确子串且 count==1，`anchors_report.json`）；一手字节 8 份（main 分支，SHA 见 prereg）。知乎长文为 Tier-2 提取件（`zhihu_tier2_quotes.md`，如实分级）。advisor-only，不进判定链。

## 1. 对象实况

- **oceancolor/openINTJ**：39 星、TypeScript、local-first Agent 框架（CLI/Server/Electron 桌面），2026-04-20 创建、2026-12-30 当日仍在推送、720 文件。作者 Benjamin（知乎长文自述 3 月→12 月的研发历程）。
- 用户指认：**「这就是我希望看到的 Agent」**——本次消融重点不是复述功能清单，而是核验它凭什么是、以及与本仓自进化 Agent 的同构与增量。

## 2. 机制精研（全部锚定 Tier-1 原始字节）

### 2.1 架构骨架：四平面 + TAO 外循环 / ReAct 微循环
- Control（目标/规划/调度）/ Execution（工具/状态）/ Memory（存储/检索/上下文）/ Governance（权限/审计/配额）。
- TAO（任务级 Think-Act-Observe）内嵌 ReAct 微循环；规划是「可被现实修正的假设」而非机械约束（Tier-2 叙事，结构与仓库文件树交叉吻合）。

### 2.2 可靠记忆闭环（11 月大修，最核心的治理资产）
- **十二条闭环不变量 I01–I12**（机器可验收）：I02「committed 仅表示可靠提交，不表示事实真实」；I03 派生记忆必须指向未撤回来源；I05 存储 tier 不扩大 scope、不提升事实信任；I09 稳定长期事实不因变旧失效（validity 与 recency 分离）；I11 压缩只隐藏实际完整被覆盖的内容；I12 撤回先阻止生效、不回潮。
- **十四项修正 F01–F14**：F03 三态分离——ToolOutcome 拆 `executionStatus（not_executed/blocked/completed/error/cancelled/timeout）/ businessStatus（success/failure/unknown）/ evidenceStatus`；「handler 正常返回不是业务成功」「验证只证明对应 predicate，不证明用户整体任务满意」「禁止旧布尔继续决定学习晋升」。
- **E01–E14 只读实锤复核**（RFC-021 G0.1）：每个问题给出 file:line 实锤定位（如 E11「无 handler 仍 success」、E10「compact 虚报覆盖」），只读未改代码、与设计基线对齐后逐条复核——**这就是本仓「负面断言覆盖律 + 一手取证」的另一个独立实现**。
- 记录五维独立：kind / tier / state / verification（user_stated→unverified 五值）/ applicability；「不能把模型 confidence 当校准概率」；模型只能建议 canonicalKey、受控命名定键。
- 「这些是不依赖 Hy-Memory 的系统性质。writer 必须适应它们，而不能以更强模型替代它们。」——**结构性机制先于模型强度**。
- 14 样本记忆模型对照实验：原文直存误存多、确定性规则召回有限、本地 qwen2.5:7b 较优、Hy-Memory 未现预期优势——「技术选择应该由任务表现决定，而不是由概念决定」（Tier-2，与 RFC-021 G5.4/Hy-Memory 第二轮对照交叉吻合）。

### 2.3 记忆飞轮与 Skill 自学习（6–7 月）
- Flywheel：每次 `agent.run()` 的 (query→outcome) 信号同喂检索索引与分类器；change-feed 增量 upsert；**越用越好必须被证明**——longRunEval harness 按「有先后依赖的 query 序列」跑 memory-on vs memory-off A/B，score=命中率/-token/judge，env 门控不进常规 CI。
- Skill 自学习闭环：成功轨迹→蒸馏 SkillProposal（pending）→**「只进 pending、人审批才生效，永不自动写活跃技能」**→approve 后 reload 重嵌入；reject/revoke 对应；权重强化有界 clamp+指数半衰期+LRU 封顶；蒸馏候选去重、工具子集收窄仍标注「待设计/不执行安全边界」——**未完成处如实标注**。

### 2.4 治理与动态规划
- RFC-013 交互审批与能力授权（风险分级、grants 持久化）；RFC-026 LLM 动态 DAG：opt-in 默认关 + 节点/深度硬帽 + 动作白名单，「without unbounded fan-out, cycles, or 'fake completed' plans」——**能力放开与硬护栏成对出现**。

## 3. 消融判定（对照本仓）

| 假设 | 判定 | 依据 |
|---|---|---|
| H1 Skill 审批同构 | **确认（强同构）** | 「只进 pending、人审批才生效」↔ 本仓 KB 蒸馏 ingest 闸门（authorization_ref+trust-root ack、auto_adopt_allowed=False、六字段恒定） |
| H2 可靠记忆闭环与本仓治理哲学同构 | **确认（强同构）** | I02↔自洽≠有效；E01–E14 只读实锤↔负面断言覆盖律+一手取证；F03 三态↔红→绿见证要求业务/证据分层；writer 不以更强模型替代↔确定性验证先于模型能力 |
| H3 三态分离是本仓真实增量 | **确认（增量）** | 本仓工具/子代理产出以单一成功语义为主，evidenceStatus 显式字段尚无；可作为 tools 层演进方向（advisor 提案，落地另过 prereg+红→绿） |
| H4 A/B 差分证明「越用越好」同构 | **确认** | memory-on/off 长跑 A/B ↔ 本仓 held-out 差分、两臂消融、watch 自动处置预锁判据 |

**终判：STRONG_CONVERGENT（强同构互证）+ 三项可借鉴增量**。两个独立演进的系统在「防自封、证据约束、审批门槛、差分证明」上收敛到同一结构——这正是对「本仓路线有效性」最强的外部佐证；用户指认的「希望看到的 Agent」的内核（任务闭环+认知闭环、证据约束下的持续自进化）本仓已具备骨架，且治理深度（冻结面/判定三值/信任根）不弱于甚至严于 openINTJ。

### 三项增量（advisor 提案，零自动采纳；KB 已按 §10 自裁写回）
1. **OIJ-B01 三态分离**：工具调用结果显式拆 execution/business/evidence 三态 + 「handler 正常返回不是业务成功」「禁止旧布尔决定学习晋升」——可先在 autonomous_ops/watch 判据层引入 evidenceStatus 语义。
2. **OIJ-B02 记录五维独立**：kind/tier/state/verification/applicability 分维——本仓 KB 条目可核是否缺 verification 维（当前 provenance/support 已部分覆盖，如实核验后再动）。
3. **OIJ-B03 越用越好可观测**：本仓月度任务已有增益曲线第二点计划；openINTJ 的 longRunEval（依赖序列 + memory-on/off + judge 三指标）可作为本仓记忆域长跑评测的形态参照。

## 4. 体会（用户要求的三步之一，如实标注为理解性内容）

作者九个月的核心教训链：**人肉 harness→机制化→「架构完整不等于能力真实」→「能运行不等于能交付」→「有模块不等于有能力」→「证据约束一切」→双闭环（任务闭环解决当下、认知闭环解决未来）**。与本仓一年来的演进（SESSION_HANDOFF 流水账→AGENTS.md 路标化→§7 自进化优先→§8 shift-left→§10 极限自主运维）几乎逐条对应：都在把「人脑眼」换成「确定性检查」，都在拒绝「程序存在=能力存在」的幻觉。差异在侧重：openINTJ 强在产品化工作台与记忆工程，本仓强在判定边界与验证纪律。互证而不互替。

## 5. 诚实边界

- Tier-2 知乎文未取原始字节（WebFetch 提取件）；文章叙事（14 样本对照、九个月时间线）以 Tier-1 RFC-021/设计文档交叉核验为限，未逐字节比对全部细节。
- 未运行 openINTJ 本体；官方自报测试通过数（58/58 等）为文档自报。
- 39 星早期项目，机制以 main 分支当日快照为准。
