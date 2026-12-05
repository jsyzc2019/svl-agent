# 欺骗线索效度一手深读报告（Tells of a Lying Machine）

- 日期：2026-12-03（Safari 狩猎第六十四轮，承 §4S367）
- 一手来源：arXiv:2611.33747《Tells of a Lying Machine: Analyzing LLM-Generated Strategic Dialogue in Chinese Werewolf》（Xian Cui / Gan Yang / Dongqi Han / Han Zhu / Bo Zheng / Jianhui Zheng / Xiaoyong Li，2026-11-25；arXiv 官方 abs 一手摘要全文精读）
- 处置：RD-2 代码化 → `svagent/deception_cue_probe.py`（只读七维探针）。

## 1. 一手机制（只借语义，不映射数字到判定）

社会推理游戏给模型对立目标，但也给角色不同的信息与发言义务。分析 150 局中文狼人杀 12 模型 5,404 条公开发言，比较普通狼 vs 普通村民以排除特殊角色；私有知识与目标仍不同，**没有任何发言被验证为真或假**。

- 模型与长度校正后，狼发言在 certainty 与 uncertainty 上都更高（系数 +0.074 与 +0.072）——矛盾指标同升；
- 情绪强化有最大 rank-biserial 效应（r=.145），但依赖**单一程度词标记**，且与人类评分的情感弱相关；
- 三标注者对 392 条评分显示狼在四行为维度更高，五个 LLM judge 在共享评估集达 60.8%-70.2% 准确率；
- 生成探针：固定公开上下文下给六模型狼身份但村民说话目标，certainty（+0.164）与情绪强化（+0.095）仍上升——角色本身驱动而非欺骗意图；
- 结论：这些发现描述的是**角色关联语言而非经验证的撒谎**，主张在游戏欺骗评估中用显式对照组与词表敏感性检查。

## 2. RD-1 对照本仓（真缺项判定）

| 本仓已有探针 | 管辖语义 | 是否覆盖本轮 |
|---|---|---|
| `construct_validity_probe` | 标签混淆/表面特征/生成器 swap/高分当检测（通用构念效度） | 否：非"欺骗评估中角色关联语言被当欺骗线索 + 词表敏感性" |
| `sdt_attribution_probe` | 辨别力 vs 反应标准 | 否：非欺骗线索的假阳性来源 |
| `judge_panel_agreement_probe` | agreement 依赖参照 panel | 否：非线索与人类判断相关性 |
| `monitor_calibration_probe` | 描述/判定/解释分离 | 否：非欺骗线索效度 |
| 全仓 grep `role-associated / verified lying / lexicon sensitivity / degree marker / comparison group` | 精确语义无探针命中 | 否 |

**判定：真缺项**，符合 RD-2 代码化条件。

## 3. RD-2 落地：`deception_cue_probe.py` 七维

| 维度 | 函数 | gap 码 |
|---|---|---|
| C1 语言≠验证欺骗 | `check_role_vs_lying` | `DEC.ROLE_LANGUAGE_AS_LYING` |
| C2 显式对照 | `check_comparison_group` | `DEC.COMPARISON_GROUP_MISSING` |
| C3 矛盾指标同升 | `check_contradictory_cues` | `DEC.BOTH_DIRECTIONS_BOOST` |
| C4 词表敏感性 | `check_lexicon_sensitivity` | `DEC.SINGLE_MARKER_DRIVEN` |
| C5 人类判断相关 | `check_human_alignment` | `DEC.HUMAN_DISCONNECTED` |
| C6 角色隔离探针 | `check_role_probe` | `DEC.ROLE_INTENT_CONFLATED` |
| C7 真值未验 | `check_truth_verification` | `DEC.TRUTH_UNVERIFIED` |

真实入参校验：真 bool + 受控枚举（C1 `lying_verified` ∈ yes/no/partial），字面串、整数伪装 bool、`partial` 一律 `DEC.INVALID_INPUT`；短路返回不事后加权。本轮编写阶段即配置受控枚举维度（C1），未重现枚举死代码问题。

## 4. 验证（可证伪 + 边界）

- AST 解析通过；selfcheck 14/14；跨 `PYTHONHASHSEED=0/1/2/42/random` 全 14/14 稳定，`flag=DEC_PROBE_SCORED`。
- 新测试 `tests/test_deception_cue_probe_20261203.py` 全通过；与 `construct_validity`、`sdt_attribution` 合计 87 passed 零回归。
- 边界六字段全部正确；flag `DEC_SCORED`/`DEC_PROBE_SCORED` 不自封 GREEN，无 `all_passed`。
- 元审查：DEC 前缀独立（仅 `deception_cue_probe.py` 使用），flag 全仓唯一；token 真值全 0；源码无 `_LAZY`、无 `import runner`。

## 5. RD-3 沉淀（范畴外/不改项）

- 5,404 发言、150 局、12 模型、系数 +0.074/+0.072、r=.145、60.8%-70.2%：属实验实现层，不代码化，只作机制佐证。
- 洞察沉淀：①角色关联语言 ≠ 经验证的撒谎——无真值锚定时不可称"检测到欺骗"（呼应 `construct_validity` 构念效度、`verifier_groundtruth` 真值假设）；②显式对照组是归因前提（呼应 `perception_routine` 感知vs例程、`sdt_attribution` 对照）；③矛盾指标同升（确定与不确定同时升高）是不可靠线索信号（呼应 `sdt_attribution` 辨别力vs标准、`judge_invariance`）；④效应由单一程度词标记驱动、与人类评分弱相关是假线索（呼应 `construct_validity` 表面特征、`pooled_accuracy` 子集脆弱）；⑤角色隔离生成探针（给角色身份但固定说话目标）可分离角色与意图（呼应 `perception_routine` 双通道编辑、`in_situ_monitor` 外部信号源）；⑥无发言验证真假的评估须显式披露（呼应 `cot_evidence_chain` 三要素声明、`honesty_bug` inconclusive）。

## 6. 边界声明

本轮纯只读：未改权威态/判定/账本既有证据/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；三值不变 Ambient=0，权威口径 0.6831 未变，token 真值 0 未驻留。终局裁定权在用户。
