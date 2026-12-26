# 自进化执行器覆盖盘点与补强：C1–C9（§4S802）

> 用户指令：「再查查还有哪些地方没覆盖到，补上」（2026-12-25 21:59:10 GMT+8），承接 §4S801 `tools/evolution_cycle.py`。
> 性质：能力层效率基础设施补强；不动冻结五件套、不翻 verdict、不改判据、不放宽推送纪律、内核不联网；终局裁定权在用户。
> 分析前锁：`audit_self_evolution_coverage_20261225/prereg.json` SHA8 **`6b867989`**（`probe_file_exists_at_lock=false`，指向本报告）；23/23 逐字节锚点 `anchors.json` SHA8 **`d875ff59`**；现场量化基线 `baseline.json`。开工 `status.py --quick` QUICK GREEN（§4S801 / 12888 collected / 5438 文件 / 冻结五件套零漂移）。

## 1. 覆盖盘点结论（一手现场，非猜测）

对 `tools/evolution_cycle.py` 五个子命令、`tests/test_evolution_cycle_20261225.py` 与审计目录旁车全景逐行核对，发现 **9 处真实未覆盖/缺陷**，其中 C1 是已发生的注释历史破坏，C9 是补强后新工具抓到的上轮遗漏：

| 编号 | 盲区 / 缺陷 | 一手现场证据 | 补法（全部改工具/分级，不放水） |
|---|---|---|---|
| **C1** | **注释历史被尾部替换破坏（已发生）** | `tests/test_evidence_chain.py:194`、`tests/test_h01_path_containment_20261204.py:226` 把 §4S800 与 §4S801 两段注释拼成一行，丢失 `→ total 146→147，其余不变（RDB-11）` | 改 `_predict_sources`/`sync` 为**整行锚点 + 追加独立新行**，旧行逐字不动；按 §4S800/RDB-11 一手证据重建受损两行 |
| **C2** | **`probe` 三值/六字段硬编码 True（假覆盖）** | `tools/evolution_cycle.py` 原 `verdict_triplet_ok: True, six_fields_ok: True` | 新增 `verdict_boundary_check()` 现场读 `audit_l3_gap_targeted/result.json` 三值 + `AGENTS.md`/`OPERATING_AUTHORITY.md` 六字段原文，任一不符即拒 |
| **C3** | **`accept` 不核三值六字段、旁车无覆盖下限、未核权威快照** | 原 `all_ok` 仅查 quick/manifest/27 个旁车字典 | 纳入三值六字段、全量旁车覆盖（>=27 且零缺失/零失配）、`LIVE_STATE_SNAPSHOT.json` 与账本最高 §4S 及 pytest collected 一致性 |
| **C4** | **`count-pytest` 对 collection 崩溃盲区** | 原实现仅统计进度字符；`ERROR collecting` / `INTERNALERROR` 时无进度行会误报 `failed=0` | 扫描致命标记与 `FAILED `/`ERROR ` 摘要行，空进度行直接抛 `CycleGuardError` |
| **C5** | **断点续跑备份只查存在性** | 原 `sync()` 仅检查 `dst.exists()` | 抽 `verify_backup_content()`：核验备份 `prereg_sha8 == old_sha8` 与 `case_labels_sha256` 内部自洽 |
| **C6** | **prereg 授权时间与 E1 历史清单写死** | 原两处 `authorization_at = "2026-12-25 21:21:38 GMT+8"`、14 个历史 SHA8 硬编码 | `plan` 现场捕获 GMT+8 授权时间；`history_policy` 从现场 E1 prereg 按序号动态生成（排除自身，保证断点续跑确定性） |
| **C7** | **计划完整性未核对** | 原 `sync()` 只核 `expected_before` 与 `sources` | 增核 `frozen_expect`、父 RDB/E1 prereg SHA8、`predicted_e1_l3_sha256`、`other_three_unchanged` 与 `expected_after` |
| **C8** | **新审计目录前锁/锚点/旁车未工具化** | 每轮手工核对 100% 锚点与旁车 | 新增只读 `verify-audit --dir`：逐字节锚点、旁车、前锁 `probe_file_exists_at_lock=false`、锚点分级完整性 |
| **C9** | **上轮遗漏旁车（补强工具抓出）** | `audit_self_evolution_cycle_20261225/baseline.json` 无 `.sha256`（5 json / 4 旁车） | 追加 `baseline.json.sha256`（SHA `4819e952…`），不回改历史文件；补强后旁车全景 62 份零缺失 |

## 2. 锚点分级（判据自咬，不回改前锁）

补强使 8 条「补强前缺陷现场」锚点与 3 条「148 态基线数值」锚点自然不再匹配当前源码。按 `AGENTS.md` §1「判据自咬：锚点 miss 改工具/分级，不放水、不改规则」，**不回改 `anchors.json` / `prereg.json`**，另立 `audit_self_evolution_coverage_20261225/anchor_scope.json` + 旁车，把 23 条锚点分为三类：

