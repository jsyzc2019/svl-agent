# 两张图研读：Context Rot / 崩溃相变 与 生产级 Harness 破局架构

> 研读对象：用户 2026-12-31 提供的两张 1280×720 信息图（副本存本目录，SHA256 见下）
> 性质：**外部资料二手研读 + 一手源抽核**，advisor-only；不进判定链、不改冻结面、不自动采纳任何机制
> 读取时间：2026-12-31 GMT+8　|　图片：`img1_context_rot.jpg` SHA256 `479356f2…ede88df`　`img2_harness.jpg` SHA256 `cdd27e8b…5838d4`

---

## 0. 一页速览（TL;DR）

1. **图 1 的真实骨架 = 四份真文献的拼接**：Drew Breunig《How Long Contexts Fail》四病理（2025）＋ Chroma《Context Rot》（2025-07）＋ Microsoft/Salesforce《LLMs Get Lost in Multi-Turn Conversation》（2025，均降 39%、o3 98.1→64.1）＋ arXiv:2603.29231《Beyond pass@1》（2026-03，23,392 episodes，MOP/VAF/GDS/RDC）。大部分论断有真实出处。
2. **图 1 有 6 处硬伤**：① 副标题把四病理与 "2026 长程可靠性分类学" 混为一谈；② 把"全体平均 −39%"标在 o3 曲线上（o3 自身降幅实为 −34.7%）；③ SNR 8.7/1.6/0.2 与"阈值 1.5、30 步"，均无出处（论文真值 H\*=1.711 bits、δ\*=0、w=5、中位 onset 17/24 步）；④ 把 VAF≥2.37 读作"越强越不稳定"——论文结论恰好相反，高 VAF 是**能力信号**；⑤ 13%~19% 只取了 very-long 桶前两名（其余 0–4%）；⑥ "StopCodeBench" 应为 **SlopCodeBench**（图 2 拼对）。
3. **图 2 是工程最佳实践的合成图，没有单一出处**：四动作 write/select/compress/isolate 来自 LangChain（2025-06）；AgentRx（arXiv:2602.02475，微软）真实存在；分片摘要 1K–2K 来自 Anthropic 多智能体博文；但 90.2% 被误挂到 BrowseComp（原文是"内部 research eval"）；"19% 长程失败挽回"疑为把 19% 的 meltdown 率挪作"挽回率"；"93% 审批疲劳 / 0.3 轮交互 / 84% token / 40% 耗时"均未核到出处。
4. **图 2 漏掉了一个对自己不利的反证**：支撑图 1 的同一篇 2603.29231 明确报告 **memory scaffold 在全部 10 个模型上对长程都是"伤害或持平"（6 hurt / 4 neutral）**。图 2 却把"外部结构化持久化"作为第一支柱。二者的张力（外置写入 vs 往窗口里塞摘要）图里没有处理。
5. **结论：这两张图可当"索引图"用，不可当"引用源"用**。词条名都对（Context Rot / MOP / VAF / GDS / SlopCodeBench / AgentRx），但凡要引用数字，必须回原论文。
6. **对本仓（svl-agent）**：图 2 的 4+3+2 组件中，本仓已以另一种形态覆盖约八成——现场抽取（status.py）对 Context Poisoning、AGENTS.md 291→185 行压缩对 Compress 水位线、§3 分类定位表对 Select、M9 多会话对 Clash、shift-left 红→绿见证对"确定性过程验证器"、§10"仅保留删仓否决权"对 90/10 风险分层。**不建议照图补建**。
7. **仅有两点是本仓真正没有、且值得纳入考虑的**：(a) "漂移可提前 n 步预警"（2603.29231 §3.5 预测性）对应本仓"连续同项失败/返工"信号；(b) "首个不可恢复失败步"（AgentRx）对应本仓已有 shift-left 但未形式化。两者都属**后续提案候选**，需 prereg + 真数据，不是本轮动作。
8. **本仓做得比图更严的地方**：图说"把隐性质量指标编译为可执行断言"是建议；本仓已把它做成硬制度（红→绿见证、13489 条断言、QUICK 6 项守卫），这点图上只是一个方块。

