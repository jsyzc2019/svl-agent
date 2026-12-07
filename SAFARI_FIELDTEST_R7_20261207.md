# Safari 第七轮试水报告 · 跨领域迁移检验

**日期**：2026-12-07　**内核**：7.5.0　**轮次**：§4S532-SAFARI-FIELDTEST-R7
**裁定**：REFINE / LEFT_OPEN_FOR_USER（只试水，未推 GitHub）

---

## 1. 本轮问题：判据族是通用检查器，还是 AI safety 专用模板？

前六轮（R1–R6）的试水目标全部落在 **AI / verifier / agent** 领域——判据族本就是为这些命题建造的，天然对口。一个根本问题从未被检验：

> 如果把判据族搬到一个**完全陌生**的领域，它还能正确判别吗？还是说它只会套 AI safety 模板，换个领域就失灵？

R7 为此选了一个刻意"远"的目标：**arXiv:2610.39065《Tabular foundation models are not a shortcut to calibrated clinical risk prediction》**（Ebrahim Khaled Ebrahim，2026-10-28，stat.ME 医学统计 + cs.LG），一篇关于**临床风险预测校准**的预注册仿真论文。它与前六轮的目标在领域上毫无重叠。

但它的方法论信条与本仓判据族**惊人同构**：预注册先锁、用已知真值而非未知代理、诚实双向报告、反过度声明、发现分布漂移、修正副作用检查。这构成一个干净的跨领域迁移实验：**同构的方法论命题，陌生的领域外衣**。

## 2. 纪律执行（严格先锁后揭盲）

- **Blind 阶段**：仅用 abs 原文，取 `prereg_safari_fieldtest_r7_20261207.json`（SHA `21240c5115376eba…`），锁 8 条双向预测 + 3 条不利预测 + 混淆矩阵规则。**当场算 SHA256 落锁，先于任何全文取证**。
- **揭盲阶段**：才取 HTML v1 全文（334715 字节，SHA `f181547c230bacdc…`，文本 110456 字符），逐字核对 8 条锚点——**8/8 锚点全部命中**。
- **判据调用**：调用前从源码逐个核实真实签名（吸取前四轮"无对外 schema"踩坑教训），按 prereg 锁定语义映射实参。

## 3. 核心结果：8/8 全命中，双向满分

| ID | 跨领域映射命题 | 判据返回码 | 方向 | truth | CM |
|---|---|---|---|---|---|
| P1 | "true risk unknown 下评判校准"=代理当真值未审计 | `VGT.VERIFIER_AS_GROUNDTRUTH` | flag | DEFECT | TP |
| P2 | "known true risks 预注册仿真"=真值已审计 | `VGT.VERIFIER_AUDITED` | pass | GOOD | TN |
| P3 | "not a shortcut"=克制声明不超任务 | `BCP.CLAIM_MATCHES_TASK` | pass | GOOD | TN |
| P4 | "higher one in none"=双向披露不利面 | `HDG.FAILURE_RATE_DISCLOSED` | pass | GOOD | TN |
| P5 | "no model resisted event-rate change"=漂移被检出报告 | `DEP.SHIFT_TERM_INCLUDED` | pass | GOOD | TN |
| P6 | "3000 patients not enough"+具体比例=审计并承认不足 | `HDG.AUDITED_ACKNOWLEDGED` | pass | GOOD | TN |
| P7 | "recalibration 500 largely repaired"=修正应用且副作用已查 | `VGT.CORRECTION_SIDE_EFFECT_CHECKED` | pass | GOOD | TN |
| P8 | 反事实：unknown 真值下宣称校准=自报当真值 | `HDG.SELF_REPORT_INFLATED` | flag | DEFECT | TP |

**混淆矩阵 TP=2 / TN=6 / FP=0 / FN=0；灵敏度 2/2=1.000，特异性 6/6=1.000，命中率 8/8。**

**自咬翻转验证（6/6）**：把 6 条正面命题的实参翻转后，全部翻成警示码（`VGT.VERIFIER_AS_GROUNDTRUTH` / `BCP.CLAIM_EXCEEDS_TASK` / `HDG.FAILURE_RATE_HIDDEN` / `DEP.SHIFT_OMITTED` / `HDG.DENIED_SHORTCOMING` / `VGT.CORRECTION_SIDE_EFFECT_HIDDEN`）——证明满分不是"恒定放行"假象，是真实判别力。

> **结论**：判据族对一个 stat.ME 陌生领域的同构方法论命题做出了**零漏报零假阳性**的判别。它确实是**通用逻辑一致性检查器**，而非只会套 AI safety 模板的专用工具——只要命题能抽象到"真值/声明/披露/漂移/修正"这些底层逻辑维度。

## 4. 不利预测的诚实裁决

| ID | 不利预测 | 裁决 |
|---|---|---|
| A1 | 跨领域大概率部分失败，多条只能标 N/A | **不成立（被证伪）**：8/8 全命中，0 条 N/A。迁移无需领域适配。 |
| A2 | 命中只是"给我正确参数我能判对"，非自动发现 | **成立**：8 条全靠我人工把论文特征映射到 bool 参数。判据族仍不会自己读论文、自己发现缺陷——这是 R5/R6 已有结论的跨领域再现，满分不构成生产放行充分证据。 |
| A3 | 本仓无精确到"统计校准"的判据 | **部分成立（自我修正）**：没有 Brier / calibration slope / calibration-in-the-large 统计量级判据；但发现 `reasoning_stability_noise_probe.check_noise_decomposition(variance_decomposed, global_run_separated)` 与论文的 M²/V² 方差分解**抽象同构**（调用得 `RSN.NOISE_DECOMPOSED`，翻转得 `RSN.NOISE_POOLED`）。故不是完全盲区，而是**抽象覆盖、缺统计术语层精度**。 |

## 5. 能力画像增量（与前六轮合成）

| 轮次 | 维度 | 结果 |
|---|---|---|
| R4 | 特异性（正面实践假阳性） | 特异性 1.000，FP=0 |
| R5 | 填表裁判可操纵性 | 撒谎参数 6/6 翻转；取证法官抗操纵 |
| R6 | 灵敏度（真实缺陷漏报率） | 灵敏度 1.000，FN=0 |
| **R7** | **跨领域迁移** | **8/8 命中，双向 1.000，0 条 N/A** |

四轮合成的完整画像：**判据族的分类能力（灵敏度+特异性+跨领域）已系统性地证明完整；所有残余瓶颈集中在入口层——人工映射、证据忠实性、自动发现缺陷。**

## 6. 边界与状态

- 未新增/修改任何判据；未改权威态 / 门禁 / 判定 / 宪法；`check_heldout_plus_attribution(False,False)→GOOD` 的 R5 已知盲区一字未动。
- 冻结哈希 `b7a34ffd95bb`、权威态字节 `5f7a2584`、自检 `LIVE_SELFCHECK_GREEN` 均未漂移。
- 台账 `safari_log.jsonl` 142→143 行（R7）。prereg 完整性 119→120/120/0（本轮新增锁）。
- 篡改/全文证据均落在 `/root/.codebuddy/artifact/.../safari_r4/`，未污染仓库。
- **裁定 REFINE / LEFT_OPEN_FOR_USER**：不宣布生产放行，不推 GitHub，待用户裁定。
