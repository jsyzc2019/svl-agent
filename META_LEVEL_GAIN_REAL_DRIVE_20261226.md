# §4S815 `meta_level_gain` 真实驱动改造报告

> 授权原文：「按①②③④把 meta_level_gain 改成真实驱动」（2026-12-26 23:55 GMT+8）
> ①②③④ 来源：`META_LEVEL_GAIN_ABLATION_20261226.md`「四、最小补证路径」
> 分析前锁：`audit_meta_level_gain_real_drive_20261227/prereg.json`（24 锚点逐字节唯一命中，`verify_audit all_ok=true`）
> 一手基线：`audit_meta_level_gain_real_drive_20261227/first_hand_baseline.json`（SHA-256 `403943f379e9…`）

## 一、结论摘要

**自封布尔已消除，`meta_level_gain` 现由真实跨夜台账中同起点、匹配预算、唯一变量、held-out 能力差分与真实长程反馈的五判据机械派生。** 真实心跳夜班首次落账 7 条 HL 事件（含 1 条 `RSI_META_CONTRACT`），心跳记录含全部 11 项可独立核验的配对字段；按只读台账回放，`improver_heldout_delta = +1` 时 P1–P5 全真，M1=`PASS`、M2=`PASS_COEVOLUTION_BOUNDED`、M3=`PASS`。

关键诚实点：**第一次真实跑时 `improver_heldout_delta = 0`，M1 如实为 `INSUFFICIENT_META_EVIDENCE`、M3 为 `INSUFFICIENT_REAL_FEEDBACK`**；第二次真实跑时，第一次落账的真实跨夜反馈进入历史快照，improver v2 的判读能力差分由真实数据变为 +1，M1 才由真实证据驱动翻为 `PASS`。这正说明判据不再由输出侧 `clean` 布尔自封，而随真实长程反馈变化。

**边界**：当前 held-out 仅 1 对、2 个有效判分字段，统计效力弱；本轮不编译门禁、不进 verdict、不 consumed、不自封 L3/L5；冻结五件套、判定三值 `GAP_INCONCLUSIVE / l3=false / absolute=false` 与治理六字段零漂移；终局裁定权始终在用户。

## 二、①②③④ 逐项落地

| 项 | 要求 | 落地实现 | 实证 |
|---|---|---|---|
| ① | 真实心跳夜班触发 `criterion_improve_once` HL 分支并落非 0 `RSI_META_CONTRACT` 事件 | `run_beat_evolution` → `criterion_improve_once` → `H.run_cycle`，真实夜班两次执行并 append-only 落账 | 真实 HL 事件 0 → **7**，`RSI_META_CONTRACT` 0 → **2**，含 `heuristic_infra` 的心跳记录 0 → **2** |
| ② | 心跳事件记录可核验配对字段，使 P1–P5 可由只读台账逐条核验 | 心跳记录顶层与 `RSI_META_CONTRACT` 事件同步落 11 字段：`initial_policy_sha256`、`improver_v1_sha256`、`improver_v2_sha256`、`budget_json`、`night_key`、`improver_heldout_delta`、`feedback_origin`、`meta_same_start`、`meta_matched_budget`、`meta_level_gain`、`real_pair_control`（含 `control_digest` 与逐对明细） | `tests/test_meta_level_gain_real_drive_20261227.py::test_04` 从真实台账独立复核全部字段与内容寻址哈希 |
| ③ | 把 `meta_level_gain` 由 `int(clean)` 改为由真实成对 `improver_heldout_delta > 0` 驱动 | 新增 `tools/meta_improver_pair.py`；`rsi_meta_contract` 完全忽略调用方裸 `meta_level_gain` 布尔，只从通过 `verify_real_pair_control` 的证据派生 `meta_level_gain_derived`；心跳 `criterion_improve_once` 用 `real_pair["meta_level_gain"]` 替换 `int(clean)` | 裸 `meta_level_gain=1` 无配对证据 → `SELF_TRAINING_ONLY` / `INSUFFICIENT_META_EVIDENCE`；篡改 `control_digest`、`v2_sha`、`delta` 或 `synthetic_case_bank_used` 均被证据门拒绝 |
| ④ | 维持 M2 底线哈希不可自改、M3 仅接受真实长程反馈 | M2 维持 `bottom_line_sha256 == H.bottom_line_digest()`；M3 同时要求 `feedback_origin ∈ REAL_FEEDBACK_ORIGINS` 且 `real_pair_control_verified`；`real_pair_control` 强制 `synthetic_case_bank_used=False`、`self_reported_clean_used=False` | `BOTTOM_LINE_TAMPER` 与 `INSUFFICIENT_REAL_FEEDBACK` 负向测试通过；`heuristic_infra_posture` 真实驱动核验 `all_ok=true` |

