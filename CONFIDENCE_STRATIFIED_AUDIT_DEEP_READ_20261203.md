# 置信分层审计与效率边界深读报告（2026-12-03 Safari 第一百一十九轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2610.35698`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2610.35698 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S436。

## 1. 论文一手要点（arXiv:2610.35698）

**标题**：From Self-Confidence to Statistical Accuracy: Scaling Human-in-the-Loop Evaluation with Direct and LLM-Assisted Auditing
**作者**：Harine Choi, Chenchen Kuai, Zihao Li, Jiwan Jiang, Yunlong Zhang, Zhiwen Fan, Zhengzhong Tu, Yang Zhou｜2026-10-26｜cs.CL｜21 页 8 图。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. LLM/MLLM 自报置信度常误校准，但仍可用于高效评估。
2. LLM-as-a-judge 提供可扩展替代直接人工审计，但实益取决于校准质量与推断成本。
3. 统一统计框架覆盖两条评估路线的多种采样策略。
4. direct auditing：confidence-stratified sampling 从部分验证输出恢复 population accuracy，无需 calibrated confidence；刻画有限样本不确定度，分析高度不均 confidence strata 如何影响审计效率与标签分配。
5. judge-assisted evaluation：judge 用 sensitivity 与 false-positive rate 建模，得 error-corrected estimator 含 calibration uncertainty。
6. 两路线通过 human-label 与 total-cost 效率边界比较。
7. MMLU-Pro/MMMU-Pro 上误校准 self-confidence 仍支持统计有效的分层审计；高度不平衡 confidence 分布下 proportional allocation 相对等层分配大幅降估计误差。
8. judge-assisted 只有小部分 target-verifier 对满足理想 human-label 效率条件，自动推断成本进一步限制潜在节省。
9. 核心：置信分层与 judge 校正是两条可比较的审计路线，效率须按 human-label 与总成本边界评估。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `verifier_groundtruth` | 验证器输出当真值 | 非"confidence 分层恢复 population accuracy" |
| `measurement_first_audit` (MFA) | 污染主张按证据分级与 scorer 验证门 | 非"两路线效率边界" |
| `instrument_calibration` | 已知构造 foil 校准 | 非"sensitivity/FPR 建模的 error-corrected 估计" |
| 全仓 grep | `confidence-stratified` / `population accuracy recovery` / `sensitivity false-positive rate` / `efficiency boundary` / `proportional allocation` | 探针层零命中 |

**裁决**：真缺项。"置信分层 + 无需校准即可分层 + judge sensitivity/FPR + error-corrected 含校准不确定度 + 两路线效率边界 + proportional 分配 + 误校准仍可用"是独立维度。

## 3. RD-2 落地：`svagent/confidence_stratified_audit_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| V1 置信分层审计 | `check_confidence_stratified` | `CSA.UNIFORM_SAMPLING` | `CSA.CONFIDENCE_STRATIFIED` |
| V2 无需校准即可分层 | `check_no_calibration` | `CSA.CALIBRATION_REQUIRED` | `CSA.NO_CALIBRATION_NEEDED` |
| V3 judge sensitivity/FPR（受控枚举） | `check_judge_modeling` | `CSA.JUDGE_RAW_SCORE` | `CSA.JUDGE_SENSITIVITY_FPR` |
| V4 error-corrected 含不确定度 | `check_error_corrected` | `CSA.CORRECTION_IGNORES_UNCERTAINTY` | `CSA.ERROR_CORRECTED` |
| V5 两路线效率边界 | `check_efficiency_boundary` | `CSA.SINGLE_ROUTE` | `CSA.EFFICIENCY_BOUNDARY` |
| V6 proportional 分配 | `check_proportional` | `CSA.EQUAL_ALLOCATION` | `CSA.PROPORTIONAL_ALLOCATION` |
| V7 误校准仍可用 | `check_miscalibration_usable` | `CSA.MISCALIBRATION_DISCARDS` | `CSA.MISCALIBRATION_USABLE` |

- 入参：真 bool + 受控枚举 `audit_scope`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `CSA.INVALID_INPUT`；`no` 合法触发 V3 gap。
- 四值边界六字段固定；flag `CSA_SCORED` / `CSA_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_confidence_stratified_audit_probe_20261203.py` 与 verifier_groundtruth / measurement_first_audit / instrument_calibration 零回归全绿；flag 唯一；全仓 194 个 `_SCORED` flag 无跨文件重复。

## 4. RD-3 沉淀（实验层不代码化）

- MMLU-Pro/MMMU-Pro / 效率比 / 56 对中 6 对属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - confidence-stratified sampling 无需校准即可恢复 population accuracy——呼应 `instrument_calibration` 已知构造校准、`total_evaluation_error` 方差分解；
  - judge 用 sensitivity/FPR 建模得 error-corrected 估计——呼应 `verifier_groundtruth` 验证器可信、`measurement_first_audit` scorer 验证门；
  - 校正须含 calibration uncertainty，否则过自信——呼应 `total_evaluation_error` SE 校正、`claim_rigor` 区间；
  - 两路线按 human-label 与总成本边界比较——呼应 `benchmark_maintenance_debt` 资源预算、`gain_attribution` 归因；
  - 高度不平衡下 proportional 分配降误差——呼应 `distribution_estimand` 估计量分离、`evaluation_rigor` 分母；
  - 误校准置信仍可用于有效分层，不外推弃用——呼应 `monitor_calibration` 判决≠解释、`condition_sensitivity` 边界；
  - 只有部分 target-verifier 对满足效率条件，须筛选而非默认——呼应 `measurement_first_audit` 主张按证据分级、`judge_task_dependence` 任务依赖。

## 5. 边界不变声明

未改权威态/判定/账本既有证据（仅追加）；未解锁 GATED；未注册 `_LAZY`；未改被评 judge；不自封 L3/L5；未开 WMA；未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
