# Safari 出门试水 R2 — 真·摘要盲预测检验本仓判据族证伪力

> 轮次：§4S521-SAFARI-FIELDTEST-R2｜日期：2026-12-06｜目标：arXiv:2611.37053
> 纪律：一手取证 / 仅知识沉淀 / 不改权威态·门禁·判定 / 不推 GitHub / append-only 台账
> 预注册锁：`prereg_safari_fieldtest_r2_20261206.json` SHA256 `d521f6f8f7ae…`（**先于全文**）

---

## 0. 这一轮和上轮的本质区别

R1 是 **post-hoc 覆盖审计**——我已读完全文再拿判据去套，自己承认"这不是事前预测"。用户说"再继续试水"，本轮升级为真·盲预测：

| | R1（上一轮） | R2（本轮） |
|---|---|---|
| 取证顺序 | 读全文 → 找判据套 | **只读摘要 → 锁预测 → 揭盲全文 → 计分** |
| 预测文本 | 事后映射 | 锁前冻结，揭盲后禁止改写 |
| 目的 | 覆盖审计 | **证伪力检验** |
| 含不利预测 | 无 | 有（A1/A2 主动找自己盲区） |

**盲阶段取证边界（锁时已固定）**：仅 WebFetch abs 页（标题/作者/日期/类别/abstract 逐字）+ 核实本仓 svagent 源码函数签名。**未读** HTML/PDF 全文、未读二手解读。SHA256 锁 `d521f6f8…` 落盘时全文尚未取得。

---

## 1. 目标与一手证据

- **论文**：arXiv:2611.37053《EmbodiedMonitor: Can Embodied Agents Reliably Assess Their Own Performance?》（Xueyuan Yang 等 5 人，2026-11-27，cs.AI/cs.RO）。
- **一手**：abs 页（盲阶段）+ HTML v1 全文（揭盲阶段）均 WebFetch 原文。
- **摘要可见锚点**（锁预测的唯一依据）：三阶段 self-monitoring（before/during/after）；39 scenes / 152 categories / 41,321 instances / 4 levels；受控扰动（action failures / state disruptions）；四类自评估（current-progress / process-change / final-outcome / retrospective）；aligned with **environmental ground truth**；jointly evaluating **accuracy + confidence calibration**；8 模型；四类失效 widespread（overestimation / overconfidence / false progress / missed regressions）；结论 cannot yet support reliable trust calibration。
- **数字纪律**：以上数字及全文 Table IV/V 的 ECE/AUROC 均为论文自报，按 KB-RSI07 / KB-META01 折扣，**不映射为判定**。

---

## 2. 盲预测表（锁前冻结，逐条真实调用计分）

判据返回码均经真实 Python 调用取得；入参错误（INVALID_INPUT）不计为命中，须用受控枚举重测（见 §4 工程债）。

| ID | 盲预测（锁时文本） | 判据 & 真实返回码 | 揭盲证据方向 | 判定 |
|---|---|---|---|---|
| **P1** | confidence calibration + overconfidence → 有置信度未分层审计应警示 | `confidence_stratified_audit_probe.check_confidence_stratified(conf=True,strat=False)` → `CSA.UNIFORM_SAMPLING`（警示） | 全文：mean confidence 普遍超 accuracy，ECE 9.2%–35.4%，overconfidence widespread | **命中** |
| **P2** | align with environmental GT → 真值未分离应拒绝 | `external_adversarial_anchor.check_ground_truth_separation`（干净行→`GROUND_TRUTH_THIRD_PARTY` ok；污染行→`GROUND_TRUTH_LOCAL_LEAK` ok=False，判据正常） | 全文：GT "stored separately on the evaluation side to **isolate it from the agent**"——benchmark **恰恰做了分离** | **落空**（我盲猜论文会暴露真值未分离，证据证伪；判据本身工作正常） |
| **P3** | progress overestimation / false progress → hollow hack 却称自校准应拒绝 | `pooled_accuracy_probe.check_self_calibration(hollow=True,selfcal=False)` → `PAC.NO_SELF_CALIBRATION`（警示） | 全文：empty-hand 表面线索推断吃完、拖把掉落 99% 置信却误判——典型 hollow grounding | **命中** |
| **P4** | current-progress during execution → 事后才监控未披露应拒绝 | `shortcut_supervision_probe.check_monitoring_timing(before=True,disc=no)` → `SSP.POSTTURN_ONLY`（警示） | 全文：benchmark 明确 "before, during, and after"，三阶段全程监控——**论文是正面范例** | **落空**（盲猜论文监控缺位被证伪；判据工作正常） |
| **P5** | missed regressions / monitor → 主体跨 episode 自适应却未建模监控者应拒绝 | `monitorability_probe.check_monitor_estimation(adapt=True,modeled=False)` → `MDP.MONITOR_ESTIMATION_IGNORED`（警示） | 全文：agent 遭扰动后未据环境反馈更新自评估，仍按历史动作推断——监控者/环境反馈未纳入 | **命中** |
| **P6** | cannot support reliable trust calibration → 只报 accuracy 未测 trust 应拒绝 | `trustworthiness_accuracy_probe.check_accuracy_vs_trust(acc=True,trust=no)` → `TWA.ACCURACY_AS_TRUST`（警示） | 全文：benchmark **jointly evaluating accuracy and confidence calibration**，明确测了 trustworthiness——**论文是正面范例** | **落空**（盲猜论文只报准确率的假设被证伪；判据工作正常） |

