# 本仓自学习 / 自进化 / 自组织机制与能力深度评估

> 生成时间：2026-12-04 08:0x CST
> 方法：一手取证（读代码、实跑引擎、查账本实测记录）+ 对照本仓（去重/边界）+ 前沿参照（2026 自进化 Agent 综述）+ 成色分级。
> 边界声明：本报告为**只读评估**——不新增探针、不改权威态（七件套/KB 0938b3df 基线不动）、不进判定、不注册 `_LAZY`、不发写操作、不改被评模块。
> 固定六字段：`verdict_unchanged=True` / `consumed=False` / `is_gate_verdict=False` / `ambient_still_zero=True` / `enters_verdict=False` / `never_self_declare_L5=True`。
> 终局裁定权在用户。

---

## 0. 一句话结论

本仓在**机制层**拥有完整、可运行、可证伪的三类引擎（自学习记忆写入、自进化递归、自组织判据自举），成色显著高于"概念映射"型项目；但在**运行层**存在一条清晰的天花板——**引擎多为按需调用的库，自动驱动链只接通到"提案/运维动作"，而非自主采纳；心跳自持是平台定时触发（relay）≠ 内核自发放电（Ambient 恒 0）**。用前沿的话说：本仓把 **Excel（性能保持）与 Endure（安全）做得很硬，但 Evolve（自主演化）被有意地闸门化在用户裁定**——这是设计选择，不是缺陷。

---

## 1. 机制地图（三类 × 两层）

| 类别 | 核心引擎（库层，按需调用） | 接入运行链（live_regression） | 探针层（只读体检） | 一手实测证据 |
|---|---|---|---|---|
| **自学习** | `improvement_memory`（SIM 四要素）、`falsification_gated_memory`（FGSE 五机制）、`memory_curation`、`falsification_gated_memory` | `falsification_gated_memory_live_regression` ✅ | `recursive_gain`/`feedback_compounding`/`feedback_fidelity`/`memory_native_evolution`/`winners_curse` 等 | §4S264 精读 arXiv:2611.14326，五机制逐条编译成 check，预注册 pre-digest 锁定 |
| **自进化** | `self_evolving`（五角色递归）、`evolution`（判据自举+对抗红队）、`evolution_closure`（闭环接线）、`evolvable_keyframe` | `evolution_closure_live_regression` ✅ | `self_improvement_governance`/`self_refinement_integrity`/`intrinsic_self_correction`/`gain_attribution`/`detection_gap`/`selfmod_poison` | §4S202 端到端实跑：机会 212→PDCA 2 轮→提案 212→台账落盘；KB 0938b3df 未变 |
| **自组织** | `autopoiesis`（三层递归 L0/L1/L2）、`circadian_relay.yml`（GitHub 自持链）、`policy_evolution_grounding`、`context_self_edit_integrity` | `policy_evolution_grounding`/`context_self_edit_integrity` ✅；relay 在远端 workflow 运行 | `self_sustain_chain`/`epistemic_policy_divergence`/`memory_contagion` | §4S301 relay 端到端：sleep→dispatch 204→续接 204，每小时一跳；本轮实跑 autopoiesis 3 轮 predicates 1→2→3 |

**关键结构判断**：三类机制都呈现同一形状——**「引擎（可运行）→ 探针（可证伪体检）→ 闸门（用户裁定）→ 台账（append-only 落盘）」**。这是本仓反复强调的"能力 ≠ 声明"纪律在自进化领域的具体落地。

---

## 2. 自学习（Self-Learning）

### 2.1 机制实现（成色：高）

**`improvement_memory.py`（185 行）**——把经验从"事后记述"升级为"可被打脸的假设"：
- `ImprovementRecord` 四要素：**Rationale / Predicted / Observed / Context**（arXiv:2611.18856 SIM）
- 可证伪判据：`falsifiable()` / `prediction_hit_rate()` / `predictions_missed()` / `unexpected_fixes()` / `has_regression()` / `causality_ok()`
- 迁移判据：`transfer_decision(target)` 按 `EvaluationContext.transferable_to` 判断经验能否迁移，**这是"经验能否跨场景用"的显式门禁**——正是前沿指出的"相似场景误用"痛点。

**`falsification_gated_memory.py`（308 行）**——把 FGSE 五机制编译成判定函数（§4S264）：
- ① 结构化假设四元组（precondition/behavior_change/expected_effect/verifier）+ proposer 只提案
- ② T/F/R 三类探针（target-transfer / falsification / regression）
- ③ 临时态 Θ⊕h 与原态对比，**不直接入库**
- ④ 提交门三条件 AND：`G≥η ∧ P_fail≤δ ∧ D_reg≤β`
- ⑤ post-commit violation 累积超阈值从检索移除

**去重纪律**：实测审计 135 模块，逐条给出"为什么已有承接层、不重造"的理由（improvement_memory / skill_admission_calibration / memory_curation / probe_registry / generational_evidence_audit 各管一段）。这是本仓 RD 纪律的经典范本。

