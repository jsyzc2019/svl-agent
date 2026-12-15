# SAFARI 研究报告：架构迁移评测治理门（MEI）

> 用户请求（2026-12-13）：研究并借鉴 Anthropic 官方文章《Building agents: When to fold subagents into your main agent loop》与配套开源仓库 `anthropics/single-agent-loop-kit`。
>
> 本轮为**只读借鉴**：论文/项目数字一律 `STRUCTURAL_ONLY`，不映射本仓判定、不作能力证据；候选探针不进 verdict、不自封等级、不注册 `_LAZY`、不定义 `live_regression`、不联网不 spawn。终裁权在用户。

## 1. 一手取证

| 资源 | 定位 | 取证方式 | SHA256(前16) |
| --- | --- | --- | --- |
| 官方文章 | claude.com/resources/articles/building-agents-when-to-fold-subagents-into-your-main-agent-loop | 直取 HTTP 200，587KB HTML，无 PoW 挑战 | `203f5fb9b3099a5f` |
| 文章正文 | 同上，BeautifulSoup 去脚本样式派生 | 18KB 纯文本 | `df28143c76fad9c2` |
| 配套仓库 | github.com/anthropics/single-agent-loop-kit | Bearer token（仅内存，SHA12 `d8c6f7b78594`）提额，release 分支 215 blobs | — |
| 仓库文档 | README/SKILL.md/六步 steps/四脚本/reference_loop/schema | raw.githubusercontent 共 15 份 | 见 sources.json |

文章发布 2026-10-22；仓库 Python / 643★ / Apache-2.0 / `release` 分支，明确标注 **"Reference implementation. Not maintained and not accepting contributions."**（据实标注，不替其维护状态背书）。

sources SHA `4acc33eb1c9f`、prereg SHA `f197d974a7ce`（分析前锁、零改）。

## 2. 核心机制拆解

文章与仓库共同主张一个反直觉立场：**不假设单 agent loop 必胜，而是测量**。每次变更都用同一套 eval 前后打分，只有数字说替代方案站得住，subagent 才消失。

可机械核验的四个机制点（本轮编译对象）：

1. **链覆盖前置门（chain coverage gate）**：生产中的每条 handoff 链必须在 baseline eval 里有"覆盖整条链并判其末端"的任务；无覆盖 → `exit 1` 拦截变更；**空表不得读作全覆盖**。
2. **完成数裁决（task-completion verdict）**：变更后完成的任务数若少于变更前，变更不成立——这条优先于总分、延迟、成本的改善。
3. **翻转 task 检查（flipped tasks）**：不只看总分，要看哪些任务翻转/变坏并逐条读轨迹（文章实证：fold 降了延迟，但破坏了原本通过的 order-lookup 流程）。
4. **多 rep 复现**：每个 task 跑多次，因为一次破坏只在两次中的一次暴露；grade 非有限数字 / task id 报告同形一律停手。

主动排除（部分同构，按 §9h 不重造）：四判定 fold/merge/as-tool/keep 属启发式分类；progressive disclosure / context bloat 与本仓冻结基线+manifest+skill 生态部分同构；coupling_map 的 merge 共现阈值属统计启发式。

## 3. 严格去重（负面断言覆盖律）

按 knowledge_cycle recall 10 词 + 全仓 grep 18 词 + 精读 11 个最近探针 docstring 核实：

| 已覆盖探针 | 判什么 | 为什么不同构 |
| --- | --- | --- |
| `improvement_memory` | 改前预期 vs 实测 + 回归登记 | 事后记述，非变更前链覆盖门/完成数裁决 |
| `component_attribution` | 失败归因到组件 + 低频用途覆盖 | 判归因，非链覆盖前置门 |
| `evaluation_reliability` / `judge_invariance_probe` / `eval_objective_isolation` | 评估可信度/judge 独立性/目标意识 | 判评估本身可信度，非架构变更 A/B 裁决 |
| `agent_report_diff_guard` / `autopilot_regression_probe` | agent 自报验 diff / 性能回退预算 | 判报告真实性/性能，非 task-completion 裁决 |
| `control_coverage_probe` / `verifier_collapse_probe` | 运行时控制覆盖 / verifier 坍缩 | 判控制与 verifier 有效性，非迁移评测治理 |
| `coupling_augmentation_probe` | 人机认知耦合度 | 判耦合，非 subagent 共现 merge |
| `handoff.py` | 人工交接切靶 | 非 agent handoff 链覆盖 |

全仓精确 grep：`完成数`=0、`完成变少`=0、`dropped handoff`=0、`无覆盖拦`=0、`chain coverage`=0 → 真空缺成立。

## 4. 机制代码化：`migration_eval_integrity_gate.py`（MEI）

