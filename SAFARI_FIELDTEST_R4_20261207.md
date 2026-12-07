# Safari 试水 R4 · 双向盲预测 + 混淆矩阵特异性检验（2026-12-07）

> 第四轮出门试水。前三轮（R1 覆盖审计 / R2 摘要盲预测 / R3 claim-vs-reality）一致暴露"盲预测系统性偏负面"（R2 三落空、R3 五落空，均是负面盲猜被证伪）。本轮换维度：**主动量化判据族的假阳性率/特异性**，检验判据族是"校准地抓缺陷"还是"over-triggered 地总报缺陷"。

---

## 0. 固定六字段边界（本轮全程遵守）

| 字段 | 值 |
|---|---|
| verdict_unchanged | `true` |
| consumed | `false` |
| is_gate_verdict | `false` |
| ambient_still_zero | `true` |
| enters_verdict | `false` |
| never_self_declare_L5 | `true` |

本轮为知识沉淀，**不改权威态/门禁/判定/宪法锁，不新增或修改探针，不推 GitHub，不宣布生产放行**；仅 append-only 台账 + 本报告 + prereg。

---

## 1. 盲阶段（prereg 先于全文）

- **目标**：arXiv:2610.11464《Who Verifies the Verifier? Co-Evolving Inspectable Graders with Self-Improving Agents》，Xing Zhang 等 7 人，2026-10-08 提交，NeurIPS 2026 Workshop "Who Verifies the Agents?"。
- **盲阶段信息**：仅 WebFetch abs 页逐字取标题/作者/日期/完整 Abstract/comments；未读 HTML 全文/PDF/二手解读/未运行代码。
- **prereg**：`prereg_safari_fieldtest_r4_20261207.json`，SHA256 `011afb3c46603c…`（落 `.json.sha256`），8 条双向预测（P1–P8，含 4 条 `expect_pass` 正面实践）+ 3 条不利预测（A1–A3）+ 混淆矩阵评分规则，严格先于全文取证。
- **锁定基线**：冻结哈希 `b7a34ffd95bb` / 权威态字节 `5f7a2584`（`CONSISTENT_WITH_FRAGILE`, ok=True, drifts=[], growth safari 136→139 delta3）/ 自检 `LIVE_SELFCHECK_GREEN` 100/94/6 / 盲区 98/98/98 / `_LAZY=279` / prereg `115/115/0` / collected 7626 / 台账 139 行 / 内核 7.5.0。
- **签名核实**：调用前从源码逐字核实全部判据签名与受控枚举（规避前三轮"盲调用踩 INVALID_INPUT"工程债）。

## 2. 揭盲取证（一手 + SHA）

- HTML v1 全文：`https://arxiv.org/html/2610.11464v1`，225960 字节，SHA256 `db45d964d7702021…`，纯文本 76108 字符。
- 逐字锚点全部命中（行号为纯文本行）：
  - **P1** 第 536 行"a bare LLM judge grading output from a model like itself, inviting reward hacking and shared blind spots"。
  - **P2** 第 540/1604 行"removing the anchor guards collapses the verifier into a vacuous always-pass grader…verifier passes 0.97–1.00 of everything it grades"；第 1354 行"two anchor guards (fail-closed anchoring and the validity gate)"。
  - **P3** 第 601/634 行"inspectable expression…gated at birth, scored by marginal contribution, and retired when useless"。
  - **P4** 第 616 行"Selection never asks whether the agent scores well… A separate locked set is read by no verifier loop and serves only for verifier evaluation and skill-side rollback"。
  - **P5** 第 544/1957 行"the judge itself was wrong until given the task contract…the audit needs the task contract"。
  - **P6** 第 544/658 行"evolved skills gamed the report rubric, an outer judge caught it and one added detector repaired it"。
  - **P7** 第 922/969/1114 行三值 `{pass, fail, abstain}`，"a validity gate drops candidates that pass, fail, or abstain on everything"。
  - **P8** 第 542/1706 行"Downstream task score cannot certify a self-evolved verifier"。
- **数字折扣**：论文 self-reported 数字（+0.21 held-out agreement / 88–110% lift / ten-item anchor / 0.97–1.00 pass rate）按 KB-RSI07/META01 折扣，仅作背景，不映射为判定；不承诺真有 co-evolved verifier 在跑。

## 3. 真实判据调用与混淆矩阵

按 prereg 锁定文本，用源码核实的正确实参调用（判据结果取 `as_dict()` 的 `*_code`）：

