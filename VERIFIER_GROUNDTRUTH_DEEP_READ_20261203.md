# 验证器真值假设一手深读报告（Verify-and-Revise 失败模式）

- 日期：2026-12-03（Safari 狩猎第五十六轮，承 §4S358）
- 一手来源：arXiv:2611.34427《Mitigating Hallucinations in Medical Question Answering on ESC Cardiology Guidelines: Evaluation and Retrieval Optimization》（Ilkin Masimov / Rufana Baghirli / Muhammad Rashid，2026-11-25；arXiv 官方 abs 一手摘要全文精读）
- 处置：RD-2 代码化 → `svagent/verifier_groundtruth_probe.py`（只读七维探针）。

## 1. 一手机制（只借语义，不映射数字到判定）

verify-and-revise 流水线（逐条声明对检索证据核查）是标准缓解手段，但评估几乎普遍**把验证器的输出当作真值**，这一假设很少被检验。论文逐条对人工判断测量流水线失败：

- 被 flag 的声明中只有 44.7-50.6% 是真幻觉（误报过半）；
- 纠正循环 85.2-95.1% 收敛，**但 35% 的真实最终错误是纠正引入的**；
- 单次运行真幻觉召回 35.6-41.2%，三次并集 71-80%；验证器一致性中等（kappa 0.505）；
- 盲探估计 accepted-claim 漏检率 3.2%；最终真实错误率 1.7%；
- 结论：逐声明验证把幻觉内容降一个数量级，但瓶颈是**验证器可靠性而非生成**，必须测量而非假设。

## 2. RD-1 对照本仓（真缺项判定）

| 本仓已有探针 | 管辖语义 | 是否覆盖本轮 |
|---|---|---|
| `verifier_audit_probe` | verifier 作 reward proxy 的 signed gap / selection error / saturation / padding / starvation / harmless band / magnitude | 否：奖励代理语境，非"验证器输出被当真值 + 纠错引入新错" |
| `monitor_calibration_probe` | 描述/判定/解释分离 | 否：非验证器可靠性作为瓶颈 |
| `gate_evidence_probe` | 门控证据充分性 | 否：非 verify-and-revise 纠正循环副作用 |
| `tool_failure_fabrication_probe` | headline 值 tool output 回源 | 否：非验证器自身被当真值 |
| 全仓 grep `verifier ground truth / flagged hallucination / correction introduce error / converged wrong / single-run recall / verifier agreement kappa` | 无探针命中 | 否 |

**判定：真缺项**，符合 RD-2 代码化条件。

## 3. RD-2 落地：`verifier_groundtruth_probe.py` 七维

| 维度 | 函数 | gap 码 |
|---|---|---|
| V1 验证器真值假设 | `check_verifier_groundtruth` | `VGT.VERIFIER_AS_GROUNDTRUTH` |
| V2 flag 精度 | `check_flag_precision` | `VGT.FLAG_PRECISION_UNKNOWN` |
| V3 纠错引入错 | `check_correction_side_effect` | `VGT.CORRECTION_SIDE_EFFECT_HIDDEN` |
| V4 收敛≠正确 | `check_convergence` | `VGT.CONVERGENCE_AS_CORRECT` |
| V5 多次召回 | `check_multi_run_recall` | `VGT.SINGLE_RUN_RECALL_ONLY` |
| V6 验证器一致性 | `check_verifier_agreement` | `VGT.VERIFIER_AGREEMENT_UNKNOWN` |
| V7 瓶颈归属 | `check_bottleneck` | `VGT.BOTTLENECK_MISATTRIBUTED` |

真实入参校验：真 bool + 受控枚举（V1 `verifier_audited` ∈ yes/no/partial），字面串、整数伪装 bool、`partial` 一律 `VGT.INVALID_INPUT`；短路返回不事后加权。本轮在编写阶段即配置受控枚举维度（V1），未重现枚举死代码问题。

## 4. 验证（可证伪 + 边界）

- AST 解析通过；selfcheck 14/14；跨 `PYTHONHASHSEED=0/1/2/42/random` 全 14/14 稳定，`flag=VGT_PROBE_SCORED`。
- 新测试 `tests/test_verifier_groundtruth_probe_20261203.py` 全通过；与 `verifier_audit`、`monitor_calibration` 合计 87 passed 零回归。
- 边界六字段全部正确；flag `VGT_SCORED`/`VGT_PROBE_SCORED` 不自封 GREEN，无 `all_passed`。
- 元审查：VGT 前缀独立（仅 `verifier_groundtruth_probe.py` 使用），flag 全仓唯一；token 真值全 0；源码无 `_LAZY`、无 `import runner`。

## 5. RD-3 沉淀（范畴外/不改项）

- ESC 指南、160 问题、627 记录、kappa 0.505、1.7% 最终错误率、盲探 3.2%：属实验实现层，不代码化，只作机制佐证。
- 洞察沉淀：①验证器输出不可默认当真值——须用人工/独立真值审计（呼应 `verifier_audit` verifier 作代理的局限、`gate_evidence` judge 当金标替代）；②flag 精度须测——被 flag 声明可能过半非真错（呼应 `monitor_calibration` 证据反致假阳性、`pooled_accuracy` 子集 false average）；③纠错可引入新错——副作用须显式检查（呼应 `monitor_intervention` 强惩罚副作用）；④收敛 ≠ 正确——循环收敛需真值验证（呼应 `cot_evidence_chain` 属性分离、`honesty_bug` inconclusive）；⑤召回须报单次与多次并集——覆盖率透明（呼应 `pooled_accuracy` 分层报告）；⑥验证器间一致性须测——可靠性有据（呼应 `winners_curse` 不确定性、`evaluation_rigor` 噪声带）；⑦瓶颈归属到验证器非生成器——归因正确才不会优化错对象（呼应 `monitor_intervention` 反馈通道即攻击面、`perception_routine` 例程vs感知）。

## 6. 边界声明

本轮纯只读：未改权威态/判定/账本既有证据/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；三值不变 Ambient=0，权威口径 0.6831 未变，token 真值 0 未驻留。终局裁定权在用户。
