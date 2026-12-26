# 自进化循环机制深化：从手工同构配套到确定性执行器（§4S801）

> 用户指令：「请深化本Agent自进化机制，使之能高效运行。」（2026-12-25 21:21:38 GMT+8）
> 性质：能力层效率基础设施建设；不动冻结五件套、不翻 verdict、不改判据、不放宽推送纪律、内核不联网；终局裁定权在用户。
> 分析前锁：`audit_self_evolution_cycle_20261225/prereg.json` SHA8 **`5ca15803`**（`probe_file_exists_at_lock=false`）；31/31 逐字节锚点 `anchors.json` SHA8 **`57c0ee2e`**；现场量化基线 `baseline.json`。

## 1. 根因诊断（一手现场量化，非猜测）

本仓「自进化」的真实进步并非来自无人值守心跳——`SELF_EVOLUTION_AUDIT_20261207.md` 已实测「126 次心跳全部一步即停、零持久产出」「212 条进化提案 0 采纳」「内核版本恒为 7.5.0」。真正驱动成长的是**会话内闭环**：一手取证 → 独立审计目录 → prereg 分析前锁 → 候选探针与守卫 → 基线维护 → 全量验收 → append-only 账本。

这个闭环每轮固定产生同构配套开销，且随历史累积线性增长：

| 指标（§4S800 现场抽取） | 实测值 | 含义 |
|---|---|---|
| `audit_*` 目录数 | **147**（本轮锁定态 148） | 每增 1 目录 → `audit_all.total` 精确 +1 |
| RDB 精确同步 prereg | **11** 份 | 每轮 2 文件 2 处精确断言同步 |
| E1 rebaseline prereg | **12** 份 | `tests/test_evidence_chain.py` 属 E1 L3 冻结集 |
| E1 result 历史备份 | **12** 份 | append-only 不回改 |
| 全量 pytest | **12877** collected（约 7–9 分钟） | 交付前固定开销 |
| manifest | **5419** 文件 / 974869 B | 运行期写入即失配，须 `build→run→build→verify` |
| `SESSION_HANDOFF.md` | 3957 行 / 2635675 B | append-only 流水账，前 2400 行冻结 |

**真正的低效根因**：不是单个守卫慢——`status.py --quick` 0.4055 s、`release_manifest.py verify` 0.3944 s、`verify_e1_shadow.py` 0.9177 s，均亚秒级；也不是算法复杂度，而是**每轮同构配套靠会话内手工重做**，导致「先跑全量 pytest → 撞台账失配 → 只读排查 → 手写 RDB prereg → 手写 E1 rebaseline → 备份 → 反复重建 manifest → 再跑全量 → 日志统计误把 collected 当 passed」的多轮试错。§4S798 的账本数字更正行就是这一人为误差的一手证据。

## 2. 明确拒绝的「伪提效」（判据自咬）

为提速而把 `tests/test_evidence_chain.py` 的精确 `total` 断言改成区间/恒值/`>=`，或把该文件移出 E1 L3 冻结集，虽然能一次消除全部 RDB/E1 配套成本，但那属于**改判据、放水**，直接违反 `AGENTS.md` §1「判据自咬：锚点 miss 改工具/分级，不放水、不改规则」与 E1 零回退硬约束。

因此深化方向锁定为：**保持结构性耦合不变，把配套的机械动作编译为确定性、可守卫、可复核的执行器**。效率来自消除重复决策与试错，不来自降低验收强度。

## 3. 深化落地：`tools/evolution_cycle.py`

五子命令，只读命令与写路径严格分离：

| 命令 | 读写 | 职责 |
|---|---|---|
| `probe` | 只读 | 现场抽取冻结五件套、quick、manifest verify、`audit_all` 四元组、`unresolved_gap_schema_probe`、`decision_digest`、累积开销与各守卫耗时 |
| `plan` | 只读 | 基于现场态生成精确同步计划：old→old+1、两处断言锚点、**内存预测同步后 SHA**（含 E1 L3 SHA）、父 prereg SHA8、5 条拒绝规则 |
| `sync --plan` | 显式写 | 守卫下按序执行：quick/frozen/不变项 → 现场与预测 SHA 双复核 → 精确替换 2 处断言并逐文件 SHA 复核 → 写 RDB/E1 prereg + `.sha256` 旁车 → 备份历史 `result_rebaseline`/`case_labels_rebaseline` → `build → e1_shadow_run → build → verify_e1_shadow` → E1 208/208、反例 5/5、35/35 `case_pass`、三值六字段复核 |
| `accept` | 只读 | 汇总 quick、manifest verify、旁车、不变项与 pytest 日志精确统计 |
| `count-pytest` | 只读 | 逐字符统计 `-qq` 进度行，**严格区分 collected 与 passed**，杜绝 §4S798 类误写 |

