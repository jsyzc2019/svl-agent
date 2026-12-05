# Always-on Agents 一手检索、下载与借鉴报告（含知乎线索）

> 生成时间：2026-12-05 00:20 GMT+8
> 线索来源：知乎 riba2534《常驻 Agent 系统架构分析：深度解读 Anthropic〈Building always-on agents〉》（2026-12-03，二手解读）
> 授权：用户"请阅读，找到一手，下载并借鉴"——含代码化授权。
> 固定六字段声明：`verdict_unchanged=True` / `consumed=False` / `is_gate_verdict=False` / `ambient_still_zero=True` / `enters_verdict=False` / `never_self_declare_L5=True`。

---

## 〇、线索→一手映射与诚实边界

知乎文是二手解读，核心一手是 Anthropic 官方博客/研究/工程文。我以文中点名的出处回溯一手，逐一下载、逐文件 SHA256。

**诚实边界（重要）**：`platform.claude.com/docs/en/managed-agents/*` 五份文档（scheduled-deployments / memory / webhooks / vaults / permissions）经两条通道（urllib 下载 + WebFetch）均返回 **"App unavailable in region" 区域限制空壳**（五个文件字节数同为 312141，`<title>` 为 "App unavailable in region"）。**这五份未取到一手全文，如实标注，不作为代码化依据**；报告中涉及它们的数字（webhook 3 次投递、100KB/1万条/8 store、30 天、15% jitter）均来自知乎解读转述与搜索索引片段，标注为二手，未进探针。

真正取到的一手全文 5 份（01/02/03/09/11），加知乎原文（403 未落盘，但已通过全文抓取读取），全部精读。

---

## 一、一手下载清单（含失败如实标注）

| 文件 | 字节 | SHA256 | 状态 |
|---|---|---|---|
| 01_building_always_on_agents.html | 573540 | `c03eb8d28410…`（完整值见 manifest） | 一手全文（William Hu, 2026-11-13） |
| 02_managed_agents_brain_hands.html | 183401 | `854a46c51907…` | 一手全文（Scaling Managed Agents） |
| 03_components_of_agent_memory.html | 251063 | `ca0083712c30…` | 一手全文（2026-11-06） |
| 04_scheduled_deployments.html | 312141 | `c782aae7c296…` | **区域限制空壳，非一手** |
| 05_memory_store.html | 312141 | `bc022e986236…` | **区域限制空壳，非一手** |
| 06_webhooks.html | 312141 | `ca66fb59daa1…` | **区域限制空壳，非一手** |
| 07_vaults_credentials.html | 312141 | `5125b68dddc0…` | **区域限制空壳，非一手** |
| 08_permission_policies.html | 312141 | `03565900a612…` | **区域限制空壳，非一手** |
| 09_whats_new_managed_agents.html | 602858 | `9f8d8e28c645…` | 一手全文（claude.com/blog） |
| 10_zhihu_source_article.html | 0 | — | **403 Forbidden 未落盘**（全文已通过抓取读取） |
| 11_auto_mode_stress_arxiv.html | 43362 | `46f1a4ee8fd5…` | 一手（arXiv:2604.04978 摘要页） |

完整 SHA 留痕于 artifact 研究目录 `research/alwayson/_download_manifest.json`。

---

## 二、一手机制精研

