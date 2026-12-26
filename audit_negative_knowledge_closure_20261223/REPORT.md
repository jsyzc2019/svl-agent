# NK-2 负知识闭环报告（2026-12-23）

> 授权：「全部推进」（2026-12-23 20:11 GMT+8），落实 `ZHIHU_HITL_RSI_DEEP_READ_20261223.md` 建议 1 的三项后续。
> 分析前锁定：`prereg.json` SHA8 **`01bfb6e5`** + `.sha256` 旁车；配套 rebaseline `prereg_rebaseline.json` SHA8 **`e901ece7`**（承 `01bfb6e5`，不回改历史）。
> 一手锚点：`audit_zhihu_hitl_rsi_20261223/sources/anchors.md` SHA8 `9cc5a56c`。
> 定位：`evidence_scope=deterministic_mechanism_ablation_not_capability_evidence`；不进 verdict、不 consumed、不自封 L3/L5、不编译门禁、不注册 `_LAZY`、不接入发版链、内核不联网。

## 1. 三项工作流实测

| 工作流 | 改动 | 验收 |
|---|---|---|
| **WS1 E1 拒绝台账写入端补负知识字段** | `audit_e1_dual_gate_shadow_20261223/verify_e1_shadow.py` 新增 `derive_negative_knowledge_fields` 与 `build_rejection_entry`（唯一构造入口）；新写入行含 11 字段 + `field_provenance` + `schema_validation`；`retry_condition` / `discriminating_counterexample` 由真实 `baseline_failures` 机械派生并标注 `derived_deterministically_from:...`，源缺字段仍字面标 `not_recorded_in_source` | 用真实首跑 `case_reject` 结果（`fc415c7f`）在隔离副本调用同一函数，schema 校验 PASS、幂等去重 1 行、生产 `rejection_ledger.jsonl` SHA 仍为 `02d29b5c`（历史行零回改）；现场样本 `post_writer_sample.jsonl` |
| **WS2 生产治理规则四字段模板** | `AGENTS.md` / `OPERATING_AUTHORITY.md` / `PUSH_POLICY.md` 末尾各追加 `## RULE:` 元数据块（触发条件 / 适用范围 / 反例与区分案例 / 状态 `active` + `must:<target>`）；三份文件原文前缀字节逐字不变，只复述既有红线/授权/推送纪律，不新增放行条件 | 四字段覆盖 **0/3 → 3/3**；`parse_rule_template` 3 块零错误；`detect_rule_conflicts` 0 冲突；原文前缀 SHA256 全等 |
| **WS3 维度级 2×2 消融** | D1=统一负知识字段完整性（含重试条件与区分反例），D2=生产规则四字段覆盖与冲突检查；同一真实触发事件 `E1 双闸门 paired 评估：case_reject`、同一确定性提议器，对 `pre_writer`（旧迁移台账两字段缺失）与 `post_writer`（WS1 新写入记录）两阶段各跑 4 cell | 8/8 cell 机械导出；负向注入 8/8 按预期；closure verify **18/18 PASS**，`case_pass` |

## 2. 消融核心结论（诚实、非能力声称）

| 阶段 | D1=0,D2=0 | D1=0,D2=1 | D1=1,D2=0 | D1=1,D2=1 | 重复提议坏规则 |
|---|---|---|---|---|---|
| `pre_writer`（旧台账，`not_recorded_in_source`） | 重提 | 重提 | 重提 | 重提 | **4/4** |
| `post_writer`（WS1 新写入端） | 重提 | 重提 | 拦截 | 拦截 | **2/4** |

- **D1（负知识字段完整性）是阻止重复提议的必要维度**：旧台账即便有统一 schema，因 `retry_condition` / `discriminating_counterexample` 源中缺失，仍无法安全拦截；补全写入端后才在 D1=1 的两个 cell 生效。
- **D2（规则四字段模板）单独不能替代 D1**：它的作用是规则完整性守门（覆盖 0/3→3/3、冲突 0），与 D1 互补而非互替。
- 提议器是纯确定性字段完备性检查，不调用模型、不联网、不生成新事实；**这只证明机制因果链，不构成模型行为能力证据**。

## 3. 诚实失败尝试与历史 prereg 状态（不回改）

| 项 | 现场事实 | 处理 |
|---|---|---|
| §4S788 `negative_knowledge.py` 历史 verify | `10/13 PASS`，3 项失败（`frozen_inputs_all_ok` / `result_frozen_matches_live` / `governance_docs_read_only`） | 因本轮用户裁定改写三份生产治理文档，原 prereg `2c9bc917` 锁定的「生产文档零改动」前提按设计失效，**非回归、非放水**；原 prereg/result/ledger 原位保留不回改，由 `01bfb6e5` / `e901ece7` 接续 |
| E1 rebaseline3 `d29cff06` | 首次运行冻结文件失配（`tests/test_evidence_chain.py` 期望 `dbf49b38` ≠ 实际 `5cbcdf36`） | 该 prereg 在断言同步**之前**锁定，按「不回改历史 prereg」另立 rebaseline4 `db0a5f95`；`d29cff06` 与旁车原位保留作失败留痕 |
| E1 rebaseline4 首次运行 | `case_L0_fail`（manifest 在新增 prereg 后、E1 运行前未重建） | 备份 `result_rebaseline_failed_attempt_l0.json`，修正 manifest 时序后重跑为 `case_pass` |
| NK-2 首跑 `01bfb6e5` | 配套 B11/RDB-3 同步两测试断言后，冻结输入 2 项失配 | 备份 `result_01bfb6e5.json` / `post_writer_sample_01bfb6e5.jsonl`，另立 `prereg_rebaseline.json` SHA8 `e901ece7` 锁定同步后 SHA |

## 4. 配套基线维护（反放水规则）

- **目录计数 138→139**：`tests/test_evidence_chain.py` 与 `tests/test_h01_path_containment_20261204.py` 补注释、精确相等不放宽；E1 rebaseline4 prereg `db0a5f95`（承 `0abbeb41`），E1 paired 208/208、反例 5/5、verify **35/35 PASS**。
- **RDB-3 真实数据基线**：`prereg_real_data_baseline_maintenance3_20261223.json` SHA8 `9eb28744`（承 `4bff5429`），6 文件 7 处精确同步 `39→40 / 37→38 / 8→9` 与 9 目录精确集合；`misread_count=0`、`misread_rate=0.0` 未变；18 个定向用例全过。

## 5. 边界与后续

- 生产治理文档只追加元数据块、未放宽任何红线；冻结五件套字节全等，三值 `GAP_INCONCLUSIVE/false/false` 与六字段守恒。
- E1-4（达标制品纳入 manifest 版本化）、负知识库常驻化与线上接入仍未授权；按『先攒批再推』，B45 后本地增量 §4S773–§4S790 继续攒批未推送。

## 6. 交付前验收

- **全量 pytest**：`12795 passed, 2 skipped, 13 subtests passed`，EXIT 0（7m03s）
- **独立 verify**：NK-2 closure `18/18 PASS`（`e901ece7`）、E1 `35/35 PASS`（`db0a5f95`）；四份 prereg 旁车 `sha256sum -c` 全 OK
- **守卫**：`status.py --quick` QUICK GREEN、冻结五件套零漂移、三值 `GAP_INCONCLUSIVE/false/false` 与六字段守恒；manifest 5211 文件全等（运行期 DOCSTATS 刷新后最终重建，digest 以现场 `status.py --quick` 为准）
