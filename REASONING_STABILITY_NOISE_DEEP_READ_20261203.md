# 推理分数分布稳定性深读报告（2026-12-03 Safari 第一百零三轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2512.07795`（arXiv 官方 abs v2 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2512.07795 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S419。

## 1. 论文一手要点（arXiv:2512.07795）

**标题**：ReasonBENCH: Benchmarking the (In)Stability of LLM Reasoning
**作者**：Nearchos Potamitis, Vansh Ramani, Har Ashish Arora, Dhairya Kuchhal, Lars Klein, Akhil Arora｜2025-12-08 v1，2026-05-30 v2｜cs.AI/cs.CL/cs.LG｜29 页 19 表 85 图。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. 推理系统分数被报为单数字，但同模型/策略/任务在重复执行（含贪心 T=0）下可产生不同答案与成本。
2. 该方差非统计噪音：最高策略对最近对手仅 **77% head-to-head 胜率**，单次分数可静默误排系统。
3. 30 独立试验 × 10 策略 × 12 模型 × 6 任务，把质量与成本当**分布**而非点估计。
4. 方差是结构化的：两分量 —— **Global Noise**（跨基准不均）与 **Run Noise**（基准内随机）；策略架构预测稳定性 profile，模型与策略移动分布的正交方面。
5. 层级分解把四分之三分数方差归于 benchmark/system/item 结构，残余被单次评估静默吸收。
6. 成本-质量非对称解耦：便宜方法结构免疫联合成本-质量失败，昂贵方法无论多准仍暴露。
7. 结论：不稳定性是推理系统固有属性，distribution-aware 评估应成标准。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `stability_agreement` (STA) | judge 内稳 vs 跨评一致 | 非"分数当分布 + 跨基准 vs 基准内方差分解" |
| `winners_curse` (WCP) | 选择复用通胀/点估计主张/不确定性报告 | 非 Global/Run Noise 两分量与 77% 误排 |
| `distribution_estimand` (DEP) | 估计量分离与外推 | 非 run-to-run 结构性方差 |
| 全仓 grep | `Global Noise` / `Run Noise` / `distribution-aware` / `head-to-head win rate` / `cost-quality decoupling` | 探针层零命中 |

**裁决**：真缺项。"分数当分布 + 单次误排披露 + Global/Run Noise 分离 + 结构残余披露 + 成本质量非对称解耦 + 策略架构 profile"是独立维度。

## 3. RD-2 落地：`svagent/reasoning_stability_noise_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| R1 分数当分布（受控枚举） | `check_distribution` | `RSN.POINT_ESTIMATE_ONLY` | `RSN.DISTRIBUTION_REPORTED` |
| R2 单次误排披露 | `check_misranking` | `RSN.MISRANKING_HIDDEN` | `RSN.MISRANKING_DISCLOSED` |
| R3 Global/Run Noise 分离 | `check_noise_decomposition` | `RSN.NOISE_POOLED` | `RSN.NOISE_DECOMPOSED` |
| R4 结构残余披露 | `check_residual` | `RSN.RESIDUAL_ABSORBED` | `RSN.RESIDUAL_DISCLOSED` |
| R5 重复试验充分性 | `check_repeated_trials` | `RSN.SINGLE_TRIAL` | `RSN.REPEATED_TRIALS` |
| R6 成本质量非对称解耦 | `check_cost_quality` | `RSN.COST_QUALITY_POOLED` | `RSN.COST_QUALITY_DECOUPLED` |
| R7 策略架构 profile | `check_architecture` | `RSN.ARCHITECTURE_IGNORED` | `RSN.ARCHITECTURE_PROFILED` |

- 入参：真 bool + 受控枚举 `distribution_reported`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `RSN.INVALID_INPUT`；`no` 合法触发 R1 gap。
- 四值边界六字段固定；flag `RSN_SCORED` / `RSN_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_reasoning_stability_noise_probe_20261203.py` 与 stability_agreement / winners_curse 零回归全绿。

## 4. RD-3 沉淀（实验层不代码化）

- 77% 胜率 / 30 试验 / 10 策略 / 12 模型 / 6 任务 / 3/4 方差属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - 分数是分布非点估计，单次观测可静默误排系统——呼应 `winners_curse` 点估计主张、`trustworthy_verdict` 单轴不可靠；
  - 高 head-to-head 胜率仍非确定，须披露单次误排风险——呼应 `stability_agreement` 内稳≠一致、`judge_invariance` 不变性≠正确；
  - 方差须分跨基准不均（Global）与基准内随机（Run），混同使结构不可辨——呼应 `distribution_estimand` 估计量分离、`gain_attribution` 归因分解；
  - 结构残余被单次评估吸收须披露，不可静默低估方差——呼应 `claim_rigor` 口径诚实、`winners_curse` 不确定性报告；
  - 分布须多次独立试验估计，单次估分布不可靠——呼应 `stability_agreement` test-retest、`evaluation_rigor`；
  - 成本与质量非对称解耦，便宜方法结构免疫联合失败，不外推——呼应 `condition_sensitivity` 方向对照、`criteria_alignment` TASK_SPECIFIC_OVERFIT；
  - 稳定性 profile 依策略架构，不外推单策略——呼应 `criteria_alignment` 判据忠实、`distribution_estimand` 外推。

## 5. 不变项

未改权威态/判定/账本既有证据（仅追加）/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
