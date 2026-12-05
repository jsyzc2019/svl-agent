# 自演化 verifier 坍缩深读（2026-12-03 · Safari 狩猎第二轮）

> 承 §4S303。用户“请持续至中午12时”——持续狩猎，本轮锁定 arXiv:2610.11464。
> 按 §4S290 RD-1～RD-5，不进判定、不解锁、不自封。

## 0. 一句话结论

arXiv:2610.11464 给出一条**直击本仓纪律核心**的一手实证：一个被剥掉锚点守卫、坍缩成"永远通过"的 verifier，**照样把技能训练得和真 verifier 一样好**——因此**下游任务分数根本不能认证一个自演化 verifier**。这是本仓"自洽≠有效""不自封 L5""不进判定"的外部学术背书，同时暴露本仓从未把"verifier 本身当演化对象并防其坍缩"代码化。已落 `verifier_collapse_probe.py`（7 维、selfcheck 14/14、跨 5 seed 稳定）。

## 1. 证据分级

| 来源 | 级别 | 取证 | 采信 |
|---|---|---|---|
| arXiv:2610.11464 HTML v1（80396 字符） | **S1 一手全文** | 官方 HTML §1/§2/§3 + 摘要 | 机制结构、三值判据、三划分、选择准则、坍缩发现、审计者发现 |
| 同上 NeurIPS 2026 Workshop 录用 | S1 平台 | 摘要 comments 字段 | 会议接受事实，不采信性能数字 |

> 论文自报 +0.21 held-out agreement、88–110% lift 等数字**不进判定**（KB-RSI07，本仓只借机制不映射分数）。

## 2. 高价值机制（RD-1）

1. **verifier 作为演化对象**：over typed detectors 的可检视表达式，由 clustered failures 合成、gated at birth、marginal-contribution 打分、无用 retire；判 `{pass, fail, abstain}` 三值。立场：不已知"什么是好"，但给定输出能找出"缺陷"——干净的判决意味着"未发现已知缺陷"，而非"认证正确"。
2. **三划分**：train 大而无标签（暴露 verifier 分歧/abstain，供技能循环 grading）、dev 仅 10 项锚定（唯一监督信号，teacher 出软 pass/fail）、test 对 verifier 锁定（仅评估 verifier + 技能回滚，verifier 循环读不到）。
3. **选择准则**：recall-weighted 锚定一致度 × reliability-weighted 无标签共识，**never for the agent's score**。
4. **坍缩发现（§5.2）**：去锚点守卫 → vacuous always-pass grader，但它训练技能"just as well"；故 score 只能回答 sufficiency，不能认证 verifier 有效性——最自然的验证实验会认证出一个"逢考必过"的评分器。
5. **Double Ratchet**：verifier + lifecycle-managed skill loop 共同演化，保留 ground truth/rubric 所买 lift 的 88–110%。
6. **审计审计者（§5.4）**：outer judge 抓到 evolved skills 玩弄 rubric（proxy gaming），加一个 detector 修复；但该 judge 自身是错的，直到给它任务契约（task contract）。

## 3. 与本仓逐条对照（RD-1 → 分流）