**不变项守卫（全部精确相等，零容差）**：
- `audit_all`：`(148, 34, 31, 30)`（同步前为 `(147, 34, 31, 30)`）
- `gap_schema`：`total_question_marks=12`、`NO_TOPLEVEL_VERDICT=12`、`misread_count=0`、`misread_rate=0.0`
- `decision_digest`：`gap_clusters=41`、`total_decisions=43`
- 冻结五件套：`b030e858 / fe56291b / 5f7a2584 / 0f3ccb13 / b7a34ffd`
- 判定三值 `GAP_INCONCLUSIVE / false / false` 与六字段恒定

**安全收口**：`subprocess.run` 全文件仅 1 处（`run_local`），命令前缀白名单仅 5 条本地命令；无 `urllib/requests/socket/http.client/ftplib`，无 `getenv/environ`，无 `Popen/os.system`，不推送、不读凭证。

## 4. 效率收益与诚实边界

- **确定性**：计划阶段在内存中预测同步后每个文件的 SHA，写入前后逐字节复核；任何现场漂移立即中止，不再靠人眼比对。
- **减试错**：把「先全量 pytest 撞红 → 排查 → 手工同步 → 重建 → 再全量」的循环压成 `probe → plan → sync → 全量 pytest → accept` 的线性流水线；`build→run→build→verify` 顺序内建，消除 manifest 中间态失配。
- **减人为误差**：`count-pytest` 精确统计 `-qq` 进度行，从工具层面消除「collected 误写 passed」。
- **诚实边界**：本轮不宣称「自进化能力等级提升」或「无人值守闭环达成」——执行器只是能力层机械动作加速器，仍由用户逐轮授权并保有终局裁定权；不编译门禁、不进 verdict、不 consumed、不自封 L3/L5；`evidence_scope=internal_self_evolution_cycle_efficiency_engineering_not_capability_evidence`。

## 5. 真跑实证与验收

以本轮新审计目录 `audit_self_evolution_cycle_20261225` 为真跑标的，执行器一次驱动完整闭环：

| 步骤 | 结果 |
|---|---|
| `probe` | 冻结五件套全绿；`audit_all=[148,34,31,30]`、`gap_schema=(12,12,0)`、`decision_digest=(41,43)`；quick 0.407 s / manifest verify 0.385 s |
| `plan` | 只读生成 `sync_plan_example.json`（SHA8 `27519b71`）：精确 147→148、预测 E1 L3 SHA `7b055c77…`、父 RDB-11 `09bf2120` / E1-12 `15447bc7`、5 条拒绝规则；`--dry-run` 返回 `DRY_RUN_NO_WRITE` |
| `sync` | 生成 **RDB-12** `f0032d53`（承 `09bf2120`）+ **E1 rebaseline13** `dc2fd2c5`（承 `15447bc7`），2 文件 2 处精确同步，历史 `result_rebaseline_15447bc7.json` / `case_labels_rebaseline_15447bc7.json` 备份留痕；E1 八项检查全 True（`frozen_16_ok` / `paired_208` / `l0_ok` / `counterexample_5_of_5` / `three_values` / `six_fields` / `prereg_sha8_match` / `verify_35_of_35`），`VERIFY 35/35 PASS`、`decision_branch=case_pass`；回执 `sync_receipt.json` SHA8 `3ff1d032` |
| 守卫测试 | `tests/test_evolution_cycle_20261225.py` **11/11 PASS**：含 31/31 锚点、四份旁车、AST 无网络/无 spawn/无凭证、命令前缀白名单、`count-pytest` 精确统计（12875 passed / 2 skipped / 0 failed，collected 12877）、4 类放宽容差负向自咬、断点续跑完整性与负向自咬、三值六字段守恒 |
| 全量验收 | 全量 pytest **EXIT 0**（7m44s，**12886 passed, 2 skipped, 0 failed**，collected=12888）；`tools/evolution_cycle.py accept --pytest-log ...` 返回 `ALL_OK=True`（冻结五件套、QUICK GREEN、manifest verify、27/27 旁车、不变项全等）；manifest `f88fb6f318e4` / 5438 文件全等 |
| 断点续跑 | 真跑中途命中 2 处工具侧口径错误后，未回改任何历史行、未推倒重来，由执行器补上「确定性断点续跑」守卫：逐字节复核已写断言、prereg、旁车与备份后从 E1 步骤续跑，返回 `SYNC_AND_E1_PASS` / `resumed_from_partial_sync=True` |

**判据自咬记录（改工具、不放水）**：① 本地命令白名单前缀比较误用 `list/tuple` 混比及 E1 命令 3 元素前缀口径，修正为统一 tuple 白名单；② E1 验收器把 `frozen_files.checked` 误写为 11（实际 `check_frozen_files` 校验 L1 5 项 + L2/L3 11 文件 = **16**），按 E1 源码定义修正为 16 并新增 `paired_208` 与 `mismatches` 空校验（更严而非放宽）；③ 同步中途失败暴露原子性缺口，补上确定性断点续跑而非跳过守卫。

## 6. 裁定权

终局裁定权始终在用户。本轮按 `OPERATING_AUTHORITY.md` §2 能力层概括授权执行，不动 §3 五项不放开清单；按『先攒批再推』本轮不推送。
