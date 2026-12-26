# §4S817 真实样本复跑：False 样本补齐与采纳的真实检验

> 用户指令（2026-12-27 07:37 GMT+8）：「拿真实样本跑一遍采纳，看 False 样本能不能补上」
> 分析前锁：`audit_self_evolution_refactor_20261227/prereg_v3.json`（不回改 v1/v2）
> 证据：`audit_self_evolution_refactor_20261227/real_sample_run_result.json`

## 一、直接回答

**能补上，但补上之后，原来的采纳不再成立 —— 真实判据拒绝了新的采纳。**

| 项 | 结果 |
|---|---|
| False 样本能否补上 | **能**：扩样后真实可计分字段 38 个，其中 **25 个是 False**（recurring 13 False / 5 True；hit_zero 12 False / 2 True） |
| 补 False 的必要条件 | ① 样本面扩到**全部真实动作**（SAFARI + CRITERION_IMPROVE，共 19 对输入样本，仅用 CRITERION_IMPROVE 只有 7 对且 False=0）；② 标签语义改为三态：**真实未发生且可判定 → False**（旧语义记 None 不计分，因此 False 被系统性抹掉） |
| 仍补不上的部分 | `no_regression` 仍单侧（4 True / 0 False / 14 未观测）—— 真实台账迄今**没有**真实回归事件，无法构造真实 False；**不以构造样本冒充** |
| 本次采纳结果 | **未采纳**。候选 `r\|proposal_history_nonempty\|h\|always_false\|n\|always_false` 全量更优（+5，全量 30/38 vs 生产规则 25/38）但 **held-out 退化（−4）** → `heldout_not_worse=false` → 按锁定的 v2 判据拒绝 |
| 顺带发现的真问题 | §4S816 那次采纳是在**单侧标签**下达成的；扩样到含 False 的真实样本后，该生产规则真实表现仅 **25/38（65.8%）** —— 单侧标签下的采纳判别力未被真实负样本检验。本轮已把该表现落为基线，后续退化即落 `EVO_ROLLBACK_PROPOSAL`；**不自动回滚**（裁定权在用户） |

## 二、为什么"补上 False"反而推翻了之前的采纳

单侧标签（全部 True）下，`always_true` 类规则天然满分，任何候选都无法超过 baseline；而 baseline_v2 恰好全对 → 表面"无提升空间"。加入真实 False 后：

- 真实标签分布变为 `recurring 5 True / 13 False`、`hit_zero 2 True / 12 False` —— 不平衡但**有负样本**；
- dev 段上"总是 False"能拿满分（过拟合），但 held-out 段立刻暴露（−4），被 `heldout_not_worse` 条款挡下；
- 这正是 v2 判据中"held-out 零退化"条款的价值：**判据在真实负样本下正确地拒绝了虚高采纳**。

## 三、执行事实（真实台账）

- 真实跑一遍（夜间窗口外，MANUAL 演练、不占配额，已如实标注）：`EVO_JUDGEMENT`（adopted=false，criteria 全量落账，improvement_delta=+5）、`EVO_VENDOR_CALL`（DS `deepseek-flash`）、`EVO_EXPERIENCE`。
- 配对来源升级为 `action_level_all_actions`（19 对，SAFARI 13 + CRITERION_IMPROVE 6）。
- 六字段守恒、治理不变量 `all_ok=true`、姿态 `all_ok=true`、冻结五件套与判定三值 `GAP_INCONCLUSIVE/l3=false/absolute=false` 零漂移。
- 标签语义修正只作用于动作级配对（§4S816 的按夜配对语义与 M1 判据未动，已锁证据链不受影响）。

## 四、诚实边界

1. False 样本来自真实历史事件窗口（SAFARI 之后的窗口真实地没有新提案），**非构造、非回填、未改写历史行**。
2. `no_regression` 的真实 False 仍缺（台账无回归事件）；待真实回归出现后自然补齐，不造样本。
3. 本轮未采纳是**判据正确工作**的证据；强行采纳才是失败。生产规则是否回滚属用户裁定。
4. 本轮是机制与判据的第一次真实负样本检验，不是能力增益的统计证明；终裁权在用户。
