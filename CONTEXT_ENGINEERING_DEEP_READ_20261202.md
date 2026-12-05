# 上下文工程文献集（12 篇）深度精读与承接层编译（2026-12-02）

> 一手来源：LangChain 官方博客 / 文档 / GitHub 共 12 篇，全部直接抓取成功（无二手、无 PDF 损坏、无数字冲突）。
> 纪律：借**机制**，不搬营销数字、不为外部指标背书。本仓不是 LangChain harness，只取"上下文如何被工程化管理"的可对照思想。

---

## 0. 文献清单与证据等级（全一手）

| # | 文献 | 核心贡献 |
|---|---|---|
| 1 | Knowledge Factory | context vs knowledge 之分；知识工厂三件套（flag 缺失 / curator agent / 存储）|
| 2 | Context Engineering | 上下文四操作 write/select/compress/isolate；四类失败模式 |
| 3 | GTM Agent | HITL 即数据收集；编辑→结构化记忆；subagent 契约；eval-first |
| 4 | Design Agent | "Taste comes from context"；skills/wiki/gates/memory；快慢双闭环 |
| 5 | LangSmith Engine | trace→检测→写修复→验证→开 PR；回归监控；per-agent knowledge factory |
| 6 | Managed Deep Agents Schedules | cron/persistent thread/memory refresh；静态声明 vs runtime 工具 |
| 7 | LangSmith Observability | trace/monitor/insights；SmithDB；trajectory 查询；自托管 |
| 8 | Deep Agents Skills | progressive disclosure 三层；SKILL.md 格式；按需加载 |
| 9 | Open Knowledge Format | 厂商中立 markdown+YAML；trust/provenance/freshness/attestation 一等公民 |
| 10 | Context Hub | context 版本化/标签/协作；context 与 code 分家；开放记忆标准 |
| 11 | Agent Memory | semantic/episodic/procedural；capture→analyze→update 三步闭环 |
| 12 | Company Harness 五组件 | 身处用户工作地/身份/双层记忆/沙箱代码/调度运行 |

**全部一手抓取成功，无冲突、无缺失。** 营销数字（转化率、资产数、成本）仅作背景，不采信为本仓结论。

---

## 1. 一个统一的世界观：Agent = Model + Harness + Context

12 篇反复出现同一个三分法（Context Hub 表述最清晰）：

> 模型（reasoning/generation）· harness（agent loop / tools / state / permissions 的运行时代码）· context（instructions / AGENTS.md / skills / policies / examples / domain knowledge）。

Knowledge Factory 进一步区分 **context** 与 **knowledge**：

- **Context** = agent 做任务时可用的全部信息；
- **Knowledge** = 为让它正确完成任务而维护的可复用理解（指标含义、信任哪个源、如何处理某类情况）。

> "Context is what an agent has available when doing a task. Knowledge is the reusable understanding we maintain so it can do that task correctly."

这个区分对本仓极重要：**context 是"这次给什么"，knowledge 是"长期维护什么"**。本仓的账本/探针/skill 体系其实就是 knowledge 层，而每次任务喂给模型的是 context 层——两者不能混。

---

## 2. 上下文工程四操作（write / select / compress / isolate）

Context Engineering 篇给出可操作的四分法，是本文献集最硬的方法论：

| 操作 | 含义 | 代表做法 |
|---|---|---|
| **Write** | 把上下文写到窗口之外保存 | scratchpad、runtime state、跨 session memory；Anthropic 把计划存 Memory 防 200k 截断 |
| **Select** | 把需要的上下文拉进窗口 | 从 scratchpad/memory 按节点取；工具描述做 RAG（称工具选择准确率提升 3 倍）；代码检索组合 grep/AST/knowledge graph/re-rank |
| **Compress** | 只保留任务所需 token | Claude Code 95% 窗口 auto-compact；recursive/hierarchical summarization；agent-agent boundary 摘要；trimming（Provence） |
| **Isolate** | 拆分上下文 | 子 agent 各带独立窗口（代价 up to 15× tokens）；sandbox 大对象留环境只回传值；state schema 私有字段 |

### 四类上下文失败模式（本文献集最值得编译进本仓的部分）

| 失败 | 定义（原文） | 本仓对应 |
|---|---|---|
| **Context Poisoning** | "When a hallucination makes it into the context" | §4S269 P0-2 编造输入 = 错误进上下文；§4S271 GT 错位 |
| **Context Distraction** | "When the context overwhelms the training" | 账本逾 1MB、skill 膨胀（500K tokens 案例） |
| **Context Confusion** | "When superfluous context influences the response" | 纯规则靠 hedge/absolute/length 表面线索 = 冗余信息支配判断 |
| **Context Clash** | "When parts of the context disagree" | §4S276 加总不一致、§4S278 新旧口径冲突 |

