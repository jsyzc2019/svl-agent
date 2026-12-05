# 联合 rubric 评估干扰深读报告（2026-12-03 Safari 第九十五轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2608.14684`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2608.14684 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S409。

## 1. 论文一手要点（arXiv:2608.14684）

**标题**：Mitigating Rubric Interference in LLM Judges via On-Policy Self-Distillation
**作者**：Dingyao Yu, Tong Zhang, Yutao Mou, Yunxiao Zhang, Wei Ye, Shikun Zhang｜2026-08-05 v1，2026-08-26 v2｜cs.LG/cs.AI。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. LLM judge 越来越多用细粒度 rubric checklist 评估回复；当一样本需多个 rubric 时，当前做法通常各自单独 inference call。
2. 把所有 rubric 放进单次 pass 更高效，但引入 **rubric interference**：某 rubric 的 verdict 随共现的其他 rubric 改变而漂移。
3. 预研：只有约**三分之一**样本在变化的 rubric 集合下得到完全一致 verdict。
4. 测量框架四种受控操作：rubric 集合 **expansion / subsetting / reordering / noise injection**。
5. SARA（Self-Anchored Rubric Alignment）：以模型自身单 rubric 判定作稳定锚点，用 on-policy self-distillation 把多 rubric 推理对齐到锚点，无需外部监督。
6. HealthBench / FLASK / ResearchQA 三数据集，Qwen3 / Llama-3.1 两模型族；一致性提升且保持与基座、GPT-4.1 参考 judge 的一致；**一致性跨数据集迁移**，说明是通用能力非数据集特异拟合。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `criteria_alignment` (CAP) | `CRITERIA_SWAP_FRAGILE/ROBUST`：换**指令忠实判据内容**重判后优势是否还在 | 非"同一判据随共现判据集合变化而漂移"；本文判据内容不变、只变共现编排 |
| `monitor_rubric_anchor` (MRA) | 数字锚点/审计预算/CoT-行动分离/utility proxy | 非判据共现干扰 |
| `judge_panel_agreement` (JPA) | **跨 judge** 一致性、reliability blind、weak panel | 非单 judge 内判据共现干扰 |
| `stability_agreement` (STA) | judge 内稳 vs 跨评一致 | 非判据集合编排敏感性 |
| 全仓 grep | `rubric interference` / `joint evaluation` / `isolation evaluation` | 探针层零命中 |

**裁决**：真缺项。"判据共现编排导致 verdict 漂移 + 四操作受控测量 + 一致性披露 + 自锚点纯度 + 跨数据集迁移 + 参考 judge 一致维持"是独立维度。

## 3. RD-2 落地：`svagent/joint_rubric_interference_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| R1 共现漂移 | `check_joint_isolation_stability` | `RIF.VERDICT_COPRESENT_DRIFT` | `RIF.VERDICT_COPRESENT_STABLE` |
| R2 四操作测量（受控枚举） | `check_operations_coverage` | `RIF.OPERATIONS_INCOMPLETE` | `RIF.OPERATIONS_COMPLETE` |
| R3 一致性披露 | `check_consistency_disclosed` | `RIF.CONSISTENCY_UNDISCLOSED` | `RIF.CONSISTENCY_DISCLOSED` |
| R4 自锚点 | `check_self_anchor` | `RIF.ANCHOR_EXTERNAL_ONLY` | `RIF.SELF_ANCHOR_USED` |
| R5 锚点纯度 | `check_anchor_purity` | `RIF.ANCHOR_JOINT_CONTAMINATED` | `RIF.ANCHOR_ISOLATION_CLEAN` |
| R6 跨数据集迁移 | `check_cross_dataset_transfer` | `RIF.DATASET_SPECIFIC_FIT` | `RIF.CONSISTENCY_TRANSFERS` |
| R7 参考 judge 一致维持 | `check_reference_agreement` | `RIF.REFERENCE_AGREEMENT_LOST` | `RIF.REFERENCE_AGREEMENT_KEPT` |

- 入参：真 bool + 受控枚举 `operations_reported`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `RIF.INVALID_INPUT`；`no` 是合法值且触发 R2 gap。
- 四值边界六字段固定；flag `RIF_SCORED` / `RIF_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_joint_rubric_interference_probe_20261203.py` 与 monitor_rubric_anchor / criteria_alignment 零回归全绿。

## 4. RD-3 沉淀（实验层不代码化）

- 三分之一一致率、三数据集、两模型族、GPT-4.1 参考 judge 等属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - 联合评估更高效但引入判据共现干扰，同一判据 verdict 可随共现集合漂移——呼应 `criteria_alignment` 判据忠实、`monitor_calibration` 判决≠解释；
  - 干扰须用四操作（expansion/subsetting/reordering/noise）受控测量而非单次联合分数——呼应 `condition_sensitivity` 条件对照、`infra_eval_rigor` 仪器效应；
  - 一致性低须显式披露，否则联合分数被高估——呼应 `claim_rigor` 口径诚实、`judge_panel_agreement` reliability blind；
  - 可用模型自身单判据判定作稳定锚点，无需外部监督即可对齐——呼应 `verifier_groundtruth` 真值来源、`instrument_calibration` 已知构造校准；
  - 锚点须取自隔离评估且不被联合上下文污染，否则对齐目标失真——呼应 `gate_evidence` digest 完整、`content_free_state` 可复现≠可归因；
  - 一致性提升须跨数据集验证，区分通用能力与数据集特异拟合——呼应 `criteria_alignment` TASK_SPECIFIC_OVERFIT/TRANSFERS_ACROSS_TASKS、`gain_attribution`；
  - 提一致性不得牺牲与参考 judge 的一致——呼应 `stability_agreement` 内稳与跨评一致分离、`judge_panel_agreement` 外部锚定。

## 5. 不变项

未改权威态/判定/账本既有证据（仅追加）/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
