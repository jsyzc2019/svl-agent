# SkillMaster 一手精研与借鉴（2026-12-06）

> 用户请求："请精研并借鉴 arXiv:2605.08693 + GitHub sduyangmin/Skill-Master"
> 本仓纪律：一手取证 → 严格去重 → prereg 先锁后改 → 只读探针 → 反向注入测试 → 四文档定稿 → 全量 pytest → 账本 append。**未推送，留用户裁定。**

---

## 一、一手取证

| 来源 | 类型 | 取证状态 |
|---|---|---|
| [arXiv:2605.08693](https://arxiv.org/abs/2605.08693) | abs 页 | ✅ WebFetch 成功 |
| `https://arxiv.org/html/2605.08693v3` | 全文 HTML | ✅ WebFetch 成功；Appendix O Table 8 后 `[content truncated]`，前序逐字锚点充分 |
| [sduyangmin/Skill-Master](https://github.com/sduyangmin/Skill-Master) | README 全文 | ✅ WebFetch 成功 |

**论文**：*SkillMaster: Toward Autonomous Skill Mastery in LLM Agents*，Min Yang、Jinghua Piao、Xu Xia、Xiaochong Lan、Jiaju Chen、Yongshun Gong、Yong Li；v1 2026-05-09，v3 2026-09-30；cs.AI。
**仓库**：`sduyangmin/Skill-Master`，基于 veRL / verl-agent，依赖 ALFWorld / WebShop / Search-R1 三套环境，发布两份 SFT Parquet 数据集。

**与已有材料划界**：本仓 §4S448「十文献深读」已把本文列为 [9] 并判「训练期 RL（DualAdv-GRPO）范畴外不代码化」；`audit_skillmaster/` 是 §4S507 明确记载的**独立外部审计档案**（verdict PASS，claim-vs-code 接线审计，记录 α 论文 0.3 vs 代码 0.2 minor drift），与本轮主线「借结构纪律落只读探针」是两条线，**不混入、不复用其结论**。

---

## 二、论文逐字锚点（一手，非二手转述）

### 2.1 问题重定义：从「调用技能」到「掌握技能」

> "Skills ... remain external resources to be invoked, rather than capabilities that agents can develop, adapt, and internalize through experience."

> "The central idea is to turn skill management from an externally managed maintenance process into an optimization problem within the agent's own policy, where skill changes are generated through tool calls and credited by counterfactual downstream utility."

对照表（论文 Figure 1 语义）：

| 维度 | 既有 skill-invocation / skill-conditioned | SkillMaster autonomous mastery |
|---|---|---|
| 技能管理者 | 外部 teacher / 手工规则 / 辅助模块 | agent 自身 policy |
| agent 角色 | 检索并应用 | 检索、应用、审阅、创建、修订、保留 |
| 技能编辑是否可学习 | 通常否 | 是，纳入 RL 目标 |
| 反馈信号 | 任务成功/失败 | 任务奖励 + 反事实技能效用 |
| 质量评估 | 间接、粗粒度 | probe 任务前后对比直接衡量 |

### 2.2 两阶段 episode 与三工具调用

> "Every episode proceeds in two stages": Acting Phase（检索技能注入 observation，产生轨迹 τ）+ Skill-Mastery Phase（episode 结束后构造 skill-review prompt）。

review prompt 含 task、outcome、retrieved skills、action-observation trajectory、final environment feedback、inferred skill category。agent 须输出**恰好一个**工具调用：

- `propose_skill` — 新增技能
- `update_skill` — 修订已有技能
- `keep_skill` — 不改技能库

三工具以 OpenAI-compatible function-calling schema 注册（Appendix E，Figures 7/8/9）。

### 2.3 反事实技能效用奖励（本轮重点借鉴锚点 1）

失败 probe 记 0，步数效率 success-gated：

```
score(p, B) = 1[success] + (M - steps)/M · 1[success]

δ_i = score(p_i, B') - score(p_i, B)
δ̄  = (1/K) Σ δ_i
w   = Σ 1[δ_i > 0]        ℓ = Σ 1[δ_i < 0]
R_utility = δ̄ + α · (w - ℓ)/K
```

> "The directional consistency term α·(w−ℓ)/K reduces sensitivity to single-probe outliers, favoring skill edits whose effects are supported by multiple probes."

提交纪律（本轮锚点 2）：

> "A modification is committed to the persistent skill bank only when its utility reward satisfies R_utility > 0; otherwise, the modification is discarded."

> "During evaluation, no utility feedback is available, and all valid skill-management tool calls are directly executed and persisted."

两阶段目标不同：acting 优化即时环境反馈，skill-mastery 优化技能库长期质量。

### 2.4 DualAdv-GRPO（**范畴外，仅记录**）

vanilla GRPO 隐含同一 group 内 reward 同尺度同语义，此处失效：acting 收二值 `r_env`，skill-mastery 收连续 `R_skill`。分别归一化：

```
A_act^(j)   = (r_env^(j)   - μ_act)   / (σ_act   + ε)
A_skill^(j) = (R_skill^(j) - μ_skill) / (σ_skill + ε)

A_DualAdv^(j)(l) = A_act^(j)              if l ∈ S_act^(j)
                   γ · A_skill^(j)        if l ∈ S_skill^(j)
```

再进统一 PPO-clipped loss + β·KL。**按 §4S448 判定，本仓无 RL 训练栈，不代码化此锚点。**

### 2.5 probe 选择、隔离与局限（本轮锚点 7）

- ALFWorld 用 task family，WebShop 用 product category；K=4 same-family probes，α=0.3。
- 确定性 seed 来自 task id；probe rollout 用 seed offset 50,000 防泄漏；probe 候选**只来自 training split**，validation/test 永不参与。
- SearchQA 无预定义分组，用 Qwen3-Embedding-0.6B 离线建语义 probe index。
- 消融：

> "Random probes consistently underperform same-family probes, showing that task-related probe selection is important for informative skill-quality feedback."

- 论文自承局限：

> "the current method relies on predefined task groupings for probe selection"

> "In more open-ended environments without natural task groupings, an adaptive similarity metric ... would be required."

### 2.6 行为演化与案例

- `propose`+`update` 初期占 18.76%，后期 modification 降到 **2.34%**，`keep_skill` 升到 **97.66%**。
- skill bank 从 **58 → 118**（只新增修订，无 delete；skill deletion 列为 future work）。
- Case 2：`Open Then Heat`（放进微波炉再加热）→ 发现问题后 `update_skill` 为 `Heat While Holding Target`（握持目标时加热）；Case 3 同一 probe 任务 **8 步 → 2 步**，消除 6 步冗余。

### 2.7 自报数字（一律折扣，不采信为普遍规律）

ALFWorld 89.9%→**98.7%**（+8.8pp）、WebShop 72.7%→**82.0%**（+9.3pp）、score 85.2→95.0、SearchQA overall **48.0%**、utility reward 开销 12.13→16.00 min/step（+31.9%）、峰值显存 61.29→70.49 GiB、58→118 skills、keep 97.66%。均按 **KB-RSI07 / KB-META01** 折扣：只作论文背景，不映射本仓任何判定；`audit_skillmaster/` 亦指出主要基线数字引自他人工作非独立重跑、复现资源未公开、冷启动 SFT 仍用 Claude teacher。

---

## 三、严格去重（Explore very thorough，10 锚点）

| # | 锚点 | 判定 | 证据 |
|---|---|---|---|
| 1 | 反事实效用 / 方向一致性 | 部分重叠 | `skill_admission_calibration:check_skill_admission_calibration`（配对反事实）、`context_self_edit_integrity:efficiency_reward_success_gated`；但 `R_utility` / `(w-ℓ)/K` / 离群抑制 grep=0 |
| 2 | 训练期 commit vs 评估期 persist 阶段漂移 | **真空缺** | 门禁阶段对称性 grep 零命中；仅 `evaluator_independence_honesty:frozen_holdout_canary`、`eval_objective_isolation` 阶段隔离 |
| 3 | 异质 reward 分流归一化 | **真空缺** | `r_env/R_skill`/GRPO 零命中；§4S448 判训练期 RL 范畴外，不代码化 |
| 4 | keep 作为合法显式输出 | 已覆盖 | `silence_as_output_gate:check_do_nothing_is_output`（§4S520） |
| 5 | 技能库只增不减 & 收敛 | 已覆盖 | `self_improvement_governance_probe` V2、`skill_lifecycle_honesty:check_skill_lifecycle_honesty`、`append_only_integrity` |
| 6 | probe 来源隔离 & 防泄漏 | 已覆盖 | `self_improvement_governance_probe` V5 heldout_extrapolation、`evaluation_rigor_probe`、`memory_native_evolution_probe`、`transfer_holdout` |
| 7 | probe 相关性 vs 随机 / 分组外生性 | 部分重叠 | `condition_sensitivity_probe:check_cross_family_threshold`（跨族验阈值）；无相关 vs 随机、分组外生性披露 |
| 8 | 轨迹证据驱动知识精炼 | 部分重叠 | `plr_trace_attribution` 是泄漏 PLR 非缺口定位；近邻 `capability_evidence_matrix:check_skill_loop/check_reflection_revision`、`skill_shaping_fidelity:check_pilot_refine` |
| 9 | 外部教师→自身 policy 内化 | 部分重叠 | `skill_context_retention:check_internalization/check_no_skill_at_eval`；缺同一 policy 既 act 又 edit bank |
| 10 | 自报数字折扣 | 已覆盖 | KB-RSI07 / KB-META01、`benchmark_claim_probe`、`rsi_claim_audit_honesty` |

**取三组**：#2（真空缺，治理纪律）+ #1（实质缺口，方向一致性，与已有配对反事实互补）+ #7（实质缺口，probe 相关性与分组外生性）。
#3 虽真空缺但属训练期 RL 范畴外，仅深读记录；#4/#5/#6/#10 已覆盖，#8/#9 有近邻，本轮不重复造轮子。

---

## 四、三只读探针落地

| 文件 | 锚点 | 检查项 | 自检 |
|---|---|---|---|
| `svagent/gate_stage_symmetry_gate.py` | #2 门禁阶段对称性 | `check_commit_threshold_declared`（训练期提交须有显式门槛+证据）、`check_eval_no_bypass`（评估期绕过须显式声明并给等价门）、`check_stage_policy_consistency`（差异须有理由，禁静默漂移） | 16/16 |
| `svagent/counterfactual_utility_consistency.py` | #1 反事实效用方向一致性 | `check_direction_consistency_term`（须有 (w−ℓ)/K，禁仅 δ̄）、`check_outlier_resistance`（单 probe 不得独裁，须多数支持）、`check_strict_positive_commit`（严格 R_utility>0，success-gated） | 16/16 |
| `svagent/probe_relevance_exogeneity_gate.py` | #7 probe 相关性与外生性 | `check_related_not_random`（同族相关，禁随机 probe）、`check_grouping_exogeneity_disclosed`（预定义分组须披露，禁当普适）、`check_family_boundary_justified`（族边界须有依据，禁任意划分/跨族泄漏） | 15/15 |

统一骨架：受控枚举 mode + 真 bool，字面串/整数伪装 → `*.INVALID_INPUT`；中文锚点集中 `_A`；`blocked_at` 短路；六字段固定；flag `*_PROBE_SCORED` 不自封 GREEN；不进懒加载表；不定义 live_regression，用 `live_shots`。
`tests/test_skillmaster_deep_read_20261206.py` 57 项反向注入守卫全绿。

---

## 五、五条可迁移借鉴（本仓纪律视角）

1. **提交门槛阶段对称性**：任何"准入/放行"判据若在训练/评估、开发/生产之间切换，须显式声明差异并给出等价替代门——静默漂移本身就是缺陷，与数字无关。
2. **效用须有方向一致性**：单一平均提升可被离群样本绑架；判据应同时看"平均幅度"与"多数样本是否同向"，本仓已有配对反事实骨架可叠加此维度。
3. **效率收益须 success-gated**：失败样本上的步数节省不构成收益；任何"更快"的声明必须建立在"已成功"的前提上。
4. **相关探针优于随机探针，且分组是外生假设**：用同族/同类 probe 才提供信息量；但预定义分组须显式披露局限，不可当普适规律——开放环境无自然分组时须有自适应相似度方案。
5. **能力内化 vs 外部资源**：技能/规则若始终由外部 teacher 管理，agent 只是调用者；把管理变成自身可学习决策，才构成"掌握"而非"使用"（本仓已有 `skill_context_retention:check_internalization` 近邻）。

---

## 六、诚实边界

- 只借结构纪律与判据词汇，**不承诺真有 SkillMaster 训练框架、veRL 训练栈、probe 评估引擎或技能库产品在跑**（存在≠有效性，KB-META01 / KB-RSI07）。
- 训练期 RL（DualAdv-GRPO、probe rollout、veRL+vLLM、冷启动 SFT）按 §4S448 判**范畴外**，不代码化。
- 全部自报数字折扣不采信、不映射判定；`audit_skillmaster/` 外部审计档案与本轮两条线不混用。
- 未改权威口径/门禁/判定/宪法锁/冻结字节；不自封 L3/L5、不宣布生产放行。
- 固定六字段：`verdict_unchanged=True`、`consumed=False`、`is_gate_verdict=False`、`ambient_still_zero=True`、`enters_verdict=False`、`never_self_declare_L5=True`。终局裁定权在用户。
