# §4S806 · 冲突隔离旁车对齐与去留痕

> 授权：「冲突隔离那 1 个也补上，别留痕」（2026-12-26 GMT+8）。依据 `AGENTS.md §5`「终局裁定权始终在用户，冲突时更晚的用户裁定优先」，对 §4S805 事后旁车策略作显式覆盖；**不改冻结五件套、不翻判定三值六字段、不改判据、不动 kernel、不编译门禁、不推送**。

## 1. 一手现场

| 项 | 值 |
|---|---|
| 冲突目标 | `audit_safari_2612.18956_20261214/prereg.json` |
| §4S805 留痕旁车 | `0244c17041eb2d3eb9f1eeecfc9c9805a41eea7275dd9f54da05ba4325952de8` |
| 当前主产物 / `result.json.prereg_sha256` | `350b963ef171dba8745a652f4281636d6c1d8dc415ce176f1fb67b73fad9070e` |
| 历史依据 | `SAFARI_MEASUREMENT_TAMPER_20261214.md:13` 记首次写旁车时 html SHA 误填占位符、锚点分析前回填并记录自咬 |

按用户裁定，该旁车不再作为「冲突隔离」保留，而是对齐到当前主产物字节；冲突隔离清单 `audit_historical_sidecar_attestation_20261226/sidecar_conflicts.json` 及其旁车一并移除，执行器中冲突隔离分类退役。历史调查报告 `SAFARI_MEASUREMENT_TAMPER_20261214.md` 与 `SESSION_HANDOFF.md` 历史行（含前 2400 行冻结面）**不回改、不删除**，Append-only 与证据链纪律保持。

## 2. 分析前锁与判据自咬

新建 `audit_conflict_sidecar_alignment_20261226/`：37/37 逐字节唯一行锚点 `anchors.json` SHA8 **`472937b8`** + 旁车，分析前锁 `prereg.json` SHA8 **`c3eb636e`** + 旁车（`probe_file_exists_at_lock=false`，`probed_artifact=alignment_receipt.json`）。

补强后 25 条补强前实现/旧测试/旧旁车现场行自然 miss、3 条 §4S804 历史基线数值锚点，按「锚点 miss 改工具/分级，不放水、不改规则」不回改前锁，另立 `anchor_scope.json` + 旁车分为 `defect_evidence_locked_ids`(25) / `baseline_value_locked_ids`(3) / `current_source_ids`(9)，`verify-audit` 全绿。

真实台账增长驱动精确同步 **152→153**，**RDB-17** + **E1 rebaseline18**，E1 八项全 True，`SYNC_AND_E1_PASS`。

## 3. 落地能力

- **`tools/evolution_cycle.py` 精确白名单对齐**：新增 `_align_conflict_sidecar()`，仅精确命中 `CONFLICT_ALIGN_TARGET` + 旧留痕 SHA + 当前 SHA + `result.json.prereg_sha256` 一手依据时允许刷新旁车；其他任何失配一律 `CycleGuardError` 拒绝，不静默覆盖。`attest-historical` 保持主产物零改动复核、写路径白名单、幂等继承；`sidecar_attestation_manifest.json` 去掉 `preserved_conflicts` / `no_conflict_sidecar_overwrite`、新增 `no_conflict_quarantine: True`，`attested_count` 511→512。
- **冲突隔离退役**：删除 `ATTEST_CONFLICTS` / `CONFLICT_FIRST_HAND_EVIDENCE` / `_explain_conflict`；`historical_sidecar_posture()` 要求零缺失、零失配且冲突清单不存在；`discover_managed_dirs()` 去 `conflict_quarantine`，分层变为 **Tier-1 7 / Tier-2 146 / 冲突 0**；`doctor()` / `accept()` / `metrics()` 同步。
- **判据自咬（同步链旁车缺口）**：E1 rebaseline 后 `result_rebaseline.json` / `case_labels_rebaseline.json` 与历史备份旁车停留在旧字节；按判据自咬改 `sync()` 第 5 步，对本轮 E1 当前产物与历史备份精确刷新旁车，不回改任何历史产物内容、不放宽对齐白名单。

## 4. 实证与残留

- 旁车对齐后 `_attest_scan()`：**647 个顶层 `*.json`，0 缺失、0 失配**；`attest-historical` 幂等复跑 `to_attest=0, alignments=0`；`doctor` `sidecar_gaps_count=0`，`historical_sidecar_posture.ok=True`、`conflicts=[]`。
- 五族守卫 **48/48 PASS**（含新增 `tests/test_conflict_sidecar_alignment_20261226.py` 6 项负向/幂等/姿态守卫），冻结五件套零漂移，三值六字段守恒。
- **如实残留**：补录/对齐旁车为事后字节见证，不等同于分析前锁；7 个目录 `legacy_anchor_schema` 不回改历史；RDB/E1 prereg 文件名日期后缀沿用 `_20261225` 历史口径；按『先攒批再推』本轮不推送。