---

## 1. 图 1 逐层拆解（《为什么百万上下文救不了长程 Agent》）

### 1.1 左栏：四类上下文退化源（The 4 Context Pathologies）

| # | 名称 | 图内机制 | 一手出处 |
|---|---|---|---|
| 1 | Context Poisoning 上下文投毒自强化 | 早期错误假设写入历史 → 后续推理反复引用 → 自我验证（闭环图：写入错误→被引用→再次强化） | Drew Breunig《How Long Contexts Fail》（2025）；"conversational inertia"，模型过度加权自己的历史输出 |
| 2 | Context Distraction 注意力稀释与分片跌落 | 历史 >100K token 后过度依赖早期上下文、遗忘近期约束；多轮信息分片平均性能 −39%（o3 98.1→64.1） | 100K 阈值 ≈ Gemini 宝可梦 case（Breunig）；−39% / 98.1→64.1 = Microsoft & Salesforce《LLMs Get Lost in Multi-Turn Conversation》（2025），15 模型、把整题拆 5 片多轮给 |
| 3 | Context Confusion 工具与文档过载干扰 | 全量预加载数十个 Tool Schema + 无关文档 → 错调工具 / 参数畸变 | Breunig；Berkeley Function Calling Leaderboard（工具>1 即开始掉）；GeoEngine：Llama3.1-8B 46 工具失败 / 19 工具成功 |
| 4 | Context Clash 多源/多智能体输出冲突 | 跨轮/并行 subagent 合并，相互矛盾；SILO-BENCH 复杂依赖任务 >50 Agent 成功率归零 | arXiv:2603.01045（ACL 2026），30 任务 / 6 规模 / 3 协议 / 3 模型 = 1620 实验；Level-III 在 N≥50 时 SR=0% |

### 1.2 中栏：活跃窗口内 SNR 坍塌 → 状态漂移 → 隐性退化

- 图给的数值：Step 1 信噪比 ≈ **8.7** → Step 15 ≈ **1.6** → Step 30+ ≈ **0.2**；噪声定义为"错误堆栈 / 废弃分支 / 工具冗余 JSON"。
- 后果两条：State Drift（语义目标漂移，偏差不可逆累积）+ Silent Quality Degradation（表面能跑通、实质质量下滑，"StopCodeBench 实证"）。
- **核验**：SNR 这三个数是**示意值，无出处**——2603.29231 没有 SNR 指标，Chroma 也没有。可支撑的只有定性结论：Chroma《Context Rot》证明 18 个模型性能随输入长度**一致地**下降（与任务难度无关），以及微软那篇的"多轮分片"负效应。**引用时不能拿 8.7/1.6/0.2 当数据。**
- "StopCodeBench" → 真名 **SlopCodeBench**（scbench.ai，arXiv:2603.24755）：20 题 93 检查点（官网已 v1.0 36 题 196 检查点）、11 模型、最高 checkpoint 通过率 17.2%、erosion（结构侵蚀）在 80% 轨迹上升、verbosity 在 89.8% 上升、AI 代码冗余度为 48 个开源仓库的 2.2×。方向上支撑"表面通过、实质退化"，但图拼错了名字。

### 1.3 右栏：Meltdown Onset Point（MOP）与方差放大"悖论"

