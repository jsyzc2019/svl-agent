# 精研精鉴借鉴：MemRSI — 递归策略-Harness 协同进化（arXiv:2611.36706v2）

> 用户点名「请精研并借鉴：arxiv.org/abs/2611.36706 + litong-liu.github.io/MemRSI/」（2026-12-12）。
> 北极星 P0 自学习记忆 / 自进化 × P1 方法论护城河。
> 与最近五轮（§4S621 评估者代差、§4S622 假设谱系、§4S623 误进化检测、§4S624 压缩谱系、
> §4S625 一致性缺口）**机制不同构**：本轮是「记忆管理策略与其训练 harness 的协同进化闭环」。

## 一、选题与一手取证

用户点名两源，自主出域只读 GET（arxiv.org + 用户显式授权的项目页），三源 binary_exact 锁字节，
SHA 落 `sources.json`：

| 源 | 角色 | 字节 | SHA256[:8] |
|---|---|---|---|
| S1 | arXiv abs | 45,376 | `90724f92…` |
| S2 | arXiv HTML 全文 | 489,731 | `f7c7fb79…` |
| S3 | 项目主页 | 340,506 | `2e334ea4…` |

逐字锚点在原始字节连续命中；长句跨 `<span>`/LaTeX/软换行不连续者，改取真实连续子串
（如 `and harness advance together only if the gain is positive`、`rejected without training.`），
不硬套、不臆造。

## 二、核心机制（忠实原文，只借形态不映射数值）

1. **问题**：记忆策略在预先设计的 harness 内学习；策略改进后剩余失败模式变化，固定 harness
   按原设计组织交互/反馈/优化，限制进一步提升。
2. **递归 Policy–Harness 协同进化**：manager 从记忆轨迹诊断失败（`Diagnosis from memory traces`）
   → 把诊断转成可执行修订 `r_k ~ π_θ(·|D_k, H_k)`，`H'_k = H_k ⊕ r_k`，提案含目标弱点/
   改动组件/预期效果 → **训练前检查**运行在目标决策、产生有限学习信号，
   `a revision that fails is rejected without training` → **只在增益为正时保留**
   `and harness advance together only if the gain is positive`（ΔV>0 才 `(θ',H')` 前进，
   否则对偶不变）。
3. **Credit 守恒硬约束**：事务动作分段 `Seg_H`，有界执行回放估计各段贡献 Δ_i，
   credit router 把会话级组优势 `A_g` 重分配为段级优势 `Ã_1:n`，守恒 `ΣÃ_i = A_g`；
   `Spans without replay support receive zero credit.`；训练前检查 activation / finite /
   support mask / conservation。
4. **审计轨迹诚实**：proposals/diffs/训练设置/checkpoints/evals 保留，
   `Coding-assisted repairs to trace alignment and to numerical or conservation guards are
   recorded separately.`；验证集是 `development signal` 非独立确认；
   `matched-continuation controls separately assess` 区分修订效果与额外更新；
   诚实承认 `revisions to the memory harness did not help in our searches`。
5. **诚实边界**：8.6/11.3 点、跨 4B/9B/27B、七未见设置均为论文实证，本仓未复现不背书。

## 三、严格去重与 §9h BIA 比对

核心术语 `policy-harness / recursive coupling / credit conservation / credit router /
executable constraint / revision hypothesis / keeps a revision only / numerical or conservation
guards / 协同进化 / harness 修订` 全 **0 命中**（真空）。相关命中项逐维比对：

| 命中项 | 既有探针 | 判定 | 理由 |
|---|---|---|---|
| 递归增益 / 自改进治理 | `recursive_gain_probe`、`self_improvement_governance_probe` | non_isomorphic | 判物理 RSI 增益归因/治理审计，非记忆 manager 的 policy-harness 协同闭环 |
| 策略演化接地 / harness 配置增益 | `policy_evolution_grounding`、`harness_adapter_condition_probe` | non_isomorphic | 判策略可寻址反馈/外部 adapter 配置条件增益，非 manager 自诊断并修订 harness 组件 |
| 迭代精修 / 验证 harness 完整性 | `self_refinement_integrity_probe`、`verification_harness_integrity` | non_isomorphic | 判精修链/程序验证完整性，非记忆 harness 自修订的 credit 守恒 |
| 误进化检测 / 进化成本记账 | `misevolution_detection_gate`、`evolution_cost_accounting_probe` | partially_covered_non_isomorphic | 有进化审计/成本意识，但无 ΔV>0 保留+credit 守恒+guard 修补分记，融优不重造 |
| 记忆原生演化 | `memory_native_evolution_probe` | partially_covered_non_isomorphic | 判记忆演化载体（MemT），非策略与训练 harness 协同进化，融优不重造 |

真增量 = **递归协同进化闭环（诊断→可执行约束→训练前检查→ΔV>0 保留）+ credit 守恒硬约束
+ 审计轨迹诚实（guard 修补分记 + 对照 + 有限有效）**。

## 四、交付物

| 文件 | 说明 |
|---|---|
| `svagent/policy_harness_coevo_gate.py` | PHC 候选探针（三维 + 12 受控枚举 + 真 bool 六字段 + audit 短路 + selfcheck/live + main） |
| `tests/test_policy_harness_coevo_gate_20261212.py` | 守卫测试 62 项（全绿） |
| `audit_memrsi_20261212/` | sources（三 binary_exact 一手源 + 逐字锚点 + BIA）/ prereg（编译前锁 SHA `d0138861…`）/ result（顶层 verdict）/ downloads（三源文件 + fetch_log） |
| `SAFARI_MEMRSI_20261212.md` | 本报告 |

- selfcheck：`PHC_SELFCHECK_GREEN`，35 shots 全绿；live：`PHC_LIVE_GREEN`，3 shots 全绿；探针 SHA `52da330d…`。

## 五、诚实自咬记录

1. 反例码互斥可达：越界/造假 > 跳过/混入 > 缺失，35 shots 一次全绿无返工，优先级有专门断言。
2. 取证锚点：三源逐条预验证，LaTeX/标签不连续长句改真实连续子串，无 relock、无判据变更。
3. §9h 九个相关探针分两类显式 BIA 画像，既不当同构重复造，也不宣称完全真空。
4. 把论文的诚实边界本身内化为判据：验证集标开发信号（禁冒充独立）、承认有限有效（禁普遍宣称）、
   guard 修补单独记录（禁混入正式修订）——这是本研究最有价值的治理形态，与 KB-R07 一脉相承。

## 六、验收与边界

- selfcheck 35 + live 3 全绿；守卫测试 62 项全绿；全量 pytest 与双闸门推送按账本 §4S626。
- **边界**：候选探针代码化≠落盘采用（§9c），不进 verdict/门禁/判据、不翻三值六字段、不自封
  GREEN、不注册 `_LAZY`、不联网、不 spawn；selfcheck 全绿只证守卫在场≠系统真有协同进化治理
  （KB-R07）；论文实证数值未复现不背书；守 P3 防御性审读不产出攻击。**终裁权在用户。**