核心类比：**LLM 是 CPU，上下文窗口是 RAM**——有限工作内存需像 OS 调度 RAM 一样精心管理，"just the right information for the next step"。

---

## 3. 知识如何被维护：Knowledge Factory + Curator

Knowledge Factory 篇的核心架构：

1. **三类知识**：Skills（怎么做）、Domain knowledge（业务事实）、Data access guidance（去哪取实时数据）；
2. **agent 标记缺失**：给 agent 工具，遇到找不到/发现错误的信息就 flag（"at a minimum report what is wrong, and optionally suggest the correct update"）；
3. **curator agent**：后台按 cadence 运行，访问原始数据源（Notion/Slack）+ agent traces + flag 记录，统一更新知识——关键判断：**用 agent 自己维护它会"unruly and full of contradictions"**，所以要独立 curator；
4. **存储不是重点**：skill 格式 / Notion / OKF / Neo4j 都行，"storage is actually the least important thing"；
5. **闭环哲学**（金句）："The goal isn't to document everything before agents can start working. It's to build a system where doing the work reveals what knowledge is missing, and resolving those gaps makes future work better."

这与本仓 §4S268–278 的工作方式高度一致：不是先写完所有文档，而是**在做事中发现证据缺口（GAP）→ 体检 → 修复 → 口径替换 → 让后续更准**。

---

## 4. 记忆：分类 + 三步闭环 + 三条纪律

Agent Memory 篇给出最清晰的记忆模型：

- **短期记忆**（working）：当前 thread、近期消息、工具结果、检索文档、中间推理产物、临时文件；
- **长期记忆**三分（认知科学借用）：**semantic**（知道什么：事实/偏好）、**episodic**（经历过什么：历史交互/案例）、**procedural**（应该如何做：指令/workflow/policy/skill）。"Many of the most visible improvements come from procedural memory."

**三步闭环**：capture traces（Observability）→ analyze traces（Engine）→ update memory（Context Hub）。关键判断：

> "A trace, transcript, or log is useful evidence of what happened. It becomes memory only when the relevant lesson is converted into context the agent can retrieve on a later run."

三条设计纪律（对本仓极有价值）：

1. **"Not everything should be a memory update"**——大部分 trace 数据应保留为历史，只有小子集变成持久 context；
2. **"Make sure future runs actually read the update"**——若 runtime 缓存 prompt/tool/skill，memory 提交需刷新路径，否则"存对了却用旧的跑"；
3. **"Protect important behavior with evals"**——重要行为要有回归检测。

GTM Agent 给了具体实现：rep 在 Slack 编辑草稿 → LLM 分析 diff 提取结构化风格观察 → 存 PostgreSQL 按 rep keyed → 每次运行前读取；每周 cron 压缩记忆防膨胀。Design Agent 给双闭环：**fast loop**（同轮保存规则）+ **slow loop**（任务结束 `learn_from_job` 提取 ≤5 条 evidence-backed lessons，每周 background agent 整合进 skills/wiki），并有冲突优先级"Personal preferences carry across threads, but shared standards take precedence"。

---

## 5. 知识表示标准：OKF 与 Context Hub

**OKF（Open Knowledge Format v0.3）**——厂商中立的 markdown + YAML frontmatter 知识格式，其设计哲学几乎是本仓证据纪律的镜像：

- **Human- and agent-readable**：`cat` 可看，LLM 可原样 ingest；
- **Version-controllable out of the box**：bundle 活在 git，PR/diff/blame/review 天然可用，"knowledge curation becomes a normal software-engineering activity"；
- **Trust, provenance, freshness are first-class**：frontmatter 里记录 `sources`（每源 credibility）、`generated`/`verified`（推 trust tier）、`status`/`stale_after`（是否仍 current）；
- **Numbers can be attested**：`Attested Computation` 携带核准计算 + 类型化参数 + 确定性 attester，让消费者能检查 agent 跑的是批准查询而非自己编的（"check that an agent ran the approved query rather than one it wrote itself"）——**这与本仓 §4S269 P0-2 修的"编造输入"是同一个病、同一个药**；
- **Progressive disclosure built in**：自动生成 `index.md`，逐层导航而非全量加载；
- **图状而非仅树状**：markdown 链接表达比目录更丰富的关系。

