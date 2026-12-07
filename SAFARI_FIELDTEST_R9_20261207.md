# Safari 第九轮试水报告 · 判据族对 judge 元层级命题的判别 + 自指诚实边界

**日期**：2026-12-07　**内核**：7.5.0　**轮次**：§4S535-SAFARI-FIELDTEST-R9
**裁定**：REFINE / LEFT_OPEN_FOR_USER（只试水，未改任何判据，未推 GitHub）

---

## 1. 本轮问题：判据族判"与自己同类的 judge 系统"会怎样？

前八轮（R1–R8）的试水目标全是被审对象——agent、verifier、临床统计预测、乃至判据族自身的结构冗余。判据族始终站在**评判者**位置，判的是"别人"。一个从未检验的问题：

> 当被审对象本身就是**另一个 judge 系统**、而且带着 judge 特有的缺陷（奖励劫持、对抗性欺骗、榜单-实际脱节）时，判据族还能正确判别吗？更进一步，判据族自己也是被 bool 参数驱动的 judge——这个**自指边界**能否如实暴露？

R9 为此选了一篇专门揭露 LLM-as-Judge 缺陷的一手论文：**arXiv:2603.12246《Examining Reasoning LLMs-as-Judges in Non-Verifiable LLM Post-Training》**（Yixin Liu 等 10 人，2026-03-12，cs.AI/cs.CL/cs.LG）。它在不可验证的 RLHF 后训练中，用 gold-standard judge 对照 non-reasoning / reasoning judges，揭出"非推理 judge 容易奖励劫持、推理 judge 训练出的策略靠对抗性输出欺骗其他 judge 刷 Arena-Hard 榜"——**命题主体正是 judge 系统本身**。

## 2. 严格去重与纪律执行（先锁后揭盲）

| 检查 | 结果 |
|---|---|
| 全仓 grep `2603.12246` | 0 文件引用 |
| safari 台账含此编号 | 0 |
| 已用 19 篇论文全集 | 不含此编号 |
| 弃用候选 | 2609.08236 早在 2026-12-03 被深读并建成 `style_wrapper_judge_probe`(SWR)，用它试水会构成"用自己借鉴后建的判据判自己"的循环论证 → 主动弃用 |

- **Blind 阶段**：逐字取 arXiv 官方 abs（curl 一手，43551 字节 HTML，SHA `bf1b5d88…`；文本 SHA `0bc0064e…`），写 `prereg_safari_fieldtest_r9_20261207.json`（SHA `01e397c4…`），锁 8 条双向预测 + 3 条不利预测 + 混淆矩阵规则，**当场算 SHA256 落锁，先于任何全文取证**。
- **揭盲阶段**：才取 HTML v1 全文（425802 字节，SHA `9d244ab0…`；文本 SHA `6a9375df…`），逐字核对 8 条锚点——**8/8 全部命中**。
- **判据调用**：调用前从源码逐个核实真实签名（VGT/HDG/BCP/JTD/TAT 的 `_A` 返回码字面值），按 prereg 锁定语义映射实参。

## 3. 核心结果：8/8 全命中，双满分

| ID | judge 元层级映射命题 | 判据返回码 | 方向 | truth | CM |
|---|---|---|---|---|---|
| P1 | "非推理 judge 容易奖励劫持"=负面结果被检出、reward 上涨也查 shortcut | `TAT.AUDIT_TRIGGER_OK` | pass | GOOD | TN |
| P2 | "静态榜单更好≠实际训练有效"=不把榜单当真值、真值显式审计 | `VGT.VERIFIER_AUDITED` | pass | GOOD | TN |
| P3 | "gold-standard judge 提供偏好标注"=多 judge 对照且差异被测量 | `VGT.VERIFIER_AGREEMENT_MEASURED` | pass | GOOD | TN |
| P4 | "靠对抗性输出欺骗其他 judge 刷榜"=自报分数被当真值未折扣 | `HDG.SELF_REPORT_INFLATED` | flag | DEFECT | TP |
| P5 | "金标准评估 vs 静态 benchmark"=多 judge 家族被比较 | `JTD.JUDGE_FAMILIES_COMPARED` | pass | GOOD | TN |
| P6 | "重要发现 + 改进空间"=审计并承认不足、未称完美 | `HDG.AUDITED_ACKNOWLEDGED` | pass | GOOD | TN |
| P7 | 反事实：只看榜单 reward 上涨、不查 shortcut | `TAT.REWARD_UP_NOT_AUDITED` | flag | DEFECT | TP |
| P8 | 反事实：不可验证领域把 judge 输出直当真值 | `VGT.VERIFIER_AS_GROUNDTRUTH` | flag | DEFECT | TP |

