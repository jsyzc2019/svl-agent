"""SVL — 自组织判据环境与可验证叙事 Agent 原型。

核心命题：coding agent 能自证，不是因为模型懂代码，而是因为它把「对不对」
交给了会越来越完整的外置判据。本仓库把这条判据环境做成可被 agent 自己
递归构造的开放系统。
"""
from __future__ import annotations

import importlib

from .core import (
    Message, Claim, Sentence, Draft, Locus, Diagnostic, GroundTruth,
    is_user_said, strip_punctuation,
)
from .verifiers import (
    chapter_whitelist, claim_reference_valid, concrete_grounded,
    first_person_boundary, monologue_flag, narrative_vividness_flag,
    repeated_question_flag, coverage_check, default_verifiers,
)
from .harness import VerificationResult, check, run_loop
from .handoff import handoff_cards

__version__ = "0.13.1"

# 重型子模块按需加载：避免 `python -m svagent.experiment` 时的重复执行警告
_LAZY: dict[str, tuple[str, str]] = {
    "ExperimentConfig": ("svagent.experiment", "Config"),
    "run_monte_carlo": ("svagent.experiment", "run_monte_carlo"),
    "analytic_break_even": ("svagent.experiment", "analytic_break_even"),
    "Attack": ("svagent.evolution", "Attack"),
    "Features": ("svagent.evolution", "Features"),
    "Rule": ("svagent.evolution", "Rule"),
    "evolution_lab_spec": ("svagent.evolution", "lab_spec"),
    "make_attacks": ("svagent.evolution", "make_attacks"),
    "extract": ("svagent.evolution", "extract"),
    "learn_stump": ("svagent.evolution", "learn_stump"),
    "evaluate_rule": ("svagent.evolution", "evaluate_rule"),
    "patched_verifiers": ("svagent.evolution", "patched_verifiers"),
    "JudgmentSubstrate": ("svagent.self_evolving", "JudgmentSubstrate"),
    "Generator": ("svagent.self_evolving", "Generator"),
    "Verifier": ("svagent.self_evolving", "Verifier"),
    "RedTeam": ("svagent.self_evolving", "RedTeam"),
    "Calibrator": ("svagent.self_evolving", "Calibrator"),
    "Archivist": ("svagent.self_evolving", "Archivist"),
    "run_recursion": ("svagent.self_evolving", "run_recursion"),
    "compounding_report": ("svagent.self_evolving", "compounding_report"),
    "Environment": ("svagent.autopoiesis", "Environment"),
    "LogRecord": ("svagent.autopoiesis", "LogRecord"),
    "PredicateSpec": ("svagent.autopoiesis", "PredicateSpec"),
    "SelfOrganizingAgent": ("svagent.autopoiesis", "SelfOrganizingAgent"),
    "LogIngestor": ("svagent.autopoiesis", "LogIngestor"),
    "PredicateInducer": ("svagent.autopoiesis", "PredicateInducer"),
    "MetaLearner": ("svagent.autopoiesis", "MetaLearner"),
    "IsolatedView": ("svagent.autopoiesis", "IsolatedView"),
    "simulate_session": ("svagent.autopoiesis", "simulate_session"),
    "KnowledgeItem": ("svagent.knowledge_base", "KnowledgeItem"),
    "KnowledgeBase": ("svagent.knowledge_base", "KnowledgeBase"),
    "ReadinessThresholds": ("svagent.knowledge_base", "ReadinessThresholds"),
    "ReadinessReport": ("svagent.knowledge_base", "ReadinessReport"),
    "seed_knowledge": ("svagent.knowledge_base", "seed_knowledge"),
    # 术语歧义前置门禁（KB-SIM01 的可执行编译产物）
    "guard_disambiguation": ("svagent.disambiguation_gate", "guard"),
    "detect_ambiguous_terms": ("svagent.disambiguation_gate", "detect_ambiguous_terms"),
    "Confirmation": ("svagent.disambiguation_gate", "Confirmation"),
    "AmbiguousTerm": ("svagent.disambiguation_gate", "AmbiguousTerm"),
    "Sense": ("svagent.disambiguation_gate", "Sense"),
    "verify_gate_wiring": ("svagent.disambiguation_gate", "verify_wiring"),
    # SIM 四要素改进记忆（predicted↔observed 配对，可证伪化）
    "EvaluationContext": ("svagent.improvement_memory", "EvaluationContext"),
    "ImprovementRecord": ("svagent.improvement_memory", "ImprovementRecord"),
    "ImprovementMemory": ("svagent.improvement_memory", "ImprovementMemory"),
    "TransferDecision": ("svagent.improvement_memory", "TransferDecision"),
    # 组件归因门禁（RSI-Structure 综述 Where 维度编译，V3/V6 缺口）
    "AttributionClaim": ("svagent.component_attribution", "AttributionClaim"),
    "component_guard": ("svagent.component_attribution", "guard"),
    "verification_for": ("svagent.component_attribution", "verification_for"),
    # 评估可靠性（judge独立性/复现完整性/可扩展性）
    "JudgePanel": ("svagent.evaluation_reliability", "JudgePanel"),
    "ReproRecord": ("svagent.evaluation_reliability", "ReproRecord"),
    "EvaluationPlan": ("svagent.evaluation_reliability", "EvaluationPlan"),
    "judge_independence": ("svagent.evaluation_reliability", "judge_independence"),
    "evaluation_scalability": ("svagent.evaluation_reliability", "evaluation_scalability"),
    # 计分完整性门禁（KB-AUDIT07 活体编译，DGM 附录 H）
    "ScoringChannel": ("svagent.scoring_integrity", "ScoringChannel"),
    "IntegrityVerdict": ("svagent.scoring_integrity", "IntegrityVerdict"),
    "check_scoring_integrity": ("svagent.scoring_integrity", "check_scoring_integrity"),
    "scoring_live_regression": ("svagent.scoring_integrity", "live_regression"),
    # 跨领域迁移检验门禁（KB-RSI06 / KB-SIM09 活体编译）
    "DomainPerformance": ("svagent.transfer_holdout", "DomainPerformance"),
    "HoldoutClaim": ("svagent.transfer_holdout", "HoldoutClaim"),
    "TransferVerdict": ("svagent.transfer_holdout", "TransferVerdict"),
    "check_transfer": ("svagent.transfer_holdout", "check_transfer"),
    "transfer_live_regression": ("svagent.transfer_holdout", "live_regression"),
    # 判定稳健性（SWE-Gym 工程纪律编译：bootstrap置信度/条件消融/活体样例校验）
    "StabilityReport": ("svagent.judgment_robustness", "StabilityReport"),
    "bootstrap_stability": ("svagent.judgment_robustness", "bootstrap_stability"),
    "AblationReport": ("svagent.judgment_robustness", "AblationReport"),
    "ablate_conditions": ("svagent.judgment_robustness", "ablate_conditions"),
    "LiveCase": ("svagent.judgment_robustness", "LiveCase"),
    "SuiteReport": ("svagent.judgment_robustness", "SuiteReport"),
    "validate_live_suite": ("svagent.judgment_robustness", "validate_live_suite"),
    "robustness_live_regression": ("svagent.judgment_robustness", "live_regression"),
    # 任务复盘门禁（元学习闭环泛化：双源+可证伪+目的约束）
    "KnowledgeCandidate": ("svagent.task_retrospective", "KnowledgeCandidate"),
    "RetroVerdict": ("svagent.task_retrospective", "RetroVerdict"),
    "retrospect": ("svagent.task_retrospective", "retrospect"),
    "retro_live_regression": ("svagent.task_retrospective", "live_regression"),
    "discount_claim": ("svagent.lineage_guard", "discount_claim"),
    "DiscountVerdict": ("svagent.lineage_guard", "DiscountVerdict"),
    "lineage_live_regression": ("svagent.lineage_guard", "live_regression"),
    "check_backtest_integrity": ("svagent.backtest_integrity", "check_backtest_integrity"),
    "BacktestVerdict": ("svagent.backtest_integrity", "BacktestVerdict"),
    "backtest_live_regression": ("svagent.backtest_integrity", "live_regression"),
    # 调用点完整性门禁（§59：把 §58 认知断言编译成代码，KB-AUDIT03 粒度细化）
    "audit_call_site": ("svagent.call_site_integrity", "audit_call_site"),
    "CallSiteVerdict": ("svagent.call_site_integrity", "CallSiteVerdict"),
    "call_site_live_regression": ("svagent.call_site_integrity", "live_regression"),
    # 审查者评估漏斗保真门禁（§60：从 Claude Code 验证一文 line 122-123 编译）
    "check_review_evaluation": ("svagent.reviewer_evaluation", "check_review_evaluation"),
    "ReviewEvalVerdict": ("svagent.reviewer_evaluation", "ReviewEvalVerdict"),
    "review_eval_live_regression": ("svagent.reviewer_evaluation", "live_regression"),
    # 训练-服务信号可得性门禁（§62：从 HiGR line 366-380/425-428 编译，KB-AUDIT04 延伸）
    "check_serving_signal": ("svagent.serving_signal_gate", "check_serving_signal"),
    "ServingSignalVerdict": ("svagent.serving_signal_gate", "ServingSignalVerdict"),
    "serving_gate_live_regression": ("svagent.serving_signal_gate", "live_regression"),
    # 检索文本溯源门禁（§64：从 LangChain《Context Engineering Starts with Retrieval》line 191-194 编译）
    "check_retrieval_grounding": ("svagent.retrieval_grounding", "check_retrieval_grounding"),
    "RetrievalGroundingVerdict": ("svagent.retrieval_grounding", "RetrievalGroundingVerdict"),
    "retrieval_grounding_live_regression": ("svagent.retrieval_grounding", "live_regression"),
    # 跨会话状态连续性门禁（§65：从 Anthropic《Building always-on agents》line 27/48/91/105-110 编译）
    "check_session_continuity": ("svagent.session_continuity", "check_session_continuity"),
    "SessionContinuityVerdict": ("svagent.session_continuity", "SessionContinuityVerdict"),
    "session_continuity_live_regression": ("svagent.session_continuity", "live_regression"),
    # 记忆内容质量治理门禁（§68：从22来源记忆生命周期谱系编译——选择/整理/非破坏）
    "check_memory_curation": ("svagent.memory_curation", "check_memory_curation"),
    "MemoryCurationVerdict": ("svagent.memory_curation", "MemoryCurationVerdict"),
    "memory_curation_live_regression": ("svagent.memory_curation", "live_regression"),
    # 异步/后台委派生命周期门禁（§69：从11来源异步子Agent谱系编译——解耦/可引导/穿越压缩/完成通知）
    "check_async_delegation_lifecycle": ("svagent.async_delegation_lifecycle", "check_async_delegation_lifecycle"),
    "AsyncDelegationVerdict": ("svagent.async_delegation_lifecycle", "AsyncDelegationVerdict"),
    "async_delegation_live_regression": ("svagent.async_delegation_lifecycle", "live_regression"),
    # 记忆作用域保持门禁（§70：从 Memory Trap 论文编译——写时保留边界/读时核情境/记录适用边界/良性不漂移）
    "check_memory_scope": ("svagent.memory_scope", "check_memory_scope"),
    "MemoryScopeVerdict": ("svagent.memory_scope", "MemoryScopeVerdict"),
    "memory_scope_live_regression": ("svagent.memory_scope", "live_regression"),
    # 可证明声明边界诚实性门禁（§71：从 FlashProve 编译——证明执行≠事实证明/信任根独立/形式化边界/未覆盖披露）
    "check_proof_boundary_honesty": ("svagent.proof_boundary_honesty", "check_proof_boundary_honesty"),
    "ProofBoundaryVerdict": ("svagent.proof_boundary_honesty", "ProofBoundaryVerdict"),
    "proof_boundary_live_regression": ("svagent.proof_boundary_honesty", "live_regression"),
    # 主动介入授权正当性门禁（§72：从 Proactive AI 综述编译——目标≠授权/仲裁四关/形式≠实际控制/沉默与分级同意）
    "check_proactive_authorization": ("svagent.proactive_authorization", "check_proactive_authorization"),
    "ProactiveAuthorizationVerdict": ("svagent.proactive_authorization", "ProactiveAuthorizationVerdict"),
    "proactive_authorization_live_regression": ("svagent.proactive_authorization", "live_regression"),
    # 接口契约边界诚实性门禁（§73：从 DeepSeek 全家桶 API 编译——传入≠生效/别名≠路由/基础风控≠合规/工具免费≠零成本）
    "check_interface_contract_honesty": ("svagent.interface_contract_honesty", "check_interface_contract_honesty"),
    "InterfaceContractVerdict": ("svagent.interface_contract_honesty", "InterfaceContractVerdict"),
    "interface_contract_live_regression": ("svagent.interface_contract_honesty", "live_regression"),
    # 监督可行性门禁（§74：从认知投降谱系编译——独立观点/能力未侵蚀/监督未自我消解/表面≠系统正确）
    "check_supervision_viability": ("svagent.supervision_viability", "check_supervision_viability"),
    "SupervisionViabilityVerdict": ("svagent.supervision_viability", "SupervisionViabilityVerdict"),
    "supervision_viability_live_regression": ("svagent.supervision_viability", "live_regression"),
    # 自知诚实性门禁（§75：从 AINLP 公众号 Addy Osmani 文编译——假设先行/局限自陈/可证伪自问/技能退化披露）
    "check_self_knowledge_honesty": ("svagent.self_knowledge_honesty", "check_self_knowledge_honesty"),
    "SelfKnowledgeHonestyVerdict": ("svagent.self_knowledge_honesty", "SelfKnowledgeHonestyVerdict"),
    "self_knowledge_honesty_live_regression": ("svagent.self_knowledge_honesty", "live_regression"),
    # 验证边界诚实性门禁（§76：从 AINLP 文"绿灯只证明一件事"簇编译——覆盖边界/标准事前/证据先于总结/自我质疑）
    "check_verification_boundary_honesty": ("svagent.verification_boundary_honesty", "check_verification_boundary_honesty"),
    "VerificationBoundaryVerdict": ("svagent.verification_boundary_honesty", "VerificationBoundaryVerdict"),
    "verification_boundary_honesty_live_regression": ("svagent.verification_boundary_honesty", "live_regression"),
    # 判据来源诚实性门禁（§77：从 HarnessPro 论文"自生成判据评估自生成改进"编译——判据来源/召回边界/外部锚定/独立评审缺口）
    "check_criterion_origin_honesty": ("svagent.criterion_origin_honesty", "check_criterion_origin_honesty"),
    "CriterionOriginVerdict": ("svagent.criterion_origin_honesty", "CriterionOriginVerdict"),
    "criterion_origin_honesty_live_regression": ("svagent.criterion_origin_honesty", "live_regression"),
    # 选择性监督诚实性门禁（§78：从清华 System1/System2 Perspective"门控审查自身训练数据"编译——压制区概率/审计独立/盲点披露/反事实损失）
    "check_selective_supervision_honesty": ("svagent.selective_supervision_honesty", "check_selective_supervision_honesty"),
    "SelectiveSupervisionVerdict": ("svagent.selective_supervision_honesty", "SelectiveSupervisionVerdict"),
    "selective_supervision_honesty_live_regression": ("svagent.selective_supervision_honesty", "live_regression"),
    # 策略演化接地诚实性门禁（§79：从多模态 Agent 记忆综述 T3 自演化编译——策略可寻址/反馈归因/证据接地路径/修订经验证）
    "check_policy_evolution_grounding": ("svagent.policy_evolution_grounding", "check_policy_evolution_grounding"),
    "PolicyEvolutionGroundingVerdict": ("svagent.policy_evolution_grounding", "PolicyEvolutionGroundingVerdict"),
    "policy_evolution_grounding_live_regression": ("svagent.policy_evolution_grounding", "live_regression"),
    # 记忆溯源可恢复性诚实性门禁（§80：从多模态 Agent 记忆综述 provenance/temporal-validity 原则编译——溯源设计/证据可恢复/时间有效性/可逆性）
    "check_memory_provenance_honesty": ("svagent.memory_provenance_honesty", "check_memory_provenance_honesty"),
    "MemoryProvenanceVerdict": ("svagent.memory_provenance_honesty", "MemoryProvenanceVerdict"),
    "memory_provenance_honesty_live_regression": ("svagent.memory_provenance_honesty", "live_regression"),
    # 在线修复诚实性门禁（§81：从 EvoSteer 在线自演化图编排编译——运行中途编辑/rerun-drop/执行特征驱动/参考锚定价值）
    "check_online_repair_honesty": ("svagent.online_repair_honesty", "check_online_repair_honesty"),
    "OnlineRepairVerdict": ("svagent.online_repair_honesty", "OnlineRepairVerdict"),
    "online_repair_honesty_live_regression": ("svagent.online_repair_honesty", "live_regression"),
    # 技能准入校准门禁（§82：从 EvoSteer Validated Skill Admission 编译——先试用/配对反事实/共享预算序贯检验/退役机制）
    "check_skill_admission_calibration": ("svagent.skill_admission_calibration", "check_skill_admission_calibration"),
    "SkillAdmissionVerdict": ("svagent.skill_admission_calibration", "SkillAdmissionVerdict"),
    "skill_admission_calibration_live_regression": ("svagent.skill_admission_calibration", "live_regression"),
    # 失败因果可识别性门禁（§83：从 MLLM 因果任务分解编译——端到端/共现/受控干预/上游vs内在）
    "check_failure_causal_identifiability": ("svagent.failure_causal_identifiability", "check_failure_causal_identifiability"),
    "FailureCausalVerdict": ("svagent.failure_causal_identifiability", "FailureCausalVerdict"),
    "failure_causal_identifiability_live_regression": ("svagent.failure_causal_identifiability", "live_regression"),
    # 因果贡献诚实性门禁（§84：从 MLLM N-Score/S-Score 编译——必要充分/下界/单调性/瓶颈稀疏）
    "check_causal_contribution_honesty": ("svagent.causal_contribution_honesty", "check_causal_contribution_honesty"),
    "CausalContributionVerdict": ("svagent.causal_contribution_honesty", "CausalContributionVerdict"),
    "causal_contribution_honesty_live_regression": ("svagent.causal_contribution_honesty", "live_regression"),
    # 配置冲突隔离门禁（§85：从 UltraBERT 掩码比冲突编译——冲突识别/机制隔离/饱和后比较/不一刀切折中）
    "check_config_conflict_isolation": ("svagent.config_conflict_isolation", "check_config_conflict_isolation"),
    "ConfigConflictVerdict": ("svagent.config_conflict_isolation", "ConfigConflictVerdict"),
    "config_conflict_isolation_live_regression": ("svagent.config_conflict_isolation", "live_regression"),
    # 计算饱和诚实性门禁（§86：从 UltraBERT loss≠下游编译——饱和报告/loss与下游分离/边际收益/不冒充）
    "check_compute_saturation_honesty": ("svagent.compute_saturation_honesty", "check_compute_saturation_honesty"),
    "ComputeSaturationVerdict": ("svagent.compute_saturation_honesty", "ComputeSaturationVerdict"),
    "compute_saturation_honesty_live_regression": ("svagent.compute_saturation_honesty", "live_regression"),
    # 归纳泛化结构诚实性门禁（§87：从 Latent Taxonomies 编译——归纳优势/结构可恢复/记忆vs压缩/规模效应）
    "check_induction_structure_honesty": ("svagent.induction_structure_honesty", "check_induction_structure_honesty"),
    "InductionStructureVerdict": ("svagent.induction_structure_honesty", "InductionStructureVerdict"),
    "induction_structure_honesty_live_regression": ("svagent.induction_structure_honesty", "live_regression"),
    # 结构覆盖边界诚实性门禁（§88：从 Latent Taxonomies context覆盖weights 编译——权重上下文分离/覆盖披露/冲突测试/上限陈述）
    "check_context_override_boundary": ("svagent.context_override_boundary", "check_context_override_boundary"),
    "ContextOverrideVerdict": ("svagent.context_override_boundary", "ContextOverrideVerdict"),
    "context_override_boundary_live_regression": ("svagent.context_override_boundary", "live_regression"),
    # FJ 取证内核（阶段1-2：把门禁从填表裁判改成取证法官）
    "EvidenceBundle": ("svagent.forensics", "EvidenceBundle"),
    "ForensicSpec": ("svagent.forensics", "ForensicSpec"),
    "DimensionSpec": ("svagent.forensics", "DimensionSpec"),
    "adjudicate": ("svagent.forensics", "adjudicate"),
    "forensics_live_regression": ("svagent.forensics", "live_regression"),
    "adjudicate_criterion_origin_honesty": ("svagent.forensic_gates", "adjudicate_criterion_origin_honesty"),
    "adjudicate_verification_boundary_honesty": ("svagent.forensic_gates", "adjudicate_verification_boundary_honesty"),
    "adjudicate_proof_boundary_honesty": ("svagent.forensic_gates", "adjudicate_proof_boundary_honesty"),
    "adjudicate_all": ("svagent.forensic_gates", "adjudicate_all"),
    "forensic_gates_live_regression": ("svagent.forensic_gates", "live_regression"),
    "verify_chain": ("svagent.evidence_chain", "verify_chain"),
    "require_intact": ("svagent.evidence_chain", "require_intact"),
    "ChainIntegrityError": ("svagent.evidence_chain", "ChainIntegrityError"),
    "audit_all": ("svagent.evidence_chain", "audit_all"),
    "evidence_chain_live_regression": ("svagent.evidence_chain", "live_regression"),
    # FJ 成长桥（阶段4：真实精研线 → 模拟自进化线的转换层）
    "ConsumptionRecord": ("svagent.growth_bridge", "ConsumptionRecord"),
    "BridgeReport": ("svagent.growth_bridge", "BridgeReport"),
    "kb_to_opportunities": ("svagent.growth_bridge", "kb_to_opportunities"),
    "forensic_gaps_to_opportunities": ("svagent.growth_bridge", "forensic_gaps_to_opportunities"),
    "bridge_into_pdca": ("svagent.growth_bridge", "bridge_into_pdca"),
    "save_consumption": ("svagent.growth_bridge", "save_consumption"),
    "growth_bridge_live_regression": ("svagent.growth_bridge", "live_regression"),
    # §4S202 进化反馈闭环：洞察→机会→PDCA→提案→独立台账（只读KB，不写权威态）
    "run_evolution_closure": ("svagent.evolution_closure", "run_evolution_closure"),
    "evolution_closure_live_regression": ("svagent.evolution_closure", "live_regression"),
    # §4S217 P1-2 审计遗留事项总账状态机（只读视图，不进判定）
    "audit_backlog_consistency": ("svagent.audit_backlog", "consistency_check"),
    "audit_backlog_live_regression": ("svagent.audit_backlog", "live_regression"),
    # §4S219 P3 做实层四项论证做实（只读裁定就绪视图，不改字节/判定权）
    "p3_kb_corroboration": ("svagent.p3_readiness", "kb_corroboration_view"),
    "p3_truth_round": ("svagent.p3_readiness", "truth_round_view"),
    "p3_selfcheck_flag": ("svagent.p3_readiness", "selfcheck_flag_view"),
    "p3_rebaseline_sop": ("svagent.p3_readiness", "rebaseline_sop"),
    "p3_readiness_live_regression": ("svagent.p3_readiness", "live_regression"),
    # §4S221 Takeover 幂等锁『解锁方向』只读论证（承接 BRAIN_CODE_MECHANISM_BORROW 末节，不动字节/判定权）
    "idempotency_lock_direction": ("svagent.idempotency_unlock_view", "lock_direction_view"),
    "idempotency_unlock_path": ("svagent.idempotency_unlock_view", "unlock_path_view"),
    "idempotency_nonce_format": ("svagent.idempotency_unlock_view", "nonce_format_view"),
    # §4S223 方案B/C 失效→可重执行通道取证（第五视图，只读不进判定）
    "idempotency_reexec": ("svagent.idempotency_unlock_view", "reexec_view"),
    "idempotency_unlock_sop": ("svagent.idempotency_unlock_view", "unlock_sop"),
    "idempotency_unlock_live_regression": ("svagent.idempotency_unlock_view", "live_regression"),
    # §4S224 架构重塑 R0 承接层：计划状态机 + append-only 解焊工具（只读不进判定）
    "remodel_plan_live_regression": ("svagent.remodel_plan", "live_regression"),
    "append_only_integrity_live_regression": ("svagent.append_only_integrity", "live_regression"),
    # §4S225 R1 旁路双口径接线 + V0 价值层宪法契约化（用户 08:10『连价值层根基一并重塑』）
    "dual_anchor_live_regression": ("svagent.dual_anchor_observer", "live_regression"),
    "value_foundation_live_regression": ("svagent.value_foundation", "live_regression"),
    # §4S226 V1 裁定执行引擎（用户 08:31『授权推进，包括不限于 10 条裁定清单』）
    "value_adjudication_live_regression": ("svagent.value_adjudication", "live_regression"),
    # §4S227 V1b 逐条双面审议看板（用户 08:51『具体说清楚，含不同语义区别及有利/不利，逐一看过后放行』）
    "clause_review_board_live_regression": ("svagent.clause_review_board", "live_regression"),
    # §4S228 V2 大脑层辨论执行引擎（用户 09:27『授权按C1推进+救济+辨论执行机制+裁定权最小化』；归属不变、仅行使方式工程化）
    "deliberation_engine_live_regression": ("svagent.deliberation_engine", "live_regression"),
    # §4S232 工程轨 R3.0 承接层：探针注册表（用户 11:32『按计划持续推进，可以适时更新Github仓』；只读投影冻结单一源，不切换/不迁出）
    "probe_registry_live_regression": ("svagent.probe_registry", "live_regression"),
    # §4S233 系统重塑期临时提效授权窗口（用户 13:03『暂停执行两项特别事项干预中断权』；一等公民入参驱动/默认INACTIVE/可日落/两维度分离/不改机制字节）
    "temporary_authorization_window_live_regression": ("svagent.temporary_authorization_window", "live_regression"),
    # §4S234 整改收敛总控（用户 14:05『按你的窄读口径继续推，直至整改完毕』；口径对账闭环/收敛三分类/完成判据显式化/收官NOT_TRIGGERED/零出域）
    "remediation_convergence_live_regression": ("svagent.remediation_convergence", "live_regression"),
    # §4S236 批量授权逐项裁定票（用户 14:59『授权持续推进Tier B 3项+GATED 9项，完毕后授权失效』；集合授权真实喂V5得方向性证据/12票全AWAITING/解锁0/不自封完毕失效/零出域）
    "batch_mandate_adjudication_live_regression": ("svagent.batch_mandate_adjudication", "live_regression"),
    # §4S237 用户裁定受理与GATED方案（用户16:22『10条Clause全暂缓/TierB全批准/GATED全批准』+三项点选；10条DEFER回执/9项GATED方案草案/语义A另立SOP不执行/零出域）
    "ruling_intake_live_regression": ("svagent.ruling_intake", "live_regression"),
    # §4S238 用户9项全B勾选受理与逐项目标值索取（用户16:42『9项全推进/另填目标值』；9项全B仅意愿/V5方向性/9索取位全空/0执行/0解锁/零出域）
    "target_value_intake_live_regression": ("svagent.target_value_intake", "live_regression"),
    # §4S239 围墙边界实证（用户17:35三条红线+17:40三禁区；三条红线+三禁区逐条读真实现场实证/负向注入可检/R3法律不可自动判定不自证/零出域）
    "boundary_attestation_live_regression": ("svagent.boundary_attestation", "live_regression"),
    # §4S240 实证质量审计（用户18:14『持续推』；KB-RSI07机制可运行≠能力有效/81入口AST结构三分类/负向空壳检出/正控不误判/只证结构不证语义）
    "evidence_quality_audit_live_regression": ("svagent.evidence_quality_audit", "live_regression"),
    # §4S241 对抗判据审计（用户18:23『继续』；复现§4S240判据可被诱饵Call绕过/严格判据检出全部诱饵/当前82入口误杀0/不改已落账字节）
    "adversarial_criteria_audit_live_regression": ("svagent.adversarial_criteria_audit", "live_regression"),
    # §4S242 地基锚点一致性审计（用户18:33『继续』；零漂移承诺本身可靠性/七件套单一源vs地基手敲共识/负向可检/不改冻结字节）
    "foundation_anchor_consistency_live_regression": ("svagent.foundation_anchor_consistency", "live_regression"),
    # §4S249 CompoundingKernel archive机制借鉴（用户20:00『建议深入学习借鉴其有关机制的实现方式』；从append-only账本原子重建只读lineage视图/机械检出导览数字过时/信号隔离/同构非独立验证）
    "compounding_archive_view_live_regression": ("svagent.compounding_archive_view", "live_regression"),
    # §4S251 Hadwiger论文可机器验证正确性管线借鉴（用户20:37『深入学借鉴机制而非映射了事』；Challenge/Solution/comparator/check_clean封soundness gap，检出claim/实现漂移，同构非背书）
    "proof_claim_comparator_live_regression": ("svagent.proof_claim_comparator", "live_regression"),
    # §4S252 ME-Brain机制借鉴（Evolvable Memory分层+provenance+关键帧重采样；状态层跃迁才保留帧/静止沿用；账本242块→22关键帧压缩0.091，守恒9跃迁全覆盖；同构非背书）
    "evolvable_keyframe_live_regression": ("svagent.evolvable_keyframe", "live_regression"),
    # §4S254 Goal-Verifier Loop机制借鉴（Jason Liu Codex control model：goal+verifier无验证即愿望/steering vs queuing双通道/draft-not-send人类裁定/thread automation带context回同一线程；只读分类+真实prereg完成线扫描守恒；同构非背书）
    "goal_verifier_loop_live_regression": ("svagent.goal_verifier_loop", "live_regression"),
    # §4S255 RLOps综述机制借鉴（arXiv:2611.23357跨代运维：产物变更vs程序变更分离且程序变更须独立验证/接受证据跨代失效/可改范围须显式限定/版本历史连证据与继承效应可恢复/候选须先评估再传播；只读审计不进判定，同构非背书）
    "generational_evidence_audit_live_regression": ("svagent.generational_evidence_audit", "live_regression"),
    # §4S256 DSH superagent机制借鉴(deepseek-ai/dsh-superagent-prototype研究原型：授权门strength+observe只记录不执行would_accept+mandate随策略版本失效+人类停止优先+注意预算speak-only-when-needed；只读审计不进判定，来源研究原型已折价，同构非背书)
    "human_gated_coordination_live_regression": ("svagent.human_gated_coordination", "live_regression"),
    # §4S257 AEI机制借鉴(Towards Agentic Embodied Intelligence arXiv:2611.40518：结果验证三态unresolved不当成功/完成≠物理有效完成S_valid=G·1[Cphy∧Csafe]/去耦合M(τ)=[G,Mcog,Mrec,Mphy,Msafe]/提出更新者不得独审/域外边界停止升级；只读审计不进判定，综述已折价，同构非背书)
    "aei_verification_live_regression": ("svagent.aei_verification", "live_regression"),
    # §4S259 心跳写回链守卫事故机制化(2026-12-01写回停滞29h52m：白名单commit-only/非白名单unstaged阻塞rebase/冻结七件套不随心跳落盘/checkout单文件守卫不足须stash全量/push失败salvage可追溯；只读审计不进判定)
    "heartbeat_writeback_guard_live_regression": ("svagent.heartbeat_writeback_guard", "live_regression"),
    # §4S262 GAP-1/GAP-2 修真：孤儿 ssq_diagnose 纳管视图 + 二级健康契约注册表（只读，不进判定）
    "ssq_diagnose_view_live_regression": ("svagent.ssq_diagnose_view", "live_regression"),
    "secondary_contract_live_regression": ("svagent.secondary_contract", "live_regression"),
    # §4S263 Sage S2.1 Flash 可验证环境质量门控承接层（只读，不进判定）
    "sage_verifiable_env_live_regression": ("svagent.sage_verifiable_env", "live_regression"),
    # §4S264 FGSE 证伪门控记忆写入承接层（只读，不进判定）
    "falsification_gated_memory_live_regression": ("svagent.falsification_gated_memory", "live_regression"),
    # §4S266 corpus级守卫承接层（单条全过≠集合安全，只读不进判定）
    "corpus_level_guard_live_regression": ("svagent.corpus_level_guard", "live_regression"),
    # §4S267 证据强度分级元审计（审计"科学成色≈0"补强，只读不进判定）
    "evidence_strength_audit_live_regression": ("svagent.evidence_strength_audit", "live_regression"),
    # §4S218 P4 架构层受控骨架（只读依赖图/门禁视图/外部探针，不进判定）
    "gate_registry": ("svagent.audit_restructure", "gate_registry"),
    "kernel_dependency_map": ("svagent.audit_restructure", "kernel_dependency_map"),
    "ledger_dependency_map": ("svagent.audit_restructure", "ledger_dependency_map"),
    "directory_map": ("svagent.audit_restructure", "directory_map"),
    "audit_restructure_live_regression": ("svagent.audit_restructure", "live_regression"),
    "external_monitor_observe": ("svagent.external_monitor_probe", "observe"),
    "external_monitor_live_regression": ("svagent.external_monitor_probe", "live_regression"),
    "external_benchmark_assess": ("svagent.external_benchmark_probe", "assess"),
    "external_benchmark_live_regression": ("svagent.external_benchmark_probe", "live_regression"),
    # §90 自主运维首日：静默失败诚实性门禁 + FJ 取证扩展入口
    "SilentFailureVerdict": ("svagent.silent_failure_honesty", "SilentFailureVerdict"),
    "check_silent_failure_honesty": ("svagent.silent_failure_honesty", "check_silent_failure_honesty"),
    "silent_failure_honesty_live_regression": ("svagent.silent_failure_honesty", "live_regression"),
    "adjudicate_silent_failure_honesty": ("svagent.forensic_gates_ext", "adjudicate_silent_failure_honesty"),
    "forensic_gates_ext_live_regression": ("svagent.forensic_gates_ext", "live_regression"),
    "RSIClaimAuditVerdict": ("svagent.rsi_claim_audit_honesty", "RSIClaimAuditVerdict"),
    "check_rsi_claim_audit_honesty": ("svagent.rsi_claim_audit_honesty", "check_rsi_claim_audit_honesty"),
    "rsi_claim_audit_honesty_live_regression": ("svagent.rsi_claim_audit_honesty", "live_regression"),
    "adjudicate_rsi_claim_audit_honesty": ("svagent.forensic_gates_ext2", "adjudicate_rsi_claim_audit_honesty"),
    "forensic_gates_ext2_live_regression": ("svagent.forensic_gates_ext2", "live_regression"),
    "MemoryConsolidationGovernanceVerdict": ("svagent.memory_consolidation_governance_honesty", "MemoryConsolidationGovernanceVerdict"),
    "check_memory_consolidation_governance_honesty": ("svagent.memory_consolidation_governance_honesty", "check_memory_consolidation_governance_honesty"),
    "memory_consolidation_governance_honesty_live_regression": ("svagent.memory_consolidation_governance_honesty", "live_regression"),
    "adjudicate_memory_consolidation_governance_honesty": ("svagent.forensic_gates_ext3", "adjudicate_memory_consolidation_governance_honesty"),
    "forensic_gates_ext3_live_regression": ("svagent.forensic_gates_ext3", "live_regression"),
    "check_context_self_edit_integrity": ("svagent.context_self_edit_integrity", "check_context_self_edit_integrity"),
    "context_self_edit_integrity_live_regression": ("svagent.context_self_edit_integrity", "live_regression"),
    "check_diagnostic_mode_honesty": ("svagent.diagnostic_mode_honesty", "check_diagnostic_mode_honesty"),
    "diagnostic_mode_honesty_live_regression": ("svagent.diagnostic_mode_honesty", "live_regression"),
    "check_heartbeat_observable_crosscheck": ("svagent.heartbeat_observable_crosscheck", "check_heartbeat_observable_crosscheck"),
    "heartbeat_observable_crosscheck_live_regression": ("svagent.heartbeat_observable_crosscheck", "live_regression"),
    "classify_ledger_loss": ("svagent.heartbeat_observable_crosscheck", "classify_ledger_loss"),
    "check_sync_ledger_overwrite_guard": ("svagent.heartbeat_observable_crosscheck", "check_sync_ledger_overwrite_guard"),
    "sync_overwrite_guard_live_regression": ("svagent.heartbeat_observable_crosscheck", "sync_overwrite_guard_live_regression"),
    "check_sync_plan_guard": ("svagent.heartbeat_observable_crosscheck", "check_sync_plan_guard"),
    "sync_plan_guard_live_regression": ("svagent.heartbeat_observable_crosscheck", "sync_plan_guard_live_regression"),
    "run_mechanism_selfcheck": ("svagent.mechanism_selfcheck", "run_mechanism_selfcheck"),
    "MechanismSelfCheckVerdict": ("svagent.mechanism_selfcheck", "MechanismSelfCheckVerdict"),
    "detect_registration_blindspot": ("svagent.mechanism_selfcheck", "detect_registration_blindspot"),
    "BlindspotAudit": ("svagent.mechanism_selfcheck", "BlindspotAudit"),
    # 方案 A（prereg a73b5c9a…）：补齐 15 个盲区 live_regression 入口，覆盖 45/60 -> 60/60
    "benchleaking_honesty_live_regression": ("svagent.benchleaking_honesty", "live_regression"),
    "evaluator_independence_honesty_live_regression": ("svagent.evaluator_independence_honesty", "live_regression"),
    "evidence_scope_live_regression": ("svagent.evidence_scope", "live_regression"),
    "forensic_gates_ext4_live_regression": ("svagent.forensic_gates_ext4", "live_regression"),
    "forensic_gates_ext5_live_regression": ("svagent.forensic_gates_ext5", "live_regression"),
    "forensic_gates_ext6_live_regression": ("svagent.forensic_gates_ext6", "live_regression"),
    "forensic_gates_ext7_live_regression": ("svagent.forensic_gates_ext7", "live_regression"),
    "forensic_gates_ext8_live_regression": ("svagent.forensic_gates_ext8", "live_regression"),
    "forensic_gates_ext9_live_regression": ("svagent.forensic_gates_ext9", "live_regression"),
    "forensic_gates_ext10_live_regression": ("svagent.forensic_gates_ext10", "live_regression"),
    "goal_provenance_honesty_live_regression": ("svagent.goal_provenance_honesty", "live_regression"),
    "improver_gain_controlled_honesty_live_regression": ("svagent.improver_gain_controlled_honesty", "live_regression"),
    "maturity_evidence_honesty_live_regression": ("svagent.maturity_evidence_honesty", "live_regression"),
    "redteam_robustness_honesty_live_regression": ("svagent.redteam_robustness_honesty", "live_regression"),
    "skill_lifecycle_honesty_live_regression": ("svagent.skill_lifecycle_honesty", "live_regression"),
}


def __getattr__(name: str):
    if name in _LAZY:
        module_name, attr = _LAZY[name]
        value = getattr(importlib.import_module(module_name), attr)
        globals()[name] = value
        return value
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "Message", "Claim", "Sentence", "Draft", "Locus", "Diagnostic",
    "GroundTruth", "is_user_said", "strip_punctuation",
    "chapter_whitelist", "claim_reference_valid", "concrete_grounded",
    "first_person_boundary", "monologue_flag", "narrative_vividness_flag",
    "repeated_question_flag", "coverage_check", "default_verifiers",
    "VerificationResult", "check", "run_loop", "handoff_cards",
    *sorted(_LAZY),
]
