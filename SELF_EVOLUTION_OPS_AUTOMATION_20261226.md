# 自进化自动化运能强化（§4S804）

> 授权：「请持续强化本仓自进化的自动化运能。」（2026-12-26 00:06:03 GMT+8）
> 证据边界：`internal_self_evolution_ops_automation_not_capability_evidence`；纯能力层效率基础设施，不进 verdict、不 consumed、不自封 L3/L5、不推送。

## 1. 起步现场与盘点

起步 `status.py --quick` **QUICK GREEN**：`§4S803` / 12903 collected / 5480 文件 / 冻结五件套 `b030e858/fe56291b/5f7a2584/0f3ccb13/b7a34ffd` 零漂移；判定三值 `GAP_INCONCLUSIVE / l3=false / absolute=false`、六字段守恒。

全景盘点 150 个 `audit_*` 目录，定位 6 处真实缺口：

| 编号 | 未覆盖/低效点 | 现场证据 |
|---|---|---|
| A1 | `accept` 旁车目录硬编码 3 个，`MIN_SIDECARS=27` 静态 | 近 4 轮新审计目录未纳管；9 个目录有 anchors，仅 6 个旁车完整；3 个历史 safari 目录旁车不全，`audit_safari_2612.18956_20261214/prereg.json` 旁车失配（`0244c170…` ≠ `350b963e…`），此前无守卫发现 |
| A2 | 每轮收尾手工串 5 条命令 | `build_readme_stats --write` → `release_manifest build` → 全量 pytest → `count-pytest` → `accept` |
| A3 | 账本 append 手工找末尾锚点 | 易误改历史行；前 2400 行冻结保护未自动化 |
| A4 | 分析前锁每轮手写一次性脚本 | 前几轮反复修锚点唯一性、纯数字锚点、治理锚点原文 |
| A5 | 缺全景体检与运能度量 | 无法量化自动化收益与历史缺口 |
| A6 | `run_local` 白名单为前 3/4 元素前缀匹配 | 参数注入面宽于「精确相等零容差」纪律 |

## 2. 分析前锁与判据自咬

`audit_self_evolution_ops_20261226/` 落 **27/27 逐字节锚点** `anchors.json`（SHA8 `d0775927`）+ `baseline.json` + `prereg.json`（SHA8 `86aa86a9`，`probe_file_exists_at_lock=false`）及全部 `.sha256` 旁车。

补强后 D1/D2 四条「补强前缺陷现场行」锚点与 D6 历史旁车失配证据自然 miss。按 AGENTS.md §1「判据自咬：锚点 miss 改工具/分级，不放水、不改规则」，**不回改已锁前锁**，另立 `anchor_scope.json` + 旁车分级为 `defect_evidence_locked_ids`(5) / `baseline_value_locked_ids`(1) / `current_source_ids`(21)；`verify-audit --dir audit_self_evolution_ops_20261226` 全绿。

全量负向自咬另暴露 **C11 真盲区**：pytest 失败详情中的 `'E         '` 行被 `count_pytest_progress` 旧纯字符正则误计为 1 个进度字符（无失败用例时不显现）。按判据自咬收严为仅统计带 `[ xx%]` 后缀的进度行，并新增 `suspect_non_progress_lines` 审计；由此 `audit_self_evolution_coverage_20261225/anchor_scope.json` 的 `C4_REGEX` 自然 miss，按分级归入 `defect_evidence_locked_ids`（8→9，current 12→11），同步 `B01_150_ASSERT` 归入本轮 `baseline_value_locked_ids`，均不回改已锁前锁。

## 3. 落地能力：`tools/evolution_cycle.py` 扩为 11 子命令

