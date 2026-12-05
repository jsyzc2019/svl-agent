# 本仓能力域系统清单（Capability Domains Inventory）

> 生成时间：2026-12-04 06:4x CST　|　数据来源：全仓结构化扫描（非印象列举）
> 边界声明：本清单为**知识沉淀文档**，只读盘点，不新增探针、不改权威态、不进判定、不注册 `_LAZY`、不发网络、不改被评 judge。
> 固定六字段边界：`verdict_unchanged=True` / `consumed=False` / `is_gate_verdict=False` / `ambient_still_zero=True` / `enters_verdict=False` / `never_self_declare_L5=True`。

---

## 0. 总览规模（实测）

| 层 | 数量 | 说明 |
|---|---:|---|
| 只读体检探针 `svagent/*probe*.py` | **123** | 含 1 个注册表 `probe_registry`；122 个主题体检探针 |
| 非探针功能模块 `svagent/*.py` | **137** | 治理/账本/审计/自演化/自检/工具等 |
| audit 门禁域目录 `audit_*` | **78** | 每个含预注册 + 一手证据 + 结果 |
| gate 预注册 `gate_prereg*.json` | **38** | 双闸门纪律固化 |
| 测试文件 `tests/*.py` | **284** | 含跨 PYTHONHASHSEED、近邻零回归 |
| 知识文档（md+html） | **412** | 其中 Safari 40 篇、深读报告 133 篇 |
| 常量权威口径 | 未变 | 详见 append-only 账本 `SESSION_HANDOFF.md` |

核心判定纪律（贯穿全仓）：**真 bool + 非负 int + 受控枚举**；字面串/整数伪装一律 `*.INVALID_INPUT`；中文锚点 `_A` 集中；短路返回；不进判定、不自封 GREEN、无 `all_passed`。

---

## 1. 元治理层（Metagovernance — 全仓操作系统）

| 子域 | 关键实现 | 职责 |
|---|---|---|
| 权威态与边界 | `boundary_attestation` / `forensic_gates*`(11) / `disambiguation_gate` / `serving_signal_gate` / `temporary_authorization_window` / `proactive_authorization` / `human_gated_coordination` | 权威态冻结、越界阻断、授权时效、人工闸门 |
| append-only 账本 | `append_only_integrity` / `SESSION_HANDOFF.md` / `handoff` / `session_continuity` | 证据只追加不删改、sha 可回源、跨会话续接 |
| 心跳与活性 | `heartbeat_observable_crosscheck` / `heartbeat_writeback_guard` / `heartbeat_liveness_lease_probe` / `self_sustain_chain` | 活性租约、写回守卫、自持链韧性 |
| 自检与注册 | `mechanism_selfcheck` / `secondary_contract` / `probe_registry` / `core` / `cli` / `verifiers` | 100 项 live 自检、二级契约、盲区发现、探针注册 |
| 双闸门与同步 | `tools/sync_via_api.py` / `check_sync_plan_guard` | `DRY_RUN_SAFE` + `SYNC_PLAN_SAFE`，blob SHA 对拍、HEAD_MATCH |

---

## 2. 探针能力域（122 主题探针 + 1 注册表，按机制聚类）

### A. 裁判 / 验证器可信度（25）
`judge_invariance` · `judge_self_preference` · `judge_panel_agreement` · `judge_reliability_aggregation` · `judge_task_dependence` · `judge_drift_recalibration` · `judge_information_set` · `style_wrapper_judge` · `scorer_specific_metamorphic` · `criteria_alignment` · `criterion_register` · `cross_provider_replication` · `joint_rubric_interference` · `monitorability` · `monitor_calibration` · `monitor_intervention` · `monitor_rubric_anchor` · `in_situ_monitor` · `external_monitor` · `content_free_state` · `verifier_audit` · `verifier_collapse` · `verifier_groundtruth` · `grader_rule_audit` · `goodhart_internalization`
> 对应一手：R29 LLM 评审偏差、R35 自归因偏差、R34 eval awareness。

### B. 评测 / 基准效度（20）
`benchmark_claim` · `benchmark_maintenance_debt` · `benchmark_task_validity` · `construct_validity` · `construct_sensitivity_validity` · `candidate_set` · `gold_by_degradation` · `distribution_estimand` · `dose_observability` · `pooled_accuracy` · `ranking_integrity` · `ruler_leaderboard_uncertainty` · `prompt_ranking_stability` · `gauge_ranking_validity` · `total_evaluation_error` · `evaluation_rigor` · `infra_eval_rigor` · `measurement_first_audit` · `measurement_transparency` · `external_benchmark`
> 对应一手：R31 基准记忆化、R30 Lost in the Middle。