五维判据（受控枚举 yes/no/partial + 真 bool 三态）：

| 维度 | code | 含义 |
| --- | --- | --- |
| D1 链覆盖前置门 | `MEI.CHAIN_COVERAGE_GAP` / `MEI.EMPTY_TABLE_AS_FULL` | 生产链无 baseline 任务覆盖拦截；空表≠全覆盖 |
| D2 完成数裁决 | `MEI.COMPLETION_REGRESSED` | 变更完成后完成任务数变少即不成立（优先于总分/延迟/成本） |
| D3 翻转 task 检查 | `MEI.FLIPPED_UNREVIEWED` | 翻转/变坏 task 未逐条读轨迹 |
| D4 多 rep 复现 | `MEI.SINGLE_REP` | 每 task 仅一次 rep，偶发回归无法暴露 |
| D5 输入护栏（前置） | `MEI.NON_NUMERIC_GRADE` / `MEI.AMBIGUOUS_TASK_ID` | 非有限数字 grade / task id 报告同形 → 停手 |

- `audit()` 首红序 `SIX→D5→D1→D2→D3→D4`（护栏与前置覆盖门优先），短路不加权。
- 纯函数执行器 `evaluate_migration(baseline_rows, changed_rows, production_chains, eval_task_agents, reps_per_task, exclude)`：从两轮 eval 行 + 生产链 + 任务覆盖 agent 集合，算链覆盖缺口、完成数裁决、翻转 task、多 rep、非数字 grade / task id 同形拦截；不改入参、空链表拦截、malformed 全拒绝。

**验证**：selfcheck **33/33**、live **6/6**（first_red=NONE），flag `MEI_PROBE_SCORED` / `MEI_LIVE_GREEN` 不自封 GREEN。

## 5. 一手逐字锚点（双份命中：源码 + 本报告）

1. `chain_coverage.py`："Exit status is 1 when a chain has no task, so it can gate a change."
2. `chain_coverage.py`："an empty table must not read as "everything is covered""
3. `chain_coverage.py`："A task covers a chain when it called every agent in it."
4. `compare.py`："if the changed version completes fewer tasks than the version before it, the change does not hold"
5. `compare.py`："that is not a finite number" + "Fix the grader and rerun that task before comparing."
6. `compare.py`："read the same in a report. Rename one."
7. `coupling_map.py`："A pair is a merge candidate when one agent runs right after the other in at least --min-coupling of the traces that contain the rarer of the two"
8. `article_text.txt`："don’t just examine the final score, take a look at which tasks flipped"（原文弯引号，逐字保留）
9. `article_text.txt`："run each task more than once, since a break like this one only showed up in one run out of two"
10. `article_text.txt`："measure, change one thing at a time, and keep what holds up"
11. `README.md`："It measures. Every change is scored on the same eval before and after, and a subagent only goes away when the numbers say its replacement holds."
12. `step03_fold.md`："A change measured on an eval that cannot see its chains has not been measured."

## 6. 边界与诚实声明

- 候选探针**不进 verdict、不自封 L3/L5、不注册 `_LAZY`、不定义 `live_regression`、不联网不 spawn**，纯只读受控枚举。
- 文章/仓库数字（2x faster、system prompt -80%、643★、task 数）一律 `STRUCTURAL_ONLY`，不映射本仓判定、不作能力证据。
- 本仓 svagent 只读探针 ≠ Anthropic agent  harness，不同 substrate 不混称（KB-RSI07）；selfcheck/live 全绿只证守卫在场 ≠ 真有迁移评测治理在跑（KB-R07）。
- 仓库 ref impl "not maintained"、文章数字来自单一作者/单一模型实测，均据实标注，不替其普适正确性背书。
- Bearer token 仅内存读取（SHA12 `d8c6f7b78594`），未打印未入仓；匿名 API 403 限速后合法提额。
- 初版执行器有草稿残留（未定义辅助函数）、`_A["invalid"]` 元组/字符串不一致、lambda 括号错误、task id 同形测试数据不真同形——均在 selfcheck 暴露后按真实语义修正，判据未放宽。

## 7. 验收

- **全量 pytest**：10518 passed + 2 skipped + 13 subtests，零失败（5m55s）。全量前先把统计块刷至幂等（两次 digest 恒等 `05bbe8b3`）再重建 manifest，期间零写入，一次通过无 manifest 失配。
- **守卫测试 98 项全过**；计数真实增长 audit_dirs 117→118、unresolved/gap_clusters 24→25、total_decisions 26→27、probes 411→412。
- **边界**：manifest verify OK、QUICK GREEN、冻结面五件套零漂移、三值 `GAP_INCONCLUSIVE/false/false` 未动。

终裁权始终在用户。
