# 时间推进基线维护批次（TBM-1，2026-12-24）

> 授权原文：「另立『时间推进基线维护批次』」（2026-12-24 19:30 GMT+8）
> 分析前锁定：`audit_external/prereg_time_advance_baseline_maintenance_20261224.json`（SHA8 **`db3b0499`** + `.sha256` 旁车校验 OK；`probe_file_exists_at_lock=false`）
> 前序：§4S791 交付前全量 pytest 诚实留痕 `12811 passed, 2 skipped, 13 subtests passed, 7 failed`，其中 4 处统计刷新已由 `build_readme_stats.py --write` 消除，剩余 3 处为真实日历时间推进触发的既有脆弱断言
> 定性：`evidence_scope=test_baseline_maintenance_not_capability_evidence`；只同步真实日历推进后的诚实基线，不放宽判据、不进 verdict、不自封 L3/L5

## 1. 一手根因（只读探针，未改任何生产源码或审计 result）

2026-11-24 起账本最早心跳记录至 2026-12-24 恰好跨过 `stale_days=30` 阈值，实测 `K.staleness_probe()`：

| 字段 | 旧声明 | 现场真值 | 来源 |
|---|---|---|---|
| `counts.STALE` | 0 | **5** | `heartbeat` index 1–5，timestamp `2026-11-24T02:05:59Z`–`03:09:55Z`，`age_days` 30.348–30.392 |
| `counts.FRESH` | `total` | **8** | `heartbeat` 6–11 + `inbox` 1–2，`age_days` 26.322–27.192 |
| `counts.UNDATED` | 0 | **0** | 无缺/坏时间戳 |
| `total` | — | **13** | `FRESH 8 + STALE 5 + UNDATED 0` |
| `stale_rate` / `undated_rate` | — | **0.3846 / 0.0** | 5/13 精确四舍五入 |
| `named_missing_sections` | — | **5 条显式列名** | 5 条 STALE 均显式列出，不静默丢弃 |
| 六字段边界 | — | `verdict_unchanged=True, consumed=False, is_gate_verdict=False` | 只读不写盘不消费不进判定 |

同一真实状态驱动内核自主议程 `K.autonomous_agenda()`：`signals.stale_footprints=2` → `PRUNE` urgency `min(0.9, 0.2+0.2*2)=0.6000000000000001` 压过 `SEEK=0.3` → `chosen="PRUNE"`；同时 `signals.inbound_echo.count=2`、`echo_awareness.heard_external=True`。**这不是伪造纯闲态，也不是议程回归**：恰是「真实主账有授权消息 + 真实陈旧脚印」共同驱动的非 idle 决策，故原测试注释「SEEK 主导」已随日历推进而停更。

与 `status.py` 既有 `reality_drifts: 2`（冻结 `authoritative_state.json` 旧散文锚）严格区分，本批次不触碰冻结五件套。

## 2. 修改明细（仅 3 个测试文件 / 3 处失败断言 + 紧邻注释与 docstring）

| 文件 | 断言变更 | 前 SHA8 | 后 SHA8 |
|---|---|---|---|
| `life_kernel/tests/test_staleness_signal.py` | `STALE==0` → `STALE==5 / FRESH==8 / UNDATED==0 / total==13 / stale_rate==0.3846 / stale_days==30.0`；**收紧**为 5 条 STALE 的 `(source,index,timestamp)` 精确集合 + `named_missing_sections==5` + 全部 `age_days>=30`；保留历史函数名稳定 nodeid 并在 docstring 标注并说明 | `38e10923` | `e799745e` |
| `life_kernel/tests/test_promenade_heartbeat.py` | `chosen=="SEEK"` → `chosen=="PRUNE"`；**收紧**为 `stale_footprints==2` + `chosen_urgency==min(0.9,0.2+0.2*2)` + `inbound_echo.count==2` + `heard_external is True` + `readonly/verdict_unchanged is True` | `5e29d566` | `152f907a` |
| `tests/test_function_chain_contract.py` | `execute_agenda(...)['agenda']=='SEEK'` → `'PRUNE'`；**收紧**为 `ag['chosen']=='PRUNE'` + `ag['signals']['stale_footprints']==2`，证明执行与真实议程一致 | `122933a7` | `4620b866` |

## 3. 反放水约束

- 全部新期望值为**精确相等 / 精确集合**（非 `>=` / `<=` / 忽略时间字段）；STALE 五条逐条锁定 `(source, index, timestamp)`，PRUNE 锁定真实信号计数与 urgency 机制公式。
- 保留全部既有强断言（`no_fabrication` 语义升级为「既不凭空造 STALE 也不凭空造 FRESH」、`not_faked_idle` 语义升级为「不伪造 idle 也不伪造 PRUNE」、`normal_path_unchanged` 其余 6 项断言、G3 负向注入、隔离夹具与六字段边界）。
- 未修改 `life_kernel/kernel.py` 或任何生产判据/阈值、未改 `audit_*/result.json` 或账本历史行、未改 E1 冻结集与全部历史 prereg、未触碰冻结五件套。
- **预期下一次显式失败点（诚实债务，不放宽）**：`staleness_probe` 中 11-27 的 4 条心跳于 2026-12-27 跨过 30 天阈值（STALE 5→9），11-28 的 4 条于 2026-12-28 跨过（STALE→13）。届时须再次显式失败并由新批次裁定，不得改为宽松区间或改为不随日历变化的恒值断言。

## 4. 验收

| 项 | 结果 |
|---|---|
| 3 个修改文件定向用例 | **21 passed, 13 subtests passed**（含 3 处原失败用例） |
| 全量 pytest（`--deep` 命令，日志 `/tmp/tbm1_full_pytest_20261224.log`） | **12818 passed, 2 skipped, 13 subtests passed**，EXIT 0（7m29s） |
| E1 旁路 verify（rebaseline4 prereg `db0a5f95`） | **35/35 PASS**，`decision_branch=case_pass`（E1 冻结集未被本批次触碰） |
| `status.py --quick` | **QUICK GREEN**，冻结五件套字节全等，三值 `GAP_INCONCLUSIVE/false/false` 与六字段守恒 |
| prereg 旁车 | `sha256sum -c` OK |
| manifest | 重建且 0 失配 |

## 5. 边界与攒批

- 不进 verdict、不 consumed、不自封 L3/L5、不碰冻结五件套、内核不联网、终裁权归用户。
- 按用户『先攒批再推』裁定，B45 后本地增量 §4S773–§4S792 继续攒批，本轮不推送；推送仍须双闸门 `LIVE_SELFCHECK_GREEN` + `SYNC_PLAN_SAFE`。
