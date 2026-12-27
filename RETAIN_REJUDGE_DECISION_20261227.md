# §4S818 用户裁定落地：保留现生产规则 · 积累真实样本 · 到期再判

> 用户裁定原文（2026-12-27 08:08 GMT+8）：「保留积累再判」
> 裁定对象：§4S816 采纳的生产改进者规则（`recurring=proposal_history_nonempty, hit_zero=always_true, no_regression=always_true`）
> 分析前锁：`audit_self_evolution_refactor_20261227/prereg_v4.json`（不回改 v1/v2/v3）
> 证据：`audit_self_evolution_refactor_20261227/retain_decision_result.json`、真实台账 `EVO_RULE_RETAIN_DECISION`

## 一、裁定内容与落法

| 项 | 内容 |
|---|---|
| 裁定 | 保留现生产规则，**不回滚**；继续积累真实样本后再判 |
| 落法 | append-only 落 `EVO_RULE_RETAIN_DECISION`（真实治理台账，1 条），含裁定原文、规则标识、当前真实表现基线、再判条件与触发状态、`auto_rollback=false`、`no_automatic_rollback=true` |
| 对 Agent 的约束 | Agent **不得自动回滚**该规则；回滚只能在用户另行裁定后执行 |
| 判据 | 复判时原样沿用 prereg v2 的 `criteria_v2`（全量真实配对严格正差分 ∧ held-out 与 dev 零退化 ∧ 候选非退化 ∧ 静态验证 ∧ 证据链完整），**不为凑采纳改判据** |

## 二、"到期必再判"的机制（不靠人记着）

复判触发条件（三项须**同时**满足，prereg_v4 锁定）：

| 条件 | 阈值 | 当前实测 | 缺口 |
|---|---|---|---|
| 真实配对数 | ≥ 24 | 19 | 缺 5（每新增一个真实动作 +1 对，约 3 夜） |
| 真实 False 字段数 | ≥ 30 | 25 | 缺 5 |
| 距上次判定的夜数 | ≥ 3 | 0（首条判定无前序夜键） | 缺 3 夜 |

机制行为：
- 每次心跳判定都落 `EVO_JUDGEMENT.rejudge`（是否到期）、`rejudge_reason`（未到期的具体缺项）、`rejudge_check`（条件、实测值、逐项 met 状态）。
- **到期即自动执行一次完整判定**（判据不变），结果落 `EVO_JUDGEMENT(rejudge=true)` 或满足全部判据时落 `EVO_ADOPTED`（证据化）。
- **复判不通过也不自动回滚** —— 回滚仍属用户裁定；生产规则表现以 `production_rule_full_correct/scored` 逐次落账，退化时另落 `EVO_ROLLBACK_PROPOSAL`（提案，非执行）。

## 三、当前真实读数（保留不等于认可）

生产规则在扩样真实配对上的真实表现随样本增长而变（样本是活的）：§4S817 记录 25/38（65.8%，19 对 / 38 字段）→ 本轮新增真实动作后 **27/40（67.5%）**。该读数已逐次落账，供到期复判与退化核验使用；**不因保留裁定而粉饰**。

## 四、诚实边界

1. 保留裁定不等于认可当前表现；25/38、27/40 都是真实读数，未做美化。
2. 复判条件阈值在分析前锁定，事后不得为凑采纳或凑回滚而调整。
3. `no_regression` 的真实 False 仍缺（台账无真实回归事件），不以构造样本冒充。
4. 本轮复跑在夜间窗口外（MANUAL，不占配额，已如实标注）；窗口内 SCHEDULED 通路已于 §4S816 验证，调度守护持续积累真实夜数。
5. 不编译门禁、不进 verdict、不 consumed、不自封 L3/L5；冻结五件套与判定三值 `GAP_INCONCLUSIVE/l3=false/absolute=false` 零漂移；终裁权在用户。