## 三、真实配对实验设计（分析前锁死）

- **数据源（只读）**：`life_kernel/data/heartbeat_evolution_log.jsonl` 与 `life_kernel/data/evolution_governance_log.jsonl`。
- **严格时间因果**：`S_N` 仅含截至第 N 夜的真实 `PROPOSAL` / `PAIRWISE_CHECK` / `PAIRWISE_SNAPSHOT` 与当夜 `CRITERION_IMPROVE` 现场；标签 `Y_{N+1}` 仅来自第 N+1 夜真实落账，无未来信息泄漏；无 `ts` 的治理事件不臆测归属。
- **配对与切分**：相邻夜配对按输入夜升序；`dev = 前 floor(M/2) 对`，`held-out = 剩余对`，标签夜不重叠。
- **改进者 v1（legacy）**：恒定预测 `(False, False, True)`，等价当前固定 `predictions` 字典与 `int(clean)` 布尔；SHA-256 `094bbe42b61a3288…`。
- **改进者 v2（真实反馈驱动）**：三条确定性规则（同一提案 kind 历史出现 ≥2 次 → 预测复发；最近一条 `sim.prediction_hit_rate == 0.0` → 预测仍落空；最近 `PAIRWISE_CHECK.status == NO_REGRESSION` 且当夜零回归 → 预测无回归）；SHA-256 `d1478b9bc0bdd980…`。
- **唯一变量**：仅改进者规则函数不同；`initial_policy_sha256 = 67977252d4021f92…`（两版共享 `strict_hl`）、`budget_json`、输入快照、held-out 标签逐字节相同。
- **判分口径**：对 `Y_{N+1}` 中非 `None` 的字段计正确数；`improver_heldout_delta = v2_correct - v1_correct`，零容差，须 `> 0`。

## 四、P1–P5 逐条核验与 held-out 明细

| 判据 | 口径 | 实测 |
|---|---|---|
| P1 同起点 | 两版共享 `initial_policy_sha256` 与同一输入快照字节 | `67977252d4021f92…` 相同，`input_snapshot_sha256` 相同 → **true** |
| P2 匹配预算 | 同夜数/动作预算/判分字段/确定性 | `budget_json` 逐字节相同 → **true** |
| P3 唯一变量 | 仅 v1/v2 规则不同 | `094bbe42…` vs `d1478b9b…`，其余输入相同 → **true** |
| P4 改进者能力差分 | held-out 正确数严格 `> 0` | v1=1、v2=2，delta **+1** → **true** |
| P5 真实长程反馈 | 真实跨夜台账、非合成/自报 | 两对均来自真实落账，`control_digest = 6f366810604d0329…` → **true** |

Held-out 配对 `2026-12-28 → 2026-12-29`（2 个有效判分字段）：

| 判分字段 | v1 | v2 | 真实标签 | 判定 |
|---|---|---|---|---|
| `recurring_proposal_will_repeat` | False | True | True（2 条 `NO_CONTRACT_CANDIDATES` 属历史 kind） | v2 对 |
| `no_regression` | True | True | True（`PAIRWISE_CHECK=NO_REGRESSION`） | 均对 |
| `prediction_hit_rate_will_be_zero` | False | True | `None`（未观测，不计分） | — |

Dev 配对 `2026-12-27 → 2026-12-28`（不进最终差分）：v1=0/2、v2=2/2。

## 五、锚点分级退役（不回改已锁 prereg）

- 本轮 `audit_meta_level_gain_real_drive_20261227/anchor_scope.json`：RD-02/03/04/05（自封布尔旧行）移入 `defect_evidence_locked_ids`，20 个当前源码锚点逐字节唯一命中。
- 上轮 `audit_meta_level_gain_ablation_20261226/anchor_scope.json`：MLG-05/06/13（被本轮合法演进替代的自封行）移入 `defect_evidence_locked_ids`；已锁 `prereg.json`（`1c3313f7…`）与 `anchors.json`（`28d054b0…`）一字未回改，§4S814 `M1_NOT_PROVEN` 历史证据字节不变。
- 两目录 `verify_audit` 均 `all_ok=true`。

## 六、工程与治理配套

- 精确同步 RDB-26 / E1 rebaseline27（`audit_all_exact` 161→162，其余三项不变，`decision_digest` 保持 41/43）；派生快照与 `RELEASE_MANIFEST.json` 收敛。
- 守卫测试：`tests/test_meta_level_gain_real_drive_20261227.py`（11 例）+ 既有近邻测试全绿。
- 诚实边界与复现：`audit_meta_level_gain_real_drive_20261227/real_drive_result.json`（带 `.sha256` 旁车）；只读复现命令 `python3.11 tools/meta_improver_pair.py`。
