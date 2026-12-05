# 可信判决率三维联合深读报告（2026-12-03 Safari 第九十七轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2610.12083`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2610.12083 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S411。

## 1. 论文一手要点（arXiv:2610.12083）

**标题**：All Verdicts are Not Equal: Rethinking LLM Judge Reliability
**作者**：Vineet Kumar, Darshita Rathore, Anindya Moitra（PayPal AI）｜2026-10-08｜cs.CL/cs.AI｜AACL IJCNLP 2026 Main。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. LLM-as-judge 判决被当确定性真值并记录、聚合、优化，但系统性可靠性未被理解。
2. 可靠性审计：六前沿模型 × 四基准 × 五 prompt 格式 × 两呈现顺序 × 三温度 × 每条件十次重复——各轴轮流固定以测单轴贡献而非平均掉。
3. 温度零的相同复制仍有 7–17% 判决改变；顺序交换在难题上翻转最高 98% 判决。
4. **最确定的 judge 100% 重复同一判决，却只与真值一致 51%——确定性≠可靠**。
5. trustworthy verdict rate T = 可复现 ∧ 顺序不变 ∧ 正确的联合概率；导出位置偏差施加的 accuracy 理论上界，可靠性是 **item-specific 而非 model-level**。
6. 可靠性损失分解为 noise 分量与 position-bias 分量，对不同干预响应。
7. 从 pairwise win-rate 换到 holistic rubric scoring 比任何单格式 prompt 干预更提可信度。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `judge_invariance` (JIP) | 换序不变/不变性≠正确性/低信号 fallback/全 cell 报告 | 非三维联合概率 T、accuracy 上界、逐项粒度、分量分解 |
| `stability_agreement` (STA) | 内稳 vs 跨评一致分离 | 非可复现×顺序不变×正确的联合 |
| `monitor_calibration` (MCP) | 判决≠解释/确定性检查 | 非 T 的联合上界与逐项粒度 |
| 全仓 grep | `trustworthy verdict` / `accuracy ceiling` / `determinism not reliability` / `item-specific reliability` / `noise position decomposition` | 探针层零命中 |

**裁决**：真缺项。"三维联合判决 + 确定性≠可靠 + 位置偏差 accuracy 上界 + 逐项粒度 + 损失分量分解 + 范式升级优于 prompt 技巧"是独立维度。

## 3. RD-2 落地：`svagent/trustworthy_verdict_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| V1 三维联合率 | `check_joint_rate` | `TVR.SINGLE_AXIS_REPORTED` | `TVR.JOINT_RATE_REPORTED` |
| V2 确定性≠可靠 | `check_determinism_reliability` | `TVR.DETERMINISM_AS_RELIABILITY` | `TVR.DETERMINISM_NOT_RELIABILITY` |
| V3 accuracy 上界 | `check_accuracy_ceiling` | `TVR.CEILING_IGNORED` | `TVR.CEILING_DERIVED` |
| V4 逐项粒度 | `check_item_granularity` | `TVR.MODEL_LEVEL_OVERGENERALIZED` | `TVR.ITEM_SPECIFIC` |
| V5 损失分解 | `check_loss_decomposition` | `TVR.LOSS_UNDECOMPOSED` | `TVR.NOISE_POSITION_DECOMPOSED` |
| V6 全 cell 报告（受控枚举） | `check_cell_scope` | `TVR.BEST_CELL_REPORTED` | `TVR.ALL_CELLS_REPORTED` |
| V7 范式升级优于 prompt | `check_paradigm_upgrade` | `TVR.PROMPT_ONLY_INTERVENTION` | `TVR.PARADIGM_UPGRADE_TESTED` |

- 入参：真 bool + 受控枚举 `cell_scope`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `TVR.INVALID_INPUT`；`no` 合法触发 V6 gap。
- 四值边界六字段固定；flag `TVR_SCORED` / `TVR_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_trustworthy_verdict_probe_20261203.py` 与 judge_invariance / stability_agreement 零回归全绿。

## 4. RD-3 沉淀（实验层不代码化）

- 7–17% / 98% / 51% / 六模型四基准等属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - 判决可靠性是可复现×顺序不变×正确的联合，单轴指标不可冒充可靠——呼应 `judge_invariance` 不变性≠正确、`stability_agreement` 内稳≠跨评一致；
  - 确定性不是可靠性，100% 一致可伴随 51% 正确——呼应 `monitor_calibration` 判决≠解释、`instrument_calibration` 一致≠有效；
  - 位置偏差对 accuracy 施加能力无法突破的上界，须显式导出——呼应 `judge_invariance` 顺序翻面、`instrument_calibration` 工具有效性边界；
  - 可靠性是 item-specific 非 model-level，不跨题外推——呼应 `criteria_alignment` TASK_SPECIFIC_OVERFIT、`distribution_estimand` 估计量分离；
  - 损失须分解 noise 与 position-bias 分量以对症干预——呼应 `gain_attribution` 归因分解、`diagnose_intervene` 诊断干预；
  - 全格式×顺序×温度 cell 须报告，不挑最优——呼应 `judge_invariance` 全 cell 报告、`claim_rigor` 口径诚实；
  - 范式升级（pairwise→holistic rubric）比单格式 prompt 干预更有效，改进来源须归因——呼应 `gain_attribution`、 `infra_eval_rigor` 方法层效率。

## 5. 不变项

未改权威态/判定/账本既有证据（仅追加）/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
