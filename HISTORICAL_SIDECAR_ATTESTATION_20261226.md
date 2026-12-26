# A1/A2 按同样标准再盘与历史目录补齐（§4S805）

> 授权：「A1 和 A2 按同样标准再盘一遍，补上历史目录」（2026-12-26 GMT+8）
> 证据边界：`internal_historical_sidecar_attestation_and_a1_a2_reaudit_not_capability_evidence`；纯能力层效率基础设施，不进 verdict、不 consumed、不自封 L3/L5、按『先攒批再推』不推送。

## 1. 起步现场与 A1/A2 再盘

起步 `status.py --quick` **QUICK GREEN**：`§4S804` / 12915 collected / 5506 文件 / 冻结五件套 `b030e858/fe56291b/5f7a2584/0f3ccb13/b7a34ffd` 零漂移；判定三值 `GAP_INCONCLUSIVE / l3=false / absolute=false`、六字段守恒。

按 §4S804 的 A1/A2 标准（旁车零缺失零失配 + 自动发现 + 一键收尾 + 判据自咬不改历史）对 151 个 `audit_*` 目录逐字节现场盘点：

| 编号 | 再盘缺口 | 一手现场证据 |
|---|---|---|
| A1-H1 | 历史旁车大面积缺失 | 623 个顶层 `*.json` 中 509 个缺 `.sha256`，分布在 144 个历史目录；`accept` 只覆盖 5 个受管目录 78 个旁车 |
| A1-H2 | 1 处历史旁车失配，且**有据可查** | `audit_safari_2612.18956_20261214/prereg.json.sha256` 记 `0244c170…`，当前主产物为 `350b963e…`；`SAFARI_MEASUREMENT_TAMPER_20261214.md:13` 明载「首次写时 html SHA 误填占位符，锚点分析前以实测值回填并记录自咬」，且 `result.json.prereg_sha256=350b963e…`。**这不是损坏，是历史自咬留痕，绝不覆盖旁车** |
| A1-H3 | 历史目录无分层纳管路径 | `discover_managed_dirs()` 只发现旁车完整的新纪律目录，历史目录仅由 `doctor` 列出，无闭环；7 个目录存在 `legacy_anchor_schema`（含 1 个 Tier-1 核心目录 `audit_self_evolution_cycle_20261225` 的 `locator`/`quote` 旧键） |
| A2-H1 | `finalize` 未覆盖历史目录 | 收尾链末端 `accept` 只验收 Tier-1 旁车，历史 144 个目录不在守卫面内 |
| A2-H2 | `finalize` 无前置旁车姿态守卫与受控回执路径 | 前置仅核冻结/quick/三值六字段；回执落盘无受控目录约束 |

## 2. 分析前锁与判据自咬

新建 `audit_historical_sidecar_attestation_20261226/`：一手源覆盖 `SELF_EVOLUTION_OPS_AUTOMATION_20261226.md`（A1/A2 定义）、`tools/evolution_cycle.py`（实现现场）、`audit_self_evolution_ops_20261226/metrics.json`（历史基线数值）、`SAFARI_MEASUREMENT_TAMPER_20261214.md`（失配自咬依据）、`AGENTS.md`（治理红线）。**31/31 逐字节唯一行锚点** `anchors.json` SHA8 **`8cc526d8`** + 旁车，分析前锁 `prereg.json` SHA8 **`042d2746`** + 旁车（`probe_file_exists_at_lock=false`，`probed_artifact=sidecar_attestation_manifest.json`）。

补强后 H18（`finalize` 旧签名）与 H20（旧循环行）自然 miss，H22–H26 为 §4S804 历史基线数值。按「锚点 miss 改工具/分级，不放水、不改规则」**不回改已锁前锁**，另立 `anchor_scope.json` + 旁车分为 `defect_evidence_locked_ids`(2: H18/H20) / `baseline_value_locked_ids`(5: H22–H26) / `current_source_ids`(24)；`verify-audit` 全绿。

执行器自身驱动精确同步 **151→152**：**RDB-16**（承 `15`）+ **E1 rebaseline17**（承 `16`），两处注释 append-only 追加独立新行，E1 八项检查全 True（frozen 16/16、paired 208/208、反例 5/5、verify 35/35 `case_pass`、三值六字段守恒），回执 `SYNC_AND_E1_PASS`。

