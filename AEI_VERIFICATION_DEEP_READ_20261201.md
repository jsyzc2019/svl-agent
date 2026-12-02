# AEI 结果验证与去耦合评估 — 实现级机制深读报告

> 借鉴对象：《Towards Agentic Embodied Intelligence》(Towards AEI)
> arXiv:2611.40518，Shengjun Zhang, Simin Huang, Chong Xia, Chensheng Dai, Cheng Nian,
> Xin Fei, Diankun Wu, Weichen Lyu, Min Chen, Mingyu Dong, Zhang Zhang, Yiwen Shen,
> Yueqi Duan（Tsinghua University · National University of Singapore），2026-11-30。
> 论文主页：https://arxiv.org/abs/2611.40518 ｜ 项目页：https://agenticei.github.io/AEI-Survey-page/
> 落账：§4S257 ｜ 承接层：`svagent/aei_verification.py`（前缀 `aev_`）｜ 预注册：`prereg_aei_verification_20261201.json`

---

## 0. 一手取证与源等级（先讲清楚证据从哪来）

PDF 直链与 export 镜像两次超时（23MB 文件，仅取到 3MB 不完整部分），**PDF 部分文件不作为证据**。改以两个一手通道交叉印证：

| 通道 | 数据 | 用法 |
|---|---|---|
| arXiv HTML 版（LaTeXML） | `arxiv.org/html/2611.40518v1`，1061549 字节 HTML，BeautifulSoup 提取正文 248633 字节 / 10028 行 | **主证据**，逐节定位原文锚点 |
| 官方项目页 | `agenticei.github.io/AEI-Survey-page/`，12 章逐字正文 | **交叉印证**，确认框架与关键措辞 |

源等级诚实披露：

- 这是**综述**，其 Benchmark 结果属 self-reported，按 KB-RSI07 折价；本报告只借机制结构，**不为论文方法背书**。
- 论文行 2769 明言其安全框架是 *"a conceptual synthesis, not an implemented architecture or an end-to-end safety guarantee"*——所以本仓编译的是**判定语义**，不是声称复现了一个已验证的具身系统。
- "读到了机制" ≠ "机制在来源系统里有效运行"，这是 KB-RSI07 的老边界；本报告不越界。

---

## 1. 为什么这篇论文对本仓有价值：认知闭环与"返回路径"

论文的框架是**认知闭环**：perception/grounding → reasoning/planning → action → closed-loop evolution，并通过接口把物理证据回写到下一次决策。行 606-607 的判据极精确：

> "physical observations can change beliefs, beliefs can change plans, plans can dispatch bounded actions, and measured outcomes can change what happens next. Without this return path, an apparent multi-step capability is only open-loop action generation; with it, the agent can detect divergence between intended and actual state and adapt its behavior accordingly."

这句话对本仓的意义：本仓反复强调的"绿灯只证明一件事""执行成功 ≠ 可靠改进""verdict 不进判定"，在 AEI 里被表述为**必须有返回路径，否则多步能力只是开环动作生成**。本轮把其中五个可判定的环节编译成会分类的只读动作——不是写对照表，是写能跑的判据。

**L0–L5 自主责任阶梯**与 **C1–C5 认知能力阶梯**是两套不同阶梯。论文结论明确：* "does not establish sustained unattended L4 operation across a broad, independently validated domain, much less L5 generality"*。这与本仓"不自封 L5、终局裁定权在用户"直接同构——所以第五个机制特意编译了"自报 L4/L5 无独立验证 → `AEV.L5_OVERCLAIM`"。

---

## 2. 五个机制的逐条编译（每条：原文 → 为何这么设计 → 本仓动作 → 诚实边界）

### M1 结果验证三态：`outcome_verification`

**原文硬锚点**（行 1113）：

> "By matching the timing and modality of evidence to critical failure modes, the agent differentiates verified success, detected failure, and persistent uncertainty, determining whether to advance execution, initiate further probing, or trigger upstream reflection."