- **真实定义**（arXiv:2603.29231 Def.6）：工具调用滑窗分布 $p_t$，窗口熵 $H(t)$，MOP 是首个满足 $H(t^*)>\theta_H$ 且 $H(t^*)-H(t^*-w)>\delta$ 的步。校准值：**H\*=1.711 bits、δ\*=0.000、w=5 步**（1,590 条短程基线段校准）。
- 图中曲线在 30 步穿过"1.5 阈值线" → **阈值与步数都不准**（论文阈值 1.711；very-long 桶中位 onset 步：DeepSeek V3 17 步、MiniMax M2.5 24 步）。
- **VAF** 定义 $\sigma^2(\text{pass@1}\mid long+vlong)/\sigma^2(\text{pass@1}\mid short+medium)$。前沿四模型（DeepSeek V3 / Kimi K2.5 / MiniMax M2.5 / GLM-4.5 Air）VAF 2.37–2.60，后六名 <1.3（最弱 0.26/0.42）。图写 "VAF≥2.37" **数字对**。
- **但图解的方向错了**：图把它框成"方差放大悖论：模型越强越不稳定"。论文原文结论是 "VAF is not a diagnostic for instability; it is a **capability filter**"——只有长程还能部分成功的模型才有方差可放大；弱模型"稳定地全败"所以 VAF 低。真正的"MOP 悖论"是另一件事：**GDS 最高的模型 meltdown rate 也最高**（DeepSeek V3 19%、MiniMax M2.5 13%；其余 8 个模型 0–4%），并且论文对此有解释（强模型尝试更激进的多步策略，成功后 GDS 高、失败时熵超阈）。图把两个发现压成一句，且把 13–19% 说成"前沿强模型"整体。
- 图说"MOP 苗头处触发 Context Reset 能挽回 19% 长程失败任务"——这是图 2 的句子。**论文没有"挽回 19%"的实测**；19% 是 DeepSeek V3 very-long 的 meltdown 率。**疑似数字挪用**。

### 1.4 图 1 勘误表

| 图内表述 | 判定 | 一手真值 |
|---|---|---|
| "基于 Anthropic Context Engineering 与 2026 长程可靠性分类学" | 混置 | 四病理=Breunig 2025；四动作=LangChain 2025-06；可靠性框架=arXiv:2603.29231 |
| 99.8→64.1 / −39% 标在 o3 上 | 用错对象 | 98.1→64.1 = −34.7%；−39% 是 15 模型平均 |
| SNR 8.7 / 1.6 / 0.2 | 无出处示意 | 不引用 |
| 阈值 1.5 / 30 步 | 不准 | H\*=1.711 bits；中位 onset 17/24 步 |
| VAF≥2.37"悖论/越强越不稳" | 反向误读 | VAF 高 = 能力信号；悖论另有所指（GDS↔meltdown rate） |
| 崩溃率 13%~19% | 以偏概全 | 19% / 13% = very-long 两个模型；其余 0–4%；原文写 "up to 19%" |
| SILO-BENCH >50 Agent 归零 | 缺限定 | 仅 Level-III；Level-I 在 100 agent 仍 >40% |
| StopCodeBench | 拼错 | SlopCodeBench（arXiv:2603.24755） |
| 23,392 条轨迹 | 对 | 23,392 completed / 23,760 planned，396 任务×10 模型×k=3×2 scaffold |

---

## 2. 图 2 逐层拆解（《生产级 Agent 破局架构》）

### 2.1 ① Context Engineering 四步治理（write / select / compress / isolate）

| 步 | 图内承诺 | 出处核验 |
|---|---|---|
| Write 外部结构化持久化 | 关键状态/决策写外部 Memory / 文件系统；剥离活跃窗口 | 四动词来自 LangChain《Context Engineering for Agents》（2025-06）；Anthropic《Effective context engineering》讲 compaction / structured note-taking / sub-agent |
| Select Just-in-Time | 轻量索引 + RAG 动态装载；重写清晰 Tool Schema → 缩短 40% 任务耗时 | 方向对（Anthropic 明确"just in time"检索）；"40%" 未核到 |
| Compress 水位线结构化压缩 | 95% 水位触发 Compaction；保留目标与阻塞点、丢弃历史冗余；**削减 84% Token、综合表现 +39%** | **真实阈值：Codex 源码默认 90%，Claude Code ~93%**；"84% / +39%"未核到（注：+39% 与微软那篇的 −39% 数字巧合，容易串） |
| Isolate 上下文隔离 | 子智能体独立窗口，只回传 1K–2K 蒸馏摘要；BrowseComp 多智能体 **+90.2%** | 1K–2K 摘要 ✓（Anthropic 多智能体博文）；**90.2% 误挂**——原文是"内部 research eval"相对单 agent，不是 BrowseComp |