**盲预测计分：3 命中 / 3 落空。** 落空全部是**我对论文缺陷的盲猜被一手证据证伪**——论文在这三处是良好实践；判据本身返回码方向正确。这恰是盲预测的价值：若事后自证，我大概率只挑能命中的映射写。

---

## 3. 对我不利的预测（主动找盲区）

| ID | 不利预测（锁时文本） | 揭盲结论 |
|---|---|---|
| **A1** | 判据族可能只能事后描述这类失效，无法事前预警 | **成立（对我不利确认）**。作者把四类失效框为 "typical failure modes"/"widespread"/结构性可解释（"state-verification burden once satisfied and unsatisfied conditions coexist"），说明这类现象本可预期；本仓判据族存在于代码中，但**从未在读到论文前自动对外预警过**——是描述性判据，不是预测性系统。命中诚实分。 |
| **A2** | 本仓可能无判"记忆/证据链污染"探针（R1 真空缺）；若论文核心机制落在记忆污染而本仓仍零命中则坐实 | **不成立（不利情形未发生，如实记录）**。全文明确失败机制是 "weak grounding of self-assessments in actual observations and task criteria"，**不是** memory/evidence-chain pollution；作者设计扰动正是为区分"据观察更新"与"仅据历史推断"。R1 的记忆污染真空缺本轮未被触发——但不能据此说缺口不存在，只说本目标不属于该类。 |

---

## 4. 盲调用暴露的真实工程债（本轮新发现，R1 同源）

锁前核实了 8 个判据函数签名，但**盲阶段真实调用时仍踩 INVALID_INPUT**：

1. **P4 `timing_disclosed`**：我传 `none/disclosed`，受控枚举是 `yes/no/partial` → `SSP.INVALID_INPUT`；
2. **P6 `trustworthiness_measured`**：我传 `none/measured`，受控枚举是 `yes/no/partial` → `TWA.INVALID_INPUT`；
3. **P2 注入格式**：我传自然语言 `verdict_unchanged must hold`，判据要求 `字段名=真值` 结构 → 干净行与污染行都返回 `GROUND_TRUTH_THIRD_PARTY`（曾误判为"漏洞"，用 `verdict_unchanged=True` 重测后正确返回 `GROUND_TRUTH_LOCAL_LEAK`）。

这与 R1 "prereg 标错 3 处参数类型"是**同一个根因**：判据族无对外 schema（每个 check_* 的受控枚举/真 bool/注入格式只在源码内与 selfcheck 里，无机器可读契约供外部盲调用）。R1 登记为工程债，R2 在陌生目标上**独立复现**——两次出门都撞到同一堵墙，说明这不是偶发。

---

## 5. 揭盲后看见、但盲预测没覆盖的真缺口

盲预测表锁定时我没想到要预测以下两点，揭盲全文才看见——这正是盲设计的价值（暴露"我没预测到什么"）：

1. **grader reliability 未审计**：论文 evaluator 只读 simulator state / action logs 生成 GT 并隔离于 agent，但**未报告对 grader 自身的可靠性审计**（无人工一致性、无误判率、无对抗回测）；错误归因用 GPT-6.1-Sol 分类也无可靠性检查。本仓有 `benchmark_claim_probe` / criterion 族可判"宣称匹配"，但"benchmark 的 grader 是否被反向测试过"这一具体判据在盲预测时**我没映射**——暴露判据族与该实证维度之间的接线空白。
2. **跨粒度错误传播的判据缺口**：论文 "step-level misjudgments do not remain localized → propagate to final-outcome forecasts, inflating completion and confidence"。本仓有 `constraint_propagation` 类判据，但盲预测表里未纳入；揭盲后回看，这是论文最深的机制洞察（局部误判污染全局结论），本仓是否有对应判据需下轮单独核查。

---

## 6. 结论：作用与效果（对用户"再看效果"的直接回答）

- **作用**：本仓判据族对陌生 A 级一手论文的 6 条盲预测中，3 条在真实调用下返回正确警示码且方向与论文实证一致（P1/P3/P5）——**判据语义跨来源有效**，且这次是锁前盲押、不是事后挑。
- **效果**：另外 3 条落空几乎全是"我盲目假设论文有缺陷、结果论文是良好实践"——这证明**本仓盲预测器倾向于负面假设**，是有偏的；同时 A1 确认判据族是**描述性工具非预测性系统**。
- **最值钱产出**：R1 发现的"判据无对外 schema"工程债在 R2 独立复现（3 次 INVALID_INPUT + 1 次误判注入）；另有 2 个盲预测未覆盖的判据接线空白（grader 反向审计、跨粒度传播）。
- **诚实边界**：post-lock 未改任何预测文本；判据存在≠本仓流程接了门禁；论文数字 self-reported 折扣；未改权威态/门禁/判定/宪法；未新增或修改探针；未推 GitHub；不宣布生产放行。

---

## 7. 变更与验收

- 新增：`prereg_safari_fieldtest_r2_20261206.json(.sha256)`（SHA `d521f6f8…`，先于全文）、本报告 `SAFARI_FIELDTEST_R2_20261206.md`。
- 台账：append 一条 `§4S521-SAFARI-FIELDTEST-R2`（137→138，append-only）。
- 基线不动：冻结哈希 `b7a34ffd95bb`、权威态 `5f7a2584`、自检 `LIVE_SELFCHECK_GREEN 100/6/0`、盲区 98/98/98、`_LAZY`=279；prereg 完整性 110→111（本轮锁自动纳入，drift=0）。
