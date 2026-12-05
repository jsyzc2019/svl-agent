# judge 异质可靠性聚合深读报告（2026-12-03 Safari 第一百一十七轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2611.05556`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实，v3）。
- 入账核对：落地前 `grep -c 2611.05556 SESSION_HANDOFF.md` = 0，未重复入账。
- 候选 `arXiv:2611.39969`（Agreement With Humans Is Not a Property of the Judge）`grep -c` = 1 已入账且 `judge_panel_agreement` 覆盖，跳过。
- 本探针入账后章节：§4S434。

## 1. 论文一手要点（arXiv:2611.05556）

**标题**：AGORA: Sample-Efficient Aggregation of LLM Judges with Heterogeneous Reliability
**作者**：Junhyung Ahn｜2026-11-03v1 / 12-01v3｜cs.AI/cs.CL。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. LLM 广泛作 judge 评生成系统，其 reliability（区分 item 质量差异的能力）在 judge 与维度间差异大。
2. 聚合评分在 item 少且无 human labels 时尤其难。
3. 现有方法要么忽略可靠性差异（mean aggregation），要么从有限数据估太多参数（Dawid-Skene）。
4. AGORA 无监督方法：仅从观察评分联合估计 latent item qualities 与 dimension-specific judge reliabilities。
5. 基于 item response theory，利用评分尺度序数结构把每 judge 参数从评分类别数的平方降到线性，并利用跨评估维度相关性。
6. 理论上 judge 可靠性差异越大，AGORA 相对 mean 用更少 item 获更大精度增益，即使两模型均正确指定也比 Dawid-Skene 更样本高效。
7. 三基准上 AGORA 在小样本与全样本均达评估聚合器中与人类评分最高相关，pairwise 扩展匹配或超过基线。
8. 核心：judge 可靠性异质须显式建模、无标签可联合估计、等权 mean 掩盖可靠性差异、trust weighting 须有先验证据与 validity 对照。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `judge_panel_agreement` | 面板一致性与人类对齐 | 非"按可靠性加权聚合方法" |
| `stability_agreement` (STA) | 内稳 vs 跨评一致 | 非"无监督从评分估 reliability" |
| `trustworthy_verdict` (TVR) | 单 judge 三维联合 | 非多 judge 聚合权重 |
| 全仓 grep | `heterogeneous reliability` / `reliability-weighted aggregation` / `item response theory` / `dispersion statistic` / `sample-efficient aggregation` | 探针层零命中 |

**裁决**：真缺项。"异质可靠性建模 + 无监督联合估计 + IRT 序数降参 + 可靠性加权 + 样本效率 + 无标签 dispersion 预示 + weights 与 validity 对照"是独立维度。

## 3. RD-2 落地：`svagent/judge_reliability_aggregation_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| V1 异质可靠性建模 | `check_heterogeneity` | `JRA.RELIABILITY_IGNORED` | `JRA.HETEROGENEITY_MODELED` |
| V2 无监督联合估计 | `check_joint_estimation` | `JRA.LABELS_REQUIRED` | `JRA.JOINTLY_ESTIMATED` |
| V3 IRT 序数降参 | `check_ordinal` | `JRA.PARAMS_UNCONSTRAINED` | `JRA.ORDINAL_STRUCTURE_USED` |
| V4 可靠性加权（受控枚举） | `check_weighting` | `JRA.EQUAL_WEIGHTED` | `JRA.RELIABILITY_WEIGHTED` |
| V5 样本效率 | `check_sample_efficiency` | `JRA.LARGE_SAMPLE_ONLY` | `JRA.SAMPLE_EFFICIENCY` |
| V6 无标签 dispersion 预示 | `check_dispersion` | `JRA.WEIGHTING_UNMOTIVATED` | `JRA.DISPERSION_DIAGNOSTIC` |
| V7 weights 与 validity 对照 | `check_weight_validity` | `JRA.WEIGHTS_UNVALIDATED` | `JRA.WEIGHTS_VALIDITY_CHECKED` |

- 入参：真 bool + 受控枚举 `weight_scope`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `JRA.INVALID_INPUT`；`no` 合法触发 V4 gap。
- 四值边界六字段固定；flag `JRA_SCORED` / `JRA_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_judge_reliability_aggregation_probe_20261203.py` 与 judge_panel_agreement / stability_agreement / trustworthy_verdict 零回归全绿；flag 唯一；全仓 190 个 `_SCORED` flag 无跨文件重复。

## 4. RD-3 沉淀（实验层不代码化）

- 参数平方→线性 / 三基准 / 小样本增益属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - judge 可靠性异质须显式建模，等权 mean 忽略差异——呼应 `judge_panel_agreement` 面板、`trustworthy_verdict` item-specific；
  - 无标签可从评分联合估 item 质量与 judge reliability——呼应 `instrument_calibration` 已知构造校准、`construct_sensitivity_validity` 验证集；
  - IRT 序数结构降参使有限样本可估——呼应 `distribution_estimand` 估计量分离、`evaluation_rigor` 分母；
  - 按可靠性加权使随机 judge 近零权重——呼应 `winners_curse` 虚增、`measurement_first_audit` scorer 验证；
  - 样本效率须在小样本实证，非只在全样本有效——呼应 `benchmark_maintenance_debt` 资源预算、`condition_sensitivity` 边界；
  - 无标签 dispersion 预示 trust weighting 加权前可判——呼应 `diagnose_intervene` 干预前诊断、`gate_evidence` digest；
  - learned weights 须与 human validity 对照——呼应 `criteria_alignment` 判据忠实、`gauge_ranking_validity` 锚定正确。

## 5. 边界不变声明

未改权威态/判定/账本既有证据（仅追加）；未解锁 GATED；未注册 `_LAZY`；未改被评 judge；不自封 L3/L5；未开 WMA；未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
