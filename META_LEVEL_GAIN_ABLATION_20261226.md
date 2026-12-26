# `meta_level_gain` 真证明消融结论（§4S814）

用户要求：「把 meta_level_gain 的消融也跑一遍，看能不能真证明」。

**结论：`M1_NOT_PROVEN` —— 不能真证明。** 在当前真实运行态下，M1（改进者本身被改进）的严格判据 P1–P5 全部未满足；当前 `M1=PASS` 是单一布尔自封，不构成真 RSI 证据。

分析前锁：`audit_meta_level_gain_ablation_20261226/prereg.json`（`captured_at_utc=2026-12-26T15:41:05Z`，25 锚点逐字节唯一命中 `28d054b0`，`verify_audit all_ok=true`）；探针 `audit_meta_level_gain_ablation_20261226/runner.py` 在锁后才创建；证据 `audit_meta_level_gain_ablation_20261226/ablation_result.json`（前锁 `probed_artifacts` 预期 `result.json`，实际对齐 §4S813 先例命名，避免顶层 `result.json` 触发内核决策聚类扫描器的非证据性不变项漂移；前锁不回改，证据内容与判据零变化）；守卫 `tests/test_meta_level_gain_ablation_20261226.py` 9/9。

## 一、锁死的严格判据（零容差，事后不可调）

真证明 M1 必须同时满足：**P1 同起点**（初始改进者/策略谱系 SHA-256 相同）、**P2 匹配预算**（相同夜数/动作预算/样本预算）、**P3 唯一变量**（仅改进者机制版本不同）、**P4 改进者能力差分**（测改进者产出更好策略的能力，held-out 正确数 > 0，不是输出侧 clean 布尔）、**P5 真实长程反馈**（真实跨夜环境互动，非合成 case bank、非自报 clean）。

## 二、三个探针的真实结果

| 探针 | 唯一变量 / 口径 | 结果 | 证据层级 |
|---|---|---|---|
| A 布尔翻转 | `meta_level_gain` 1→0，其余字段逐字节相同 | `PASS → SELF_TRAINING_ONLY`，`all_ok` 同步翻转，`ablation_verdict=degrades` | **反证自封**：证明当前 M1 仅由 `int(clean)` 单布尔驱动，与改进者能力无关 |
| B 真实台账审计 | 只读全量心跳 19 行 + 治理 235 行，按 P1–P5 逐条核验 | P1–P5 **全 false**；真实 `RSI_META_CONTRACT` 事件 **0** 条、真实 HL 事件 **0** 条、心跳含 `heuristic_infra` **0** 行 | **一手运行态事实**：§4S813 接线代码已入仓，但真实夜班尚未跑到该分支（台账末次 `CRITERION_IMPROVE` 为 2026-12-28 夜，接线在 12-26 晚完成，属时间顺序与运行态缺口，非判据放水） |
| C 改进者对照 | 同起点 `permissive`、同 4 候选、同 dev 13 / held-out 9 预算；v1=`no_blind_select+no_handoff_gate` vs v2=`full` | P1/P2/P3 真，P4 held-out 差分 **+6**（`degrades`），P5 假 | **STRUCTURAL_DISCRIMINATION_ONLY**：同源构造冻结反例库，非真实跨夜环境互动，不得据此宣称真 RSI |

合成结论严格按前锁规则：`M1_PROVEN` 需 B 满足 P1∧P2∧P3∧P4∧P5 且 C 满足 P3∧P4；B 全部缺失 ⇒ **`M1_NOT_PROVEN`**。

## 三、为什么这次不能证明（关键诚实点）

1. **判据自封**：`tools/heartbeat_evolution.py` 中 `"meta_level_gain": int(clean)` 把四层评测 clean 布尔直接当作「改进者本身变强」；`rsi_meta_contract` 的 `same_start`/`matched_budget` 也硬编码为 True。探针 A 移除单个布尔即翻判据，说明这是自我声明而非配对实证。
2. **真实运行态零证据**：真实治理台账中 `RSI_META_CONTRACT` 与 HL 五类事件均为 0 条。§4S813 的 5 条 HL 事件只产生于隔离台账的 MANUAL 强制回放，不能冒充真实跨夜观测。
3. **构造样本的天花板**：探针 C 证明改进者机制有判别力（+6），但 dev/held-out 为同源构造冻结反例库，缺 P5 真实环境长程反馈。文章 B 明确「事实 > 经验」「Self-Training ≠ RSI」，本仓红线「自洽≠有效」，因此判别力不能升级为能力证明。

## 四、最小补证路径（需用户裁定，未自动接线）

1. 让真实心跳夜班触发 `criterion_improve_once` 的 HL 分支并落 `RSI_META_CONTRACT` 事件，先在真实台账观测到非 0 的 HL 事件流。
2. 在真实心跳事件中记录可核验的配对字段：`initial_policy_sha256`、`improver_v1_sha256` / `improver_v2_sha256`、`budget_json`、`night_key`、`improver_heldout_delta`、`feedback_origin`，使 P1/P2/P3/P4/P5 可由只读台账逐条独立核验。
3. 经用户裁定后，把 `meta_level_gain` 由 `int(clean)` 改为由真实成对 `improver_heldout_delta > 0` 驱动；未裁定前维持现状并如实标 `structured_mechanism_ready, real_meta_gain_unverified`。
4. 维持 M2 独立底线哈希不可自改、M3 仅接受真实长程反馈，绝不改冻结五件套与判定三值六字段。

## 五、边界

冻结五件套零漂移，判定三值 `GAP_INCONCLUSIVE/l3=false/absolute=false` 与六字段零漂移；`kernel.py` 一字未改，内核不联网不 spawn；探针只读真实台账、不写任何生产台账；不编译门禁、不注册 `_LAZY`、不进 verdict、不 consumed、不自封 L3/L5。终裁权在用户。