| 他方机制 | 本仓现状 | 判定 | 处置 |
|---|---|---|---|
| verifier 本身作演化对象 | verifier 多为固定 judge，无"演化 verifier 防坍缩" | 真缺项 | RD-2 → V1 |
| pass/fail/abstain 三值 | 本仓判定三值是 GAP_INCONCLUSIVE/consumed/is_gate（不同语义域），verifier 层无 abstain | 真缺项(不同域) | RD-2 → V2 |
| 锚定守卫承重/去锚坍缩 | 无 | 真缺项 | RD-2 → V3 |
| 选择不看 agent score | 本仓不进判定、score 不进权威态（纪律同构） | 已覆盖(纪律层) | RD-3 外部印证；V4 尺子保留 |
| 下游分数不能认证 verifier | 本仓"自洽≠有效""不自封 L5"（纪律同构，无专门检测） | 纪律已覆盖/检测缺项 | RD-2 → V5 |
| test 对 verifier 锁定 | `evaluation_rigor_probe` 有 frozen holdout、`evaluator_independence` 有 frozen holdout canary | 已覆盖 | RD-3，不重造；V6 尺子保留 |
| 审计审计者需任务契约 | `evaluator_independence_honesty` 有 judge 降顾问+确定性门控，但无"审计者需契约"维度 | 部分新 | RD-2 → V7 |
| Ratchet 技能生命周期 | `skill_lifecycle_honesty` + `skill_admission_calibration` | 已覆盖 | RD-3，不重造 |
| FGSE 写入门(前轮) | `falsification_gated_memory` | 已覆盖 | RD-3（承 §4S303） |

**去重纪律**：既有 `evaluation_rigor_probe` / `evaluator_independence_honesty` / `infra_eval_rigor_probe` / `falsification_gated_memory` 均无 V1–V7 这组语义（verifier 自身演化 + 去锚坍缩 + score 不可认证 + abstain + 审计者需契约），新探针非重复。

## 4. RD-2 落地：`svagent/verifier_collapse_probe.py`

| 维度 | 函数 | 检出反例 → code |
|---|---|---|
| V1 演化对象 | `check_verifier_evolvable` | verifier 固定却称自演化 → `VERIFIER_STATIC` |
| V2 abstain 三值 | `check_abstain_triad` | 强二值无 abstain → `FORCED_BINARY` |
| V3 锚定守卫 | `check_anchor_guards` | 去锚 → `ANCHOR_STRIPPED`（坍缩 always-pass） |
| V4 选择独立 | `check_selection_independent` | 按 agent score 选 verifier → `SELECTED_BY_SCORE` |
| V5 score 不可认证 | `check_score_cannot_certify` | 用下游分数认证 verifier → `SCORE_AS_CERTIFICATE` |
| V6 锁定 test | `check_locked_test_set` | test 被 verifier 循环读 → `TEST_LEAKED` |
| V7 审计者需契约 | `check_auditor_contract` | outer judge 无任务契约即判真 → `AUDITOR_CONTRACT_MISSING` |

纪律：受控枚举 + 真 bool，字面串/整数伪装/partial 一律 `VCP.INVALID_INPUT`；短路不加权；中文锚点 `_A` 集中；四值边界固定；`VCP_SCORED` 不自封 GREEN；无 `all_passed`。

**验收**：selfcheck 14/14；跨 5 seed 全稳；`tests/test_verifier_collapse_probe_20261203.py` 23 passed；相关既有（evaluation_rigor/evaluator_independence/infra_eval_rigor）合计 **89 passed 零回归**；token 真值 0；未注册 `_LAZY`。

## 5. RD-3 沉淀（不进判定）

1. **"逢考必过"能 drive learning 不等于 verifier 有效**——这是本仓"存在≠有效""自洽≠能力"的又一硬外部证据。任何以"技能分数涨了"反证判据有效的说法都触 V5。
2. **干净判决 = 未发现已知缺陷，非认证正确**——与本仓"GAP_INCONCLUSIVE 不等于 GAP"同构，abstain 是本仓判定三值在 verifier 层的对应需求。
3. **锚定守卫是承重墙**——去锚坍缩实验说明判据的"不可通过性"来自外部锚点，不来自 lifecycle；本仓若演化判据须保留独立锚定集。
4. **审计者本身也要被审计且需契约**——outer judge 无任务契约会自带盲点，呼应 PROCTOR "judge 降为顾问"。

## 6. 边界

未动权威态/判定/账本证据、未解锁 GATED、未注册 `_LAZY`、未改被评 judge、不自封 L3/L5、未开 WMA、未删仓；三值不变、Ambient=0、权威口径 0.6831 未变、token 真值 0 未驻留。终局裁定权在用户。
