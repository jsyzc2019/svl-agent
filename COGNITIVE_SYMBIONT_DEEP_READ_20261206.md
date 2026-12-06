# 《From Autonomous Agents to Cognitive Symbionts》一手精研与借鉴

> 用户请求：阅研 `https://arxiv.org/abs/2611.05376` + 项目主页 `https://cognitive-symbiont.github.io`
> 精研日期：2026-12-06　纪律：prereg 先锁后改（`prereg_cognitive_symbiont_deep_read_20261206.json` SHA `2695e0e0…`）；只借结构纪律不迁移代码；self-reported 数字折扣不采信。

## 1. 一手取证

| 项 | 内容 |
|---|---|
| 论文 | `From Autonomous Agents to Cognitive Symbionts: Toward AI-Augmented Human Intelligence`，Hao Fei（单作者），arXiv:2611.05376，2026-11-03，cs.CL/cs.AI；59 页 / 21 图 / 18 表；CC BY-NC-ND 4.0 |
| 项目主页 | `cognitive-symbiont.github.io`（A Perspective on Future Physical AI，作者 Hao Fei，含 Video 与 Perspective Paper 链接） |
| 一手获取 | WebFetch 取 arXiv abs + HTML v1 全文（正文在第 5.4 节截断，但逐字锚点充分）+ 项目主页全文成功；无代码仓库、无数据集、无完整实验方法 |
| 立场 | 观点性论文（perspective），作者明言：`We propose no new algorithm; the claim of the paper is to the framing, to the organization of the design space, and to the standard of evidence it sets.` 评价单位从 AI 转向被增强的人：`the measure of progress is how much more capable each particular person has become.` |

## 2. 逐字锚点（结构纪律）

1. **认知差距（全文 invariant）**：`The cognitive gap is the invariant of the paper. It measures something other than intelligence: the price every person pays, every day, in what they forgot, failed to notice, could not think through, or could not put into words.` symbiont 的工作：`to shrink G_t: to return to the person, at the right moment, the part of their own context that is out of reach.` 明确否认 mind reading 是必要条件。
2. **AGI vs AHI 边界形式化**：`AGI raises U(·; s), and AHI raises U(·; h⊕s)`；`U` 是情境特定结果、不跨情境求和，`⊕` 是耦合条件非算术；主页：`AGI asks how intelligent a machine can be` / `AHI asks how much intelligence a machine can enable in a person`，`scored on what the AI completes` vs `scored on what the person can now do`。
3. **瓶颈从模型转向耦合**：`A person's cognitive bandwidth is fixed.`；`The capability of AI on isolated tasks keeps rising, but the coupling between an AI and a given person has barely changed`；`The next step for personal AI is tighter coupling, and tighter coupling is a different problem from a larger model.` 但限定：反对的只是"更大 base 就足够"的假设，耦合本身仍建在强 base 上。
4. **六阶段共生环路**：`sense and interact`（borrowed senses/voice/digital traces）→ `keep`（live context/working state/lifelong knowledge）→ `understand`（person's situation/mind/relations/goals，built on a replaceable backbone）→ `live alongside`（real-time/private/proactive，`with silence as one of the formal outputs`）→ `act for and think with`（从 errands 到 thinking 到 social life 的阶梯）→ `grow`（从结果学习并更新 record/model/policy/whole stack）。`the output of each section is the input of the next`。
5. **六属性与相互张力**：lifelong（`one relationship and one memory kept across years`）/ embedded / real-time / private / low-friction / proactive；`Each property is necessary`；`The properties pull against one another: being proactive conflicts with being low-friction, and being lifelong conflicts with being private.` `'All day' is read throughout as availability, never as continuous computation.`
6. **runtime 与 trust 包围**：`Beneath the loop is the runtime that makes it run across devices and time; around it is trust, which governs authorization, privacy, correction, and exit.`；`trust encloses everything`；symbiont `is a new kind of harness, one organized around a life instead of a task`（task-level harness 有始有终、请求驱动、memory scoped to task、score=completion）。
7. **沉默作为正式输出**：`with silence as one of the formal outputs`；当前 harness `have no body, no first-person senses, no model of the person, and no output that means "do nothing."`；`the right words at the wrong time are no words`。
8. **可替换 backbone**：`Foundation models, world models, and methods of self-improvement enter it as enabling technologies and as replaceable components`；明确否认 `any one foundation model, or any one way of organizing a system around it, is the only correct backbone`。
9. **终身记忆/多视图**（目录可见）：`6.1 Three Timescales of One Record` / `6.4 One Life, Many Views` / `6.5 Updating, Forgetting, and Repair`；当前 memory 缺陷：`no distinction between what the person said and what the system inferred, no views that switch with the question, no distinction between short-lived context and settled knowledge, no consistent treatment of forgetting and deletion`。
10. **symbiont-to-symbiont**（主页六场景之 06）：`visible`（只说此人在场）/ `discoverable`（public tags match）/ `shareable`（`within what each approved`）/ `committable`；`Under two seconds, inside the rings both have opened. Neither inner model ever crosses.`
11. **风险治理是范式内部**：`When a student can recall a textbook during an examination, or a negotiator is handed a line that reads the other side's hesitation, the gain of one person is a cost to another, and the other party usually does not know.`；`Products built on this capability have already been sold for cheating, as Cluely was in 2025`；`We treat these concerns as part of the proposal.`；symbiont `external, removable, and inspectable` → verifiable abstention；目录含 15.7 `Inequality and the arms race` / `Convergence of thought` / `Fragility and concentration`。
12. **数字（self-reported，折扣）**：主页唯一结果式数字 `2023 pilot · 72% retained · n = 410`（无实验设置/指标定义）；论文引用 `1,052 real people`（Park et al. 2024）/ `twenty minutes of personal data`（Meta sEMG）；`under two seconds` 为场景叙述。按 KB-RSI07/META01 不采信为普遍规律，不作判定映射。

