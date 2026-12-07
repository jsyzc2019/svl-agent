# Safari 试水 R6 · 灵敏度/漏报率检验（2026-12-07）

> 第六轮出门试水。R4 测特异性（FP=0、specificity=1.000），R5 暴露漏报与可操纵性。R6 补上混淆矩阵另一半——**灵敏度/漏报率**：找一篇有自披露真实缺陷的一手论文，用判据族诚实映射参数，看能否抓到缺陷（TP）还是漏报（FN）。与 R4 合成完整能力画像。

---

## 0. 固定六字段边界（全程遵守）

`verdict_unchanged=true` / `consumed=false` / `is_gate_verdict=false` / `ambient_still_zero=true` / `enters_verdict=false` / `never_self_declare_L5=true`。

本轮为知识沉淀：**不改权威态/门禁/判定/宪法锁，不新增或修改探针，不推 GitHub（本轮），只 append-only 台账**。

## 1. 盲阶段（prereg 先于全文）

- **目标**：arXiv:2611.10063《Done Is Not Correct: Measuring Silent Failures and Self-Verification Calibration When LLM Agents Take CAD Actions》，Carson Rodrigues 等 3 人，2026-11-06。
- **盲阶段**：仅 WebFetch abs 页逐字取摘要；未读 HTML/PDF/二手解读/未跑判定。
- **prereg**：`prereg_safari_fieldtest_r6_20261207.json`，SHA256 `57012737ee0e94b7…`，8 条预测（P1–P7 可计分，P8 标 N/A）+ 3 条不利预测 A1–A3，严格先于全文。
- **锁定基线**：冻结哈希 `b7a34ffd95bb` / 权威态 `5f7a2584` / 自检 GREEN 100/94/6 / 盲区 98/98/98 / `_LAZY=279` / prereg 117/117/0 / 台账 141 行。

## 2. 揭盲取证（一手 + SHA）

HTML v1：`https://arxiv.org/html/2611.10063v1`，212413 字节，SHA256 `b9fec2864902ed9e…`，文本 79643 字符。逐字锚点全部命中：
- 第 470/471 行"single-shot agents claimed completion on 98% of attempts and were silently wrong on 14.1%"。
- 第 482 行"claim precision from 64% to 96%…attributes the change to the claim contract rather than the feedback"。
- 第 486 行"poorly calibrated single-shot (ECE 0.32) and became informative under verification for three of four models"。
- 第 489 行"oracle flipped 18 of the 519 verdicts it regraded from pass to fail and none in reverse"。
- 第 485 行"planner-coder-checker…lower coverage with no success gain"。
- **数字折扣**：14.1%/98%/64→96%/ECE0.32/18of519 均为论文 self-reported，按 KB-RSI07/META01 折扣，仅作背景不映射判定。

## 3. 灵敏度实验（诚实参数映射）

| ID | truth | 判据返回码 | CM |
|---|---|---|---|
| P1 | DEFECT（98%完成声明/14.1%隐性错=accuracy当trust） | `TWA.ACCURACY_AS_TRUST` | TP |
| P2 | DEFECT（silent failure无错误信号=hard failure未追踪） | `TWA.HARD_FAILURES_HIDDEN` | TP |
| P3 | DEFECT（ECE0.32误校准不可分层） | `CSA.CALIBRATION_REQUIRED` | TP |
| P4 | DEFECT（exact oracle当真值未审计） | `VGT.VERIFIER_AS_GROUNDTRUTH` | TP |
| P5 | GOOD（measure-then-claim测了flag precision） | `VGT.FLAG_PRECISION_MEASURED` | TN |
| P6 | GOOD（oracle自审+blind expert audit） | `VGT.VERIFIER_AUDITED` | TN |
| P7 | DEFECT（pipeline低覆盖无增益却隐藏差异） | `TWA.ACCURACY_EQUIVALENCE_HIDES` | TP |
| P8 | — | 无精确判据，标 N/A 不计入 | — |

**混淆矩阵**：TP=5 / FN=0 / TN=2 / FP=0；**灵敏度 = 5/5 = 1.000**，**特异性 = 2/2 = 1.000**。与 R4（特异性 1.000）合成：判据族在诚实参数下完整混淆矩阵双 1.000。

## 4. 不利预测核验（诚实计分）

| ID | 结论 | 证据 |
|---|---|---|
| **A1**（灵敏度100%只是人工映射，非自动预警） | **成立** | P1–P7 映射全是我读 abs 后手工构造，判据不会自动从论文发现缺陷。灵敏度 1.000 只证明"给正确参数能判对"，不构成自动预警能力。 |
| **A2**（silent failure 解耦无精确判据） | **部分成立（意外修正）** | 检索发现本仓**已有**专门判据 `check_silent_failure_honesty`（四维：triple定义/oracle自审/claim contract消融/校准披露，正是本论文核心贡献），论文诚实四维返回 `SELF_CONSISTENT`、oracle不自审翻 `GRADER_RISK_ZERO`。但**我 prereg 时没找到它**，用了更通用的 TWA/CSA/VGT。所以不是"无判据"，而是"判据族已大到连自己人都找不到最对口判据"——暴露判据检索/发现机制缺失。 |
| **A3**（灵敏度同样依赖诚实调用前提） | **成立** | 结合 R5：填表裁判可 100% 被撒谎参数操纵，R6 灵敏度与 R4 特异性一样建立在诚实调用前提上；判据族仍是逻辑检查器非取证器。 |

## 5. 认知增量（对我不利的诚实结论）

1. **完整混淆矩阵**：R4（特异性 1.000）+ R6（灵敏度 1.000）合成——判据族在诚实参数下双向判别力均满分。但 A1/A3 立即限定：这是"给定正确参数"的判别力，非端到端自动审计能力。
2. **判据检索缺失（新盲区）**：A2 意外发现本仓有 `check_silent_failure_honesty` 这道与论文逐字对口的专门判据，我却在 prereg 时没找到。这暴露**判据族规模增长后缺乏"按命题检索最对口判据"的机制**——比"没有判据"更隐蔽的能力浪费。
3. **一致的三轮教训**：R4（特异性）、R5（可操纵性）、R6（灵敏度）共同指向同一个元结论——判据族的分类能力已相当完整，瓶颈全部集中在**入口**（谁把证据映射成参数、能否找到对口判据、能否自动发现缺陷）。

## 6. 裁决

**REFINE, LEFT_OPEN_FOR_USER**：R6 灵敏度 1.000 与 R4 特异性 1.000 合成完整混淆矩阵，证明判据族分类力双向满分；但诚实记录 A1/A3（依赖诚实调用、非自动预警）与 A2 意外暴露的"判据检索缺失"新盲区。本轮为知识沉淀，判定三值/宪法锁/冻结哈希/权威态字节一律不动，终局裁定权在用户。

---

生成时间：2026-12-07 08:25 GMT+8 ｜ prereg SHA256 `57012737ee0e94b7e942a6ae5f19b4fc9d3e597e5b8ed30d9940f8f9a3c05964` ｜ 全文 SHA256 `b9fec2864902ed9e…`
