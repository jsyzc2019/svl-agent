# AutoMaster 深度精读与借鉴（2026-12-06）

> 论文：AutoMaster: Autonomous Post-Training by Making the Same Model a Better Teacher（arXiv:2611.26510，人民大学高瓴人工智能学院，2026-11-20）
> 项目主页：https://aweai-team.github.io/AutoMaster/ ｜ 代码：https://github.com/RUCAIBox/AutoMaster ｜ 模型合集：https://huggingface.co/collections/RUC-AIBOX/automaster
> 用户请求：「请精研并借鉴」。本轮按本仓纪律：一手取证 → 严格去重 → prereg 先锁后改 → 只读探针 → 全量 pytest → 用户裁定。

---

## 一、一手取证与诚实边界

三处一手全文精读（论文 html 全文 §1–§6、项目主页、GitHub README + skills/README.md + docs/method.md）：

| 一手来源 | 用途 | 状态 |
|---|---|---|
| arxiv.org/html/2611.26510 | 方法/公式/消融/案例逐字锚点 | ✅ 全文取得 |
| aweai-team.github.io/AutoMaster | 定位/9 skills/结果/insights | ✅ 全文取得 |
| github.com/RUCAIBox/AutoMaster (README, skills/README, docs/method) | Skill-FT 定义、行为塑形三案例、开源范围 | ✅ 全文取得 |
| huggingface.co/collections/RUC-AIBOX/automaster（含 /api/...） | 模型清单 | ❌ 两次 WebFetch 均 `fetch failed`，记为 unavailable，不猜不凑 |

**诚实边界**：论文与主页全部性能数字（Table 1 的 1.42–8.99pp、Keep-Remove 2.15–4.01pp、Table A4 消融、A6 paired bootstrap CI）均为作者 self-reported；模型代号（GPT-6 Astra / DeepSeek-V4-Pro-Preview / Qwen3.5-4B/9B / Terminal-Bench 2.1）系论文自述。按 KB-RSI07 **一律不采信、不映射判定**，只借结构纪律。本仓未安装、未执行其代码与权重，`docs/method.md` 明确写道："The autonomous research controller, Teacher-generation service and SFT orchestration are not included in this release"——即开源的是精选 skill 集与推理 recipe，非完整后训练系统。

---

## 二、论文核心命题（逐字锚点）

### 2.1 问题重定义：成功 ≠ 值得学习的示范

> "**Task success alone does not specify which behaviors post-training should reinforce.**"（Abstract / §1）
> "A teacher can reach the correct outcome despite **unsupported assumptions, unproductive repetition, or superficial verification**."（§1）

传统 SFT 在成功教师轨迹上训练，会把坏习惯与正确动作一起强化。因此要分离「结果成功」与「行为质量」。

### 2.2 Skill-FT：用 skill 引导固定教师

> "**Skill-FT** uses natural-language skills to suppress undesirable habits and elicit underrepresented effective behaviors during teacher rollouts, then fine-tunes a student model on the resulting trajectories."（Abstract）

- 公式(1)：`τ ~ Rollout(π_T, x; p ⊕ s)` —— skill 文本 `s` 拼到 base system prompt `p`，引导固定教师 `π_T` 生成轨迹。
- 公式(2)：`θ_r = SFT(θ_0, D_r)` —— 每轮从**同一初始学生** `θ_0` 训练，非连续微调。
- skill 四类例子（附录 B）：evidence–claim consistency / evidence-guided search / diagnosing verification failures / explicit rules and their scope。
- 官方开源 9 个 skill（`execute-numeric-decision` / `verify-consumer` / `preserve-reference-operations` / `recover-search-anchor` / `measured-relations` / `source-terms` / `collaborator-contracts` / `run-observed-public-call` / `owned-regions`），每个是自含目录 + `SKILL.md`（`name`/`description` frontmatter），`catalog.json` 记路径与哈希。

### 2.3 AutoMaster：双闭环自主研究系统

> "AutoMaster uses an LLM agent to develop and refine Skill-FT interventions through **two nested loops** (Figure 2). Within each setting, the teacher, training task pool, and initial student checkpoint are fixed."（§3）

- **Inner loop（塑造示范）**：分析轨迹 → 设计 skill → `pilot rollouts test whether candidate skills elicit the intended behaviors without introducing new problems` → `refine both the skill instructions and their scope of application` → batch rollouts → 按结果+行为选轨迹。
- **Outer loop（向学生学）**：SFT → 无 skill 评估（`At evaluation, the student follows the benchmark's official protocol without the generated skills`）→ 分数与轨迹反馈驱动下一轮 skill/数据选择。

### 2.4 三个关键发现（结构层，非数字层）

1. **generation 与 selection 互补**：`Removing either component lowers mean performance in all six settings`（§4.3）。
2. **skill 上下文保留利于内化**：训练时保留 skill 指令优于移除，`preserving skill context can help the student learn when the demonstrated action applies`（§5.2），即使评测时无 skill。
3. **探索不必单调**：`The highest mean scores occur in rounds two through four ... individual rounds need not improve monotonically`（§5.3）。

### 2.5 行为塑形三案例（docs/method.md 逐字）

- 收敛验证：`Both solvers meet the error threshold. The unguided Teacher claims fourth-order accuracy; the guided Teacher diagnoses the numerical error and verifies convergence across grid resolutions.`
- 找导演：`Both searches identify the same episode. The unguided Teacher repeatedly guesses an award; the guided Teacher follows episode credits to identify the director, then checks the award clue.`
- 排序检查：`A flawed self-test prompts the unguided Teacher to reverse the sorting rule. The guided Teacher diagnoses the test input, preserves the required order, and passes 38 of 38 tests.`

