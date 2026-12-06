# Safari 出门试水报告 · 本仓判据族 vs 一手论文实证（2026-12-06）

> 用户："本仓 Agent 建设这么久，应该到了出门发挥功能作用的时候了。你 Safari 去试试水，看看作用和效果。"
> 纪律：一手取证、仅知识沉淀、不改权威态/门禁/判定/宪法、不新增或修改探针、不推 GitHub。
> **诚实前提**：已在锁 prereg 前读完论文全文 → 本轮是 **post-hoc 判据覆盖审计 + 证伪力测试**，不是事前预测验证，绝不把事后映射包装成命中（KB-RSI07/META01、eval awareness）。

---

## 一、试水设计：这次到底测什么

本仓建设了 340+ 只读探针、7422 项测试、136 轮 Safari。用户问"作用和效果"——真正该答的不是"又读了一篇论文"，而是：

> **当一套真实的一手实证摆在面前，本仓判据族能不能判对它？判不了的地方在哪？**

所以本轮把论文拆成 10 个事实锚（F1–F10），用 prereg 冻结的 7 个现有判据逐一实测真实返回码，专门找盲区。`prereg_safari_fieldtest_20261206.json` SHA `46b7c42c…` 先于判定锁定。

**目标论文**：arXiv:2611.08318《Learning the Task or Learning the Verifier? Rethinking Criteria Exposure in Embodied Self-Improvement》（Wenbo Huang 等 13 人，2026-11-05，cs.AI/cs.RO，22 页/8 图/10 表）。abs + HTML v1 全文经 WebFetch 一手取得，Appendix C 逐任务判据修改表截断（不猜）。

---

## 二、论文的实证事实锚（一手，非二手）

| 锚 | 实证发现 | 关键数字 |
|---|---|---|
| F1 | 暴露成功判据（CE）产生"自改进"高分 | criteria-limited 51.6% vs 27.8%（+23.8pp） |
| F2 | 换 instruction-faithful 判据重判同批 episodes，CE 优势消失 | 45.0% vs 47.2%，gap 缩 25.9pp |
| F3 | 让 learner 读不同判据，分数跟随所读判据、不跨判据携带 | LCEorig 57→45%；LCEfaith 65→**13.5%** |
| F4 | 跨任务迁移 CE 领先不复现 | RoboDojo target 80/200(w/o CE) vs 71/200(w/CE) |
| F5 | 跨 benchmark 迁移 CE 不优 | LIBERO-PRO 48 vs 46/60；RoboCasa365 24 vs 24/100 |
| F6 | CE  learner 写入 verifier-specific 记忆 | 约 1/3 暴露记忆引用判据代码，success-only 为 0 |
| F7 | benchmark 判据普遍比指令要求更多 | 42 任务中 20 criteria-limited；33 要求双臂归位但仅 5 指令提及 |
| F8 | 开发反馈本身有噪声 | 同库重跑 4% verdict 翻转；round-0 两批 ≥13% 不同 |
| F9 | 作者自承局限 | Cfaith 是自写 proxy、只改 RoboDojo、模拟反馈、样本小机制推断 |
| F10 | 政策结论 | 默认不暴露判据测自改进，并列报告 faithful 判据 SR |

---

## 三、判据族实测计分（真实返回码，非纸面映射）

| 锚 | 本仓判据（prereg 冻结） | 输入语义 | 真实返回码 | 判定 |
|---|---|---|---|---|
| F1 | `benchmark_claim_probe.check_claim_task_match` | 声称自改进=发现能力，但任务只需匹配固定判据 | `BCP.CLAIM_EXCEEDS_TASK` | ✅ **命中** |
| F2 | `construct_validity_probe.check_highscore_evidence` | 高分当能力证据=是，构念诚实未声明=否 | `CVP.HIGHSCORE_IS_EVIDENCE` | ✅ **命中** |
| F2 | `criterion_register_probe.check_construct_integrity` | 换判据形式（Corig→Cfaith），构念未固定 | `CRP.CONSTRUCT_CONFOUNDED` | ✅ **命中** |
| F3 | `gain_attribution_probe.check_overfit_lowerbound` | 过拟合是观察到的增益的诚实下界解释 | `GDA.OVERFIT_LOWERBOUND` | ✅ **命中** |
| F4/F5 | `gain_attribution_probe.check_heldout_plus_attribution` | 有留出集复验=是，但增益归因=否 | `GDA.HELDOUT_ONLY` | ✅ **命中** |
| F7 | `criterion_origin_honesty.check_criterion_origin_honesty` | 判据来源/召回边界/外部锚/独立评审四维全否 | `CRITERION_ORIGIN.SELF_AS_ANCHOR` | ✅ **命中** |
| F8 | `instrument_calibration_probe` | prereg 写 `instrument_calibration` 函数 | **函数不存在**（实为 check_agreement_validity 等） | ❌ **映射失败** |
| F6 | 无专门判据 | "记忆内容被所读判据污染" | grep 零命中 | ⚠️ **真空缺** |
| F9/F10 | 边界纪律（非探针） | self-reported 折扣 + 不自封 | 六字段固定 | ✅ 纪律覆盖 |

