# 提示词榜单排名稳定性深读报告（2026-12-03 Safari 第一百零四轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2606.24381`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2606.24381 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S420。

## 1. 论文一手要点（arXiv:2606.24381）

**标题**：On the Stability of Prompt Ranking in Large Language Model Evaluation
**作者**：Shaoshuai Du, Penghao Liang, Yixian Shen, Chuanqi Shi, Hang Zhang, Lun Wang｜2026-06-23｜cs.CL/cs.AI。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. prompt 评估→排名→选 top-1 的 workflow 隐含假设：排名在评估条件微变下稳定。
2. 三开放权重 LLM × 两基准，随机种子与有限评估子集下：整体 rank correlation 常中等偏高，但 **top-performing prompt 的身份频繁变化**——选择决策不可靠。
3. 提出稳定性感知选择：**lower confidence bound**（兼顾表现与方差）。
4. 在不稳定场景提升鲁棒性，在稳定场景仍有竞争力。
5. 结论：prompt 选择与 LLM 基准须计入评估不确定性。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `winners_curse` (WCP) | 选择复用通胀/点估计主张/胜者未校正 | 非"榜单相关高但 top-1 身份变化"的决策级不稳定性 |
| `reasoning_stability_noise` (RSN) | 分数分布/Global-Run Noise | 针对推理策略系统，非 prompt 选择的 lower confidence bound |
| `selector_signal` (SSL) | 按概率 vs 按选中答案评估 | 非 top-1 排名稳定性 |
| 全仓 grep | `rank correlation` / `top-1 identity` / `lower confidence bound` / `selection stability` | 探针层零命中 |

**裁决**：真缺项。"榜单相关≠决策稳定 + top-1 身份变化披露 + 种子/子集变异检验 + 下方置信界选择 + 选择不确定性计入"是独立维度。

## 3. RD-2 落地：`svagent/prompt_ranking_stability_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| P1 榜单相关≠决策稳定 | `check_decision_stability` | `PRS.CORRELATION_AS_STABILITY` | `PRS.DECISION_STABILITY_CHECKED` |
| P2 top-1 身份变化（受控枚举） | `check_top1_disclosure` | `PRS.TOP1_CHANGES_HIDDEN` | `PRS.TOP1_CHANGES_DISCLOSED` |
| P3 种子/子集变异检验 | `check_variability` | `PRS.VARIABILITY_UNTESTED` | `PRS.VARIABILITY_TESTED` |
| P4 下方置信界选择 | `check_lower_bound` | `PRS.MEAN_ONLY_SELECTION` | `PRS.LOWER_BOUND_SELECTION` |
| P5 选择不确定性计入 | `check_uncertainty` | `PRS.UNCERTAINTY_IGNORED` | `PRS.UNCERTAINTY_ACCOUNTED` |
| P6 稳定/不稳定场景分化 | `check_regimes` | `PRS.REGIMES_POOLED` | `PRS.REGIMES_DIFFERENTIATED` |
| P7 稳健性提升归因 | `check_robustness_attribution` | `PRS.ROBUSTNESS_UNATTRIBUTED` | `PRS.ROBUSTNESS_ATTRIBUTED` |

- 入参：真 bool + 受控枚举 `ranking_scope`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `PRS.INVALID_INPUT`；`no` 合法触发 P2 gap。
- 四值边界六字段固定；flag `PRS_SCORED` / `PRS_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_prompt_ranking_stability_probe_20261203.py` 与 winners_curse / reasoning_stability_noise 零回归全绿。

## 4. RD-3 沉淀（实验层不代码化）

- 三模型两基准 / rank correlation 中高 / top-1 频繁变化属实验层，不映射本仓判定。
- 洞察沉淀：
  - 整体排名相关高不等于 top-1 选择稳定，两种一致性须分离——呼应 `winners_curse` 选择复用、`stability_agreement` 内稳≠跨评一致；
  - top-1 身份跨条件变化须披露，平均排名掩盖选择不可靠——呼应 `reasoning_stability_noise` 单次误排、`judge_invariance` 全 cell；
  - 排名稳定性须在随机种子与有限子集变异下检验——呼应 `reasoning_stability_noise` 重复试验、`evaluation_rigor`；
  - 下方置信界兼顾表现与方差，优于纯均值选择——呼应 `winners_curse` 不确定性报告、`trustworthy_verdict` 单轴不可靠；
  - 选择须计入评估不确定性，否则决策脆弱不可复现——呼应 `claim_rigor` 口径诚实、`gate_evidence` 误拒；
  - 稳定/不稳定场景须分化报告，方法适用边界清楚——呼应 `criteria_alignment` TASK_SPECIFIC_OVERFIT、`condition_sensitivity`；
  - 鲁棒性提升须归因稳定性感知机制，非巧合——呼应 `gain_attribution` 归因分解、`diagnose_intervene`。

## 5. 不变项

未改权威态/判定/账本既有证据（仅追加）/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
