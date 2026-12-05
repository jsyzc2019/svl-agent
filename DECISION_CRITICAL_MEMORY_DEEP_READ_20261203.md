# 决策关键记忆双层深读报告（2026-12-03 Safari 第九十九轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2612.01503`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2612.01503 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S414。

## 1. 论文一手要点（arXiv:2612.01503）

**标题**：DC-Bench: Does Agent Memory Keep What Decisions Depend On?
**作者**：Leon Oks, Kelvin Li 等 7 作者｜2026-12-01｜cs.AI。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. agent 多步任务常需当前观察中已不可见的早前信息；定义**决策关键**（decision-critical）=改变其值会改变正确下一步动作，而任务与当前观察固定。
2. 现有记忆基准测信息恢复或任务执行，但不系统检查"改变被测早前信息是否会改变正确下一步动作"。
3. DC-Bench：800 轨迹对 × 八领域（web/desktop/mobile/tool use），每对仅早前信息局部不同、任务与当前观察共享，但要求不同下一步动作。
4. 双层评估：L1 信息可恢复性（固定 reader 从记忆恢复）、L2 决策使用（固定 policy 支持正确动作选择）。
5. **配对准确率**须两条轨迹都对，默认答案只对一条不得分。
6. 12 方法最佳配对准确率 L1 57.5% / L2 27.9%；DC-Ledger（训练免、推理时按"不同值如何改变正确动作"选 ledger 字段）达 L1 64.6% / L2 37.5%——**L1 与 L2 有显著落差**。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `memory_lifecycle` (MLP) | 记忆信用/归因/筛选/衰减 | 非"决策关键性"定义与 L1/L2 双层测量 |
| `memory_scope` | 记忆范围边界 | 非"改值才改变动作"配对构造 |
| `evidence_acquisition` (EAC) | 证据发现-获取-观察覆盖 | 非记忆恢复 vs 决策使用分离 |
| 全仓 grep | `decision-critical` / `information recoverability` / `paired accuracy` / `change value changes action` | 探针层零命中 |

**裁决**：真缺项。"决策关键性定义 + L1 恢复/L2 决策双层分离 + 配对准确率 + 默认答案惩罚 + 决策相关字段选择"是独立维度。

## 3. RD-2 落地：`svagent/decision_critical_memory_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| D1 决策关键性（受控枚举） | `check_criticality` | `DCM.CRITICALITY_UNDEFINED` | `DCM.CRITICALITY_DEFINED` |
| D2 双层分离 | `check_layers` | `DCM.LAYERS_CONFLATED` | `DCM.LAYERS_SEPARATED` |
| D3 配对准确率 | `check_paired_accuracy` | `DCM.SINGLE_ACCURACY_USED` | `DCM.PAIRED_ACCURACY_USED` |
| D4 局部扰动构造 | `check_local_perturbation` | `DCM.PAIR_CONFOUNDED` | `DCM.LOCAL_PERTURBATION_PAIR` |
| D5 决策相关字段选择 | `check_relevant_fields` | `DCM.RELEVANCE_BLIND` | `DCM.DECISION_RELEVANT_FIELDS` |
| D6 恢复-使用落差披露 | `check_gap_disclosure` | `DCM.GAP_HIDDEN` | `DCM.GAP_DISCLOSED` |
| D7 动作随值变化校验 | `check_action_varies` | `DCM.ACTION_INVARIANT_ASSUMED` | `DCM.ACTION_VARIES_WITH_VALUE` |

- 入参：真 bool + 受控枚举 `criticality_defined`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `DCM.INVALID_INPUT`；`no` 合法触发 D1 gap。
- 四值边界六字段固定；flag `DCM_SCORED` / `DCM_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_decision_critical_memory_probe_20261203.py` 与 memory_lifecycle / evidence_acquisition 零回归全绿。

## 4. RD-3 沉淀（实验层不代码化）

- 800 轨迹对 / 八领域 / L1 57.5% / L2 27.9% / DC-Ledger 64.6%/37.5% 属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - 决策关键性须按"改值是否改变正确动作"定义，而非只测信息恢复——呼应 `evidence_acquisition` 观察覆盖、`condition_sensitivity` 条件对照；
  - 信息可恢复（L1）不等于决策可用（L2），两层落差须显式分离——呼应 `monitorability` 可测性、`instrument_calibration` 一致≠有效；
  - 配对准确率须两条轨迹都对，默认答案只对一条不得分——呼应 `stability_agreement` 双向、`gate_evidence` 误拒；
  - 轨迹对须仅早前信息局部不同其余共享，差异才可归因——呼应 `injection_surface` payload 恒定、`condition_sensitivity`；
  - 记忆字段应按"如何改变正确动作"选择，非无差别记录——呼应 `memory_lifecycle` 筛选、`silent_value_completion` 隐藏值补全；
  - L1 与 L2 落差须披露，只报恢复率会掩盖决策失效——呼应 `criteria_alignment` score-criteria decoupled、`claim_rigor`；
  - 关键性须校验"改值确实改动作"，不能假设不变——呼应 `dose_observability` 剂量-可测、`instrument_calibration` foil。

## 5. 不变项

未改权威态/判定/账本既有证据（仅追加）/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
