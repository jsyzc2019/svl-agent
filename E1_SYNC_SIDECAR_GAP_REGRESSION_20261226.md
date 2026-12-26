# §4S807 · E1 同步链旁车缺口补测

> 授权：「E1 同步链那个缺口，先补测一下」（2026-12-26 GMT+8）。针对 §4S806 判据自咬修复的 `sync()` 第 5 步旁车缺口补回归测试；**不改生产代码、不改冻结五件套、不翻三值六字段、不改判据、不编译门禁、不推送**。

## 1. 缺口回顾与现场

§4S806 精确同步时发现：`e1_shadow_run.py` 更新 `result_rebaseline.json` / `case_labels_rebaseline.json` 与历史备份后不写旁车，导致旁车停留在旧字节；当时按判据自咬在 `sync()` 第 5 步补上精确旁车刷新，但未留专门回归测试。

本轮一手现场：`audit_conflict_sidecar_alignment_20261226/sync_receipt.json` 含 4 条 `e1_sidecar_sync`；`audit_e1_dual_gate_shadow_20261223/` 的当前 2 个产物与最近一对备份 `*_497f28f4.json` 旁车全等，`_attest_scan()` 零缺失、零失配。

## 2. 分析前锁与精确同步

新建 `audit_e1_sync_sidecar_gap_20261226/`：25/25 逐字节唯一行锚点 `anchors.json` SHA8 **`994bd85a`** + 旁车，分析前锁 `prereg.json` SHA8 **`6ee2c4b1`** + 旁车（`probe_file_exists_at_lock=false`，`probed_artifact=test_receipt.json`）。本轮 RDB-18/E1 rebaseline19 刷新旁车后 E18/E19 两条锁定时旁车字节按「锚点 miss 改工具/分级」列入 `baseline_value_locked_ids`，其余 23 条为 `current_source_ids`，`verify-audit` 全绿。

真实台账增长精确同步 **153→154**，**RDB-18** + **E1 rebaseline19**，`SYNC_AND_E1_PASS`；回执 steps 直接实证 `e1_sidecar_sync` 4 项（非断点续跑全路径）。

## 3. 补测内容（`tests/test_e1_sync_sidecar_gap_20261226.py` 4/4）

| 用例 | 覆盖 |
|---|---|
| `test_01` | 现场 4 份旁车全等 + 同步回执 4 条 `e1_sidecar_sync` + `_attest_scan()` 零缺失零失配 |
| `test_02` | **负向复现**：产物更新而旁车停留旧字节时 `sidecar_pairs` 检出 mismatch、`_align_conflict_sidecar` 拒绝该失配（不放宽白名单）、`historical_sidecar_posture()` 拒绝 |
| `test_03` | **完整非断点续跑回归**：隔离 tmp 中还原 old 态并模拟 `e1_shadow_run.py` 写新产物不写旁车，验证 `sync()` 第 5 步刷新当前 2 + 备份 2 共 4 份旁车全等，且历史备份内容逐字节不变 |
| `test_04` | 单 `subprocess.run` 调用点、无网络/凭证、冻结五件套与三值六字段守恒 |

精确基线配套：`test_evolution_cycle_20261225.py` 四元组 `153→154`、续跑计划指向本轮 `sync_plan.json`；Tier-1 随新审计目录自动发现 `7→8`，同步 4 处旧测试口径。六族守卫 **52/52 PASS**。

## 4. 残留

补测仅验证旁车字节闭环，不把事后旁车等同分析前锁；7 个目录 `legacy_anchor_schema` 不回改历史；按『先攒批再推』本轮不推送。