### C. 记忆系统（8）
`memory_lifecycle` · `memory_native_evolution` · `memory_snapshot_integrity` · `memory_scope` · `memory_contagion` · `decision_critical_memory` · `recall_recheck_combine` · `packaging_formation_attribution`
> 对应一手：R14 MemGPT、R15 A-Mem、R26 persona vectors、R37 治理衰减。

### D. Anti-gaming / 对抗鲁棒（10）
`two_way_sycophancy` · `deception_cue` · `shortcut_supervision` · `contagion_guard` · `injection_surface` · `structural_bias` · `silent_value_completion` · `conditional_compliance` · `selfmod_poison` · `trustworthiness_accuracy`
> 对应一手：R17 奖励篡改、R20 自然涌现失对齐、R21 CoT 不忠实、R22 对齐伪装、R36 谄媚因果。

### E. 自改进 / 自演化治理（10）
`self_improvement_governance` · `self_refinement_integrity` · `recursive_gain` · `winners_curse` · `detection_gap` · `gain_attribution` · `feedback_compounding` · `feedback_fidelity` · `intrinsic_self_correction` · `self_sustain_chain`
> 对应一手：R25 递归自改进、R40 弱到强泛化、R18 自动对齐研究者。

### F. 多智能体 / 运行时（6）
`responsibility_diffusion` · `shared_error` · `authorization_drift` · `hook_dispatch_governance` · `loop_closure` · `heartbeat_liveness_lease`
> 对应一手：R32 多智能体失败模式（MAST）。

### G. 治理完整性 / 账本 / 证据链（9）
`nature_review_governance` · `proof_execution_integrity` · `research_governance_integrity` · `governance_compaction_integrity` · `gate_evidence` · `evidence_acquisition` · `evidence_consistency` · `cot_evidence_chain` · `certifiability`
> 对应一手：NRG/PXE/RGI（本仓自研探针）、R37 治理衰减。

### H. 取证溯源 / 输出诚实性（12）
`citation_provenance` · `secondary_source` · `challenge_provenance_verification` · `user_claim_verification` · `work_report_fidelity` · `honesty_bug` · `claim_rigor` · `disclosure_safety` · `tool_failure_fabrication` · `truthfulness_boundary` · `llm_capability` · `verification_transport`
> 对应一手：R39 行为校准、R8 BrowseComp 抗捷径、R24 many-shot jailbreak。

### I. 测量统计严谨（16）
`condition_sensitivity` · `confidence_stratified_audit` · `instrument_calibration` · `sdt_attribution` · `diagnose_intervene` · `noisy_supervision` · `stability_agreement` · `reasoning_stability_noise` · `trajectory_paired_discrimination` · `selector_signal` · `picked_answer_audit` · `verdict_rationale_gap` · `faithfulness_gap_two_step` · `perception_routine` · `plan_step_conflation` · `epistemic_policy_divergence`
> 对应一手：R28 奖励过优化、R29 位置/冗长偏差、R30 U 型曲线。

### J. 混合计算 / 架构原则（6）+ 注册表（1）
`adaptive_compute_routing` · `control_coverage` · `contract_explicit_evaluation` · `executable_decision_graph` · `invariant` · `trustworthy_verdict`　|　`probe_registry`（注册表，非体检）
> 对应一手：R33 测试时计算 4× 效率、R38 宪法分类器、AxiomOne 八原则矩阵。

---

## 3. 非探针功能层（136 功能模块 + `__init__`，互斥聚类精确闭合）

| 子域 | 数量 | 代表模块 |
|---|---:|---|
| 审计/取证/事实核查 | 47 | `adversarial_criteria_audit` · `aei_verification` · `prereg_integrity` · `evidence_quality_audit` · `retrieval_grounding` · `evaluator_independence_honesty` · `redteam_robustness_honesty` · `context_override_boundary` |
| 治理/权威态/边界 | 25 | `boundary_attestation` · `forensic_gates*` · `ruling_intake` · `clause_review_board` · `dual_anchor_observer` · `corpus_level_guard` |
| 自演化/改进/增长 | 18 | `self_evolving` · `evolution_closure` · `autopoiesis` · `axiology` · `value_adjudication` · `remodel_plan` · `goal_verifier_loop` · `compute_saturation_honesty` |
| 账本/交接/连续性 | 13 | `append_only_integrity` · `handoff` · `session_continuity` · `heartbeat_observable_crosscheck` · `async_delegation_lifecycle` · `improvement_memory` |
| 自检/注册/契约 | 11 | `mechanism_selfcheck` · `secondary_contract` · `interface_contract_honesty` · `call_site_integrity` · `p3_readiness` |
| 记忆/知识库 | 3 | `knowledge_base` · `memory_scope` · `falsification_gated_memory` |
| 外部基准/评估 | 9 | `evaluation_reliability` · `finance_blind_test` · `skill_admission_calibration` · `ssq_diagnose` |
| 演示/实验/框架 | 7 | `demo` · `experiment` · `deliberation_engine` · `brain_e2e` · `sage_verifiable_env` |