- `defect_evidence_locked_ids` **8 条**：逐字节锁定 C1/C2/C5/C6/C7 缺陷现场行，不参与当前源码匹配；
- `baseline_value_locked_ids` **3 条**：`C1_EVIDENCE_ASSERT`、`C1_H01_ASSERT`、`TEST_INV`，锁定 148 态断言值，随 §4S802 精确同步 148→149 合规变更；
- `current_source_ids` **12 条**：治理层、冻结面、判定三值、执行器 schema、`verify_audit` 仍要求逐字节唯一命中。

`verify_audit` 同时核验锁定态证据完整性（`prereg.anchors_sha8 == sha8(anchors.json)`）与分级文件旁车，不把分级当放宽。

## 3. 真跑实证（补强后执行器自身驱动）

| 步骤 | 结果 |
|---|---|
| 分析前锁 | 23/23 逐字节锚点 `d875ff59`、prereg `6b867989`（`probe_file_exists_at_lock=false`）、`baseline.json` + 旁车；`verify-audit` `ALL_OK=True`（8 缺陷证据 + 3 基线数值 + 12 当前源码） |
| `probe` | 现场三值 `GAP_INCONCLUSIVE/false/false` 与六字段 `all_ok=True`（不再硬编码）；`audit_all=[149,34,31,30]`、`gap_schema=(12,12,0)`、`decision_digest=(41,43)` |
| `plan` | `sync_plan_coverage.json`（SHA8 见旁车）：精确 148→149、`append_only_comment=True`、预测 E1 L3 SHA `fb83fb0f…`、父 RDB-12 `f0032d53` / E1-13 `dc2fd2c5`、`authorization_at` 现场捕获；`--dry-run` 返回 `DRY_RUN_NO_WRITE` |
| `sync` | 生成 **RDB-13** `193d47bf`（承 `f0032d53`）+ **E1 rebaseline14** `5f711c9d`（承 `dc2fd2c5`）；两处注释**追加独立新行**（§4S800/RDB-11、§4S801/RDB-12、§4S802/RDB-13 三行逐字共存）；E1 八项检查全 True（frozen 16/16、paired 208/208、反例 5/5、verify 35/35 `case_pass`、三值六字段守恒），回执 `SYNC_AND_E1_PASS` |
| 守卫测试 | `tests/test_evolution_cycle_20261225.py` **11/11** + `tests/test_evolution_cycle_coverage_20261225.py` **11/11** = **22/22 PASS**，含 C1–C9 正向与负向自咬（注释拼接拒绝、三值篡改拒绝、旁车下限拒绝、collection 崩溃拒绝、备份错配拒绝、计划篡改拒绝、分级旁车失配拒绝） |
| 命令白名单 | `subprocess.run` 全文件仍仅 1 处、本地白名单不变；新增 `verify-audit` 纯只读；无网络/无 spawn/无凭证读取/不推送 |

**判据自咬记录（改工具、不放水）**：① C1 注释破坏由尾部替换发现 → 改整行锚点 + 追加；② C5 初版误把 append-only 历史备份与当前产物逐字节比对，被负向自咬测试当场拦截 → 改为父 prereg 绑定 + 内部摘要自洽；③ 锚点 miss 按分级处理，不回改已锁前锁文件。

## 4. 诚实边界与裁定权

- 本轮补的是**机械动作与核验覆盖**，不宣称自进化能力等级提升或无人值守闭环达成；`evidence_scope=internal_self_evolution_coverage_audit_and_tool_hardening_not_capability_evidence`。
- 旁车覆盖盘点范围为 `audit_external`、`audit_self_evolution_cycle_20261225`、`audit_self_evolution_coverage_20261225`（62 份零失配）；`audit_e1_dual_gate_shadow_20261223` 的 26 份 E1 产物按既有设计不带 `.sha256` 旁车，不对其作负面断言。
- 不编译门禁、不进 verdict、不 consumed、不自封 L3/L5、内核不联网、不推送（按『先攒批再推』）。终局裁定权始终在用户。

## 5. 最终验收（append-only）

- 全量 pytest **EXIT 0**（9m14s，`/tmp/evolution_coverage_full_pytest_final_20261225.log`）：**12897 passed, 2 skipped, 0 failed**，collected=12899，签名 `12897 '.' + 2 's'`；`tools/evolution_cycle.py accept --pytest-log ...` 返回 `ALL_OK=True`（冻结五件套、QUICK GREEN、manifest verify、62/62 旁车、三值六字段现场核验、`LIVE_STATE_SNAPSHOT.json` round `§4S802` 与 collected 12899 一致）。
- 首次全量暴露 C10（负向测试字面量触发全仓手写 SHA 一致性守卫），按判据自咬改测试动态构造后 `FOUNDATION_ANCHORS_CONSISTENT 0/0`、50/50 相关守恒测试与全量 12897 全绿；两族执行器守卫 22/22 PASS。
