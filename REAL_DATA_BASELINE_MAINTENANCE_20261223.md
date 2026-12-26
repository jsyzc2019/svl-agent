# 真实数据基线维护批次（RDB-1，2026-12-23）

> 授权原文：「可以，另立真实数据基线维护批次」（2026-12-23 11:27 GMT+8）
> 分析前锁定：`audit_external/prereg_real_data_baseline_maintenance_20261223.json`（SHA8 **`70495cb5`** + `.sha256` 旁车校验 OK）
> 前序：§4S784（B11 先例「测试基线维护」同步 125→136）、§4S785（交付前全量 pytest 暴露 7 个既有失败）
> 定性：`evidence_scope=test_baseline_maintenance_not_capability_evidence`；只同步诚实台账增长基线，不放宽判据、不进 verdict、不自封 L3/L5。

## 1. 一手根因（只读探针，未改任何生产源码或审计 result）

§4S785 全量 pytest 日志 `/tmp/e1_full_pytest_20261223.log`（SHA256 `ef365bcd…`）暴露 7 个失败，分两族：

| 族 | 字段 | 旧声明 | 现场真值 | 增量 | 来源 |
|---|---|---|---|---|---|
| 结构增长 | `total_decisions` | 29 | **38** | +9 | §4S652–§4S785 新增 9 个带顶层 `verdict` 的审计目录 |
| 结构增长 | `unresolved_gaps` / `gap_clusters` / `unresolved_gap_count` | 27 | **36** | +9 | 同一批 9 个悬置判定（`GAP_INCONCLUSIVE` / `INCONCLUSIVE`） |
| schema 异构 | `total_question_marks` | 0 | **7** | +7 | 7 个新审计目录以 `case_x` / `decision_branch` 记结论、未设顶层 `verdict`；判据正确归类 `NO_TOPLEVEL_VERDICT`，`misread_count=0`、`misread_rate=0.0` |

7 个 `NO_TOPLEVEL_VERDICT` 目录（精确锁定集合）：
`audit_e1_dual_gate_shadow_20261223`、`audit_r3_2_b1_method_m1_20261222`、`audit_r3_2_b2_m2_pca_20261222`、`audit_r3_2_b2_stat_power_20261222`、`audit_r3_2_b2b_stat_power_90min_20261222`、`audit_r3_2_d2_triad_20261222`、`audit_r3_c1_neg_stability_20261222`。

**与 `status.py` 既有 `reality_drifts: 2` 区分**：那是 `authoritative_state.json` 旧散文锚（`round=§4ij` / `tests_passed=1773`），属已登记 fragile 债务，且 `authoritative_state.json` 在冻结五件套内，本批次不触碰。

## 2. 修改明细（仅 6 个测试文件 / 7 处失败断言 + 紧邻注释与 docstring）

| 文件 | 断言变更 | 前 SHA8 | 后 SHA8 |
|---|---|---|---|
| `tests/test_function_chain_contract.py` | `total_decisions == 29` → `== 38` | `839533d5` | `2c01ed2b` |
| `life_kernel/tests/test_anthropic_verifier.py` | `unresolved_gaps == 27` → `== 36` | `f99040d8` | `ffe5786a` |
| `life_kernel/tests/test_decision_digest.py` | `gap_clusters == 27` → `== 36` | `0eea6cc9` | `73440a5f` |
| `life_kernel/tests/test_gap_convergence.py` | `unresolved_gap_count == 27` → `== 36` | `9d12163d` | `d9e4dc50` |
| `life_kernel/tests/test_gap_backfill.py` | `"?" not in dist` → `dist.get("?", 0) == 7`；`total_question_marks == 0` → `== 7`；`counts` 全 0 → `NO_TOPLEVEL_VERDICT == 7` 且其余分类全 0；补 `true_blank_files` 精确集合与 `misread_count == 0 / misread_rate == 0.0` | `e0c6c9c3` | `a2243307` |
| `life_kernel/tests/test_gap_schema.py` | `total_question_marks == 0` → `== 7`；同补精确集合、误读计数与分类强断言 | `b6fe3c91` | `34672704` |

## 3. 反放水约束

- 全部新期望值为**精确相等**（非 `>=` / `<=`）；日后新增或删除审计目录须再次显式失败并由新批次裁定，不得改为宽松区间。
- `?` 相关断言不仅同步 7，更**收紧**为：`true_blank_files` 精确集合 + `misread_count == 0` + `misread_rate == 0.0` + `NO_TOPLEVEL_VERDICT == 7` + 其余误读分类严格为 0。
- 既有强断言（`counts` 非 `NO_TOPLEVEL_VERDICT` 全 0、`verdict_unchanged`、`is_gate_verdict`、`consumed`、隔离目录负向注入测试）全部保留。
- 未修改 `life_kernel/` 生产源码、未修改任何 `audit_*/result.json`、未补写顶层 `verdict` 以规避计数、未触碰 E1 冻结集与 prereg、未触碰冻结五件套。

## 4. 验收

| 项 | 结果 |
|---|---|
| 7 处定向用例 | **7/7 PASS** |
| 全量 pytest（`--deep` 命令，首次未重建 manifest 时 1 处 manifest 失配；重建后复跑） | **12795 passed, 2 skipped, 13 subtests passed**，EXIT 0（8m57s；日志 `/tmp/rdb1_full_pytest_final_20261223.log`） |
| E1 旁路 verify（rebaseline prereg `891e0de0`） | **33/33 PASS**，`decision_branch=case_pass` |
| `status.py --quick` | **QUICK GREEN**，冻结五件套字节全等，三值 `GAP_INCONCLUSIVE/false/false` 与六字段守恒 |
| prereg 旁车 | `sha256sum -c` OK |

## 5. 边界与攒批

- 不进 verdict、不 consumed、不自封 L3/L5、不碰冻结五件套、内核不联网、终裁权归用户。
- 按用户『先攒批再推』裁定，B45 后本地增量 §4S773–§4S786 继续攒批，本轮不推送；推送仍须双闸门 `LIVE_SELFCHECK_GREEN` + `SYNC_PLAN_SAFE`。