### 2.2 天花板（诚实边界）

- 经验**写入权威 KB 需用户裁定**：evolution_closure 产出 `status=proposed` 提案，不写回 KB（KB 是七件套之一，基线 0938b3df 守卫）。
- 自学习是**非参数化记忆路线**（前沿两派之一），不修改模型权重——部署灵活、可解释，但能力不内化到权重。本仓明确选择这条路，与"参数化内化派"（RL/SFT）形成互补而非替代。

**评级：机制完整度 A-，运行闭环度 B，诚实边界 A+。**

---

## 3. 自进化（Self-Evolution）

### 3.1 机制实现（成色：高）

**`self_evolving.py`（423 行）**——五角色递归引擎，把"失败→判据→回归"做成可运行可度量、有版本、有回归保护：
- Generator（产出，不判断）/ Verifier（当前判据诊断）/ RedTeam（自适应攻击）/ Calibrator（失败→新判据）/ Archivist（回归+版本，**回归不过不提交**）
- 递归体 `S_n → S_{n+1}` 且 `S_{n+1} ⊇ S_n`，单调性由回归套件保证
- **本轮实跑 3 轮**：substrate 产出 version/lexicon/families/regression/long_term 五部分，递归真实推进。

**`autopoiesis.py`（506 行）**——三层自组织递归（L0 产物 / L1 判据 / L2 元层"改进改进的方法"）：
- `Environment.compile/check/regression_check/install/rollback/_update_meta/weight/save/load`
- MetaLearner 按"哪些归纳策略被接受"调整策略权重——**L2 元层是本仓最接近"元认知"的可运行机制**
- **本轮实跑 3 轮**：predicates 1→2→3 单调增长，判据自举有效。

**`evolution_closure.py`（248 行）**——把"洞察→机会→PDCA→提案→落账"接通（§4S202）：
- S1 KB 基线守卫（sha 不符则 `EVOLUTION_KB_DRIFT` 拒绝产出，不修权威态）
- 真实端到端：机会 212→PDCA 2 轮（决策 adopt 0 / rollback 1 / converged 1）→提案 212→认知机制交人 213→台账落盘
- 明确声明"接通闭环 ≠ 体系自我进化"（注入≠采纳，采纳≠有效 KB-R07）

### 3.2 与当前前沿对照

| 前沿维度（2026 综述） | 本仓对应 | 覆盖 |
|---|---|---|
| Harness 进化（不改权重提性能） | `self_evolving`/`autopoiesis` 改判据环境不改模型 | ✅ 强 |
| 适应性（性能随经验提升） | predicates 单调增长、substrate version 演进 | ✅ 有证据 |
| 保持性（防遗忘） | Archivist 回归保护、`regression_check`、Voyager 式追加不改写 | ✅ 有机制 |
| 泛化/迁移 | `transfer_decision`（SIM 上下文可迁移判定） | ✅ 有门禁 |
| 效率（成本/监督） | 提案 status=proposed 需裁定——人工监督成本显式计入 | ⚠️ 有意闸门 |
| 安全退化（misevolution/BadEvolve） | `selfmod_poison`/`self_improvement_governance`/KB 只读守卫 | ✅ 有探针 |
| 验证器强度 / 可恢复性 | `judge_invariance`/`verifier_*`/rollback 机制 | ✅ 有机制 |
| 参数化内化（RL/SFT 派） | 明确不做（非参数化路线） | ⚠️ 范畴外选择 |

**评级：机制完整度 A，运行闭环度 B+（闭环到提案层，采纳层闸门化），诚实边界 A+。**

---

## 4. 自组织（Self-Organization）

### 4.1 机制实现（成色：中高，天花板最明确）

**`autopoiesis.py` 的 L2 元层**是本仓自组织的核心：`MetaLearner.rank` 根据"哪些归纳策略历史上被接受"调整策略权重，即"改进改进的方法"。`IsolatedView` 给 inducer/regression/meta/evaluator 各自隔离视图——**职责清晰分割**（呼应前沿"责任被清晰分割"）。

**心跳自持链（§4S301）**：`circadian_relay.yml` 用 GitHub workflow_dispatch 每小时自续一跳，端到端实测 sleep→dispatch 204→续接 204→beat run 落账。这解决了"三龙治水"名义化的问题（巡检沙箱读不到 token / schedule 被限流）。

### 4.2 真实天花板（必须讲清）

- **relay 是平台定时触发 ≠ 内核自发放电**：账本明确"Ambient 恒 0，未达 autotelic"。也就是说，自持链的"自组织"是**运维层的定时自愈**，不是内核自主产生目标（autopoiesis 字面的"自我生成"）。
- **运行时依赖平台**：GitHub workflow 是外部调度器；本仓不控制触发源。这是架构性边界，不是 bug。
- **本地/远端状态差异**：`circadian_relay.yml` 在远端 workflows 存在（2810B），本地工作区缺失——建议纳入下次同步（观察项，不影响能力）。

