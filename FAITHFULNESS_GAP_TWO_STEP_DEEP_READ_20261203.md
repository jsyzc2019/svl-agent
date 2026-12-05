# 忠实性缺口两步分离深读报告（2026-12-03 Safari 第九十八轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2606.00476`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2606.00476 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S412。

## 1. 论文一手要点（arXiv:2606.00476）

**标题**：Doing What They Say, Not What They Reason: Locating the Faithfulness Gap in LLM Agents
**作者**：Yufeng Wang｜2026-05-30 v1，2026-07-06 v2｜cs.AI。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. 在有可验证参考动作的德州扑克模拟器中研究 agent 是否按所述推理行动——把忠实性缺口分两步：
   - reasoning→conclusion：所述决定能否从 agent 自身推理推出；
   - conclusion→action：agent 是否执行其所陈述的决定。
2. 两步行为差异很大：conclusion→action 可靠——从显式 tag 读结论时不一致仅 0.7%（Claude Haiku 4.5）/ 1.4%（DeepSeek-Reasoner）；free-text 提取结论却报 22–26%——**主要是结论如何被解析的产物，非模型属性**。
3. reasoning→conclusion 才失效，但非单一主导失败：错误约均分于坏输入、borderline 情形、规则误用（从正确估计的输入推出与自身重述规则矛盾的结论）。
4. 成分模型依赖：规则误用占 Haiku 可解释错误约三分之一，DeepSeek 仅 8%。
5. 稳健信号是方向性的：误用自身规则时几乎总（Haiku 99.5%）朝 risk-averse 方向错。
6. 部分是对冲行为非能力极限：机械套用规则的指令使误用率减半（13.9%→6.8%）、遵守提升 8 个百分点。
7. 结论：过程忠实性评估应用机器可检查结论并探方向性偏误，不假设单一上游失败，以免**把测量噪声当模型行为**。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `work_report_fidelity` (WRP) | 工作报告对轨迹/观察/成功的忠实性 | 非"推理→结论 vs 结论→行动"两步缺口定位、非解析产物披露 |
| `cot_evidence_chain` (CEC) | CoT 可定位性 vs 忠实性属性分离 | 非两步分解与方向性偏误 |
| `feedback_fidelity` (FFP) | 反馈追溯/压缩 | 非此两步语义 |
| 全仓 grep | `faithfulness gap` / `reasoning-to-conclusion` / `conclusion-to-action` / `risk-averse direction` / `extraction artifact` | 探针层零命中 |

**裁决**：真缺项。"两步缺口分离 + 解析产物≠模型属性 + 错误成分分解 + 方向性偏误 + 机械套用干预 + 模型依赖披露"是独立维度。

## 3. RD-2 落地：`svagent/faithfulness_gap_two_step_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| F1 两步缺口分离 | `check_two_steps` | `FGF.TWO_STEPS_CONFLATED` | `FGF.TWO_STEPS_SEPARATED` |
| F2 解析产物披露（受控枚举） | `check_extraction_artifact` | `FGF.EXTRACTION_ARTIFACT_HIDDEN` | `FGF.EXTRACTION_ARTIFACT_DISCLOSED` |
| F3 错误成分分解 | `check_error_composition` | `FGF.SINGLE_FAILURE_ASSUMED` | `FGF.ERROR_COMPOSITION_DECOMPOSED` |
| F4 方向性偏误 | `check_directional_bias` | `FGF.DIRECTIONAL_BIAS_UNPROBED` | `FGF.DIRECTIONAL_BIAS_PROBED` |
| F5 机械套用干预 | `check_mechanical_override` | `FGF.HEDGING_CAPABILITY_CONFLATED` | `FGF.MECHANICAL_OVERRIDE_TESTED` |
| F6 模型依赖披露 | `check_model_dependence` | `FGF.COMPOSITION_GENERALIZED` | `FGF.COMPOSITION_MODEL_DEPENDENT` |
| F7 参考动作可验证 | `check_reference_action` | `FGF.REFERENCE_ACTION_ABSENT` | `FGF.REFERENCE_ACTION_VERIFIABLE` |

- 入参：真 bool + 受控枚举 `extraction_tag`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `FGF.INVALID_INPUT`；`no` 合法触发 F2 gap。
- F1 两步"已检查"语义对称判定：任一步未检查即 `TWO_STEPS_CONFLATED`（避免只检查单步的反向漏判）。
- 四值边界六字段固定；flag `FGF_SCORED` / `FGF_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_faithfulness_gap_two_step_probe_20261203.py` 与 work_report_fidelity / cot_evidence_chain 零回归全绿。

## 4. RD-3 沉淀（实验层不代码化）

- 0.7%/1.4%/22-26%/99.5%/13.9%→6.8% 属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - 忠实性缺口须分推理→结论与结论→行动两步定位，失败源不可混——呼应 `work_report_fidelity` 轨迹核验、`plan_step_conflation` 失败源分离；
  - 提取方式是测量产物非模型属性，free-text 提取噪声不可当行为不一致——呼应 `instrument_calibration` 工具读数、`infra_eval_rigor` 仪器效应；
  - 错误须分解为坏输入/borderline/规则误用，不假设单一上游失败——呼应 `diagnose_intervene` 诊断干预、`gain_attribution` 归因分解；
  - 误用自身规则有方向性（risk-averse），须探方向非只看误用率——呼应 `condition_sensitivity` 方向对照、`criteria_alignment` 判据忠实；
  - 机械套用指令可区分对冲与能力极限，避免把可缓解行为当能力缺陷——呼应 `dose_observability` 剂量-可测、`diagnose_intervene` 消融；
  - 错误成分模型依赖，不外推单模型结论——呼应 `stability_agreement` 跨评差异、`criteria_alignment` TASK_SPECIFIC_OVERFIT；
  - 忠实性评估须用可验证参考动作校准，否则不可校准——呼应 `verifier_groundtruth` 真值来源、`gate_evidence` digest 充分性。

## 5. 不变项

未改权威态/判定/账本既有证据（仅追加）/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
