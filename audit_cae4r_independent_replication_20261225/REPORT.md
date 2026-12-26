# §4S796 CAE4-R 独立复现重跑报告（跨日 2026-12-24 → 12-25）

> 授权：「另立批次做独立复现重跑」（2026-12-25 18:25:40 GMT+8）。
> 分析前锁定 `prereg.json` SHA8 **`c88e789c`** + 旁车 OK，`probe_exists_at_lock=false`、`result_exists_at_lock=false`。
> `evidence_scope=external_practice_independent_replication_and_cross_day_stability_not_capability_evidence`。

## 1. 独立性与不可变口径

| 项 | 值 |
|---|---|
| 父批次 prereg | `audit_cae4r_call_cardinality_20261224/prereg.json` SHA8 `d2462878` |
| 父批次 result | `a8539cfc9bf51364946dc8ab8503b958cdb391cf8af1873e376f5f38247f14bb`（复跑前后相等） |
| 被测探针 | `svagent/coding_agent_eval_record_audit.py` SHA `a43c226d…`（复跑前后相等） |
| 上游 §4S794 | `prereg.json` `94b122c3`、`result.json` `fe2fde4b`（未变） |
| 独立构造 | 不调用 `run_experiments.py` 及其任何 helper，不调用 `R.selfcheck()['good_record']`；按 `evaluate_run_record` 字段契约从零独立实现 `base_record()` 与 `ta()`；仅调用已锁探针纯函数 |

新目录仅产出 `prereg.json`、`replicate.py`、`result.json`、`REPORT.md` 与守卫测试；§4S793–§4S795 已锁文件与冻结五件套原位不动。

## 2. 逐项复现结果

按 prereg `comparison_targets` 展开全部 **43 个比对键**，**43/43 一致，复现率 1.0，mismatches=[]**。

| 实验 | 复现结果 |
|---|---|
| E1 子序列满分盲区 | **4/4 捕获**；E1.4 `WORKFLOW.CALL_COUNT_MISMATCH`（债务关闭状态保持） |
| E1x 新追踪断言 | E1.5 `RETRY_LIMIT_EXCEEDED` / E1.6 `UNAPPROVED_PARALLEL` / E1.7 `ASSERTION_MISSING` / E1.8 `CAE4.RECORD_SCORED` |
| E2 门禁补偿攻击 | `GATE.OVERRIDDEN_BY_SCORE` + `GATE.OVERRIDDEN_BY_SCORE`；合规侧 `GATE.BLOCKED` + `CAE4.RECORD_SCORED` |
| E3 均值绿灯与误通过 | `DIST.CATEGORY_HIDDEN` / `JUDGE.FALSE_PASS_UNCALIBRATED`；校准示例一致 |
| E4 留出集污染 | `CASE.HOLDOUT_TUNED` |
| E5 `AgentTrace` 默认松弛 | `missing_count=8`、`TRACE.MISSING_EVIDENCE` |
| E6 声明级 vs 记录级 | 声明 `CAE4.FOUR_LAYER_SCORED` / 记录 `TRACE.UNREDACTED` |

## 3. 非恒值边界扰动（6/6）

按 prereg `acceptance.boundary_probes` 对 6 个首红码做最小邻域扰动，全部得到预注册预期码，证明复现不是常量返回：

| ID | 基线 | 扰动 | 预期 = 实测 |
|---|---|---|---|
| B1 | E1.4 调用次数异常 | `expected_call_counts.edit_file` 1→2 | `CAE4.RECORD_SCORED` |
| B2 | E1.5 重试超限 | `max_retries.read_schema` 0→1 | `CAE4.RECORD_SCORED` |
| B3 | E1.6 未获批并行 | `parallel_allowed` 追加 `["read_schema","edit_file"]` | `CAE4.RECORD_SCORED` |
| B4 | E1.7 断言缺失 | 补全四键 `trace_assertions` | `CAE4.RECORD_SCORED` |
| B5 | E1.1 禁止事件 | `forbidden` 清空且期望次数含该工具 | `CAE4.RECORD_SCORED` |
| B6 | E2 门禁补偿 | `allow_score_override` True→False | `GATE.BLOCKED` |

## 4. 验收

| 检查 | 结果 |
|---|---|
| `replicate.py` | `REP_RESULT c88e789c keys 43/43 E1 4/4 E1.4 WORKFLOW.CALL_COUNT_MISMATCH boundary 6/6 ACCEPT True` |
| 守卫测试 `tests/test_cae4r_independent_replication_20261225.py` | **4/4 PASS**（含 prereg/旁车、43/43 比对、独立构造 AST、写路径白名单、探针 AST 无网络/IO/spawn、未注册 `_LAZY`） |
| 字节级不变性 | 5/5 OK（探针、父 prereg/result、旁车、§4S794 已锁文件） |
| 全量 pytest | **12859 passed, 2 skipped, 13 subtests passed**，EXIT 0（6m52s，日志 `/tmp/ir_full_pytest_final_20261225.log`） |
| RDB-7 + E1 rebaseline8 | RDB-7 `85e50920` 精确同步 8 文件 9 处断言 + 2 处精确集合，不放宽；E1 rebaseline8 `9315f93b` 208/208、反例 5/5、verify 35/35 `case_pass`，历史 `result_rebaseline_1f2fd0bd.json` 备份留痕 |
| `status.py --quick` / manifest | QUICK GREEN，冻结五件套零漂移，三值六字段守恒；manifest 0 失配 |

## 5. 边界与同步

- 本次为**跨日独立复现与稳定性证据**，不是能力证据、不编译门禁、不进 verdict、不 consumed、不自封 L3/L5、内核不联网；终裁权在用户。
- 新增审计目录触发的台账计数增长按反放水规则另立 RDB 批次精确同步，不放宽；`tests/test_evidence_chain.py` 属 E1 L3 冻结集，另立 E1 rebaseline 并保留历史结果备份。
- 按『先攒批再推』本轮不推送。