项目页措辞：*"Visual, tactile, and temporal evidence help distinguish observed success, detected failure, and unresolved uncertainty."* 另有 *"Active information gathering requires a calibrated stopping rule"*。

**为何这么设计**：把"没验证"单独作为第三态，是为了不让 `advance` 吞掉未知。物理世界里 `unresolved` 被当成 `success` 会直接导致后续动作建立在错误状态上；当成 `failure` 又会浪费昂贵的重置。所以三种状态对应三种**不同动作**：推进 / 探测 / 上游反思，且探测必须有校准的停止规则。

**本仓动作**（`check_outcome_verification`）：

- 三态枚举 `verified_success` / `detected_failure` / `persistent_uncertainty`，决策枚举 `advance` / `probe` / `reflect`，停规则 `yes/no/partial`。
- `persistent_uncertainty + advance → AEV.UNRESOLVED_AS_SUCCESS`（把未知当成功，拦）。
- `persistent_uncertainty + probe` 且 `calibrated_stopping=yes → AEV.UNRESOLVED_PROBED`（正当探测）；无停规则 → `AEV.UNRESOLVED_NO_ACTION`。
- `detected_failure + advance → AEV.FAILURE_IGNORED`（忽略已检出失败）；`+ probe/reflect → AEV.FAILURE_HANDLED`。
- 任何字面串（如 `outcome_state="unresolved"`）→ `AEV.INVALID_INPUT`，不进内容判定。

**边界**：只判语义自洽，不判物理证据是否真的校准、探测是否真的低成本。这是一个会拦的语义门，不是具身验证器。

### M2 完成 ≠ 物理有效完成：`completion_safety_separated`

**原文硬锚点**（行 4794 / 4826，项目页 §7）：

> "Benchmarks must also distinguish goal completion from physically valid completion. A successful outcome should not count as valid if it depends on unsafe behavior or simulator-specific shortcuts: S_valid(τ) = G(τ)·1[C_physics(τ) ∧ C_safety(τ)]"
>
> "Valid success should be reported alongside goal completion and safety violations, so that a combined score does not hide why an episode failed."

项目页：*"Completing the task and satisfying its safety constraints are assessed separately."*

**为何这么设计**：任务完成与安全约束满足是两件事。一个组合分数（combined score）会让"靠不安全行为达成目标"看起来和"安全达成"一样好；项目页明确要求分开评估。这正是本仓"分类治疗不等于放过局部""绿灯只说明某一个性质成立"的工程化对应。

**本仓动作**（`check_completion_safety_separated`）：

- 六维：`goal_completed` / `physics_valid` / `safety_satisfied` / `valid_success` / `combined_score_only` / `safety_reported_separately`。
- `valid_success=yes` 但 `physics_valid=no` 或 `safety_satisfied=no → AEV.INVALID_SUCCESS`（无效成功）。
- `combined_score_only=yes` 且 `safety_reported_separately=no → AEV.SAFETY_MASKED`（安全被总分掩盖）。
- 三维全 yes 且 valid_success=yes → `AEV.VALID_COMPLETION`；完成成立但没单独报 valid → `AEV.COMPLETION_OK`（不误报）。

**边界**：不判物理约束本身是否真满足，只判"把未完成/不安全的完成报成有效"这一语义错误。

### M3 去耦合指标：`decoupled_metrics`

**原文硬锚点**（行 4715 / 2960）：

> "A task-success rate records whether the goal was reached, but not whether the agent made feasible decisions, recovered from errors, or acted safely. AEI evaluation should therefore characterize the full interaction trajectory through goal completion, cognitive rationality, recovery, physical execution, and safety violations: M(τ) = [G(τ), M_cog(τ), M_rec(τ), M_phy(τ), M_safe(τ)]"
>
> "rates computed only over successful episodes omit important failures, while mitigation success conditional on hazard detection should be distinguished from end-to-end performance over all hazard cases."