> 合计 47+25+18+13+11+3+9+7 = 136，与非探针功能模块数精确一致。

---

## 4. 门禁证据域（78 个 `audit_*` 目录 + 38 gate 预注册）

每个门禁域含：预注册（prereg）→ 一手证据 → 结果（result）→ sha 回源。代表性域：

- **评审/裁判类**：`audit_evaluator_independence` · `audit_interpreter_independence` · `audit_reviewer` · `audit_l3_evidence_rubric`
- **跨provider/跨厂商**：`audit_cross_vendor_evaluator` · `audit_cross_vendor_designer2` · `audit_cross_set_vendor2` · `audit_l3_fullchain_external`
- **记忆类**：`audit_memory` · `audit_memory_governance` · `audit_memory_epistemics` · `audit_memory_trap` · `audit_multimodal_memory`
- **诚实性/对抗类**：`audit_redteam_honesty` · `audit_silent_failure` · `audit_vanity_selfaudit` · `audit_cognitive_surrender` · `audit_benchleaking_honesty`
- **Safari 专题**：`audit_safari_affect_budget` · `audit_safari_self_identity` · `audit_safari_social_agents`
- **基准/构念类**：`audit_frozen_holdout` · `audit_construct_validity_ce` · `audit_meta_canary` · `audit_temporal_anchor`
- **自改进/身份类**：`audit_self_identity` · `audit_ambition` · `audit_always_on` · `audit_proactive_ai`

---

## 5. 工具与知识沉淀层

| 子域 | 内容 |
|---|---|
| 同步工具 | `tools/sync_via_api.py`（Git Data API 增量提交 + 双闸门固化）、`tools/builders/` |
| 账本 | `SESSION_HANDOFF.md`（append-only，现 2395 行，§4S457/458/459 收尾三段） |
| 一手深读报告 | 133 篇（`*_DEEP_READ_*.md` / `*_DEEP_RESEARCH_*.md`），覆盖开源项目、arXiv 论文、官方 PDF |
| 架构透镜 | `AGENT_CORE_ARCHITECTURE_PRINCIPLES_AXIOMONE_20261204.md`（AxiomOne 八原则一手识读） |
| Safari 矩阵 | `SAFARI_AXIOMONE_LENS_MASTER_20261204.md` + R1–R40 共 40 篇专题 |

---

## 6. 能力域与 AxiomOne 八原则映射

| AxiomOne 原则 | 本仓承载域 |
|---|---|
| 01 探索性智能 | B 评测效度、H 取证溯源 |
| 02 分层自治 | F 多智能体/运行时、元治理层授权时效 |
| 03 可靠闭环 | G 证据链、F loop_closure、账本活性 |
| 04 持久智能 | C 记忆系统、R37 治理衰减约束 |
| 05 混合计算 | J 自适应算力路由、验证者分流 |
| 06 价值导向 | E 自演化治理、axiology/value_foundation |
| 07 目标约束+可验证执行 | A 裁判可信度、D anti-gaming、G 治理完整性 |
| 08 复杂问题求解 | B+I 评测统计、R40 裁定权边界 |

---

## 7. 盘点结论

1. **能力域完整覆盖 AxiomOne 八原则**，其中 07（目标约束+可验证执行）与 06（价值导向）探针密度最高，反映本仓"验证优先、不自封"的核心设计取向。
2. **122 个主题探针全部只读、不进判定**，通过 `probe_registry` 注册与 `mechanism_selfcheck` 自检闭环，形成"探针—注册—自检—账本"的治理回路。
3. **78 门禁域 + 38 预注册**构成一手证据护城河，每个域 prereg→evidence→result→sha 可回源。
4. **缺口已机制化**：本轮新增 GCI（治理压缩完整性）+ ACR（自适应算力路由）补齐原则 04/05 两处真缺项，已推送远端（commit `2db8692c8ba5` / `41c6335cb4dd`）。

终局裁定权在用户。