**计分：6/7 可判事实锚命中（F1/F2×2/F3/F4F5/F7）；1 项映射失败（F8）；1 项真空缺（F6）。**

---

## 四、作用与效果：诚实评估

### 4.1 真作用（可验证）

本仓判据族在**未被修改**的情况下，对一篇从未见过的 2026 A 级一手论文，把其中 6 个核心实证现象判到了专属拒绝码：

- 论文说"CE 高分换判据就消失" → 本仓 `CVP.HIGHSCORE_IS_EVIDENCE` + `CRP.CONSTRUCT_CONFOUNDED` 正是"高分被当能力证据但构念未声明/换形式失守"。
- 论文说"分数跟随所读判据、LCEfaith 换回 Corig 只剩 13.5%" → 本仓 `GDA.OVERFIT_LOWERBOUND` 正是"过拟合是增益的诚实下界"。
- 论文说"迁移不外推" → 本仓 `GDA.HELDOUT_ONLY` 正是"有留出集但归因不足"。

**这说明本仓判据族不是纸面文章**：它的判据语义与外部一手实证方向一致，跨来源有效。这是"建设这么久"的真实回报。

### 4.2 真效果边界（必须说清）

1. **post-hoc 非预测**：这些命中是事后映射，不证明本仓能"事前预见"论文结论。真预测力需另做预注册实验（本轮没做，不冒充）。
2. **判据≠系统**：`CVP.HIGHSCORE_IS_EVIDENCE` 存在于代码库，不代表本仓自己的任何评估流程真的接了这道门禁。存在≠有效性（KB-META01）。
3. **self-reported 折扣生效**：论文 51.6%/13.5% 等数字只作对照，未映射本仓任何 verdict。
4. **未改权威态**：verdict 仍 GAP_INCONCLUSIVE，l3/absolute 未动，六字段固定。

### 4.3 找到的真缺口（证伪力——本次最值钱的产出）

| 缺口 | 证据 | 性质 |
|---|---|---|
| **判据签名无对外 schema** | prereg 中 3 处参数类型标错（bool 写成枚举字符串），真实调用才暴露 | 工程债：判据族缺 machine-readable 调用契约 |
| **F6 记忆判据污染无探针** | 论文"1/3 暴露记忆引用判据代码"，本仓 memory/grounding 族无对应判据 | 真空缺：判"记忆内容被验证器语义污染" |
| **F8 仪器噪声映射失败** | prereg 函数名 `instrument_calibration` 不存在 | 工程债：prereg 未核对函数存在性 |
| **`check_heldout_plus_attribution(False,False)` 仍返回 GOOD** | 实测 heldout_only=False,attribution=False → `GDA.HELDOUT_PLUS_ATTRIBUTION` | 需复核：语义是否应把"无留出集无归因"也判为不足（本轮不改，只登记） |

这四条正是 NEXT_STAGE_PLAN P0 要的"找自己信条的错"——出门试水的价值不在证明自己对，而在发现 4 个自己看不到的缺口。

---

## 五、五条可迁移借鉴（只沉淀，不代码化）

1. **判据暴露本身是测量选择，不是实现细节**："whether the learner reads the criteria ... determines what a reported gain means"——本仓一切自改进评估应默认不暴露判据，并列 faithful 判据下的 SR。
2. **增益须经"判据扰动"存活**：只在原判据下高、换等价判据就塌的增益，是过拟合判据而非学会任务。本仓 `criterion_register_probe` + `construct_validity_probe` 已可表达此判据。
3. **经验迁移看瓶颈是否共享**："Experience transfers where the bottleneck is shared"——跨 benchmark 迁移差不是经验无用，是源里没有对标的瓶颈。
4. **记忆会被验证器语义污染**：暴露判据的 learner 把失败解释为"违反某条件"，记忆写成 verifier 术语，迁移即噪声。本仓缺此探针（F6 缺口）。
5. **开发反馈要估重测噪声**：4% verdict 翻转、13% batch 差异——任何基于单次 dev batch 的"改进"结论都要先扣噪声底。

---

## 六、边界声明（固定六字段）

`verdict_unchanged=True`；`consumed=False`；`is_gate_verdict=False`；`ambient_still_zero=True`；`enters_verdict=False`；`never_self_declare_L5=True`。

全程：一手取证、post-hoc 审计诚实标注、未装/执行论文代码、未改权威态/门禁/判定/宪法锁、未新增或修改探针、未注册 _LAZY、未推 GitHub、未自封 L3/L5、不宣布生产放行；论文数字 self-reported 折扣不采信；token 真值全 0 未外泄。终局裁定权在用户。

---

## 七、一句话结论

**能判**：本仓 6/7 判据对陌生 A 级一手实证方向正确，判据库确实"会干活"。
**不能判**：记忆判据污染（真空缺）、仪器噪声映射（工程债）、判据签名无 schema（工程债）。
**效果定性**：这是一次有效的"出门试水"——既验证了判据族跨来源有效，也用 4 个真缺口回答了"下一步该往哪建"，没有自封、没有事后冒充预测。