---

## 三、严格去重划界（全仓，不重建已覆盖）

| 锚点 | 判定 | 依据 |
|---|---|---|
| 1 成功≠好示范 | **已覆盖，不重建** | shortcut_supervision_probe（独立监督捷径行为）、trajectory_paired_discrimination_probe（outcome-only judge 盲区+paired discrimination）、selective_supervision_honesty（MNAR） |
| 2 行为塑形（冻结教师+skill+pilot→refine+已成功上改进） | **真空缺 → SSF** | skill_admission_calibration/context_override_boundary/goodhart_internalization/brain_hands_decoupling 均不同截断面 |
| 3 双闭环 inner/outer | **部分重叠 → DSA 收口** | evolution_closure/loop_closure_probe/feedback_compounding/self_improvement_governance 是通用闭环，无 inner/outer 结构判据 |
| 4 generation/selection 互补 | **部分重叠 → DSA 收口** | rsi_claim_audit_honesty.selection_unused_eval/mechanism_increment_isolation/equal_budget_band 是通用消融，无「去任一下降」专门编码 |
| 5 skill 保留 vs 移除/内化 | **真空缺 → SCR** | goodhart_internalization 是负面内化；retention_quantification 只量化保持率；skill_lifecycle_honesty 是库生命周期 |
| 6 无 skill 评测迁移 | **并入 SCR** | transfer_holdout/verification_transport/eval_rigor 通用 held-out，无专门判据 |
| 7 同一 θ0 训练 | **已覆盖，不重建** | rsi_claim_audit_honesty.improver_gain_isolated（相同起点+匹配预算），recursive_gain_probe 已承认覆盖 |
| 8 自主迭代非单调 | **部分重叠 → DSA 收口** | self_improvement_governance 可回溯近似；self_evolving 强制单调方向相反，层次不同如实记录 |

特别核实：`audit_skillmaster/` 是**另一篇论文** SkillMaster（arXiv:2605.08693，GRPO/skill review/DualAdv-GRPO）的审计，名字近但主题不同，不混用互证。全仓 `grep automaster / 2611.26510` 零命中。

---

## 四、三只读探针落点（本仓可迁移借鉴）

| 探针 | sha8 | 判据 | selfcheck | live_shots |
|---|---|---|---|---|
| svagent/skill_shaping_fidelity.py | `564ac711` | 教师冻结 / skill 入 system prompt / pilot→refine / 激发新行为（含已成功任务）/ 行为非只看成功 | 25/25 `SSF_PROBE_SCORED` | `SSF_LIVE_GREEN` |
| svagent/skill_context_retention.py | `939a0a2f` | Keep-vs-Remove（监督输出一致前提）/ 评测无 skill / 行为迁移 / 规则+条件内化 | 22/22 `SCR_PROBE_SCORED` | `SCR_LIVE_GREEN` |
| svagent/demonstration_selection_ablation.py | `14b540ea` | inner(pilot→refine→batch→select) / outer(SFT→无skill评估→反馈) / gen×select 互补 / 候选保留非单调 | 24/24 `DSA_PROBE_SCORED` | `DSA_LIVE_GREEN` |

三探针均：受控枚举 mode + 真 bool；字面串/整数伪装 → `INVALID_INPUT`；中文锚点集中 `_A`；`blocked_at` 短路；六字段边界固定（`verdict_unchanged=True` / `consumed=False` / `is_gate_verdict=False` / `ambient_still_zero=True` / `enters_verdict=False` / `never_self_declare_L5=True`）；flag 不自封 GREEN；**不注册 `_LAZY`、不定义 `live_regression`、用 `live_shots()`**，盲区计数不变。测试 `tests/test_automaster_skill_ft_20261206.py`（sha8 `f74aa1ff`）34 项逐类反向注入 + 守卫 + 边界 + 注册/盲区/锚点/prereg 回读 SHA 锁，全过。

**可迁移的方法论借鉴**（非数字、非权重、非自报结论）：
1. **「成功只是门槛，行为才是训练信号」**——与本仓 evaluator_independence / claim_rigor 同向，但落点是"挑示范而非挑结果"，补上 SFT 数据侧的一维。
2. **行为塑形 ≠ 换强教师**——固定教师、改 prompt 与选择就能提质，本仓把它写成可判据的"冻结+注入+迭代"结构，不引入任何外部模型依赖。
3. **Keep > Remove 的条件化学习**——保留规则文本与其适用条件，学生学"何时用"而非只抄动作；对 prompt 工程与 skill 沉淀有直接启发。
4. **对照消融必须 matched**——任务 ID 与每任务样本数匹配（Task-Matched SFT），本仓 equal_budget_band / mechanism_increment_isolation 已有同构纪律，互为印证。

---

## 五、诚实结论与边界

- 只借结构纪律，**不映射任何 self-reported 数字**到判定；不承认论文模型代号为真值，不承诺本仓真有 post-training 引擎在跑（存在≠有效性 KB-META01/KB-RSI07）。
- 未改权威口径/门禁/判定；四冻结锚点全等（2cd9fdbe/46a99d2c/fadd8e7b/38de9b64）；盲区 98/98/98、自检 100/6/0、`_LAZY` 279、token 敏感 0。
- 未自封 L3/L5、未开 WMA、未删仓；生产级复审未重跑，不宣布生产放行。
- HF 合集 unavailable 如实记录；Safari/推送等后续动作由用户裁定。

固定六字段：`verdict_unchanged=True` / `consumed=False` / `is_gate_verdict=False` / `ambient_still_zero=True` / `enters_verdict=False` / `never_self_declare_L5=True`。