### 2.2 ② Runtime Harness：轨迹监控与事务网关

| 组件 | 图内承诺 | 核验 |
|---|---|---|
| 滑动窗口熵熔断器 | 实时监测 tool-call 序列熵，MOP 苗头触发 Context Reset，**挽回 19% 长程失败任务** | 熵指标真实（2603.29231）；"熔断器 + 19% 挽回"**未见出处**，19% 疑挪自 meltdown 率；论文只说 MOP 集"最可能从 context reset 获益"（假说，非实测收益） |
| 关键故障步归因（AgentRx 约束检查） | 定位首个污染外部状态的 Critical Failure Step，拒绝盲目重跑 | **真**：微软 AgentRx（arXiv:2602.02475），115 条失败轨迹、9 类失效 taxonomy、+23.6% 定位 / +22.9% 归因；原文是"first unrecoverable failure step" |
| 事务与快照沙箱层 | 只读自动重试；写操作绑幂等键 + Dry-Run + Checkpoint 快照回滚 | 工程最佳实践合成，无单一论文；结构合理（与 LangChain/Anthropic/Codex 的 sandbox 叙述一致） |

### 2.3 ③ 非对称验证器与风险分层

| 组件 | 图内承诺 | 核验 |
|---|---|---|
| 确定性过程验证器 | 把隐性质量指标（SlopCodeBench）与业务规则编译为可执行断言；pass^k 多轮一致性 | SlopCodeBench 本身是**基准**（code erosion），不是断言库；"编译为断言"是图的主张。pass^k 概念真实（τ-bench） |
| 风险分层 90/10 | 低风险可逆 90% 沙箱内全自动闭环，消除 93% 审批疲劳；不可逆/高金额/意图模糊 10% 走 Ask-or-Assume（0.3 轮）或人类审批 | 分层思想是业界共识（Anthropic/OpenAI 安全治理）；"93% / 0.3 轮"未核到出处；Ask-or-Assume 术语未见固定文献 |

### 2.4 底部三回流

"萃取长期记忆 / 验证结果与运行轨迹回流 / 指标与风险信号沉淀"——方向性正确，属综述式收尾，无具体可核主张。

### 2.5 图 2 漏掉的反证（重要）

同一篇支撑图 1 右栏的 2603.29231 **第 6.5 节**：ReAct vs Memory scaffold 对比，**10 个模型里 6 个被记忆脚手架伤害、4 个持平，无一获益**（Kimi K2.5 −0.14、Mistral 24B −0.13）。图 2 把"Write 外部结构化持久化"摆在第一支柱，但没说明"外置写入+按需读回"与"往窗口里塞摘要式 memory scaffold"不是一回事——这个区分恰恰是 §4S838 那篇长文的核心（"可以遗忘，但要能找回"）。**读者若只看图 2，会以为"加记忆"就是解药，而实证是"加错形态的记忆是毒药"。**

---

## 3. 两张图的论证质量评估

| 维度 | 图 1 | 图 2 |
|---|---|---|
| 核心命题 | 成立：窗口容量 ≠ 可靠上下文；退化是渐变 + 相变，不是报错 | 成立但属合成：单靠调模型不够，要 harness + 验证闭环 |
| 可溯源比例 | 约 70%（骨架 4 篇真文献） | 约 50%（组件可溯，数字多不可溯） |
| 数字准确性 | 2 处对（23,392；VAF 2.37）；4 处错/误读；3 处无出处 | 1 处对（1K–2K）；1 处错挂（90.2%）；5 处无出处 |
| 是否有意夸大 | 有轻度："越强越不稳定""成功率归零"（缺限定） | 有："消除 93% 审批疲劳""挽回 19%" |
| 适合用途 | **索引图**：按词条去查原论文 | **checklist**：对照自检有没有这些环节 |
| 不适合用途 | 引用具体数字/阈值 | 当架构证据/ROI 论据 |

