# InfoQ《GitHub 能流畅打开百万行 PR 了，但人类审查 200 行就开始掉质量》一手精研与借鉴

> 用户请求：阅读 https://www.infoq.com/news/2026/11/github-pull-requests-rebuild/
> 精研日期：2026-12-06　纪律：prereg 先锁后改（`prereg_infoq_pr_rebuild_20261206.json` SHA `9494f730…`）；只借结构纪律不迁移代码；self-reported 数字折扣不采信。

## 1. 一手取证

| 项 | 内容 |
|---|---|
| 英文原文 | InfoQ News，Daniel Curtis 作，2026-11-16；URL `infoq.com/news/2026/11/github-pull-requests-rebuild` |
| 一手来源 | GitHub 工程博客 `github.blog/engineering/user-experience/rendering-huge-pull-requests-in-the-github-copilot-app/`，首席设计工程师 **Alberto Gimeno** 撰 |
| 中文官方 | InfoQ 中文 `infoq.cn/article/2lD2HAAcxyIiD3tkx6KI`（田橙译，2026-12-01），经 WebFetch 取全文 |
| 取证障碍 | 英文站反爬（HTTP 405 + "Let's confirm you are human"）；WebFetch 与 curl 均被拦。改由搜索引擎缓存还原英文全文，并以中文官方页全文 + 腾讯新闻/网易/LavX/Four Signals 多源交叉印证，措辞与数字一致 |
| 关联一手 | 2026-04 前序文 `github.blog/engineering/architecture-optimization/the-uphill-climb-of-making-diff-lines-performant/`；堆叠式 PR 文档（2026-07-30 public preview）；DEV Community 引 Microsoft 研究；Graphite/Pullfrog/CodeRabbit；Codegen CEO Jay Hack |

## 2. 逐字锚点（结构纪律）

1. **分域公式**（不再把 PR 当成单一均匀列表）：
   `总高度 = 确定的代码高度 + Σ 动态区块的有效高度 + 滚动留白`
   代码行在给定字号下高度已知、可预先计算且不反复重建；评论因 Markdown 换行、`details` 展开、回复编辑器增高、图片加载而高度多变。**不强迫一个可变高度虚拟化器同时处理两者**。

2. **按身份键控而非像素位置**：动态区块以 `(文件, 行, 所在侧)` 身份标识，指纹跟踪**内容 / 展开状态 / 测量宽度**；位移或状态变化后不重算全部。

3. **idle-gated 局部批量测量**：浏览器空闲时集中测量已挂载区块，范围限视口前后约 **2400px**；布局修正锚定读者当前视点，**不与主动滚动争位**。

4. **Observer 只标记不写入**（团队坦承的早期错误）：最初每块一个 `ResizeObserver` 把测得高度写回布局 → 典型反馈回路、成本随挂载区块增长；最终 Observer 默认**只 flag 需重测、不直接写高度**，仅当用户主动切换展开状态/回复编辑器时才帧同步写回，使下方代码同帧移动。

5. **永久结构化探针 + 固定样本性能预算**：界面内置检查自身不变量的永久探针，以合成超大型 PR 固定样本在 CI 作为性能预算运行。

6. **autopilot 冷/热启动 + agent 读日志发现回归**：自动化程序按预设流程驱动真实桌面应用冷/热启动，agent 读磁盘日志，无须人工键盘即可发现性能回退。

7. **瓶颈转移论**：AI 编码智能体产 PR 速度超过人审查，瓶颈从写代码转到读代码；Microsoft 研究称 PR 超约 **200 行**审查质量急降；Jay Hack：赢家是围绕"审查而非编写是瓶颈"重构工作流的团队。

8. **数字（self-reported，折扣）**：2200 文件 / 100 万行变更 / 400+ 行内评论 / 2400px / 200 行 / 每行约 8 React 组件 + 10 DOM 元素（后各砍半）。按 KB-RSI07/META01 不采信为普遍规律，不作判定映射，仅作锚点。

## 3. 严格去重（Explore very thorough，10 锚点）

