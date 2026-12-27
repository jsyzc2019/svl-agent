# LoopForge RSI 工作台机制借鉴落地（§4S830，2026-12-27）

> 用户指令：「请精研并借鉴落地: github.com/Tencent/LoopForge」（2026-12-27 22:43 GMT+8）
> 上游：`Tencent/LoopForge`，固定 commit `e66fbac189bbf11379da13cd62c5954df6e6687c`（pushed 2026-12-27T13:55:32Z，7171 stars，Go）。
> 该仓是"自托管编程 Agent 交付工作台"，其 **RSI 工作台**（`docs/rsi-workbench.md` + `internal/evolution/*.go` + `internal/engine/evolution_replay.go`）提供了一套完整的"指标→偏好→提案→历史回放→灰度→发布/回滚→休眠退避"闭环，与本仓自进化主题直接相关。

## 1. 一手取证与锁定

- 固定 commit 原始字节落盘于 `audit_loopforge_rsi_20261227/sources/`（15 个文件：9 文档 + 6 源码），全部带 `.sha256` 旁车；`sources.json` 记录来源、字节数、sha256。
- 抓取方式：GitHub contents API raw（`api.github.com`，allowlist 内只读 GET）。**如实记录**：`raw.githubusercontent.com` 直连本轮 124s 超时（exit 124），改用 API 后全部 200 成功——与该域名早期实测不稳定的历史一致。
- **45 条逐字锚点 45/45 命中**（`audit_loopforge_rsi_20261227/anchors.json`，SHA8 `64d6ee51`），每条在对应源文件恰好出现 1 次；`lock_anchors.py` 可重跑复现。
- 分析前锁：`prereg.json`（SHA8 `5e768d4d`），现场核验 `probe_file_exists_at_lock=false`、`guard_test_exists_at_lock=false`。
- 去重：18 个机制词形全仓扫描 0 命中、KB（`knowledge_base_store.json`）8 个词形 0 命中；KB 中 `canary` 194 次命中是 frozen-holdout canary/作弊证据语义，与 LoopForge 灰度 canary 无关，如实记录；近亲模块（`evolution_governance.py` / `self_evolution_engine.py` / `heartbeat_evolution.py`）逐项核验为 `genuine_gap`。
- 一手基线 `baseline.json` 记录 10 项结构缺口 G1–G10 与逐条代码行定位。

## 2. 提炼的可迁移机制（对照本仓落地）

| # | LoopForge 机制 | 源码/文档依据 | 本仓落点（`tools/rsi_evolution_loop.py`） | 与本仓既有差异 |
|---|---|---|---|---|
| 1 | **有序偏好 P1>P2>…** 与冲突裁决引导；按顺位选瓶颈角色 | `sopPreferenceOrder`；`SOPPreferencePromptGuidance`；"按 P1 → P2 → … 顺位比较各节点消耗…锁定最关键的优化角色" | `normalize_preferences` / `preference_guidance` / `pick_bottleneck` | 本仓仅有 STATE 五态，无偏好序；`self_evolution_engine` 无优先级概念 |
| 2 | **文本 StaticCheck**：空/未改/超 60000B/缩水>2/3/丢 `{{占位符}}` | `improver.go`: `StaticCheck` + `placeholderPattern` + `maxCandidateBytes` | `static_check` | 本仓 `verify_rule_static` 只查特征白名单，不校验候选正文 |
| 3 | **无收益指数休眠**：连续 3 次无收益后休眠 1→3→7→14 天封顶；收益/手动唤醒清零 | `SOPSleepBackoffDays`、`SOPNoGainSleepThreshold=3`、`ApplySOPProposalOutcome`、`WakeSOPPolicy` | `apply_outcome` / `next_sleep_days` / `is_sleeping` / `wake_policy` | 本仓 `rollback_check` 连续 3 次 miss 只出回滚提案，休眠退避缺位 |
| 4 | **灰度**：FNV-1a 确定性分桶、50% 默认、早停(3/组, p≥0.95)、失败阈值(p≥0.8)、Beta 后验更差概率、P1 效率闸门(降 5%/工具 0.8 绝对) | `trial.go`: `CanaryBucket`/`ClampCanary`/`ProbWorse`/`JudgeCanaryWithPreferences` | `canary_bucket` / `canary_arm` / `clamp_canary` / `prob_worse` / `judge_canary` / `evaluate_canary_goal` | 本仓无流量分流试验 |
| 5 | **回放双闸门**：断言失败拦、fixable=0 且无回归时 P1 效率目标不达标也拦（阈值 8%/10%/绝对 1.0/8%）；有修复时须 fixed≥1 且 regressed≤1 且 fixed>regressed | `replay.go`: `SummarizeWithPreferences` | `replay_summary` | 本仓 `search_and_judge` 有 dev/heldout，但无"结果断言 + P1 目标"回放双闸门 |
| 6 | **回放隔离准入 fail-closed**：仓库/MR、脚本/命令/子 SOP、外部凭据、hooks、MR 验证、共享或平台资产一律拒；命令门禁只允许"云端口非特权断网沙箱" | `engine/evolution_replay.go`: `ValidateEvolutionReplay` / `validateEvolutionReplayDefinition` | `replay_admission` | 本仓无历史回放准入判定 |
| 7 | **不可变版本 + 追加式回滚**：每次发布/手动/Chatbot/回滚都追加新版本（含 `source=rollback`），不覆盖不删除 | 文档"回滚到此版…追加一条 source=rollback 的新版本记录" | `append_asset_version` / `rollback_asset` / `verify_immutable_history` | 本仓有归档 JSON 但无资产版本时间线 |
| 8 | **失败防抖/保留待积累样本 + 10 分钟冷却**、日/月 Token 预算预检 | 文档"失败不清零…冷却后重试"、"每日与每月 RSI Token 预算" | `settle_proposal` / `optimize_trigger` / `budget_precheck` | 本仓 `budget_json` 是配对快照字段，不是预算闸门 |
| 9 | **启发式 0-100 fallback 评分** 与 **阶段判定**（monitor/optimize/gray） | `complexHeuristicScore` 公式；`DetermineSOPStage` | `heuristic_score` / `upstream_score_order_check` / `determine_stage` | 本仓只有配对命中率，无 0-100 轨迹分 |

