# EGE 证据治理采纳门一手深读（零缺项反向自检轮）

- 日期：2026-12-03（Safari 狩猎第三十五轮，承 §4S336）
- 一手来源：arXiv:2611.16378《Evidence-Governed Adoption of Self-Generated Updates in Autonomous AI Agents》（EGE，Subodh Lonkar，2026-11-12；arXiv 官方 abs 一手摘要全文精读）
- 裁决：**RD-3 零缺项沉淀（六机制已被本仓同构覆盖）**，不落新探针。
- 本轮性质：对"零缺项反向纪律"的反向自检——主动找高度重叠的高价值论文，验证去重纪律扎实、坚决不"为代码化而代码化"。

## 1. 一手机制（只借语义）

自改进 agent 能改提示词/记忆/工具/工作流/策略，但"生成一个看似合理的修改"≠"值得长期采纳"：候选选择是自适应的、评估器可能不完美、局部增益可能隐藏相对早期基线的退化。EGE 的采纳门：
1. 候选生成与确认采纳分离；
2. 冻结候选在新鲜配对审计上评估；
3. 预设主目标上须有有意义改进；
4. 通过参考相对非劣测试保护已声明能力；
5. 有界灰度发布前施加治理约束；
6. evaluator-calibrated 同时下界构造（候选级 Hoeffding 界 + 独立校准样本比较操作评估器与预设参考程序）；参考替换经 bridge tests、版本 lineage 累积退化界、审计规划条件（效应量裕度/样本量/接受概率）。
- 明确声明保证的条件性（有界配对分数、新鲜采样、有效参考构念、声明评估分布），不确立普适安全或任意分布偏移鲁棒性。Monte Carlo 压力测试是风格化统计实验，非部署 agent 评估。

## 2. RD-1 对照本仓（六机制全覆盖）

| EGE 机制 | 本仓已有探针 | 覆盖 |
|---|---|---|
| 生成/采纳分离 + 评估器校准 | `improver_gain_controlled_honesty`（匹配预算/共享起点/评估器独立/增益混淆） | ✓ |
| 冻结候选 + 新鲜配对审计 | `generational_evidence_audit.check_evidence_generational_validity/check_change_acceptance` | ✓ |
| 参考相对非劣/保护旧能力 | `gain_attribution_probe.check_residual_upperbound`（残差上界非证据）、`improver_gain_controlled` | ✓ |
| 评估器乐观偏差校准 | `verifier_audit_probe`（乐观验证器审计，本会话新落）、`evaluator_independence_honesty` | ✓ |
| 全局错误预算/Hoeffding 界 | `gain_attribution_probe.check_significance_gate`（配对显著性门槛）、`evaluation_rigor_probe.check_delta_vs_noise` | ✓ |
| 版本 lineage/bridge tests | `generational_evidence_audit.check_version_history` | ✓ |
| 有界灰度 + 保证条件性披露 | `maturity_evidence_honesty`、`verification_boundary_honesty`、`claim_rigor_probe` | ✓ |

## 3. 反向自检结论

本轮主动选取与本仓高度重叠的高价值论文（EGE 与本仓自改进诚实性家族几乎同构），确认去重纪律有效：六机制全部可映射到已有探针，**不落新探针**。这验证了"零缺项反向纪律"不是口号——即使论文质量高、机制可代码化，只要本仓已覆盖就坚决沉淀而非重造，避免"又一个探针=又进步"的错觉。

## 4. 沉淀的诚实性洞察（与既有探针互证）

1. 采纳门保证是条件性的——本仓任何"保证/安全"声明须附前提（呼应 `verification_boundary_honesty`、`claim_rigor`）。
2. 评估器乐观偏差须用独立校准样本估计，不能自证（呼应 `verifier_audit`、`evaluator_independence`）。
3. 局部增益须过参考相对非劣才采纳——本仓不因单指标涨就采纳（呼应 `improver_gain_controlled`、`gain_attribution`）。
4. Monte Carlo 压力测试 ≠ 部署评估——本仓区分风格化实验与真实证据（呼应 `maturity_evidence_honesty`）。

## 5. 边界声明

本轮零代码化、零新探针、零测试改动；未改权威态/判定/账本既有证据/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；三值不变 Ambient=0，权威口径 0.6831 未变，token 真值 0 未驻留。终局裁定权在用户。