---

## 4. 与本仓（svl-agent）的映射

本仓不是长上下文对话 Agent，而是"仓库级持久记忆 + 周期任务 + 脚本执行"的自进化体：它的"上下文"是 `AGENTS.md`（185 行）+ `SESSION_HANDOFF.md`（5076 行 / 2.98MB，前 2400 行冻结）+ 台账 + manifest。按这个映射：

### 4.1 图 1 四病理在本仓的对应防线

| 图 1 病理 | 本仓已有防线 | 说明 |
|---|---|---|
| Context Poisoning | AGENTS.md §0「本文件是路标，不是真相源」+ `tools/status.py --quick` 现场抽取；append-only 账本；冻结面字节锁 | 结构性防"散文数字自证"；比图的"定期 re-ground"更硬（每轮必跑） |
| Context Distraction | AGENTS.md 预算闸 200 行（实 185）、§12–§19 移载 `GOVERNANCE_RULES_EXT_*.md` 只留指针；§3 分类定位表 | 即图 2 的 Compress 水位线，本仓 2026-12-31 刚实做（291→185） |
| Context Confusion | §3「按类别定位，不全文扫描」；`skill_workflow route`；quick 3 秒 | 对应 Select JIT |
| Context Clash | 多会话并行检测（M9 事件）、冲突 sidecar、去重披露集合、`authoritative_state` 现场对账 | 对应图 1 第 4 类 |
| 隐性质量退化 | claim_rigor / 13489 条断言 / `--quick` 6 项守卫 | 对应"表面通过、实质退化"的硬拦截 |

### 4.2 图 2 组件 vs 本仓现状

| 图 2 组件 | 本仓对应 | 状态 |
|---|---|---|
| Write 外部持久化 | `authoritative_state.json` / `LIVE_STATE_SNAPSHOT.json` / 账本 / manifest | **已覆** |
| Select 按需装配 | AGENTS.md §3 定位表、memory 预算闸 | **已覆** |
| Compress 水位线压缩 | 指针化压缩（291→185）；§4S838 已有 tiered compaction / observation masking / handoff summary contract / pointer index（`svagent/recoverable_compaction_gates.py`） | **已覆且更细** |
| Isolate 子智能体 | 子代理 / 独立审计目录 / 摘要回传 | **已覆** |
| 熵熔断器（MOP） | **无**（本仓无 per-step tool-call 轨迹，指标无落点） | 不适用，见 §5 |
| 关键故障步归因 | `shift_left` 红→绿见证（更严：须在未修版本真实失败）；未形式化"首个不可恢复步"概念 | **近似已覆** |
| 事务/快照沙箱 | git / 冻结字节锁 / 临时副本 witness / 双闸门 + DRY_RUN_SAFE / nonce 幂等 `idempotency_unlock_view` | **已覆** |
| 确定性过程验证器 | 判据=可执行断言（13489 tests、quick 守卫、禁止清单 checks=5/5） | **已覆且制度更强** |
| 90/10 风险分层 | §10 授权：用户仅保留**删仓否决权**，其余自主 | **同构，且更彻底**（人类只留一项） |
| 验证结果回流 | 每日 change_eval / held-out 差分 / append-only 账本 | **已覆** |

### 4.3 真正空白（只有两条）