| 锚点 | 判定 | 证据 |
|---|---|---|
| 1 确定性/动态域分离 | 已完整覆盖 | `cache_prefix_stability.check_static_purity`、`dual_anchor_observer` |
| 2 身份键控 | 已完整覆盖 | `prefix_chain_identity.check_chain_dependency`、`retention_quantification_probe.fingerprint` |
| 3 Observer 只标记不写入 | 已完整覆盖 | `dual_anchor_observer.divergence_evidence_snapshot`、`invariant_probe.check_feedback_source_separation`、`heartbeat_writeback_guard` |
| 10 显式授权写例外 | 已完整覆盖 | `temporary_authorization_window`、`permission_ladder_integrity` |
| 5 锚定视点 | 部分重叠 | `no_replay_recovery.check_continue_from_next`、`temporal_anchor.verify_anchor`（有已确认基线续跑，无"当前视点/不与滚动争位"） |
| 6 永久探针+预算 | 部分重叠 | `mechanism_selfcheck`、`secondary_contract`、`ci.yml`（有永久自检+活体样本，但 TIMEOUT 是活性非性能预算） |
| 7 autopilot 冷启动回归 | 部分重叠 | `brain_e2e`、`heartbeat_observable_crosscheck`、`circadian_beat.yml`（有自动真跑+日志三源对拍，判账本丢失非性能回退） |
| 8 审查带宽瓶颈 | 部分重叠 | `supervision_viability`、`overview_delivery_integrity`（有验证是瓶颈/规模化分片，无"产出速度≠消化带宽"可判据） |
| 4 视口局部窗口 idle 测量 | **真空缺** | 最近 `prefix_recovery_boundary.check_swa_window` 是缓存局部窗口、`heartbeat_liveness_lease_probe` 是活性租约，均不覆盖 |
| 9 大变更拆独立验证栈 | **真空缺** | 最近 `generational_evidence_audit.check_change_scope`、`overview_delivery_integrity.check_chunk_chain` 均不判"可独立验证增量栈" |

**结论**：4 项已覆盖否决重建；取真空缺 4/9 + 部分重叠 6/7 暴露的实质缺口（性能预算≠活性门限、无冷/热启动回归检测）三组新探针。

## 4. 三只读探针落点

| 探针 | 文件 | 检查 | selfcheck |
|---|---|---|---|
| VMP 视口测量门 | `svagent/viewport_measurement_gate.py` | `check_idle_gate`（忙碌测量拦截）/ `check_viewport_window`（窗口外、与滚动争位、未锚定视点拦截）/ `check_batch_read_no_write`（写回布局反馈回路、单读、未挂载拦截） | 17/17 |
| ISG 增量栈门 | `svagent/incremental_stack_gate.py` | `check_stack_decomposition`（单体提交拦截）/ `check_independent_verifiability`（栈间依赖拦截）/ `check_no_monolithic_commit`（不可回放、藏于批量拦截） | 15/15 |
| ARP autopilot 回归 | `svagent/autopilot_regression_probe.py` | `check_performance_budget_distinct_from_liveness`（仅活性 TIMEOUT 拦截）/ `check_synthetic_fixture_stable`（样本重生成拦截）/ `check_cold_warm_log_replay`（单启动、无日志、需人工拦截） | 17/17 |

骨架统一：受控枚举 `mode` + 真 bool，字面串/整数伪装 → `*.INVALID_INPUT`；中文锚点集中 `_A`；`blocked_at` 命中即短路；六字段固定；flag `*_PROBE_SCORED` 不自封 GREEN；不注册 `_LAZY`、不定义 `live_regression`（用 `live_shots`）。测试 `tests/test_infoq_pr_rebuild_20261206.py` 46 项反向注入守卫全过。

## 5. 五条可迁移借鉴

1. **确定性域与动态域分而治之**——凡是"可预计算 + 需运行时测量"混合的系统，不要用一个通用机制同时服务两者，否则必错其一。本仓已用冻结整文件哈希 vs 前缀锚定双口径实现，此文是同源印证。
2. **身份键控优先于位置键控**——缓存/证据/断言以逻辑身份（父 hash + token + extra、文件+行+侧）标识，位移与状态变化不触发全量重算。
3. **只读观测默认不写回**——Observer/探针默认只标记需重测，绝不把观测值写回被观测状态；本仓 `dual_anchor_observer`/`heartbeat_writeback_guard` 已代码化，此文提供反例（反馈回路）的工程佐证。
4. **性能预算 ≠ 活性门限**——本仓 TIMEOUT 是活性判据，不能冒充性能回归预算；需独立的合成固定样本 + 门限 + 冷/热双跑 + 日志留痕，才能无人值守发现回退。
5. **审查/验证带宽才是瓶颈**——产出速度（AI 或自动 agent）超过消化能力时，价值在把大变更拆成可独立验证的增量栈，而非更快产出单体。

## 6. 诚实边界

- 只借结构纪律与判据词汇，**不承诺真有前端渲染引擎 / CI 性能预算 / autopilot / 堆叠式 PR 产品在跑**（存在≠有效性 KB-META01/KB-RSI07）。
- 所有 self-reported 数字（2200 文件/百万行/400 评论/2400px/200 行/8 组件 10 DOM）按 KB-RSI07 折扣，不采信为普遍规律、不映射判定。
- 英文原文反爬未能直取正文，以搜索引擎缓存 + 中文官方页全文 + 多源交叉印证取证，非逐字节一手 PDF/HTML；如实标注retrieval 限制。
- 未改权威口径/门禁/判定/判定三值/宪法锁；四冻结锚点全等；盲区 98/98/98、`_LAZY=279`、自检 100/6/0；不自封 L3/L5、不宣布生产放行；推送留用户裁定。
- 固定六字段：`verdict_unchanged=True`、`consumed=False`、`is_gate_verdict=False`、`ambient_still_zero=True`、`enters_verdict=False`、`never_self_declare_L5=True`。
