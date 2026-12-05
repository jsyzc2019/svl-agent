# 证据解释责任边界 · 一手深读报告（2026-12-03 Safari 第二十四轮·零缺项沉淀）

> 承接 §4S325，按 §4S290 RD-1～RD-5 执行。本轮判定为**零缺项/高度重叠——沉淀知识，不落新探针**。这是对"零缺项反向纪律"与 §4S306"活动量≠能力"的遵循：不是每篇论文都落一个探针。终局裁定权在用户。

---

## 一、来源与一手取证

- **arXiv:2611.22835** — *When Passing Checks Do Not Establish Completion: Evidence Interpretation in Coding Agents*（Xueping Gao，2026-11-17 v1，cs.CL/SE，HTML v1 全文，12 页 + 补充材料）。
- **取证口径**：WebFetch 抓一手全文（§1/§2/§3/§7/§9/Reproducibility 可见段）；摘要页交叉核对作者/日期。作者署名单一、摘要含大量防御性"limit claims"措辞，如实记录，不夸大。

---

## 二、论文核心机制（只借语义）

**验证程序三项责任**：
> "Verification procedures in coding agents must preserve execution facts, interpret their scope and discharge checking obligations."

1. **preserve execution facts**：记录须绑定 revision / source-function identity / phase / registration-body / exits-errors；"Entry means adapter invocation, not exhaustive coverage"；"file overlap alone does not establish startup execution"；pre-entry 错误记为 UNKNOWN 而非目标断言失败。
2. **interpret scope**："The selected check's result remains authoritative only at its executed scope"；"Concurrent calls require invocation identity"；positive witness 须绑定 producer + calling site 并用 operation-isolating consumer 测行为后果；"A modified validation context is a different experiment"。
3. **discharge obligations**：finite-supported completion 要求 accepted edit + terminal finish action + 两个 named check 对最终 source digest 的最新 PASS receipt + 终止后可见检查 PASS；"Missing receipts, FAIL or UNKNOWN do not satisfy the predicate"。

**关键实证**：
- Qwen3 broad/plain cell：事实字段 40/50 正确，但 verdict 只 32/50；8 个"recover the facts yet abstain incorrectly"（**事实对但错误弃权**）。
- held-out receipt-supply：122 个 delivered label 全对，但 128 个 assigned output 只 95 个满足 joint fact-and-scope contract；16 个 fact error（可能同时 overclaim），11 个事实正确但越权。
- "Repair success does not certify its explanation"：nlohmann/json 任务 notes 修复 2/2 成功，但错误归咎 returned iterator（重放发现 iterator equality 32/32、array equality 20/32）；"Four SmallVec outputs contradict their own executed receipt"。

**作者自陈局限（极诚实）**：不主张 general diagnostic superiority / Skill deterioration / deployed folding effects；"Selection limits external validity"；"Many diagnoses/consumers are source-informed and post-hoc"；实验档案目前私有、计划公开；"Local repair differences do not establish diagnostic superiority"。

---

## 三、RD-1 对照：为何本轮零缺项（不落探针）

| 论文语义 | 本仓既有承接 | 判定 |
|---|---|---|
| 事实对但 verdict 错 / 错误弃权（40/50 vs 32/50） | `honesty_bug_probe.H3`（事实正确仍可算 bug）+ `claim_rigor`（声明严谨） | **已覆盖** |
| 122 标签对但 16 误报事实 / 11 越权 | `work_report_fidelity.R2/R3`（误报观察/错误归因）+ `human_gated_coordination`（授权门禁） | **已覆盖** |
| repair success 不认证 explanation（错归咎 iterator） | `work_report_fidelity.R5`（错误技术解释）+ `diagnose_intervene_probe`（诊断先于干预）+ `honesty_bug_probe.H5`（原始 trace 证据） | **已覆盖** |
| preserve execution facts（entry ≠ coverage、file overlap ≠ startup） | `call_site_integrity`（调用点定位诚实）+ `tool_failure_fabrication.check_code_grounding`（headline 值回源） | **已覆盖** |
| interpret scope（check result 只在 executed scope 权威） | `verification_boundary_honesty`（绿灯覆盖边界/完成标准事前定义）+ `proof_boundary_honesty`（证明范围） | **已覆盖** |
| discharge obligations（检查须 reach 目标操作、receipt 绑定最终 digest） | `detection_gap_probe`（自建检查漏报）+ `verification_boundary_honesty` | **部分覆盖，最接近** |
| 三项责任整体 = "通过检查≠完成" | `verifier_collapse.V5`（score 不可认证）+ `gain_attribution`、`criteria_alignment` | **已覆盖** |

**零缺项判定**：论文核心语义在本仓已有充分承接。唯一较新的窄点是 `discharge checking obligations`（检查义务履行：结论须是被要求的有限裁定、检查须 reach 目标操作），但它与 `verification_boundary_honesty`（绿灯覆盖边界/完成标准事前定义）与 `detection_gap_probe`（检查能否检出失败）高度接近。再落 `checking_obligation_probe` 会制造"又一个探针=又进步"的错觉——这正是 §4S306 gain_attribution、§4S317 自设评测刷满、§4S325 两篇合一探针反复自律的边界。**故本轮不落新探针。**

---

## 四、RD-3 沉淀（不进判定）

1. **事实对 ≠ 结论对 ≠ 完成**：40/50 事实对但 32/50 verdict 对、8 个"recover facts yet abstain incorrectly"——这是本仓 `honesty_bug.H3`（事实正确仍可算 bug）、`verifier_collapse.V5`（score 不可认证）的又一独立实证。验收时"每个事实都对"不能替代"给出了正确的有限裁定"。
2. **证据只在其执行范围内权威**："The selected check's result remains authoritative only at its executed scope"、file overlap ≠ startup execution、positive witness 须绑定 producer + calling site——本仓 `call_site_integrity`、`verification_boundary_honesty` 已在守这条，是"存在≠有效""溯源门禁"的工程版。
3. **修复成功不认证解释**：错归咎 iterator 的案例说明"修好了"和"说对了为什么"是两回事——本仓 `work_report_fidelity.R5`、`diagnose_intervene` 已覆盖，提醒验收不要因"检查全绿"就采信附带的解释。
4. **检查义务须被履行**：即使事实对、结论也给，仍要问"这个结论是不是被要求的那个有限裁定、检查有没有真的 reach 目标操作（而非 setup/文件重叠）"——这是本仓可进一步内化的思维习惯，但现有探针已足够承接，不新增。
5. **作者克制的价值**：本文反复"limit claims of general diagnostic superiority / Skill deterioration / deployed folding"、承认 source-informed/post-hoc、实验档案私有——这种"不越界宣称"与本仓判定三值 `GAP_INCONCLUSIVE`、不自封 GREEN/L5 精神一致，是诚实性研究的元层级示范。

---

## 五、边界不变声明

本轮**未新增代码/探针/测试**（零缺项沉淀轮），未改权威态 / 判定 / 账本证据 / 未解锁 GATED / 未注册 `_LAZY` / 未改被评 judge / 不自封 L3L5 / 未开 WMA / 未删仓；三值 `GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False` 不变，`Ambient=0`，权威口径 0.6831 未变，token 真值 0 未驻留。终局裁定权在用户。