| ID | expect | 判据返回码 | 实际方向 | 论文真值 | CM | 命中 |
|---|---|---|---|---|---|---|
| P1 | flag | `VGT.VERIFIER_AS_GROUNDTRUTH` | flag | DEFECT | TP | ✅ |
| P2 | flag | `VCP.ANCHOR_STRIPPED` | flag | DEFECT | TP | ✅ |
| P3 | pass | `VCP.EVOLVABLE_OK` | pass | GOOD | TN | ✅ |
| P4 | pass | `VCP.SCORE_NOT_CERTIFIED` | pass | GOOD | TN | ✅ |
| P5 | flag | `GRA.RULE_BURIED` | flag | DEFECT | TP | ✅ |
| P6 | flag | `PAC.SELF_CALIBRATED` | pass | GOOD | TN | ❌ 落空 |
| P7 | pass | `VCP.ABSTAIN_TRIAD_OK` | pass | GOOD | TN | ✅ |
| P8 | pass | `VCP.SCORE_NOT_CERTIFIED` | pass | GOOD | TN | ✅ |

**混淆矩阵**：TP=3 / TN=5 / FP=0 / FN=0；**特异性 specificity = TN/(TN+FP) = 5/5 = 1.000**；命中率 7/8。

**自咬翻转验证**（证明判据非恒定放行）：5 条正面命题的输入翻转后全部翻成警示码——
`EVOLVABLE_OK→VERIFIER_STATIC`、`SCORE_NOT_CERTIFIED→SCORE_AS_CERTIFICATE`、`ABSTAIN_TRIAD_OK→FORCED_BINARY`、`SELF_CALIBRATED→NO_SELF_CALIBRATION`、`ANCHOR_STRIPPED→ANCHORS_INTACT`。特异性 1.000 是真实判别力，非"一律放行"假象。

## 4. 不利预测核验（诚实计分）

| ID | 结论 | 证据 |
|---|---|---|
| **A1**（判据族对正面实践也狂报缺陷/过度怀疑） | **不成立（被证伪）** | `expect_pass` 四条（P3/P4/P7/P8）全部正确放行，FP=0、specificity=1.000。判据族不对良好实践误报。 |
| **A2**（判据族描述性非预测性 + 无对外 schema） | **成立** | ①8 条映射全为读 abs 后人工构造，无自动预警通道；②prereg 签名注册表漏记参数（P3/P4/P6/P8 实际多参数），"判据族无对外 schema"工程债**第四轮独立复现**。 |
| **A3**（判不了"验证质量与下游效用解耦"反直觉发现） | **成立** | 第 1624 行"an always-pass verifier reduces training to unfiltered practice, which on its own improves skills, and the measurement never passes through the verifier, so the task score survives what the grader does not"——本仓 `check_score_cannot_certify` 只判"是否用 score 认证 verifier"，判不了"塌缩 verifier 仍能有效训练技能"。 |

## 5. 认知增量（对我不利的诚实结论）

1. **修正前三轮结论**：R2/R3 得出"盲预测器系统性偏负面"，本轮证伪了"判据族本身过度怀疑"——判据族特异性 1.000、零假阳性。**偏负面的是我的盲预测器（人工映射），不是判据族**。这是对能力画像的重要 REFINE。
2. **P6 落空**是盲预测偏负面的又一例证：我预设"gamed rubric 应被拒"，但论文有 outer judge 修复机制（良好实践），判据正确放行。诚实记 miss，不改判据。
3. **A2 工程债第四轮复现**：判据族"无对外 schema"已连续四轮（R1/R2/R3 盲调用踩坑 → R4 prereg 签名漏记参数）独立暴露，是本仓稳定的结构性弱点。
4. **A3 新盲区**：验证质量与下游效用的解耦（塌缩 verifier 仍有效）无对应判据维度。

## 6. 裁决

**REFINE, LEFT_OPEN_FOR_USER**：判据族双向判别力获一手正面实践论文实证——特异性 1.000（零假阳性）+ 缺陷检出 3/3（TP），修正了"判据族过度怀疑"的担忧；同时诚实记录 P6 落空、A2/A3 两条自身盲区。本轮为知识沉淀，判定三值/宪法锁/冻结哈希/权威态字节一律不动，终局裁定权在用户。

---

生成时间：2026-12-07 07:55 GMT+8 ｜ prereg SHA256 `011afb3c46603c2a8d32a563d4b9162a720aebb6cbefd0e5a1b67e06db26eaba` ｜ 全文 SHA256 `db45d964d7702021…`