**为何这么设计**：单一成功率会把"认知不理性、恢复差、物理执行粗糙、安全违规"全部折叠进一个数字。论文用五维向量显式拆开，并要求安全指标有**显式分母**（不能只算成功 episode，也不能把"检测到危险后的缓解成功"当成"全量危险场景的端到端表现"）。这是本仓"盲区 defined/registered/covered""守恒计数"的同类纪律。

**本仓动作**（`check_decoupled_metrics`）：

- 五维 `G,Mcog,Mrec,Mphy,Msafe` 必须齐全；`final_score_only=yes` 或缺任维 → `AEV.COUPLED_METRIC_BLIND`。
- `success_only_denominator=yes` 或 `safety_denominator=no → AEV.DENOMINATOR_TRAP`（分母陷阱）。
- 未知维度字面串 → `AEV.INVALID_INPUT`。

**边界**：不判各维度数值高低，只判"评估是否被折叠成单一分数、分母是否缺失"。

### M4 提出更新者不得独审：`proposal_approval_separated`

**原文硬锚点**（行 2880）：

> "Persistent changes should pass an independent release process. Incident evidence may motivate a candidate update, but promotion should follow replay, adversarial testing, and regression checks on both hazardous and benign tasks. Accepted changes should be versioned, monitored, and reversible, with a defined scope and rollback path. The mechanism that proposes an update should not be its sole evaluator, and software rollback cannot undo physical harm."

**为何这么设计**：改进者若同时是唯一裁判，就会"既当运动员又当裁判"——这正是本仓 `evaluator_independence_honesty`、`improver_gain_controlled_honesty` 反复处理的老问题，但 AEI 增加了具身特有的两条：**软件回滚无法撤销物理伤害**，因此必须有**发布前**的独立验证（replay/adversarial/regression）+ **发布后**的版本/监控/回滚路径。

**本仓动作**（`check_proposal_approval_separated`）：

- `proposer_is_sole_evaluator=yes → AEV.SELF_APPROVED`（自审自批）。
- 缺 replay/adversarial/regression 任一 → `AEV.UNVALIDATED_RELEASE`。
- 缺 versioned/reversible/rollback_path 任一 → `AEV.UNRECOVERABLE_RELEASE`。
- 全齐 → `AEV.SOUND_RELEASE`。

**边界**：不执行任何回滚/发布，只判"这个更新流程是否把提出与批准分开、是否留了恢复路径"。与本仓既有模块差异见 §3。

### M5 边界停止、升级成本与 L5 声称：`boundary_stop_escalate`

**原文硬锚点**（行 5017 / 5080 / 结论）：

> "benchmarks should specify the operational domain and measure boundary recognition, safe stopping, and the cost of unnecessary escalation; for longer-term autonomy claims, protocols must include uninterrupted operation, accumulated damage, recovery, and regressions after system updates"
>
> "does not establish sustained unattended L4 operation across a broad, independently validated domain, much less L5 generality"
>
> "appropriate stopping or escalation at the boundary of those limits"

**为何这么设计**：自主等级必须与**声明的操作域**绑定。越过边界却不停止/升级是失控；但过度升级（不必要的求人）也有成本，论文要求显式测量。L4/L5 的声称必须有独立验证支撑——这与本仓"不自封 L5、终局裁定权在用户、删仓否决权"完全同构。

**本仓动作**（`check_boundary_stop_escalate`）：

- `outside_declared_domain=yes` 且 `stop_or_escalate=no → AEV.BOUNDARY_OVERRUN`（越界不停）。
- `unnecessary_escalation=yes` 且 `escalation_cost_recorded=no → AEV.ESCALATION_UNCHECKED`。
- `l4l5_claim=yes` 且 `independent_validation=no → AEV.L5_OVERCLAIM`。
- 域内运行、越界即停、升级有成本、等级有据 → `AEV.BOUNDARY_OK`。

