# CoworkOS 精研借鉴（arXiv:2611.03178v1 + 项目主页，2026-12-09）

## 0. 取证与去重
- **一手**：arXiv:2611.03178v1《CoworkOS: Scaling Agent Coworkers for Real-world Automation》（人大/复旦/北大/上交/NUS/华东师大，2026-11-02）。abs（`16e82f95…`）+ export API（`e151712e…`）+ **HTML 全文 349KB**（`8fec49c6…`）+ PDF 2MB（`fea45bb8…`）；项目主页 17KB（`cd6d01ce…`）。
- **去重**：CoworkOS / 2611.03178 全仓 0 命中；与历史 openJiuwen SwarmSkills（插件生态）/ Fable（多智能体安全）/ minimax-code（harness）主题不同，真增量。
- **prereg 先锁**：`cff2729b…`，15:42:15Z，先于锚点分析；引擎 **18/18 锚点命中、来源/prereg SHA 自洽、三注入自咬全抓**，`overall=true`。

## 1. 核心机制（一手逐字）

### 1.1 「主权与执行分离」——最高价值
> "separates task strategy from execution management: the model decides actions, delegation, and acceptance, while the runtime maintains state and feedback"（P1/P2）

三层架构 Main / Coordinator Runtime / Subagents，可直接执行或同步/异步委托（P3）。最尖锐的一手论断：
> "We resolve this tension by separating authority from execution: **Main owns task-level decisions, Subagents own bounded assignments, and the Coordinator makes the exchanges between them durable and observable.**"（P7/P8）

- 完整任务上下文留在 Main（"the full task context remains in Main"，P9），context-heavy 且可独立的任务交给隔离上下文的 Subagent（P10）；
- Main 是 "the system's point of accountability to the user"（P13）——**主权归属显式**。

### 1.2 长时程连续性 + 人在回路
> "hierarchical workspaces and persistent semantic memory"（P5）；"working files, key decisions, and long-running Job logs remain shareable, reusable, and resumable after interruption"（P6）

- semantic memory 记录 "key decisions, constraints, and unfinished work"（P11）；
- Jobs 保留 status + logs，"work can be picked up accurately after waiting or interruption"（P12）；
- shared application layer 让人与 agent 改**同一份**演进中的文档/presentation/CAD/Blender（P4），人可全程 inspect results 与 redirect activity（H1/H2）。

### 1.3 RSI 自我改进（有界看待）
主页："CoworkOS turns evaluation feedback into the next training run"（H3）；"Five rounds. Eight benchmarks. 33.19 → 42.95."（H4）；论文 P14：GLM-5.3 backbone 对 Qwen3.6-35B-A3B 自动 post-training，+9.76 分。**publisher-reported，依赖大规模训练，不作本仓能力证据。**

## 2. 有界映射（BORROWED_BOUNDED）

| CoworkOS 一手机制 | 本仓对应 | 性质 |
|---|---|---|
| separating authority from execution + Main 为 accountability point | 角色分离（G1 仓外锚点 / G2 权限分离 / G3 同源检测）+ 六字段 `never_self_declare_L5` | 结构同构 |
| Coordinator 使交换 "durable and observable" | append-only 账本、逐行留痕、推送前裁定 | 结构同构 |
| Main 留 full context、Subagent 用 isolated contexts | 冻结面只读、旁路只读探针、能力层概括授权 | 结构同构 |
| semantic memory 记 decisions/constraints/unfinished + Job logs 可恢复 | WORK_ITEMS / PUSH_POLICY 记账 + prereg 快照 + watchdog dispatch 恢复 | 结构同构 |
| shared application layer 人可改同一产物并随时 redirect | 用户逐项裁定、推送前裁定门 | 方向同向 |
| RSI 反馈→下一轮训练闭环 | 借鉴→prereg→核验→裁决的认知闭环（本仓无训练能力） | 仅循环结构认知 |

**增量**：CoworkOS 把「主权归属、执行委托、交换可观测、状态可恢复、人可随时介入」打包成一个可陈述的长时程 harness 架构，为本仓分散的角色分离/账本/记账纪律提供了一致的架构语言。价值在**陈述与对照**，不改实现。

## 3. 红线与验收
- F3 结构性命中：RSI 数字与 12 benchmark 均 publisher-reported、依赖 GLM-5.3/Qwen3.6 训练与共享 GUI 应用层；本仓无对应能力，结构同构不声称获同等能力；论文无显式 limitation 章节，按默认有界处理、不外推。
- verdict 三值 `GAP_INCONCLUSIVE/false/false`、内核 `b030e858`、宪法 `fe56291b`、权威态 `5f7a2584`、result `0f3ccb13` 全零漂移；E1 候选状态未改。
- 未编译门禁、未翻 verdict、未自封等级、六字段恒定、内核不联网。
- **裁决：BORROWED_BOUNDED**——只产出认知增量与有界映射，不落地。
