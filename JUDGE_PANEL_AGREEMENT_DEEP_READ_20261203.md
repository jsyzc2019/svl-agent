# judge 一致性参照 panel 一手深读报告（Agreement Is Not a Property of the Judge）

- 日期：2026-12-03（Safari 狩猎第六十二轮，承 §4S365）
- 一手来源：arXiv:2611.39969《Agreement With Humans Is Not a Property of the Judge》（Diya Narayanan，2026-11-29；NeurIPS 2026 JUDGe Workshop Junior Spotlight；arXiv 官方 abs 一手摘要全文精读）
- 处置：RD-2 代码化 → `svagent/judge_panel_agreement_probe.py`（只读七维探针）。

## 1. 一手机制（只借语义，不映射数字到判定）

LLM judge 通常通过与人类评分的相关性来评估，该相关性常被解读为 judge 评估输出好坏的证据。

- SummEval 对同一 1,600 摘要发布的两组标注 panel：一个 judge 的分数与三位专家相关 0.43-0.61，与五位众包仅 0.03-0.07；
- 众包 panel 不是噪声——三专家 panel 预测它不比 judge 好，judge 放大 64x 也不缩小差距；
- 两个 panel 的聚合都可靠，所以校正标注者噪声会宣布两个目标都"健全"，而 reliability 对这一失败盲目；
- 既然 judge 分数越来越多地门控模型比较，不注明对照 panel 的 agreement 数字无法承载它通常被要求支持的结论。

## 2. RD-1 对照本仓（真缺项判定）

| 本仓已有探针 | 管辖语义 | 是否覆盖本轮 |
|---|---|---|
| `judge_invariance_probe` | label-free 不变性（顺序/位置 flip） | 否：非"agreement 依赖参照 panel" |
| `monitor_calibration_probe` | 描述/判定/解释分离 | 否：非参照 panel 与 reliability 盲目 |
| `criteria_alignment_probe` | 判据来源/暴露膨胀 | 否：非 agreement 数字的 panel 依附性 |
| `claim_rigor_probe` | 置信度措辞校准 | 否：非 judge-human 相关性解释 |
| 全仓 grep `agreement panel / expert crowdworker / panel not noise / reliability blind / name panel / scale 64` | 无探针命中 | 否 |

**判定：真缺项**，符合 RD-2 代码化条件。

## 3. RD-2 落地：`judge_panel_agreement_probe.py` 七维

| 维度 | 函数 | gap 码 |
|---|---|---|
| A1 agreement 命名 panel | `check_panel_naming` | `JPA.AGREEMENT_WITHOUT_PANEL` |
| A2 agreement 非 judge 属性 | `check_agreement_property` | `JPA.AGREEMENT_AS_PROPERTY` |
| A3 参照 panel 差异 | `check_panel_difference` | `JPA.PANEL_DIFFERENCE_HIDDEN` |
| A4 弱 panel 非噪声 | `check_weak_panel` | `JPA.WEAK_PANEL_DISMISSED` |
| A5 放大不弥合 | `check_scaling_limit` | `JPA.SCALING_ASSUMED` |
| A6 reliability 盲目 | `check_reliability_blindness` | `JPA.RELIABILITY_BLIND` |
| A7 门控谨慎 | `check_gate_caveat` | `JPA.GATE_OVERCLAIMED` |

真实入参校验：真 bool + 受控枚举（A1 `panel_named` ∈ yes/no/partial），字面串、整数伪装 bool、`partial` 一律 `JPA.INVALID_INPUT`；短路返回不事后加权。本轮编写阶段即配置受控枚举维度（A1），未重现枚举死代码问题。

## 4. 验证（可证伪 + 边界）

- AST 解析通过；selfcheck 14/14；跨 `PYTHONHASHSEED=0/1/2/42/random` 全 14/14 稳定，`flag=JPA_PROBE_SCORED`。
- 新测试 `tests/test_judge_panel_agreement_probe_20261203.py` 全通过；与 `judge_invariance`、`monitor_calibration` 合计 87 passed 零回归。
- 边界六字段全部正确；flag `JPA_SCORED`/`JPA_PROBE_SCORED` 不自封 GREEN，无 `all_passed`。
- 元审查：JPA 前缀独立（仅 `judge_panel_agreement_probe.py` 使用），flag 全仓唯一；token 真值全 0；源码无 `_LAZY`、无 `import runner`。

## 5. RD-3 沉淀（范畴外/不改项）

- SummEval、1,600 摘要、专家/众包 panel、0.43-0.61 vs 0.03-0.07、放大 64x：属实验实现层，不代码化，只作机制佐证。
- 洞察沉淀：①agreement 不是 judge 固有属性，依赖参照 panel 须命名（呼应 `judge_invariance` 一致性条件、`cot_evidence_chain` 三要素声明）；②同一 judge 对不同 panel 相关性可差异巨大——单点 agreement 不可跨 panel 推广（呼应 `pooled_accuracy` 分层、`distribution_estimand` 估计量）；③弱一致 panel 不是噪声——真实分歧不可当误差抹掉（呼应 `monitor_calibration` 假阳性、`sdt_attribution` 辨别力）；④放大 judge 不弥合 panel 差距——规模不是万灵药（呼应 `authorization_drift` 能力-合规脱钩、`monitor_intervention` 能力≠出处）；⑤reliability 校正对失败盲目——两个 panel 都"健全"仍可能都错（呼应 `cot_evidence_chain` 属性分离、`verifier_groundtruth` 真值假设）；⑥门控场景须注明 agreement 局限，不注明的数字无法承载结论（呼应 `gate_evidence` 评测器选择、`silent_value_completion` 前提声明）。

## 6. 边界声明

本轮纯只读：未改权威态/判定/账本既有证据/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；三值不变 Ambient=0，权威口径 0.6831 未变，token 真值 0 未驻留。终局裁定权在用户。