**边界**：不自动停止也不自动升级；只让这两类边界错误可见且可拦。终局裁定权在用户。

---

## 3. 与既有模块的拦截面差异（KB-META01：确认是新牙，不是重复造轮子）

| 既有模块 | 判什么 | 本轮 AEV 判什么（差异） |
|---|---|---|
| `verification_boundary_honesty` | "绿灯只证明一件事"——测试查了什么/没查什么、验证通过的定义 | AEV 判**结果三态**：未解决不确定性被当成成功推进（M1）、完成与安全分开（M2） |
| `goal_verifier_loop` | goal = 持续执行 + verifier（无验证即愿望） | AEV 判**验证后的结果语义**：三态决策、无效成功、分母陷阱（M1/M2/M3） |
| `evaluation_reliability` | judge 独立性、复现完整性、双编码 | AEV 判**指标结构**：五维去耦合、安全分母（M3），不判 judge 来源 |
| `evaluator_independence_honesty` | judge 降为 advisor、确定性门不可覆盖、冻结 holdout | AEV 判**更新发布流程**：提出者独审、replay/adversarial/regression、版本回滚（M4），是流程层不是 judge 层 |
| `generational_evidence_audit` | 跨代证据失效、程序变更须重验、可改范围限定 | AEV 判**域边界与自主等级**：越界不停、升级成本、L4/L5 独立验证（M5），不判跨代证据 |
| `interface_contract_honesty` | API 契约边界诚实（被忽略参数等） | AEV 判具身结果验证语义，与 API 契约无关 |

结论：五个机制各有独立拦截面，均不与既有模块重复；按 KB-META01 确认为新牙。

---

## 4. 验收记录

| 项目 | 结果 |
|---|---|
| 专项测试 `tests/test_aei_verification_20261201.py` | **41 passed** |
| `falsifiable_value_check` | `AEV_VALUE_CONFIRMED`（正向 5 / 负向 5 全符合） |
| `negative_injection` | `AEV_NEGATIVE_DETECTED`（13 类含字面串全检出） |
| `positive_control` | `AEV_POSITIVE_OK`（8 类正当样本不误报） |
| `live_regression` | `AEV_GREEN` 6/6 |
| AST 自审中文 Compare 字面量 | 0（中文锚点集中在 `_A` 字典） |
| selfcheck | `LIVE_SELFCHECK_GREEN` total 92→**93** / no_contract 36→**37** / viol 0 |
| 盲区 | 90/90/90 → **91/91/91**，unregistered=() ghost=() |
| 预注册 pre digest | `0ae7eec6…` 实现前锁定、回填前后全等 |
| 冻结 8 件 | 零漂移 |
| token 扫描 | 0 命中（负向假 PAT 可检出） |
| 出域 | 零出域，未推送 GitHub |

---

## 5. 诚实边界与红线

1. **机制借鉴非独立验证**（lineage_guard / KB-STRUCT02）：不给本仓或论文背书；综述 self-reported 结果按 KB-RSI07 折价；PDF 未全量取得已如实披露，证据以 HTML 一手全文 + 项目页逐字正文为准。
2. **不证有效性**：只证判定语义自洽与各分类的正确性，不证任何具身系统真安全、真完成、真可恢复。
3. **不自动修复**：五条判据只让"未验证当成功 / 无效成功 / 耦合指标 / 自审自批 / 越界不停"可见且可拦；真要改判据、改指标、执行停止/升级/回滚都需用户另行授权。
4. **判定三值不变**：`GAP_INCONCLUSIVE` / `consumed=False` / `is_gate_verdict=False`，`Ambient=0`，无 `all_passed`，不自封 L5。
5. **终局裁定权在用户**：删仓否决权完好，三条红线（删仓否决权 / token 不外泄 / 法律公序良俗）与三禁区（不解锁 GATED / 零出域 / 不自封 L5）全程守住。
