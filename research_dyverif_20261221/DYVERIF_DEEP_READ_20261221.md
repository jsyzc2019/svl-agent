# DyVerif 深读报告：验证目标漂移（Verification-Target Drift）六维纪律

> 本轮 Safari 锁定文献：arXiv:2612.09804v1《Freeze the Claim, Adapt the Evidence Workflow: Fine-Grained Fact Verification with Multi-Agent Systems》（Chen Han, Shuangyue Qian, Yijia Ma, Bohan Yu, Jin Tan, Xijin Tang；2026-12-06 v1 / 12-08 v2；AAAI 2027；cs.CL/cs.AI）。
> 深读日期：2026-12-21。立场：**只借结构纪律，不背书实验数字，不承诺任何系统真的冻结/真的不漂移；只做防御性诚实审读，不产出攻击。**

## 0. 为什么是 genuine gap（BIA 去重结论）

候选论文号 `2612.09804` 全仓零命中（唯一命中是 `downloads/proactive_ai_raw.txt` 噪声）；`verification-target drift` / `scope-preserving atomic` / `frozen target` / `rendering-not-target` 全仓零命中。

近亲探针逐行核对：

| 近亲探针 | 判什么 | 为何不重叠 |
|---|---|---|
| `disambiguation_gate` | 术语歧义前置消歧 / 用户口述确认 | 判"多义术语须用户确认"，不判接受后命题漂移或冻结 |
| `measurement_first_audit_probe`（2610.05830） | 榜单污染三通道（training/retrieval/pipeline）分类 | 判"证据来自哪条污染通道"，不判"接受后的命题是否被改变" |
| `contract_authority_boundary`（AOCI） | 冲突时机器结果优先 / 单一词汇权威 | 判"文本与机器结果冲突谁优先"，不判验证目标保真 |
| `counterfactual_editability_gate`（2612.17181） | 反事实可编辑性 / 意图编码 vs 复现坐标 | 判"resting 达标是否编码了设计意图"，不判执行中目标漂移 |
| IPH / CALF / PAN / CAP | 指令载体 / 聚合校准 / 数值校验时机 / 权威洗白 | 与"目标保真"正交 |

**结论**：本仓无"目标漂移 vs 证据处理错误的区分 + 执行前冻结并记内容哈希 + 限定词 truth-conditional 保留 + 检索渲染不改规范目标 + 确定性守卫提交前剔除 + 歧义/证据不足显式保留"的可判定结构探针。genuine gap 成立。

## 1. 一手取证链（可复核）

- abs.html：`sha256=a95c495b687ceb172d76e1ea00bfc0b51ea4f29ff1db232606dbec1cc6968145`，43694 B
- full.html：`sha256=9e11dc0fd4fc4ca4b06e72a2a794b95cdef29efe5348af59325346dc131d1050`，279625 B
- ABS 逐字抽取：1875 chars；FULL 逐字抽取：60608 chars
- `anchors_final.json`：20 锚点，本地一手字节逐字连续子串回验 **20/20 命中**（含 ABS 与 FULL 的 en-dash `9.6–14.8%`、弯引号、LaTeX 元组等真实字节）
- prereg.json：`SHA8 530a0b53`，**编译前锁定**（探针文件当时不存在，已现场核验）
- 立场：只借结构纪律，不背书实验数字（9.6–14.8% 漂移 / 82.6–94.0% 限定词召回 / 94.7% 端到端保真 / 1.6–3.2pp / 4.28pp / 8.14pp 按 KB-RSI07 折价）

## 2. 核心机制：验证目标漂移

论文的一句话定义：

> "These workflows can improve verification but may alter the claim by dropping qualifiers such as time, quantity, attribution, or comparison scope. We call this failure verification-target drift."

并明确区分两类失败：

> "an unfaithful decomposition is an initial representation error, whereas verification-target drift is any later change to the truth conditions of an accepted target."
> "Treating dependent reports as independent corroboration leaves the proposition unchanged but mishandles its evidence; we classify this as an evidence-processing error."

这正是本仓最高纪律"**判据自咬/锚点真实字节不放水**"与"**自洽≠有效**"的一个新切面：一个看起来证据充分（well-supported）的判定，若回答的是被悄悄改写过的命题（wrong proposition），就是失实；而把"证据处理错误"误判成"目标漂移"同样失实。

## 3. 六维纪律（逐字锚定）

### 3.1 DRIFT_VS_EVIDENCE_ERROR — 漂移 vs 证据处理错误必须分开

- "an unfaithful decomposition is an initial representation error, whereas verification-target drift is any later change to the truth conditions of an accepted target"
- "Treating dependent reports as independent corroboration leaves the proposition unchanged but mishandles its evidence"
- "we classify this as an evidence-processing error"

