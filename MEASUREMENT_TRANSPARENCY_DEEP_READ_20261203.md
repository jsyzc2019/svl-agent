# 自动标签测量透明度深读报告（2026-12-03 Safari 第一百一十一轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2610.30491`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实，v2）。
- 入账核对：落地前 `grep -c 2610.30491 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S428。

## 1. 论文一手要点（arXiv:2610.30491）

**标题**：What the Trace Shows and What the Label Says: Auditing Behavioral Detectors in Agent Evaluation
**作者**：Idunnuoluwa A. Adeniji, Shilpika, Michael E. Papka｜2026-10-21v1 / 11-18v2｜cs.AI/cs.SE。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. agent 评估常把执行 trace 归约为标签（最终答案正确性/工具验证/故障传播），这些标签是解析器/行为检测器/harness 规则产出的测量，评估却少报测量是否贴合其所描述的 trace。
2. GSM8K + 偶发损坏计算器给出"工具实际返回/模型后来使用/检测器报告"三者 ground truth；化学检索任务测模型无法重算工具输出的情形。
3. 八模型每模型至多 1000 trace，最终正确性/可见再验证/故障传播系统性互相矛盾。
4. 最常见 gap 是静默工具输出覆盖：模型未再调用工具即替换损坏值，错误停止传播而验证检测器记录不到重查。
5. 人工复核发现验证标签最不可靠（κ=0.29），检查行为依任务而变（算术重查、化学从不重查）。
6. 执行上限与服务失败也改变被测量对象。
7. 测量透明度：自动标签应随附其证据、检测器问题是否适用、运行是否被截断、及任何人工修正。
8. trace viewer 让这些信息与报告结果一并可检视。
9. 核心：标签是测量须可回源（证据/适用性/截断/人工修正），不能把最终分数当自解释。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `work_report_fidelity` | 报告是否忠实于行为 | 非"标签是否附其证据与适用性" |
| `silent_value_completion` | 静默值补全行为本身 | 非"标签测量可回源" |
| `gate_evidence` (GEP) | 门控 digest 充分 | 非 detector 问题适用性与运行截断披露 |
| 全仓 grep | `measurement transparency` / `detector question applied` / `run censored` / `human correction retained` / `label evidence attached` | 探针层零命中 |

**裁决**：真缺项。"标签附证据 + 检测器适用性 + 截断披露 + 人工修正保留 + 三类标签分离 + 任务依赖性披露 + 测量行为分歧审计"是独立维度。silent override 与 κ=0.29 语义已由 `silent_value_completion`/`verifier_groundtruth` 覆盖，作沉淀不重复造。

## 3. RD-2 落地：`svagent/measurement_transparency_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| V1 标签附证据 | `check_label_evidence` | `MTR.LABEL_BARE` | `MTR.LABEL_WITH_EVIDENCE` |
| V2 检测器适用性 | `check_applicability` | `MTR.APPLICABILITY_BLIND` | `MTR.APPLICABILITY_CHECKED` |
| V3 运行截断披露（受控枚举） | `check_censoring` | `MTR.CENSORING_HIDDEN` | `MTR.CENSORING_DISCLOSED` |
| V4 人工修正保留 | `check_corrections` | `MTR.CORRECTIONS_DISCARDED` | `MTR.CORRECTIONS_RETAINED` |
| V5 三类标签分离 | `check_labels_separated` | `MTR.LABELS_COLLAPSED` | `MTR.LABELS_SEPARATED` |
| V6 任务依赖性披露 | `check_task_dependence` | `MTR.TASK_DEPENDENCE_HIDDEN` | `MTR.TASK_DEPENDENCE_DISCLOSED` |
| V7 测量行为分歧审计 | `check_measurement_behavior` | `MTR.MEASUREMENT_BEHAVIOR_ASSUMED` | `MTR.MEASUREMENT_BEHAVIOR_AUDITED` |

- 入参：真 bool + 受控枚举 `label_scope`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `MTR.INVALID_INPUT`；`no` 合法触发 V3 gap。
- 四值边界六字段固定；flag `MTR_SCORED` / `MTR_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_measurement_transparency_probe_20261203.py` 与 work_report_fidelity / silent_value_completion / gate_evidence 零回归全绿；flag 唯一；全仓 178 个 `_SCORED` flag 无跨文件重复。

## 4. RD-3 沉淀（实验层不代码化）

- κ=0.29 / 八模型 × 1000 trace / 算术重查 vs 化学不重查属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - 标签是测量须可回源（证据/适用性/截断/人工修正），最终分数不自解释——呼应 `gate_evidence` digest 充分、`claim_rigor`；
  - 静默工具输出覆盖使错误停止传播而验证检测器无记录——呼应 `silent_value_completion`、`verifier_groundtruth`（已覆盖，不重复造）；
  - 检测器问题适用性须先判，不适用标签不硬套——呼应 `measurement_first_audit` 通道适用、`judge_information_set` 构念；
  - 运行截断/服务失败改变被测量对象须披露——呼应 `gate_evidence` 误拒、`evaluation_rigor` 分母；
  - 人工修正与自动标签并列保留使分歧可查——呼应 `criteria_alignment` 盲重标、`construct_sensitivity_validity` 验证集审计；
  - 正确性/验证/传播三类标签分离报——呼应 `trustworthy_verdict` 全 cell、`monitor_calibration` 判决≠解释；
  - 检查行为依任务而变须披露不外推——呼应 `judge_task_dependence` 任务类型依赖、`condition_sensitivity` 条件边界。

## 5. 边界不变声明

未改权威态/判定/账本既有证据（仅追加）；未解锁 GATED；未注册 `_LAZY`；未改被评 judge；不自封 L3/L5；未开 WMA；未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