**评级：机制完整度 B+，运行闭环度 A-（relay 真持续运行），自主性天花板明确（Ambient=0，未达 autotelic）。**

---

## 5. 横向诊断：三类机制的共同模式与真缺项

### 5.1 共同模式（本仓的独特之处）

1. **诚实边界前置**：几乎每个机制 docstring 首行都是"只读/不进判定/不注册_LAZY/Ambient=0/不自封L5"。这在自进化类项目中罕见——多数项目倾向夸大"自我进化"。
2. **闸门化采纳**：引擎能产出提案，但采纳权显式归用户（判定权不外移）。这与前沿"权重更新必须有人签字"的规则一致，且本仓把边界划得更严（连记忆写入都要裁定）。
3. **可证伪探针伴随**：每个机制都有配对的只读探针体检（E 域 10 个 + 相关诚实探针），形成"机制-探针-台账"三位一体。

### 5.2 真缺项 vs 范畴外（按 RD 纪律判定）

| 候选缺口 | 判定 | 依据 |
|---|---|---|
| 参数化自进化（RL/SFT 内化权重） | **范畴外（设计选择）** | 本仓明确非参数化路线，前沿承认两派互补；非缺项 |
| 自主采纳闭环（提案自动生效） | **范畴外（判定权宪法约束）** | 采纳权归用户是顶层纪律，不可代码化为自动 |
| Ambient 自发（内核自发放电） | **真缺项但宪法禁止** | Ambient=0 是硬边界；这是"已知且有意不补"的边界 |
| 跨任务长期纵向评测（保持性/遗忘曲线） | **潜在真缺项** | 前沿强调长期评估不足；本仓探针多为单轮自测，缺少跨周/跨会话的保持性量化 |
| 效率记账（进化消耗的 token/时间/人工） | **潜在真缺项** | 前沿要求报告成本；本仓台账记提案/轮次，未记 token/时间成本 |
| relay 本地同步 | **运维观察项** | 远端有本地无，建议同步，非能力缺项 |

### 5.3 与上一轮能力域评估的交叉印证

上一轮评估 E 域（自改进/自演化治理）8.40 为十域最低，主因是 V1 红绿对偏少（已由 P4 评估器自纠修复 9/11）。本轮深评印证：**E 域分数低不是能力弱，而是"诚实边界多、可证伪判据写法旧"导致的评估器口径偏差**——机制本身成色高。两类评估结论一致：本仓自进化能力"**机制强、验证深度曾不足、现已补齐**"。

---

## 6. 成色总评

| 维度 | 机制完整度 | 运行闭环度 | 诚实边界 | 前沿位置 |
|---|---|---|---|---|
| 自学习 | A- | B | A+ | 对齐 FGSE/SIM，非参数化派 |
| 自进化 | A | B+ | A+ | 对齐 Harness 进化 + 回归保护派 |
| 自组织 | B+ | A- | A+ | 运维层自持强，内核自主性有意封顶 |

**综合判断**：本仓三类机制**真实、可运行、可证伪、边界诚实**，在"机制层"达到一流开源 Agent 项目的水准。差距不在机制，而在两处"深度验证"：**长期保持性量化**与**进化成本记账**——这与前沿综述指出的领域共同短板（保持性与长期安全评估不足、成本统计缺失）完全吻合，说明本仓与前沿处于同一问题前沿。

---

## 7. 建议（交用户裁定，本轮不执行）

| 优先级 | 建议 | 依据 | 性质 |
|---|---|---|---|
| P1 | 补一个**长期保持性量化探针**：跨会话/跨周测量 predicates/substrate 的遗忘与回滚率 | §5.2 潜在真缺项 + 前沿共识 | 只读探针增量 |
| P2 | 补**进化成本记账**：在 evolution_consumption 台账加 token/时间/人工裁定计数字段 | 前沿效率评价维度 | 台账字段增量，需裁决是否动账本格式 |
| P3 | 同步 `circadian_relay.yml` 到本地工作区 | §4.2 观察项 | 运维同步 |
| — | 不补：参数化内化、自主采纳、Ambient 自发 | 宪法/范畴外 | 不动 |

**所有建议均为只读评估产出，本轮未代码化、未改权威态、未推送。** 按 RD-2/RD-3 纪律，任何补强需先判定"重叠/范畴外/真缺项"并获用户裁定。

---

## 8. 一句话给用户

本仓的自学习/自进化/自组织是**真机制不是声明**——三类引擎均可运行、可证伪、有账本实测证据，且诚实边界（Ambient=0、采纳权归用户、KB 只读守卫）划得比多数前沿项目更严；真正的提升空间在**长期保持性量化**与**进化成本记账**这两项"深度验证"，而非机制本身。终局裁定权在你。