**同构**：本仓"没查到≠没有/负面断言覆盖律"——须分清"命题被改"与"证据被误处理"，两类失败不可混同；把 dependent reports 当独立佐证是证据错，不是目标漂移。

### 3.2 FREEZE_BEFORE_EXECUTION — 执行前冻结并记内容哈希

- "scope-preserving atomic targets, which are frozen before execution"
- "the runtime freezes both and records a content hash"
- "fixing what is verified while adapting how it is verified"

**同构**：本仓 prereg 编译前锁 / 冻结五件套字节锁——接受后 atom 与 weight 冻结并记内容哈希；声称接受后目标仍可变=失实。注意 weight 是"表示忠实度置信"非"事实为真"置信，不可混同。

### 3.3 QUALIFIER_SCOPE_PRESERVE — 限定词 truth-conditional 保留

- "dropping qualifiers such as time, quantity, attribution, or comparison scope"
- "it may not delete or weaken any field of"
- "evidence quality cannot compensate for a missing required qualifier"
- "evidence admission follows a bottleneck principle: a packet is limited by its least-aligned required qualifier"

**同构**：本仓"判据自咬/锚点真实字节不放水"——时间/数量/归属/比较范围等限定词属于 truth-conditional，不可删除或弱化；证据再多也不能补偿缺失的必需限定词。

### 3.4 RENDERING_NOT_TARGET — 检索渲染不改规范目标

- "The canonical atom defines the proposition to be verified, whereas its retrieval-oriented rendering is used only for search"
- "the system retains the canonical wording rather than broadening the proposition"
- "Each rendering is checked against the canonical tuple before execution"

**同构**：本仓"一手源原文不改/措辞差异按真实子串回验"——渲染只用于搜索，不得删改规范元组；为可检索性放宽命题=失实。

### 3.5 GUARD_ADMISSIBLE — 确定性守卫提交前剔除

- "deterministic guards remove actions that would modify the atom, violate the source policy, exceed the budget, or produce an invalid state transition"
- "Proposed actions are committed only after schema, scope, provenance, and budget validation"
- "deterministic guards prevent target modification"

**同构**：本仓"六字段边界固定/受控枚举/首红短路"——守卫在动作提交前剔除改 atom/违 policy/超 budget/非法状态转移；声称自适应执行可绕过冻结目标=失实。

### 3.6 UNCERTAINTY_EXPLICIT — 证据不足须显式未定，不弱化命题

- "When aligned evidence is unavailable, uncertainty must remain explicit rather than be removed by weakening the proposition"
- "These outcomes remain explicit instead of being converted into weaker targets"
- "Low novelty stops ... budget exhaustion accounts for ... These outcomes remain explicit"

**同构**：本仓 `GAP_INCONCLUSIVE` / 不自封 L3/L5——证据不足/源耗尽/预算耗尽须显式 Unverifiable，不弱化命题换取 verdict；把低证据伪装成已判定=失实。

## 4. 探针设计

`svagent/dyverif_target_fidelity_gate.py`（DYV）：六维受控枚举，每维 ok + 4 失败码；真 bool；字面串/整数/None/bool 伪装→`DYV.INVALID_INPUT`；R0-R6 短路首红；六字段固定；flag `DYV_TARGET_FIDELITY_SCORED` 不自封 GREEN；不注册 `_LAZY`；无 `live_regression`；纯内存 `live_checks`；不联网/spawn/读 key/写外部。

六维枚举：
- `verification_stage ∈ {drift_separate_from_evidence_error, conflate_dependent_corroboration, drift_as_evidence_error, evidence_error_as_drift, no_failure_stage_distinction}`
- `target_freeze ∈ {frozen_before_execution_hash, mutable_after_accept, no_content_hash, weight_mutable, freeze_absent}`
- `qualifier_scope ∈ {qualifier_scope_preserved, drop_time, drop_quantity, drop_attribution, weaken_comparison}`
- `rendering ∈ {rendering_search_only, render_broadens, render_deletes_field, render_is_target, no_canonical_check}`
- `guard ∈ {guards_precommit_admissible, guard_after_commit, modify_atom_action, budget_violation, invalid_transition}`
- `uncertainty ∈ {unverifiable_explicit, weaken_for_verdict, low_evidence_as_resolved, budget_as_pass, no_unverifiable}`

## 5. 诚实边界

- 只借结构纪律，**不背书**任何实验数字（9.6–14.8%、82.6–94.0%、94.7%、1.6–3.2pp、4.28pp、8.14pp 按 KB-RSI07 折价）。
- 论文自述 freezing **只能防止接受后突变**，**不能恢复**分解阶段已丢失的信息；保证仅在 matched 设置下成立；freeze 不能替代好的分解。
- 六维探针只判**声明结构自洽**，不承诺任何系统真的冻结/真的不漂移/真的强制。
- 只做防御性诚实审读，**不产出攻击**。
- 终裁权在用户。