## 3. 落地形态

- 模块：`tools/rsi_evolution_loop.py`（schema `rsi-evolution-loop/v1`，stdlib-only：`hashlib/json/math/datetime`，无 IO/网络/spawn，不 import `life_kernel`，不注册 `_LAZY`，无 `live_regression`）。
- 守卫：`tests/test_rsi_evolution_loop_20261227.py` **25 例全绿**（锚点/前锁/AST/九机制/接线/姿态面/冻结三值/旁车）。
- 接线（真实链路）：
  - `tools/heartbeat_evolution.py` `criterion_improve_once` 新增只读治理事件 `RSI_LOOP_POSTURE`（六字段恒守恒、`auto_accepted=false`、`auto_adopt_allowed=false`），返回体新增 `self_evolution["rsi_loop"]`；不消耗配额。
  - `tools/evolution_cycle.py` `heuristic_infra_posture` 增加 `rsi_loop_events` / `rsi_loop_six_field_violations` 并纳入 `all_ok`。
- 真实台账只读姿态（284 治理行 + 28 心跳行）：`consecutive_no_gain=3` → `sleep_stage=1`、`sleep_backoff_days=1`、`sleep_posture=SLEEPING_SIMULATED`；`stage_hint=MONITOR`（台账无 RSI 阶段事件，如实标注来源）；`canary_trials_observed=0`；`auto_adopt_allowed=false`。

## 4. 消融实证（`ablation_result.json`，9/9 退化，SHA8 `888e4baa`）

| 编号 | 机制 | 去机制后的退化（实测） |
|---|---|---|
| E1 | P1>P2 顺位与瓶颈选择 | P1=tokens 选 planner；去顺位按 tools 错选 coder |
| E2 | 文本 StaticCheck | 缩至 1/5 且丢占位符的候选被放行；有机制 `SHRUNK` 拦截 |
| E3 | 休眠退避 | 3 次无收益后 `trigger=false SLEEPING`；去机制仍 `BATCH_READY` |
| E4 | 灰度 Beta+P1 闸门 | 0/5 vs 5/5 更差候选 `EARLY_STOP_WORSE`（p=0.9989）；P1 未降 `GOAL_MISSED`；去机制判 PASSED |
| E5 | 回放双闸门 | fixed=3/regressed=2 → `TOO_MANY_REGRESS`；无回归但 token 降 2%<8% → `GOAL_MISSED`；去机制放行 |
| E6 | 回放准入 fail-closed | 仓库+脚本+凭据+hooks+共享资产+非隔离门禁全拒（6 码）；去机制放行 |
| E7 | 不可变版本+追加回滚 | 回滚后长度 3、head `rollback`、v2 保留、verify ok；朴素覆盖丢失 v2 |
| E8 | 失败防抖 | 失败后待积累 9 保留；去机制清零丢失 |
| E9 | 预算预检 | 月超限 `MONTHLY_EXCEEDED` 暂停；去机制仍触发 |

## 5. 诚实边界与自咬记录

1. **上游文档与源码不一致（一手核验）**：
   - 文档/注释宣称启发式评分满足「失败 < 返工成功 < 一次成功」；按源码公式实测 `failed_max=18 < reworked_min=28`，但 `reworked_max=69 > clean_min=65`，存在 **[65,69] 重叠**（一次成功但 token/工具/耗时极大的运行可能低于高分的返工运行）。`upstream_score_order_check()` 复现并返回 `holds_universally=false`；本仓**忠实实现源码公式**，不把该排序当全局不变量。
   - 文档称 Reworked 区间 28–69，源码注释写 step 效率 0–10 但代码 `15 - repeats*5`；在 repeats≥1 时最大 10，数值自洽仅在"返工即 repeats≥1"前提下成立，已按代码实现。
2. **只借机制与纪律，不背书** LoopForge 的任何效果数字与产品结论；不做 Go 仓库/HTTP API/MySQL 复刻，不引入外部依赖。
3. **未自动采纳**：本模块所有输出 `auto_adopt_allowed=false`；本仓目前不存在策略类自动改写通路，故本模块只作确定性判定与只读姿态，**未**接自动执行链；`self_evolution` 的采纳判据未被本模块改动。
4. **判据自咬**：本轮未放宽任何判据；锚点初选 2 条因上游源码真实文本与记忆不同（`score = 8.0 + 0.4*(stepPts+toolRelPts)` 无空格、`engine` 同句重复两次）而改选真实唯一子串，锚点均 1 次命中；基线 `frozen_five` 多出的 `#head2400` 伪路径键在测试中单独按前 2400 行哈希核验，未改冻结基线。
5. **未覆盖**：LoopForge 的外部编辑拆分趋势（工作流版本号未变但资产被改时按时间拆分版本点）、发布后 Watch 降级观察期未在本轮落地（记入后续候选）；「跨项目/共享资产」仅作为准入拒绝项，不实现资产目录。
