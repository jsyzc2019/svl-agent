# §4S834 12 项能力输入采集接线（P0→P1）

> 用户裁定：「可以，按 P0→P1 直接实施」。本轮把 §4S832 的 12 组门、§4S833 的 12 行看板，从「大部分 NO_LIVE_INPUT」推进到「真实派生 + 结构化事件驱动」，**不伪造输入、不自动采纳、不进判定链**。

## 一、P0：消除伪输入，接真实派生

| 项 | 旧状态 | 新状态 |
|---|---|---|
| M1 自验证就绪 | `runtime_checks=[{"kind":"launch","ok":True}]` 硬编码 | 由 `status.py --quick` 的 `frozen_ok`、`manifest.ok` 与 `accept` 的真实 pytest 结果派生；缺 `runtime_ok` 时报 `TESTS_ONLY_APP_UNVERIFIED`（GAP），不再假 PASS |
| M6 完成门 | `baseline_green=True, block_count=0` 硬编码 | `baseline_green` 来自 `quick_ok and verify_ok`，`block_count` 从 `unified_scheduler_log.jsonl` 末尾连续失败派生；缺输入保持 `NO_LIVE_INPUT` |
| M7 记忆预算 | 缺 `memory_line_count` | 直接读 `AGENTS.md` 真实行数（当前 83/200），`within_budget` 实时评估；同时明确 `correction_events=0` 不等于「零纠正」 |
| M10 周期维护 | 无任何输入 | 从 `unified_scheduler_log.jsonl` 派生按 role 的连续 OK 计数，仅作 evidence，不据此判维护 PASS |
| M12 审查分诊 | 缺输入 | `finalize` 从真实增量集派生 `changes`（路径/行数/风险分类/可逆性），从实跑命令派生 `reported_checks/actual_commands/unchecked/decisions/hardest_to_undo`，并用 `release_manifest.verify` 作独立复跑 |

`tools/agent_handover_board.py::emit_finalize_events` 只在有真实 pytest 结果（`run_pytest=True`）时写事件；`run_pytest=False` 不伪造事件。

## 二、P1：唯一事件写入口与只读投影

- **事件台账**：`life_kernel/data/agent_handover_events.jsonl`，命中 `LEDGER_RE`，**不进 RELEASE_MANIFEST、不进推送**（与 runner 台账同惯例，避免每轮 manifest 漂移）。
- **唯一写入口**：`tools/agent_handover_collector.py`（`agent-handover-event/v1`）：
  - 18 种白名单事件、tip 归属校验、结构化非空 payload、六字段守恒、`auto_adopt_allowed=False`；
  - append-only：写入前校验全量历史行合法，按 `dedup_key` 与事件+payload 哈希严格去重，坏行 fail-closed；
  - 纯 stdlib，不联网、不 spawn、不 import `life_kernel`、不写事件台账以外的文件；
  - CLI：`python3.11 tools/agent_handover_collector.py --event <EVENT> --payload-file <json> [--dry-run]`。
- **看板只读投影**：`build_board(..., events_path=...)` 按 `tip` 路由到对应门；`event_integrity_ok=False` 时所有行禁止 PASS。
- **自动化接线**：
  - `tools/evolution_cycle.py::finalize` → M1/M6/M7/M12 实跑事件；
  - `tools/unified_scheduler.py::run_role` → M10_SCHEDULED_RUN 证据事件（路径随 `state_path()` 派生）；
  - `tools/push_incremental.py` → M11_SHIP_PREFLIGHT 事件（仅真实推送，dry-run 不写）；
  - `tools/heartbeat_evolution.py` → M7_MEMORY_BUDGET 事件（路径随 `governance_path` 派生，测试自动隔离）。

## 三、事件与门的映射（9 项待补输入）