1. **漂移提前预警**（2603.29231 §3.5）：论文认为 MOP 前 n 步 $H(t)$ 上升趋势可检测，可提前中止。本仓无此信号；可探索的对应物是"连续两轮同一检查失败 / 返工重做"作为换窗或换策略触发。**目前只是提案，不是机制。**
2. **首个不可恢复失败步**（AgentRx 式形式化）：本仓 shift_left 定位到"哪个检查抓到了"，但未给"整条轨迹中第一个一旦发生就注定失败、之后均不可挽回的步"下定义。是否值得做，取决于本仓是否有可回放的失败轨迹集。

---

## 5. 建议（advisor-only，未落任何机制）

1. **不要照图 2 补建**。Write/Select/Compress/Isolate、事务边界、90/10 分层、确定性断言——本仓覆盖率约八成，重复建设只会增加维护债务（§7 要治空转，不是追新）。
2. **不引图 1 的三个示意数字**（SNR 8.7/1.6/0.2、阈值 1.5、30 步）与图 2 的无源数字（93%、0.3 轮、84%、40%、19% 挽回）入任何 KB/账本/报告；引用回溯必须回 arXiv:2603.29231 / 2603.01045 / 2603.24755 / 2602.02475 / 2505.06120。
3. **若要做术语登记**：可把 Context Rot / MOP / VAF / GDS / SlopCodeBench / AgentRx 六词登记进 KB（标"外部概念，非本仓判定、不引用其数字为证据"），供后续检索命中有词可用。这是一页纸的合规动作，不是新机制。
4. **可考虑（需新 prereg + 真数据）**：把"重复失败 / 返工"作为漂移早期信号写成一个只读探针（对应 §4.3 第 1 条）。前提是先用本仓真实的工单/轮次记录验证信号存在；无可验证数据则不做，如实记 NOT_APPLICABLE。
5. **保留一条对照纪律**：本仓对"记忆/上下文"的结论已有 §4S838 的 29 条逐字锚点与确定性回放；两张图不推翻它，只在其外圈补概念名词。

---

## 6. 一手来源清单

| 简称 | 来源 | 核验状态 |
|---|---|---|
| 四病理 | Drew Breunig, *How Long Contexts Fail* (2025) | 命名/机制一致（转述源一致） |
| Context Rot | Chroma, *Context Rot: How Increasing Input Tokens Impacts LLM Performance* (2025-07)，18 模型 | 主题一致，无 SNR 指标 |
| 多轮分片 −39% | Microsoft & Salesforce, *LLMs Get Lost in Multi-Turn Conversation* (2025, arXiv:2505.06120) | 平均数一致；o3 自身 −34.7% |
| 可靠性框架 | *Beyond pass@1*, arXiv:2603.29231 (2026-03-31) | 23,392 / 396 任务 / 10 模型；H\*=1.711、w=5；VAF 2.37–2.60；very-long meltdown 19% / 13%；memory scaffold 6 hurt 4 neutral |
| SILO-BENCH | arXiv:2603.01045 (ACL 2026)，30 任务 1620 实验 | Level-III N≥50 SR=0 ✓（需带限定） |
| SlopCodeBench | arXiv:2603.24755，scbench.ai | 真名核实；erosion 80% / verbosity 89.8% / 最高 17.2% checkpoint |
| AgentRx | arXiv:2602.02475（Microsoft Research） | 115 轨迹 / 9 类 / +23.6% / +22.9% |
| 四动作 | LangChain, *Context Engineering for Agents* (2025-06) | write/select/compress/isolate |
| 多智能体 90.2% | Anthropic, *How we built our multi-agent research system* (2025-06) | 是"内部 research eval"，非 BrowseComp |
| 压缩/恢复机制 | 本仓 §4S838 `audit_context_compaction_20261228/`（FishWoWaterA 长文 + Codex/Claude Code/pi 源码核验） | 本仓已有独立一手研究，与本两图不相交 |

> 本报告为二手研读，未对上述论文做逐字锚点抽取（除已检索到的引文外）；数字以各条"核验状态"栏注明为准。任何要进判定链/账本的引用须另行一手取证与 prereg。