| 能力 | 实现 | 守卫与边界 |
|---|---|---|
| **A1 受管目录自动发现** | `discover_managed_dirs()` = 核心目录 ∪ 登记清单 ∪ 旁车完整的新纪律目录；`accept` 对全受管目录做旁车全景与锚点/前锁验收 | `audit_neuron_based_attention_20261225` 自动纳管；旁车零缺失零失配 + 单调基线（登记 floor 不得倒退）；历史未受管/异构 schema 目录由 `doctor` 如实列出，不静默吞掉、不回改历史 |
| **A2 `finalize` 一键收尾** | 快照/文档统计 → manifest build → 全量 pytest（-qq）→ `count_pytest_progress` → `accept`，任一步失败即中止 | `run_local` 收严为**整条精确白名单**（另允许 E1 `--prereg audit_external/prereg_*.json` 受控路径形态）；pytest 日志路径限定 `/tmp/evolution_*`；仍单一 `subprocess.run` 调用点、无网络/凭证/spawn |
| **A3 `ledger-append`** | 章节号严格递增 + 冻结前 2400 行 SHA + 纯追加逐字节校验 + 追加后二次冻结复核 | 重复章节号、含历史章节标记、冻结失配、非纯追加均拒；`--dry-run` 全程只读 |
| **A4 `init-audit`** | 从一手源确定性抽取逐字节唯一行锚点（≥20 条）并生成 anchors/baseline/prereg + 旁车 | 目录已存在拒；`probed_artifact` 已存在拒（强制 `probe_file_exists_at_lock=false`）；唯一锚点不足拒；`--dry-run` 全程只读 |
| **A5 `doctor` / `metrics`** | 全景体检（冻结/三值六字段/不变项/受管旁车/历史缺口/快照）+ 运能度量落盘（受管清单与旁车 floor） | 不把「没查到」说成「没有」，`doctor` 如实列出 144 个历史缺口（含 1 处旁车失配）；`metrics --write` 拒绝旁车基线倒退 |

## 4. 真跑与验收

- **分析前锁**：27/27 锚点 `d0775927`、prereg `86aa86a9`。
- **精确同步**：执行器驱动 **150→151**，**RDB-15** + **E1 rebaseline16**（承 `3175b13c`），两处注释 append-only 追加独立新行，E1 八项全 True（frozen 16/16、paired 208/208、反例 5/5、verify 35/35 `case_pass`、三值六字段守恒），回执 `SYNC_AND_E1_PASS`。
- **新能力真跑**：`ledger-append` 追加 §4S804（纯追加 2649704→2652933 B，冻结头 `b7a34ffd` 不变）；`finalize` 一键完成快照/文档统计（32.51s）→ manifest build（0.60s）→ 全量 pytest（565.27s，EXIT=0）→ `count-pytest` → `accept`，返回 **`FINALIZE_ALL_OK`**，精确统计 **12913 passed, 2 skipped, 0 failed**，collected=12915（承 §4S803 的 12901 passed + 2 skipped + 本轮新增 12 守卫用例），零致命行与可疑行；`metrics --write` 落盘 `managed_audit_dirs.json` 与 `metrics.json`（11 子命令 / 7 条精确白名单命令 / 旁车 floor 78）。三族守卫 **34/34 PASS**，`accept` 78/78 旁车与三受管锚点目录全绿，`doctor` 全绿并如实列出 144 个历史缺口（含 1 处旁车失配，不回改历史）。
- **负向自咬**：`tests/test_evolution_cycle_autonomy_20261226.py` 12 项覆盖 A1–A5 正向与负向（旁车篡改、floor 回退、白名单外命令、非法日志路径、步骤失败即中止、章节号回退、历史标记污染、事后补锁、目录覆盖、锚点不足）。过程中抓出三处实现/测试口径错误（负向 monkeypatch 污染落盘 registry、`monkeypatch.undo()` 破坏自动恢复、C11 失败详情误计进度），均改工具与测试，不放宽判据。`finalize` 前置守卫亦两次正确拦截 manifest 未同步与全量 pytest 非零退出，未静默放行。
- **已知残留（如实记录，不回改历史）**：`_build_rdb_prereg` / `_build_e1_prereg` 的文件名日期后缀仍固定为 `_20261225`（历史同构口径，本轮新增 prereg 亦沿用）；下轮若改须与断点续跑确定性一并处理并通过守卫。历史 3 个 safari 目录旁车不全与 1 处旁车失配不在本轮回改。

## 5. 边界与结论

`evidence_scope=internal_self_evolution_ops_automation_not_capability_evidence`。本轮只压缩机械动作与扩大守卫覆盖：不编译门禁、不进 verdict、不 consumed、不自封 L3/L5、内核不联网、按『先攒批再推』不推送。终局裁定权始终在用户。