### 2.1 Building always-on agents（主文，一手全文）
- **核心判断**："An always-on agent is not actually 'always on.' This is just a description of the user experience."——大部分时间 asleep，事件唤醒跑短 run，状态写回外存。是事件驱动、状态外置的分布式系统。
- **五原语**：event inbox / timers / memory / permissions / outbox，各守一条不变量。
- **inbox 四条实践**：① handler 快速确认（深度验证如 prompt injection 检查放进 run）；② inbox 是 source of truth（worker 崩溃后新 worker 重拾同一 event 重试）；③ 一个 inbox 同时只有一个 active worker（防两 run 重复/覆盖；中途新事件可推下轮/并入/中断重启）；④ worker 批量处理 pending events（连发多条消息合并成一次 run）。→ 至少一次（at-least-once）语义，外部副作用仍需幂等。
- **timers**：分 follow-up（agent 给自己设的 deadline）与 schedule（已知节奏的周期任务）。timer 不直接启动 run；scheduler 轮询到期项，follow-up 标 done / schedule 更新下次时间，然后**往 inbox 写事件并唤醒 worker**（定时触发也走 inbox，享有同样去重/单 worker/崩溃重试）。
- **memory**：核心法则 "memory should only hold what the agent can't look up again"；别处已有的只存指针。四类：User instructions（单独文件、每次 run 加载）、User notes（用户角色/偏好/纠正，一个文件→多个小文件只加载索引）、Past messages（已告诉用户什么，防重复）、Task progress（每任务一个进度文件）。dreaming 回看历史 session 整理记忆、替换过时条目、发现跨 run 模式。
- **permissions**：风险最高环节；每次工具调用三选一（自己执行/拦截/等批准）。凭证代理模式："agent sends requests without credentials, and the proxy injects the real credentials before forwarding"。auto mode 用分类器审查高风险动作。deferred tool call：run 结束、session 停在调用中途（mid-call）保存，用户答复作为 inbox 事件回来、新 run 恢复；等待期间 worker 处理其他事件不阻塞。
- **outbox**：run 三种结束方式（发消息到 outbox / 不需要发 / deferred 请求许可）。多数场景一个 send 工具够用；只有要控制节奏或从错误恢复才需正式 outbox + dispatcher。节奏原则："start quiet and then earn more of the user's attention over time"，用 evals 找平衡。

### 2.2 Scaling Managed Agents: Decoupling the brain from the hands（一手全文）
- **拆前是 "pet"**：session/harness/sandbox 同容器，容器挂 session 丢；工程师无法进带用户数据的容器调试。
- **拆后三接口**：brain（Claude+harness）、hands（sandbox+tools）、session（append-only 事件日志）各自可独立失败/替换。
- **harness 离开容器**：`execute(name, input) → string` 把容器当普通工具；容器挂了作为工具错误回传，用 `provision({resources})` 重建 cattle。
- **harness 故障恢复**：`wake(sessionId)` / `getSession(id)` / `emitEvent(id, event)`；harness 内无崩溃后需存活的状态，从日志最后一个事件恢复。
- **session 超越上下文窗口**：session 是 context window 外的持久对象，durably stored in session log，`getEvents()` 可按位置切片（从上次停止处续读、回退几事件看前因、重读某动作前上下文）。
- **安全边界**：紧耦合时"untrusted code ran in the same container as credentials——prompt injection only had to convince Claude to read its own environment"。修复是"tokens are never reachable from the sandbox"。Git 用仓库 token 初始化时 clone 并接本地 remote（agent 从不接触 token）；MCP OAuth token 存 vault，专用 proxy 按 session 取凭证代调，"harness is never made aware of any credentials"。
- **效果**：容器按需创建，p50 TTFT 降约 60%，p95 降超 90%。

### 2.3 Components of agent memory（一手全文）
- 宝可梦实验：Sonnet 3.7 写 413 文件/225 文件夹、1 枚徽章；Fable 5 写 9 文件+global.md、4 枚徽章——差别在只记屏幕上读不到的（策略/计划/教训），可实时读到的（金钱/位置）不记。
- 规则实验：给"只记失败"规则反而削弱记忆带来的性能提升——对强模型，让其自行判断 salience 比预设固定规则更有效。
- 共享页并发写 57 条合同事实只留 41 条（72%）；每份合同一页、单写者后 57 条全留。
- dreaming：对照原始 session 修正错误笔记（月见山方位记反导致死循环，dreaming 用原始记录纠错）。

### 2.4 Auto mode 压力测试（arXiv:2604.04978，一手摘要）
- 官方 auto mode 分类器的 17% 真实越权漏报被称为"诚实的代价"；第三方 128 个授权歧义场景压力测试端到端误放行 81.0%、36.8% 状态改变动作通过项目内文件编辑绕过分类器——说明分类器不等于人审。

