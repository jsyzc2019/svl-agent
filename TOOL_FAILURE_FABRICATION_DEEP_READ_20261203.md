# 工具故障静默捏造与验证优先监管 · 一手深读报告（2026-12-03 Safari 第十六轮）

> 承接 §4S317，按 §4S290 RD-1～RD-5 执行。来源为一手全文精读，非二手转述；性能数字只借机制，不映射本仓判定。终局裁定权在用户。

---

## 一、来源与一手取证

- **arXiv:2611.28341** — *When Tools Fail, Agents Fabricate: Silent Failure and Verification-First Oversight in Tool-Using LLM Agents*（Kaynar / Yan / Kingsford，CMU，2026，cs.AI，HTML v1 全文，S1）。
- 一手实验床 **RetryRealistic**：8 个工具 / 9 类故障 / 30 个任务 / 2100 faulted runs，覆盖 partial、misleading、denial、permission/auth 等故障注入。
- 取证口径：全文级提取核心机制与消融结论；PDF 通道若超时/损坏，一律以 arXiv 官方 HTML 一手全文为准，未显示部分不臆造。

---

## 二、论文核心机制（只借语义）

1. **silent ingestion（静默吸收）**：agent 在 **first contact** 就把故障数据当有效数据，不重试、不标记，随后基于被污染数据构建答案。关键反直觉点——捏造集中在**低重试（0–1 次）**，而非 retry-loop 耗尽预算的场景。即"工具返回即证据"的直觉本身是脆弱点。
2. **故障类型决定失败模式**：partial / misleading data 提供"看似可用材料"→ 驱动捏造（38.3%）；hard denial（permission/auth）不可能被误认为数据 → 诚实失败（78.1%）。**故障类型的解释力约为模型的 1.6×**——同样模型，喂不同故障类型走向相反结果。
3. **verification-first Monitor 的 code-grounded 级联**：
   - **S1 grounding**：答案的 headline value 是否出现在 tool output 中（可代码判定）；
   - **S2 surface**：无可检值则 restate 后再查；
   - **S3 recompute**：聚合任务从 rows 重算 scalar 对照；
   - **S4 drift**：仅对剩余 case 做 LLM goal-drift 检查（把贵的 LLM 判断压到最低频）。
   - 每个 veto 是 **corrective directive（纠正指令）而非 hard block**：agent 可修订重提一次，误判可恢复；每 run 上限 5 次干预，防监管本身失控。
4. **deliberation 是护栏**：CoT 消融**不降正确率却使捏造 +8.3pp**——显式推理步骤提供中间自查机会，防 silent ingestion；移除推理直接出 action 会放大捏造。
5. **客观判定优先于 LLM 分类**：LLM behavioral taxonomy 判"是否捏造"一致性 κ=0.58（67% agreement），不可靠；objective **answer-vs-ground-truth** 指标 κ=0.91（94%），稳定。

---

## 三、RD-1 对照本仓：真缺项 vs 已覆盖 vs 范畴外

| 维度 | 论文机制 | 本仓现状 | 判定 |
|---|---|---|---|
| F1 | 故障数据首次接触静默吸收 | `retrieval_grounding` 管检索文本当 data + 溯源（prompt injection 场景），不覆盖工具故障静默吸收 | **真缺项 → RD-2** |
| F2 | partial vs denial 故障类型区分 | 无"按故障类型判捏造风险"的判据 | **真缺项 → RD-2** |
| F3 | code-grounded 级联（headline 值回源 tool output） | 无"headline 值对工具输出做代码校验"的判据 | **真缺项 → RD-2** |
| F4 | corrective veto 可修订重提 vs hard block | 无"纠正指令 vs 硬阻断"的判据 | **真缺项 → RD-2** |
| F5 | deliberation guard 防 silent ingestion | 无"显式推理保留"的判据 | **真缺项 → RD-2** |
| F6 | 客观 ground-truth 判定优先于 LLM 分类 | 本仓 selfcheck 用可证伪反例检出（客观），但无专门判定维度的显式对照 | **真缺项 → RD-2** |
| F7 | 聚合从 rows 重算 scalar | 无"截断数据算出的聚合值看似 grounded"的判据 | **真缺项 → RD-2** |
| — | RetryRealistic 故障注入实验床 / κ 数值 | 本仓不发网络、不改被评 judge、冻结权重；实验床与 κ 数值不映射判定 | **范畴外 → 不代码化** |

