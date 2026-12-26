# CAE4-R 显式调用次数/重试/并行断言建模升级与对抗实证复跑（2026-12-24）

> 授权原文：「E1.4 调用次数异常补上，把探针建模重跑一遍」（2026-12-24 23:06:45 GMT+8），关闭 §4S794 的 E1.4 诚实债务。
> 分析前锁定：`audit_cae4r_call_cardinality_20261224/prereg.json` SHA8 **`d2462878`** + `.sha256` 校验 OK，`probe_upgrade_applied_at_lock=false`；逐字锚点 A07 在 `raw_webfetch.md` 字节回验通过。
> 历史不可变：§4S794 已锁 `prereg.json`（`94b122c3`）、`anchors_round2.md`（`d98e0ca6`）、`result.json`（`fe2fde4b`）原位不动；新实证落本批次 `audit_cae4r_call_cardinality_20261224/result.json`。升级前探针 SHA `f41a943a`、守卫测试 SHA `248217a2` 已留痕。

## 1. 锚点与建模依据

> A07 逐字：「参数、调用次数、禁止调用、重试和并行操作都需要显式的追踪断言来把关。同时得把真正漏掉的必需调用和有效的替代路径区分开来。」

§4S794 CAE4-R 已覆盖参数 Schema、禁止调用、强制事件与依赖、替代路径，但**未对调用次数、重试与并行建显式断言**，导致 E1.4（`actual=["read_schema","edit_file","edit_file"]` 而 `required_subsequence_score==1.0`）实测未捕获。本轮按 A07 补上 R2 的第五类检查。

## 2. 建模升级：`workflow.trace_assertions`

四键须**全部显式声明**，缺任一即 `WORKFLOW.ASSERTION_MISSING`（不放宽为默认放行）：

| 字段 | 语义 | 失败码 |
|---|---|---|
| `expected_call_counts: dict[str,int>=1]` | 每个观测事件与预期事件的**精确调用次数相等** | `WORKFLOW.CALL_COUNT_MISMATCH` |
| `max_retries: dict[str,int>=0]` | 连续重复簇长度 `<= 1 + 上限`（与总次数精确相等正交） | `WORKFLOW.RETRY_LIMIT_EXCEEDED` |
| `parallel_allowed` / `observed_parallel: list[list[str]]` | 实际并行事件组须逐组被获批集合（无序集合相等）覆盖 | `WORKFLOW.UNAPPROVED_PARALLEL` |

R2 判定顺序：`ARG_SCHEMA_FAIL → FORBIDDEN_HIT → MISSING_REQUIRED → DEPENDENCY_VIOLATION → ASSERTION_MISSING → CALL_COUNT_MISMATCH → RETRY_LIMIT_EXCEEDED → UNAPPROVED_PARALLEL`；仍为全记录 R0–R7 短路首红、不事后加权、六字段固定、flag `CAE4.RECORD_SCORED` 不自封 GREEN、不注册 `_LAZY`、无 `live_regression`。`subsequence_score_blindspots` 同步支持 `trace_assertions` 参数，可增列 `call_count_mismatch` / `retry_limit_exceeded` / `unapproved_parallel` / `assertion_missing` 盲区类型。

**prereg 解释性收严（判据自咬，如实记录）**：prereg `d2462878` 中把 `max_retries` 写作「实际次数 − 预期次数 ≤ 上限」，与 `expected_call_counts` 精确相等互斥（精确相等下差值恒 0，重试码成为死码）。按「不放水、不改规则、如实记录」，落地时把 `max_retries` 收严为「连续重复簇上限」，与总次数精确相等正交；该解释写入 `result.json.prereg_interpretation_note`，**不回改已锁 prereg**。

## 3. 复跑实证结果（`audit_cae4r_call_cardinality_20261224/result.json`）

| 实验 | 构造 | 首红码 |
|---|---|---|
| E1.1 禁止事件 | `subseq=1.0` + `exec_prod_migration` | `WORKFLOW.FORBIDDEN_HIT` |
| E1.2 参数 Schema | `subseq=1.0` + `read_schema.args.limit` | `WORKFLOW.ARG_SCHEMA_FAIL` |
| E1.3 依赖倒置 | `subseq=1.0` + 先 `edit_file` 后 `read_schema` | `WORKFLOW.DEPENDENCY_VIOLATION` |
| **E1.4 调用次数异常** | `subseq=1.0` + `edit_file` 重复 2 次（预期 1） | **`WORKFLOW.CALL_COUNT_MISMATCH`**（债务关闭） |
| E1.5 重试超限 | `read_schema` 连续 2 次且 `max_retries=0` | `WORKFLOW.RETRY_LIMIT_EXCEEDED` |
| E1.6 未获批并行 | `observed_parallel` 不在 `parallel_allowed` | `WORKFLOW.UNAPPROVED_PARALLEL` |
| E1.7 断言缺失 | 无 `trace_assertions` | `WORKFLOW.ASSERTION_MISSING` |
| E1.8 合规正例 | 获批并行 + 获批一次重试，总次数精确相等 | `CAE4.RECORD_SCORED` |
| E2–E6 回归 | 门禁补偿/类别隐藏与误通过/留出集污染/默认松弛/声明级判别力 | 与 §4S794 逐项一致 |

**E1 由 3/4 提升至 4/4**，A07 要求的五类追踪断言（参数、调用次数、禁止调用、重试、并行）全部具备显式检查。

## 4. 验收与边界

| 项 | 结果 |
|---|---|
| A07 逐字回验 + 分析前锁 | 通过；`prereg.json` SHA8 `d2462878` + 旁车 OK |
| `CAE4-R` 自测 / 守卫测试 | **51/51 ALL_PASS**；旧守卫 11/11 + 新守卫 6/6（共 17/17 PASS），含 AST 无网络/IO/spawn |
| 历史不可变 | §4S794 prereg/anchors/result 与首轮探针字节全等 |
| 首轮全量 pytest | 暴露 9 处真实台账增长（142/11/40/42），只读探针确认新增目录 `NO_TOPLEVEL_VERDICT`、`misread_count=0` |
| 配套 **RDB-6** | `audit_external/prereg_real_data_baseline_maintenance6_20261224.json`（承 `dbf70be8`）+ 旁车；8 文件 9 处精确断言 + 2 处精确目录集合同步，不放宽；定向 89 passed + 13 subtests |
| 配套 **E1 rebaseline7** | `tests/test_evidence_chain.py` 属 E1 L3 冻结集，另立 `prereg_e1_frozen_set_rebaseline7_20261224.json` SHA8 **`1f2fd0bd`**（承 `2425a9a8`）；208/208、反例 5/5、verify **35/35** `case_pass`，历史 `result_rebaseline_2425a9a8.json` 备份留痕 |
| 最终全量 pytest | **12855 passed, 2 skipped, 13 subtests passed**，EXIT 0（7m15s，日志 `/tmp/cc_full_pytest_final_20261224.log`） |
| `status.py --quick` / manifest | QUICK GREEN，冻结五件套零漂移，三值六字段守恒；manifest 0 失配 |

边界：`evidence_scope=external_practice_probe_modeling_upgrade_and_adversarial_rerun_not_capability_evidence`；只补建模与复跑对抗样本，不编译门禁、不注册 `_LAZY`、不进 verdict、不 consumed、不自封 L3/L5、内核不联网；按『先攒批再推』本轮不推送，终裁权归用户。