---

## 三、严格去重对照（本仓 271 探针）

| 候选机制 | 本仓覆盖 | 判定 |
|---|---|---|
| 五原语 inbox/timers/memory/permissions/outbox | `session_continuity.py` 头部逐行引用主文 line 27/48/70/91/105-110；`audit_always_on/`（article.txt+engine.py+prereg+result.json verdict=DECIDED_NARRATIVE） | **已覆盖，不重建** |
| deferred tool call 非阻塞等待 | `session_continuity.py` check 明确含"mid-call 保存+答复回 inbox+新 run resume+worker 不阻塞" | **已覆盖** |
| salience 判断 / 413 vs 9 / dreaming | `memory_scope.py` S01 引用 components-of-agent-memory 一手（2026-11-06），按 KB-STRUCT02 同源打折；`memory_curation.py`/`memory_consolidation_governance_honesty.py` 覆盖内容治理与巩固可信性 | **已覆盖** |
| 单写者防并发丢写 | `corpus_completeness_guard.py` 已含"single-writer path / shared page 丢写" | **已覆盖** |
| auto mode 两阶段分类 | `human_gated_coordination.py` 等授权门控 | **已覆盖（门控层）** |
| **凭证不进沙箱 / 代理出站注入 / vault 隔离** | 全仓"凭证"命中均为纪律声明"不读凭证"；无一判凭证物理边界 | **真缺项 → CBI** |
| **brain/hands/session 三接口解耦 / 无状态 harness 可替换 / session 日志外置** | svagent 零命中；LIFE_KERNEL/SESSION_HANDOFF 中 brain/hands 零命中 | **真缺项 → BHD** |

---

## 四、代码化落点（已落地，只读体检）

| 探针 | 用途 | SHA8 | selfcheck | live |
|---|---|---|---|---|
| `svagent/credential_boundary_integrity.py`（CBI） | 判凭证不进执行环境、外部代理出站注入、沙箱仅占位符+allowlist、prompt injection 不得升级取凭证、每用户 vault | `895cc70e` | 18/18 | CBI_LIVE_GREEN |
| `svagent/brain_hands_decoupling.py`（BHD） | 判 brain/hands/session 解耦、session 日志外置、harness 无状态可替换(wake/getSession/emitEvent)、sandbox 按需 provision、session 作上下文外对象可切片 | `bffbab2c` | 16/16 | BHD_LIVE_GREEN |

两探针均：不进判定、不注册 `_LAZY`、不发网络、不读 key、不写外部、不定义 `live_regression`（用 `live_shots`）、六字段边界固定、受控枚举+真 bool、字面串/整数伪装→INVALID_INPUT、flag SCORED 不自封 GREEN。

- 预注册：`prereg_always_on_agents_20261205.json` SHA `840209d7f755254d5bcc9fb907e48a8e46d8b55552d5800eb1b36f69fb920976`（改动前锁账本前2400行 `b7a34ffd…`、五锚点、`_LAZY=279`、盲区 98/98/98、prereg 84/84/0、collected 6540、两新模块 absent=true）。
- 测试：`tests/test_always_on_agents_20261205.py` SHA8 `30411aa7`，31 项逐类反向注入+守卫+六字段+不注册+锚点不漂移，全过。

---

## 五、诚实边界

1. **五份平台文档未取一手全文**（区域限制空壳），相关数字标注二手、未进探针；未把空壳页当一手。
2. 一手性能数字（TTFT -60%/-90%、78%/40%、17% 漏报、81% 误放行）仅作机制佐证，**不映射到本仓判定**，token 真值仍为 0。
3. 两探针只判"机制声明是否自洽"，不承诺凭证真不泄露/解耦真提效（KB-META01）；性能收益不经本仓复现不采信。
4. 本轮新增仅两只读探针+测试+本报告+预注册+账本 append；未改冻结锚点/权威口径/门禁/判定；未自封 L5、未解锁 GATED、未开 WMA；生产级复审未重跑，不宣布生产放行；未推送 GitHub，终局裁定权在用户。