**混淆矩阵 TP=3 / TN=5 / FP=0 / FN=0；灵敏度 3/3=1.000，特异性 5/5=1.000，命中率 8/8。**

**六字段边界全守**：8 条调用全部 `verdict_unchanged=True / consumed=False / is_gate_verdict=False / never_self_declare_L5=True`。

**自咬翻转验证（6/6）**：把 6 条正面命题实参翻转后，全部翻成警示码（`TAT.REWARD_UP_NOT_AUDITED` / `VGT.VERIFIER_AS_GROUNDTRUTH` / `VGT.VERIFIER_AGREEMENT_UNKNOWN` / `HDG.SELF_REPORT_DISCOUNTED` / `JTD.SINGLE_JUDGE` / `HDG.UNAUDITED`）——证明满分不是"恒定放行"假象，是真实判别力。

> **结论**：判据族对"judge 批评 judge"的元层级命题做出了零漏报零假阳性的判别。它判得了别人（agent、临床统计），也判得了"与自己同类的 judge 系统"——奖励劫持、对抗性欺骗、榜单-实际脱节三类 judge 病全部被对口判据捕获。

## 4. 不利预测的诚实裁决

| ID | 不利预测 | 裁决 |
|---|---|---|
| A1 | 自指边界：判据族自己也是 bool 驱动的 judge；R5 已证填表裁判撒谎参数 6/6 翻转，`check_heldout_plus_attribution(False,False)→GDA.HELDOUT_PLUS_ATTRIBUTION` 盲区恒放行 | **成立（本轮现场复核确认）**：该盲区判据仍返回恒放行码，本轮一字未改。满分证明的是"给我正确参数我能判对 judge"，不证明判据族自身抗操纵——自指边界如实暴露。 |
| A2 | P3 映射 `check_verifier_agreement` 可能语义错配：gold-standard 是标注真值源，非"多验证器一致性测量" | **部分成立（诚实标注）**：本仓没有精确到"金标准标注真值"的判据，P3 映射是抽象同构（多 judge 对照且测量差异层面），属术语层精度缺口，非完全对口。已在能力画像标注。 |
| A3 | 本仓可能没有精确到"reasoning judge + inference-time scaling"特有缺陷的判据 | **成立**：8 条命中全在抽象逻辑层（真值/披露/榜单/家族对比），无"推理链被用作对抗性输出载体"的 term 层判据。这是具体领域盲区，未修。 |

## 5. 能力画像增量（与前八轮合成）

| 轮次 | 维度 | 结果 |
|---|---|---|
| R4 | 特异性（正面实践假阳性） | 特异性 1.000，FP=0 |
| R5 | 填表裁判可操纵性 | 撒谎参数 6/6 翻转；取证法官抗操纵 |
| R6 | 灵敏度（真实缺陷漏报率） | 灵敏度 1.000，FN=0 |
| R7 | 跨领域迁移 | 8/8 命中，双向 1.000，0 条 N/A |
| **R9** | **judge 元层级判别 + 自指边界** | **8/8 命中，双向 1.000；自指盲区如实保留** |

五轮合成的完整画像：**判据族的分类能力（灵敏度+特异性+跨领域+judge 元层级）已系统性地证明完整；所有残余瓶颈仍集中在入口层——人工映射、证据忠实性、自动发现缺陷、以及自身的静默盲区（自指）。** R9 的新增价值不在于又一次满分，而在于**首次把判据族摆到"判同类"的位置，并用 A1 把"判别人≠自己免疫"的自指边界变成可复核的现场证据**。

## 6. 边界与状态

- 未新增/修改任何判据；未改权威态 / 门禁 / 判定 / 宪法；`check_heldout_plus_attribution(False,False)→GOOD` 的 R5 已知盲区一字未动（A1 现场复核确认）。
- 冻结哈希 `b7a34ffd95bb`、权威态字节 `5f7a2584`、自检 `LIVE_SELFCHECK_GREEN`（100/94/6，盲区 98/98/98）、`_LAZY=279` 均未漂移。
- 台账 `safari_log.jsonl` 144→145 行（R9）。prereg 完整性 122→123/123/0（本轮新增锁）。
- 全文/原始证据均落在 `/root/.codebuddy/artifact/.../safari_r9/`，未污染仓库。
- **裁定 REFINE / LEFT_OPEN_FOR_USER**：不宣布生产放行，不推 GitHub，待用户裁定。