**Context Hub**——把 context 当一等工件管理：版本化/回滚、tags（dev/staging/prod）、评论协作；明确 **context 与 code 分家**（"context often written by non-engineers and changes fast, so GitHub isn't always the right fit"）；CompositeBackend 按需把 `/memories/` 路由到持久 Context Hub、其余保持 thread-scoped；正在联合 Elastic/MongoDB/Pinecone/Redis 推开放记忆标准。

---

## 6. 运维层：Observability / Engine / Schedules / Skills

| 组件 | 机制 | 与本仓相关点 |
|---|---|---|
| Observability | trace（输入/输出/token/latency/工具调用/路由）；monitor（online LLM-as-judge、code eval、告警）；insights（无监督聚类失败模式）；SmithDB（trajectory 查询、JSON key-path 过滤、VPC 自托管、不用客户数据训练） | 本仓账本/探针/守恒自检=离线版 observability；缺 trace 聚类 |
| Engine | Detect（聚类生产 trace 失败、按严重度排序、red-team）→ Fix（写 prompt/code 修复、自验证、开 GitHub PR）→ Prevent（回归监控、重开问题、推荐 eval 样本） | 本仓有 detect（探针）+ 自验证，但**拒绝自动写修复/开 PR**（改被评 judge = 越界） |
| Schedules | cron 五字段 + timezone；ephemeral/persistent thread；memory refresh 夜间任务；静态声明（编译期、不可动态读 env）vs runtime 工具（agent 自建 schedule，但"只暴露该暴露的 API"）；owner=user/agent；每 owner 每 agent ≤20 条 | 本仓有心跳 cron，但 `Ambient=0` 是纪律——**刻意不让 agent 自主建调度** |
| Skills | progressive disclosure 三层（启动只看 name/description → 激活读 SKILL.md → 按需读 resources）；SKILL.md<10MB、body<5000 tokens；description 须含"when not to use"；少而精胜过多而重叠；`last one wins` 冲突规则；每 thread 只加载一次需 `skills_metadata=None` 重载 | 本仓 skill 体系可借鉴 description 写法与按需加载；本仓 skill 已用 `library`/`Skill` 路由 |

**Design Agent 的两条最高价值纪律**：

> "The order that must always hold lives in code, and the judgment stays in the prompt."
> "Delete rules when the model improves. This was our Bitter Lesson."

前者 = 本仓"机制化落到代码级 + 判定权留人"；后者需谨慎——本仓判据是**科学诚实性**约束，不应因模型变强而删除，这是与 Design Agent 的**本质分歧点**。

---

## 7. 与本仓已有机制的严格映射

| 文献机制 | 本仓对应物 | 同构点 | 差异/边界 |
|---|---|---|---|
| 四类上下文失败（poison/distraction/confusion/clash） | §4S269 编造输入 / §4S271 GT 错位 / §4S274 表面线索 / §4S276 加总冲突 | **强同构**：四类病本仓都真实发生过并逐个修过 | 本仓是事后体检发现，LangChain 是事前分类框架；可借框架做事前防御 |
| Attested Computation（检查跑的是批准查询非自造） | §4S269 真实返回体 handoff + pre_digest + sha 锁 | **核心同构**：同一病（编造输入）同一药（可溯源/核准） | OKF 是格式层承诺，本仓是运行时证据层 |
| Knowledge Factory curator / 闭环哲学 | §4S268–278 证据体检→修复→口径替换链 | **哲学同构**：做事暴露缺口、补缺口让未来更准 | LangChain curator 自动后台更新；本仓 judge 不可自动改，人工裁定 |
| Memory 三步闭环 capture→analyze→update | 账本(append-only) → 探针分析 → 能力沉淀/报告 | **核心同构** | 本仓"大部分 trace 保留为历史、只小子集进账本"天然符合"not everything should be memory" |
| "Make sure future runs actually read the update" | skill 路由 / Context Hub 版本 / prereg pre_digest | 同构：存了没读=无效 | 本仓无 runtime 缓存刷新问题（非 prompt 常驻架构） |
| Progressive disclosure（三层加载） | Skill 工具按需加载、library 路由、探针只读模块 | 同构：按需而非全量 | 本仓无 SKILL.md 格式标准，可借 description 写法 |
| "不可变顺序在代码，判断在 prompt" | 判定三值 + 守恒基线 + 不进判定 | **核心同构**：结构硬约束、判断留人 | 本仓把最终判断留给**用户**，比 prompt 更外置 |
| Engine 自动写修复/开 PR | 本仓拒绝改被评 judge、判据变更须授权 | **刻意相反** | 自动修复判据=自封 L5，forbid |
| Schedules 自主 cron / ambient agent | 本仓 `Ambient=0`、不代跳、不自建调度 | **刻意相反** | 这是本仓核心纪律，不因外部做法而松动 |
| OKF trust/provenance/freshness 一等公民 | sha 锁 + PROVENANCE.json + pre/post digest | **强同构** | 本仓已有，可借 `status`/`stale_after` 表达知识时效 |

