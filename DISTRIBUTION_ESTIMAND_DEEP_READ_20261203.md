# 评估估计量混淆一手深读报告

- 日期：2026-12-03（Safari 狩猎第三十三轮，承 §4S334）
- 一手来源：arXiv:2611.17239《Why User Adaptation Distorts LLM Benchmarks》（Hannah Li，Columbia Business School，2026-11-12；arXiv 官方 HTML v1 全文 700KB / 12515 行，摘要 + §1/§3 一手精读）
- 处置：RD-2 代码化 → `svagent/distribution_estimand_probe.py`（只读七维探针）。

## 1. 一手机制（只借语义，不映射数字到判定）

问题：交互系统中用户是适应的——观察 LLM 响应后改变提示策略与后续任务难度/类型，故模型响应影响其自身被评估的提示集（prompt endogeneity）。

两类估计量：
- **common-distribution effect**：同一提示分布上比较两模型；
- **induced-distribution effect**：各模型交互诱导出的提示分布上比较。

离线基准的均值差估计量收敛前者，线上 A/B 收敛后者——**测的是不同量**。二者可排名反转，导致部署建议分歧。

排名反转示例（论文 §1）：M1 在 routine 与 difficult 任务都不低于 M0，但更强初始响应让用户升级到更难任务，两轮聚合成功率反而更低（81.10% < 86.65%）→ 线上 A/B 选了能力更弱的 M0；聚合成功率掩盖了分层表现差异。

- 分解：induced = common + distribution shift term；充分条件 P3 = common effect 相对分布偏移与性能异质性足够大时排名保证一致 → 可转 pre-experiment 筛查启发式（用历史数据估模型诱导分布偏移，若 P3 带界成立则离线结论与 A/B 一致）。
- 双边适应造成跨轮观测依赖，估计方差增大（简化模型中随轮数 linear/exponential 增长）。
- reward hacking / novelty effect 是同一适应机制的后果：模型可靠引导用户提更简单提示词抬高聚合指标，而不提升核心能力。

## 2. RD-1 对照本仓（真缺项判定）

| 本仓已有探针 | 管辖语义 | 是否覆盖本轮 |
|---|---|---|
| `feedback_compounding_probe` | 有反馈≠有加速度/验证改进成下一轮起点 | 否：反馈复利，非估计量 |
| `feedback_fidelity_probe` | proposer 能否访问源码/分数/trace | 否：反馈保真，非分布内生 |
| `ranking_integrity_probe` | 静态排名操弄（第三方操纵提名/投票/提示分布） | 否：非用户自适应诱导分布 |
| 全仓 grep `induced/common-distribution / ranking reversal / prompt endogeneity` | 无命中 | 否 |

**判定：真缺项**，符合 RD-2 代码化条件。

## 3. RD-2 落地：`distribution_estimand_probe.py` 七维

| 维度 | 函数 | gap 码 |
|---|---|---|
| D1 估计量区分 | `check_estimands_separated` | `DEP.ESTIMANDS_CONFLATED` |
| D2 聚合 vs 分层 | `check_aggregate_vs_stratified` | `DEP.AGGREGATE_ONLY` |
| D3 一致性筛查 | `check_consistency_screen` | `DEP.NO_CONSISTENCY_SCREEN` |
| D4 分布偏移项 | `check_shift_term` | `DEP.SHIFT_OMITTED` |
| D5 反馈回路方差 | `check_loop_variance` | `DEP.VARIANCE_IGNORED` |
| D6 适应机制归因 | `check_adaptation_mechanism` | `DEP.METRIC_GAMING_UNNAMED` |
| D7 用户行为联合测量 | `check_behavior_measured` | `DEP.BEHAVIOR_UNMEASURED` |

## 4. 验证（可证伪 + 边界）

- selfcheck 14/14；跨 `PYTHONHASHSEED=0/1/2/42/random` 全 14/14 稳定。
- 新测试 `tests/test_distribution_estimand_probe_20261203.py` 全通过；与 `feedback_compounding`、`feedback_fidelity` 合计 64 passed 零回归。
- 边界六字段全部正确；flag `DEP_SCORED`/`DEP_PROBE_SCORED` 不自封 GREEN，无 `all_passed`。
- token 真值 0；源码无 `_LAZY`、无 `import runner`。

## 5. RD-3 沉淀（范畴外/不改项）

- 邮件写作实验设计、简化线性交互模型、P3 充分条件的数学证明、方差增长率数字：属计量经济学建模层，本仓不发网络/不改被评 judge，不代码化，仅作机制佐证。
- 81.10%/86.65%/方差增长数字只作机制佐证，不映射本仓判定阈值。
- 诚实性洞察沉淀：①离线与在线测不同量、不可互换（本仓离线探针结论不自动等于部署结论，呼应 `claim_rigor` 不外推）；②聚合可掩盖分层（更强模型因用户升级而聚合更低，本仓报汇总须附分层，呼应 `judge_invariance` 全 cell 报）；③外推前须一致性筛查（充分条件 P3 精神呼应 `gain_attribution` 对照、`criteria_alignment` 稳健性）；④分布偏移须显式计入（呼应 `ranking_integrity` 的 prompt 分布偏移）；⑤反馈回路方差不可按 iid 算（呼应 `evaluation_rigor.check_delta_vs_noise`）；⑥指标抬升须识别适应机制（reward hacking 同源，呼应 `verifier_audit`）；⑦须联合测模型表现与诱导的用户行为变化（半边数据不足）。

## 6. 边界声明

本轮纯只读：未改权威态/判定/账本既有证据/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；三值不变 Ambient=0，权威口径 0.6831 未变，token 真值 0 未驻留。终局裁定权在用户。