## 3. 严格去重（Explore very thorough，10 锚点）

| 锚点 | 判定 | 证据 |
|---|---|---|
| 1 认知差距/增强度量 | 部分重叠 | `telos.CognitiveProfile.observe`/`report_boundary_shift`、`supervision_viability`、`human_gated_coordination.check_attention_budget`；无 coupling≠更大模型度量 |
| 2 六阶段共生环路 | 部分重叠 | `loop_closure_probe`、`evolution_closure.run_closure`；六环节链式衔接零命中 |
| 3 沉默作为正式输出 | 部分重叠 | `proactive_authorization`(silence_and_consent_disclosed)、`verification_transport_probe.check_abstain_wrong`；harness do-nothing 合法输出零命中 |
| 4 六属性张力 | 部分重叠 | `config_conflict_isolation`(no_blanket_tradeoff)、`monitor_intervention_probe.check_signal_leak_tradeoff`；成对张力零命中 |
| 5 四信任机制 | 部分重叠 | `temporary_authorization_window`、`permission_ladder_integrity`、`authorization_drift_probe`、`deliberation_engine.revocation_drill`；四机制一体零命中 |
| 6 可替换 backbone | 部分重叠 | `hardware_compat_layering.check_backend_vtable`、`unified_mem_fallback`；基础/世界模型可替换零命中 |
| 7 终身记忆/多视图 | 部分重叠 | `memory_lifecycle_probe`、`memory_provenance_honesty`、`session_continuity`；self-report vs inference/multi-view 零命中 |
| 8 介入时机 policy | 部分重叠 | `proactive_authorization`、`human_gated_coordination.check_attention_budget`；活动进行中介入/wrong time 零命中 |
| 9 symbiont-to-symbiont | **真空缺** | grep 零命中；`CLI_ANYTHING_DEEP_READ` 的工具发现非跨主体 |
| 10 风险治理内嵌 | 部分重叠 | `capability_release_gate`、`disclosure_safety_probe`、`research_governance_integrity_probe`；考场隐蔽协助/思想趋同零命中 |

**结论**：锚点 9 真空缺；锚点 1/3 部分重叠暴露实质缺口。取此三组新探针；其余重叠锚点已有别名探针覆盖，本轮不重复造轮子，仅在下文列可迁移借鉴。

## 4. 三只读探针落点

| 探针 | 文件 | 检查 | selfcheck |
|---|---|---|---|
| SDG 跨主体发现门 | `svagent/symbiont_discovery_gate.py` | `check_cross_agent_discoverability`（隐蔽在场/公开标签不可匹配拦截）/ `check_minimal_approved_sharing`（越界共享/单方批准拦截）/ `check_inner_model_containment`（inner model 跨平台拦截） | 15/15 |
| CAP 耦合增强 | `svagent/coupling_augmentation_probe.py` | `check_coupling_not_base_scale`（"更大 base 就够"假设拦截）/ `check_augmented_subject_metric`（以 AI 完成量评分拦截）/ `check_cognitive_bandwidth_bound`（带宽无限假设拦截） | 15/15 |
| SOG 沉默输出门 | `svagent/silence_as_output_gate.py` | `check_do_nothing_is_output`（无 do-nothing 选项拦截）/ `check_right_moment_timing`（错误时机投递拦截）/ `check_silence_not_silent_failure`（因失败静默与合法沉默混淆拦截） | 15/15 |

骨架统一：受控枚举 `mode` + 真 bool，字面串/整数伪装 → `*.INVALID_INPUT`；中文锚点集中 `_A`；`blocked_at` 命中即短路；六字段固定；flag `*_PROBE_SCORED` 不自封 GREEN；不注册进懒加载表、不定义 `live_regression`（用 `live_shots`）。测试 `tests/test_cognitive_symbiont_deep_read_20261206.py` 63 项反向注入守卫全过；自检维持 `LIVE_SELFCHECK_GREEN` 100/6/0，盲区 98/98/98，`_LAZY`=279。

## 5. 五条可迁移借鉴

1. **度量单位决定系统形态**——"scored on what AI completes" 与 "scored on what person can now do" 会塑造出两类系统；本仓既有 verdict/门禁体系是"系统自我完成度"口径，若引入"被增强主体能力"口径须单列、不混入既有判定（本轮探针只声明结构、不进判定）。
2. **耦合是与规模正交的轴**——"tighter coupling is a different problem from a larger model"；把耦合度（知道多少/介入多快/打断多少/信任多深）与 base 规模分列记账，可复用本仓"冻结哈希 vs 前缀锚定"双口径的同源纪律。
3. **沉默/不干预是正式输出，不是静默失败**——需把"经决策选择沉默"与"因失败而静默"分开判据；后者是缺陷（本仓 `silent_failure_honesty`），前者是特性（本轮 `SOG`），二者互补不冲突。
4. **内部模型不越界 + 最小批准共享**——跨主体协作只暴露公开标签与批准范围，`neither inner model ever crosses`；与本仓 `dual_anchor_observer`/`append_only_integrity` 的只读观察纪律同源。
5. **新型风险属提案内部而非外部附加**——考场隐蔽协助、采用压力、思想趋同、军备竞赛须写进设计空间；可验证弃权（verifiable abstention）依赖"外部、可移除、可检查"，对应本仓 `temporary_authorization_window`/`permission_ladder_integrity` 的方向但判据更严。
