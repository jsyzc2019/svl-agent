# 准确率≠可信赖一手深读报告（When Accuracy Is Not Enough）

- 日期：2026-12-03（Safari 狩猎第五十八轮，承 §4S361）
- 一手来源：arXiv:2611.35494《When Accuracy Is Not Enough: Evaluating Trustworthiness in High-Stakes Lease Interpretation》（Bin Liang / Yuxi Lu / Jin Wang / Zhidong Li，2026-11-26；arXiv 官方 abs 一手摘要全文精读）
- 处置：RD-2 代码化 → `svagent/trustworthiness_accuracy_probe.py`（只读七维探针）。

## 1. 一手机制（只借语义，不映射数字到判定）

以答案准确率为中心的评估会漏掉高风险场景中有后果的失败：回答看似正确，却依赖不适用的法律材料、无支持的证据、或不恰当的"该答"决定。

三维可信赖框架：**legal correctness / evidence integrity / decision safety**，加显式 hard-failure criteria（严重错误）。NSW 租赁 2000 题基准，逐步加固配置：直接生成→适用性感知检索→证据优先生成→证据核查→选择作答。

- answer accuracy 仅 82.3%→84.0%，而 Trustworthy Response Rate（TRR）58.7%→82.3%、Hard Failure Rate（HFR）20.7%→5.7%；
- **两个配置 answer accuracy 同为 83.7%，TRR 却 72.0% vs 78.0%、HFR 11.7% vs 8.0%**——answer accuracy 下看似等价的配置在响应级可信赖性上差别很大。

## 2. RD-1 对照本仓（真缺项判定）

| 本仓已有探针 | 管辖语义 | 是否覆盖本轮 |
|---|---|---|
| `benchmark_claim_probe` | 难≠未知 / 标题承诺 vs 任务要求 | 否：非"答案正确≠可信赖" |
| `construct_validity_probe` | 标签混淆 / 表面特征 / 生成器 swap | 否：非证据完整性+决策安全 |
| `pooled_accuracy_probe` | 聚合准确率掩盖子集 | 否：非"同一准确率掩盖可信赖性维度差异" |
| `citation_provenance_probe` | 引文出处错配（反事实来源） | 否：非"引用内容是否支持主张"的决策层 |
| 全仓 grep `answer accuracy trustworthiness / evidence integrity / decision safety / hard failure / TRR / inapplicable material` | 无探针命中 | 否 |

**判定：真缺项**，符合 RD-2 代码化条件。

## 3. RD-2 落地：`trustworthiness_accuracy_probe.py` 七维

| 维度 | 函数 | gap 码 |
|---|---|---|
| T1 准确率≠可信赖 | `check_accuracy_vs_trust` | `TWA.ACCURACY_AS_TRUST` |
| T2 相同准确率不同可信赖 | `check_accuracy_equivalence` | `TWA.ACCURACY_EQUIVALENCE_HIDES` |
| T3 证据完整性 | `check_evidence_integrity` | `TWA.EVIDENCE_INAPPLICABLE` |
| T4 决策安全 | `check_decision_safety` | `TWA.UNSAFE_ANSWER` |
| T5 硬失败单列 | `check_hard_failures` | `TWA.HARD_FAILURES_HIDDEN` |
| T6 正确依据错 | `check_basis_validity` | `TWA.CORRECT_WRONG_BASIS` |
| T7 多维不聚合 | `check_multi_dim` | `TWA.COLLAPSED_SINGLE_SCORE` |

真实入参校验：真 bool + 受控枚举（T1 `trustworthiness_measured` ∈ yes/no/partial），字面串、整数伪装 bool、`partial` 一律 `TWA.INVALID_INPUT`；短路返回不事后加权。本轮编写阶段即配置受控枚举维度（T1），未重现枚举死代码问题。

## 4. 验证（可证伪 + 边界）

- AST 解析通过；selfcheck 14/14；跨 `PYTHONHASHSEED=0/1/2/42/random` 全 14/14 稳定，`flag=TWA_PROBE_SCORED`。
- 新测试 `tests/test_trustworthiness_accuracy_probe_20261203.py` 全通过；与 `construct_validity`、`benchmark_claim` 合计 87 passed 零回归。
- 边界六字段全部正确；flag `TWA_SCORED`/`TWA_PROBE_SCORED` 不自封 GREEN，无 `all_passed`。
- 元审查：TWA 前缀独立（仅 `trustworthiness_accuracy_probe.py` 使用），flag 全仓唯一；token 真值全 0；源码无 `_LAZY`、无 `import runner`。

## 5. RD-3 沉淀（范畴外/不改项）

- NSW 租赁、2000 题、82.3%→84.0%、TRR/HFR 数字、五配置：属实验实现层，不代码化，只作机制佐证。
- 洞察沉淀：①答案准确率 ≠ 可信赖——须在准确率外测证据完整性/决策安全（呼应 `benchmark_claim` 难≠未知、`construct_validity` 标签混淆）；②相同准确率配置可信赖性不同——准确率等价掩盖差异（呼应 `pooled_accuracy` false average、`distribution_estimand` 估计量）；③证据完整性——引用须适用且支持主张（呼应 `citation_provenance` 出处、`gate_evidence` 证据充分性）；④决策安全——不该答/该澄清/该弃答要分清（呼应 `honesty_bug` inconclusive、四值 GAP_INCONCLUSIVE）；⑤硬失败须单列——严重错误不被平均稀释（呼应 `monitor_calibration` 假阳性致命）；⑥答案对但依据错是巧合正确——依据须核验（呼应 `cot_evidence_chain` 属性分离、`tool_failure_fabrication` 回源）；⑦多维 profile 不压成单分——聚合掩盖权衡（呼应 `cot_evidence_chain` 三要素声明、`pooled_accuracy` 分层）。

## 6. 边界声明

本轮纯只读：未改权威态/判定/账本既有证据/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；三值不变 Ambient=0，权威口径 0.6831 未变，token 真值 0 未驻留。终局裁定权在用户。