## 3. 落地能力（A1 分层受管 + A2 一键收尾全覆盖）

| 能力 | 实现 | 守卫与边界 |
|---|---|---|
| **A1-H1 历史旁车补录** | 新增 `attest-historical` 子命令：`_attest_scan()` 只读扫描全部 `audit_*` 顶层 `*.json`，对缺失旁车按主产物当前字节确定性补录 `<sha256>  <name>`，落 `sidecar_attestation_manifest.json` + `sidecar_conflicts.json` 及各自旁车 | 写路径白名单；补录前后主产物 SHA 逐字节相等；冲突旁车绝不覆盖；幂等继承补录留痕；显式声明 `post_hoc_sidecar_attestation_not_prelock_evidence` |
| **A1-H2/H3 分层受管** | `discover_managed_dirs()` 分三层：Tier-1 新纪律（旁车+锚点+前锁全验）、Tier-2 历史旁车完整（仅旁车逐字节校验，不冒充前锁效力）、冲突隔离（有据自咬单列） | `historical_sidecar_posture()` 核零缺失、冲突清单逐字节一致且 `explained=True`；`accept`/`doctor`/`metrics` 全覆盖；7 个 `legacy_anchor_schema` 如实列出，不回改历史 |
| **A2-H1/H2 收尾守卫** | `finalize` 前置加入历史旁车姿态守卫；`accept` 覆盖 Tier-1 + Tier-2 全量旁车与 Tier-1 锚点/前锁；支持 `--receipt` 且回执路径限定本轮受控审计目录 | 任一守卫失败即中止；保持原有 `build_readme_stats → manifest build → full pytest → count-pytest → accept` 顺序与单一 `subprocess.run` 调用点、7 条精确白名单命令 |

## 4. 真跑实证与负向自咬

- **补录真跑**：`attest-historical` 补录 **511 条**旁车（509 条历史缺口 + 2 条本轮前锁/同步新增），补录后 636 个顶层 `*.json` 中 635 个旁车全等，**0 缺失**；唯一 1 处失配保留原旁车 `0244c170…` 与原主产物 `350b963e…` 双方不动，附一手依据 `SAFARI_MEASUREMENT_TAMPER_20261214.md` 与 `result.json.prereg_sha256`。主产物零改动复核通过。
- **分层结果**：Tier-1 **6**、Tier-2 **145**、冲突隔离 **1**；`sidecar_audit` 631/631 全绿；`doctor` `sidecar_gaps_count=0`、`legacy_anchor_schema_count=7`、`historical_gaps_count=7`（均如实保留，不把「没查到」说成「没有」）。
- **负向自咬**：新增 `tests/test_historical_sidecar_attestation_20261226.py` 8 项覆盖前锁/锚点分级/AST 单调用点、补录清单与一手冲突证据、分层全景、无据冲突拒补录且不覆盖旁车、一手解释严格性、finalize 姿态与回执路径守卫、metrics 单调不倒退、三值六字段守恒。过程中抓出 3 处实现/测试口径错误（主产物不变性误把新增清单算作变更、冲突清单含解释字段导致核心四键全等失败、dry-run 测试临时目录遗漏旁车），均改工具与测试，不放宽判据。
- **精确基线同步**：随真实能力增量同步 `tests/test_evolution_cycle_20261225.py` 现场四元组 `151→152`、断点续跑计划指向本轮 `sync_plan.json`（§4S804 计划原位不动）、`tests/test_evolution_cycle_autonomy_20261226.py` 子命令数 `11→12`。四族守卫 **42/42 PASS**。

## 5. 边界与残留

`evidence_scope=internal_historical_sidecar_attestation_and_a1_a2_reaudit_not_capability_evidence`。本轮只补齐机械见证与守卫覆盖：不编译门禁、不进 verdict、不 consumed、不自封 L3/L5、内核不联网、不推送。

**如实残留**：① 511 条补录旁车为**事后字节见证**，不等同于分析前锁，不得升格为前锁效力；② 1 处有据历史自咬冲突保留原位、隔离不纳管；③ 7 个目录 `legacy_anchor_schema` 不回改历史，Tier-2 仅做旁车完整性校验；④ `_build_rdb_prereg` / `_build_e1_prereg` 文件名日期后缀仍沿用 `_20261225` 历史口径。终局裁定权始终在用户。