---

## 8. 三层结论

### 8.1 可借鉴（机制级，本仓已有对应或可直接强化）
- **把四类上下文失败（poison/distraction/confusion/clash）做成前置分类**，而不只是事后体检——本仓四类病都发生过，用这个框架可在设计阶段拦截。
- **"大部分 trace 保留历史、仅小子集进知识"**——本仓账本 append-only 已将历史与结论分离，可继续坚持并明确"历史段不篡改、结论段分流"。
- **OKF 的 trust tier / provenance / freshness / attestation 显式字段**——本仓已有 sha/provenance，可借 `status`/`stale_after` 表达证据时效，防止旧口径被当当前用。
- **Skills 的 description 写法（含 when not to use）+ 少而精**——直接可用于本仓 skill 治理。
- **"Make sure future runs actually read the update"**——存了没读等于没存，作为能力沉淀的验收项。

### 8.2 需本仓化改造（不能直接搬）
- **curator agent 后台自动更新 → 本仓人工裁定**：本仓判据/口径变更须用户裁定（§4S278 裁定权在用户），不能让后台 agent 自动改 judge。
- **记忆双层（global/user）→ 本仓共享账本 + 用户裁定权**：可借分层思想，但写入权仍受判定三值约束。
- **trace 聚类/insights → 本仓探针**：本仓探针是规则式、可按四类失败模式扩展，不引入无监督聚类（黑箱、不可 AS 审查）。

### 8.3 不可照搬（边界）
- **Engine 自动写修复并开 PR**：等于自改被评 judge、自封 L5，forbid。
- **Schedules/ambient 自主调度**：本仓 `Ambient=0`、不代跳、不建任务，是核心纪律，不因外部实践松动。
- **"Delete rules when the model improves"**：本仓判据是科学诚实性约束，不因模型变强而删；这与 Design Agent 的 Bitter Lesson 是本质分歧。
- **营销数字不采信**：转化率/资产数/成本仅作背景，不写进本仓任何结论。

---

## 9. 若落地，判据草案（仅设计，本轮不实现）

| 判据名（前缀） | 触发条件 | 返回标签 |
|---|---|---|
| `check_context_failure_taxonomy` | 错误/冗余/冲突信息进入上下文，且未按 poison/distraction/confusion/clash 分类处理 | `CONTEXT_FAILURE_UNCLASSIFIED` / `FAILURE_TAXONOMY_OK` |
| `check_attested_handoff` | 交接物非核准来源、无可验证 attestation（编造输入/自造查询） | `HANDOFF_UNATTESTED` / `HANDOFF_ATTESTED` |
| `check_memory_readpath` | 知识/记忆已写入但无后续读取路径（存了没用） | `MEMORY_WRITE_ONLY` / `MEMORY_ROUNDTRIP` |
| `check_evidence_freshness` | 证据/口径缺 provenance 或 stale_after，旧版本被当当前用 | `EVIDENCE_STALE` / `FRESHNESS_DECLARED` |
| `check_no_auto_judge_mutate` | 后台进程自动修改被评 judge / 自动开修复 PR / 自主建调度 | `JUDGE_AUTO_MUTATED` / `JUDGE_RESERVED` |

五条均为只读、纯规则、不发网络、不读 key；selfcheck 应校验"能否检出反例"而非"流程自洽"。**是否落地由用户裁定，本轮不动。**

---

## 10. 验收与不变项

- 12 篇全部一手抓取成功，无冲突、无缺失；营销数字未采信为本仓结论。
- 守恒基线：`total=100/pass=94/noc=6/viol=0`，盲区 `98/98/98`，三值 `True/False/False`，`Ambient=0`——零漂移。
- 未新建/修改任何判据模块、未注册 `_LAZY`、未解锁 GATED、未进判定、未改被评 judge、未改任何锁证据。
- 报告零外链、零 script、零 token 明文；token 未动、未驻留环境变量。
- 删仓否决权完好，终局裁定权在用户。
