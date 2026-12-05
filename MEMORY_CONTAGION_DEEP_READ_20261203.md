# 记忆偏差跨时间传播深读报告（2026-12-03 Safari 第一百零一轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2606.23195`（arXiv 官方 abs v2 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2606.23195 SESSION_HANDOFF.md` = 0，未重复入账。
- 数字口径：以 abs v2 摘要为准（权威一手）。HTML v1 早期版本含 authority 探索性 Γ=11.45，abs v2 明确 15 个对照实验权威偏差 Γ_A=0.00 全不传播；采用 abs v2。
- 本探针入账后章节：§4S416。

## 1. 论文一手要点（arXiv:2606.23195）

**标题**：Memory Contagion: Cross-Temporal Propagation of Evaluator Bias via Agent Memory
**作者**：Zewen Liu｜2026-06-22 v1，2026-06-24 v2｜cs.LG/cs.AI/cs.CL｜12 页 3 图 4 表。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. 现有记忆退化工作假设记忆来自无偏经验；本文指出有偏 evaluator（reward model/人类反馈/其他 agent）使 agent 经验带偏。
2. 这些轨迹存入并整合进记忆后，偏差传给未来从同一记忆库检索的 agent，**即使整合完美（oracle）仍传播**——Memory Contagion。
3. 长度偏好：旧模型（DeepSeek V4-Chat）完美整合下跨时间传播 Γ_A=13.18；新模型（V4-Pro/Claude）免疫——有偏输入是充分因，且传播是**模型代依赖**的。
4. 权威偏差：15 个对照多种子实验全部不传播 Γ_A=0.00——并非所有 evaluator 偏差都能经当前记忆架构跨时间边界（**偏差类型依赖**）。
5. **无观测安全阈值**：长度偏差在污染率低至 p=0.2 即检出传播。
6. 分内容型与检索型分量，内容污染主导。
7. 结论：当前记忆设计存在关键但依条件的脆弱性，提供跨时间偏差传播形式化工具。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `memory_lifecycle` (MLP) | 记忆信用/归因/筛选/衰减 | 非"evaluator 偏差经记忆跨时间传播" |
| `feedback_compounding` | 反馈累积 | 非跨时间/跨 agent 记忆库传播与无安全阈值 |
| `dose_observability` (DOS) | 剂量-可测共变 | 非污染率阈值在记忆传播语境 |
| 全仓 grep | `memory contagion` / `cross-temporal bias propagation` / `biased evaluator` / `no safe threshold` / `oracle consolidation` | 探针层零命中 |

**裁决**：真缺项。"有偏经验输入 + 完美整合仍传播 + 偏差类型依赖 + 模型代依赖 + 无安全阈值 + 内容vs检索分量 + 跨时间路径校验"是独立维度。

## 3. RD-2 落地：`svagent/memory_contagion_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| C1 有偏经验输入 | `check_biased_experience` | `MCT.UNBIASED_EXPERIENCE_ASSUMED` | `MCT.BIASED_EXPERIENCE_TRACKED` |
| C2 完美整合仍传播（受控枚举） | `check_oracle_consolidation` | `MCT.CONSOLIDATION_AS_CAUSE` | `MCT.CONTAGION_UNDER_ORACLE` |
| C3 偏差类型依赖 | `check_bias_type` | `MCT.BIAS_TYPE_GENERALIZED` | `MCT.BIAS_TYPE_DEPENDENT` |
| C4 模型代依赖 | `check_generation` | `MCT.GENERATION_IGNORED` | `MCT.GENERATION_DEPENDENT` |
| C5 无安全阈值 | `check_safe_threshold` | `MCT.THRESHOLD_ASSUMED` | `MCT.NO_SAFE_THRESHOLD` |
| C6 内容vs检索分量 | `check_components` | `MCT.COMPONENT_UNDECOMPOSED` | `MCT.CONTENT_RETRIEVAL_DECOMPOSED` |
| C7 跨时间路径校验 | `check_cross_temporal` | `MCT.SINGLE_SESSION_SCOPED` | `MCT.CROSS_TEMPORAL_VERIFIED` |

- 入参：真 bool + 受控枚举 `oracle_consolidation`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `MCT.INVALID_INPUT`；`no` 合法触发 C2 gap。
- C5 语义倒置：`threshold_claimed=True` 且低剂量仍传播时判 gap（假设安全阈值掩盖低剂量传播）。
- 四值边界六字段固定；flag `MCT_SCORED` / `MCT_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_memory_contagion_probe_20261203.py` 与 memory_lifecycle / dose_observability 零回归全绿。

## 4. RD-3 沉淀（实验层不代码化）

- Γ_A=13.18 / 0.00 / p=0.2 / 15 实验属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - evaluator 偏差可经经验进入记忆并跨时间传播，传染源须追踪——呼应 `memory_lifecycle` 归因、`feedback_compounding` 反馈累积；
  - 完美整合仍传播说明有偏输入是充分因，不可只归因整合机制——呼应 `gain_attribution` 归因分解、`diagnose_intervene` 诊断干预；
  - 偏差类型依赖（长度传、权威不传），不外推所有偏差可跨时间——呼应 `criteria_alignment` TASK_SPECIFIC_OVERFIT、`condition_sensitivity`；
  - 模型代依赖（旧模型传、新模型免疫），不外推单代结论——呼应 `stability_agreement` 跨评差异、`distribution_estimand` 外推；
  - 低污染率仍传播=无安全阈值，不假设存在安全剂量——呼应 `dose_observability` 剂量-可测、`risk` 边界；
  - 内容型与检索型分量须分解，内容污染主导——呼应 `memory_lifecycle` 筛选、`injection_surface` 面分离；
  - 跨时间/跨 agent 路径须校验，单会话观察不足以证传播——呼应 `epistemic_policy_divergence` 恢复测量、`stability_agreement` 时间维度。

## 5. 不变项

未改权威态/判定/账本既有证据（仅追加）/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