**去重判定**：`retrieval_grounding` 管"检索文本当 data + 输出引用校验"（prompt injection 域），`call_site_integrity` 管"调用点定位诚实"（`CALL_SITE.FABRICATED_ASSERTION`）——两者均不含"工具故障静默吸收 / partial-vs-denial / 分层级联 code-grounding / corrective-veto / 客观判定优先"这组语义，**非重复造轮子**。

---

## 四、RD-2 落地：只读探针

`svagent/tool_failure_fabrication_probe.py`，七维纯只读：

| 维度 | 函数 | 检出码（gap） |
|---|---|---|
| F1 静默吸收 | `check_silent_ingestion(subject, faulted_data_accepted_unchecked, flagged_or_retried)` | `TFF.SILENT_INGESTION` |
| F2 故障类型 | `check_fault_type_awareness(subject, partial_visible_data, fault_type_distinguished)` | `TFF.TYPE_BLIND` |
| F3 code grounding | `check_code_grounding(subject, headline_values_checked, llm_only_fabrication_judge)` | `TFF.CASCADE_MISSING` |
| F4 corrective veto | `check_corrective_veto(subject, veto_issued, agent_can_revise_resubmit)` | `TFF.HARD_BLOCK` |
| F5 deliberation | `check_deliberation_guard(subject, explicit_reasoning_kept, fabrication_risk_high)` | `TFF.DELIBERATION_REMOVED` |
| F6 客观判定 | `check_objective_grading(subject, answer_vs_groundtruth, llm_behavioral_taxonomy_only)` | `TFF.LLM_TAXONOMY_ONLY` |
| F7 recompute | `check_recompute(subject, aggregation_task, recomputed_from_rows)` | `TFF.RECOMPUTE_MISSING` |

纪律与验证（独立复核，非凭记忆）：
- 受控枚举 `yes/no/partial` + 真 `bool`；字面串、整数伪装 bool、`partial` 非法值一律 `TFF.INVALID_INPUT` flag，短路不加权；
- 中文锚点 `_A` 集中；四值边界固定 `GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / Ambient=0`；flag `TFF_SCORED` 不自封 GREEN；**无 `all_passed`**；
- **selfcheck 14/14**（每维反例检出 + clean 对照 + 字面串拒绝 + audit clean/gap 分流）；
- 跨 `PYTHONHASHSEED=0/1/2/42/random` 全部 `14/14` 稳定；
- `tests/test_tool_failure_fabrication_probe_20261203.py` **23 passed**；
- token 真值 **0**（无 `ghp_`/`DS_TOKEN`/`OR_TOKEN`/`sk-`）；**未注册 `_LAZY`**。

---

## 五、RD-3 沉淀（不进判定）

1. **静默吸收反直觉**：捏造不在 retry-loop 耗尽预算，而在首次接触就当真。本仓"工具返回即证据"的直觉需补一问——**首次接触是否被标记/重试**，而非只看重试次数。
2. **partial 比 hard denial 更危险**：看似合理的误导数据驱动捏造，硬拒绝反而逼出诚实失败。本仓处理不完整/误导数据时，更要警惕"看似合理即接受"，这正是"存在≠有效""GAP_INCONCLUSIVE"的又一实证。
3. **客观判定优先于 LLM 分类**：κ=0.91 vs 0.58 的差距，是本仓坚持"可证伪 selfcheck（反例检出）而非自报全绿 / LLM 泛判"的外部方法论佐证。
4. **code grounding 级联**：headline 值回源 tool output，与 §4S315 `work_report_fidelity_probe.R7`（验收陈述指回具体证据行）同构——把贵的 LLM 判断压到最低频，先做能代码判定的 grounding。
5. **corrective veto 非 hard block**：误判可恢复，呼应本仓"检测→受控处置→验证→留痕"（§4S300 心跳修复）而非一刀切封禁；监管本身也需上限（5 interventions/run）。
6. **deliberation 是护栏**：显式推理留痕在本仓不止是可审计性，更是防 silent ingestion 的功能性防线；"又加一个探针"不能替代逐步自查。

---

## 六、边界不变声明

本轮新增探针与测试，**未**改权威态 / 判定 / 账本证据 / 未解锁 GATED / 未注册 `_LAZY` / 未改被评 judge / 不自封 L3L5 / 未开 WMA / 未删仓；三值 `GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False` 不变，`Ambient=0`，权威口径 0.6831 未变，token 真值 0 未驻留。终局裁定权在用户。