| tip | 事件 | 门 |
|---|---|---|
| 2 | `M2_CLASS_FIX` | `elevate_scope` + `evaluate_class_fix` |
| 3 | `M3_OUTCOME_CONTRACT` + `M3_GOAL_MEASUREMENT` | `outcome_contract` + `goal_met`（缺实跑度量不得 PASS） |
| 4 | `M4_CLARIFICATION` / `M4_DEVIATION` | `clarification_gate` / `deviation_ledger` |
| 5 | `M5_REFUTATION` | `adversarial_verify`（`isolated_agent` 必须如实，不自报 CONFIRMED） |
| 7 | `M7_CORRECTION` + `M7_MEMORY_BUDGET` | `correction_to_rule` + `memory_budget_status` |
| 8 | `M8_POLICY_HYGIENE` / `M8_PERMISSION_DECISION` 或 `tools/agent_handover_policy.json` | `policy_hygiene` / `evaluate_permission` |
| 10 | `M10_MAINTENANCE_RESULT`（`M10_SCHEDULED_RUN` 仅 evidence） | `evaluate_maintenance_result` |
| 12 | `M12_REVIEW_TRIAGE` | `review_triage` |
| 9 | `M9_HANDOFF_PACKET`（`push_incremental.py` 真推成功后自动派生） | 交接包就绪度由 `execute_sync` 回执 + `release_manifest.verify` 派生；`M9_PARALLEL_SESSIONS` 无真实并行会话时不发空 sessions，双门未齐仍 `NO_LIVE_INPUT` |

## 四、验收与消融

- 守卫：`tests/test_agent_handover_collector_20261228.py`（9 例）+ `tests/test_agent_handover_board_20261228.py`（11 例，其中 test_03 收紧为不接受硬编码 runtime/baseline）+ `tests/test_agent_handover_gates_20261228.py`（22 例）= 42 例全绿。
- 消融：`audit_handover_input_20261228/ablation_result.json` **26/26**（无事件 9 项回退 `NO_LIVE_INPUT`、注入事件 8 项真跑 PASS、单事件独立消融 8 项、事件台账损坏 fail-closed 1 项）。
- 分析前锁：`audit_handover_input_20261228/prereg.json`（SHA8 `0e346cdd`，锁定时 `collector` 与事件台账均不存在）。
- 同步：`audit_all_exact 167→168`（RDB-32），Tier-1 21 / Tier-2 147（新审计目录为内部实施、无外部一手锚点，如实入 Tier-2，不伪造 Tier-1）。
- 冻结五件套、判定三值 `GAP_INCONCLUSIVE/l3=false/absolute=false` 与六字段零漂移；终裁权在用户。

## 五、诚实边界

- 事件只证明「门被按结构化输入评估过」，不等于具备 Claude Code 产品面能力；`isolated_agent` 无隔离子代理时必须为 `False`，门判 `UNVERIFIED`。
- 本仓不自动提交、不自动建 PR、不自动改 `CLAUDE.md`、不自动晋升规则；`status.py --checklist` 的人工勾选不作为自动证据。
- 尚未发生的作业过程事件（M2/M3/M4/M5/M7 纠正/M8/M10 维护闭环）继续保持 `NO_LIVE_INPUT`；后续由真实作业通过 collector 逐条写入，不靠看板补造。
- M9 交接包就绪度由 `push_incremental.py` 真推成功后经 `emit_handoff_packet_event` 落事件，仅表达「迁云端前的就绪状态」，不宣称已迁云端；无 commit 回执拒写、manifest 不洁如实判 `BLOCKED`。并行会话无真实源时不发空 `sessions`，M9 行在双门未齐时仍 `NO_LIVE_INPUT`。

## 六、自咬修复留痕（全量 pytest 真实暴露）

首次全量 pytest 暴露 `tools/heartbeat_evolution.py::criterion_improve_once` 在 `governance_path` 为裸文件名时，把 `M7_MEMORY_BUDGET` 事件写到 `/workspace` 根目录，污染 manifest（`added: ['agent_handover_events.jsonl']`），并连带 3 项既有守卫红。已按不放宽原则修复：清理误写文件；`collector.append_event` 增加 `_assert_safe_path` 硬守卫（只允许 `life_kernel/data` 与 `/tmp` 测试目录）；心跳回退路径改为 `Path(ROOT)/"life_kernel"/"data"`（同时修 `ROOT` 为 str 导致的 `TypeError`）；补守卫 `test_10_refuse_write_outside_ledger_dir`。修复后全量 pytest **13298 passed + 2 skipped + 0 failed（13300 collected）**，`FINALIZE_ALL_OK`，真实看板 `PASS=5 / GAP=0 / NO_LIVE_INPUT=7 / events=4 / integrity=True`。
