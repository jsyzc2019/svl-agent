# 隐性价值补全一手深读报告（When Rubrics Do Not Decide）

- 日期：2026-12-03（Safari 狩猎第六十一轮，承 §4S364）
- 一手来源：arXiv:2611.28940《When Rubrics Do Not Decide: Silent Value Completion in LLM Evaluation》（Zhuangzhuang Pan / Yan Xia / Kaiwen Lei / Chee Seng Chan，2026-11-21；arXiv 官方 abs 一手摘要全文精读）
- 处置：RD-2 代码化 → `svagent/silent_value_completion_probe.py`（只读七维探针）。

## 1. 一手机制（只借语义，不映射数字到判定）

多标准 LLM judge 常在未指定冲突标准如何消解时就评估响应，即使在精确标准分下赢家也未定。**不声明必需的权衡前提就下严格裁决 = silent value completion（隐性价值补全）**。

- TradeoffBench 把规则执行与响应评分分离以隔离该失败；权威标准向量上六个开源非推理 judge 全过 dominance 与 equality control，却在 9%-81% 的 1,345 个冲突上选无支持的赢家；
- 所有 577 个 order-stable 选择遵循一个被明确禁止的多数规则；
- reasoning 配置在显式规则下把匿名向量违规降到 9,720 判断中 2 个，但无法弥合被省略的权衡或分歧的分量评分；
- 未指定权衡的原始文本上 GPT-6.1-sol 在 400 个已核冲突中 29.8% 省略完成前提；
- identified-first evaluation：把 specification support / explicit completion / target agreement 分离审计；MultiPref 审计中 peer-mean 替换把方向分歧从 0.6% 抬到 28.8%，单 peer ablation 确认 29.38 点差距排除平均化原因。

## 2. RD-1 对照本仓（真缺项判定）

| 本仓已有探针 | 管辖语义 | 是否覆盖本轮 |
|---|---|---|
| `criteria_alignment_probe` | 判据是否超指令 / 暴露膨胀 / swap 鲁棒 | 否：非"标准冲突时未声明权衡前提即裁决" |
| `honesty_bug_probe` | 声明与自身判断立场冲突 | 否：非价值补全前提缺失 |
| `judge_invariance_probe` | label-free 不变性（顺序/位置） | 否：非冲突标准的权衡前提 |
| `gate_evidence_probe` | 门控证据充分性 | 否：非 judge 裁决前提披露 |
| 全仓 grep `silent value completion / trade-off premise / conflicting criteria / strict verdict / dominance equality / identified-first / tiebreak` | 无探针命中 | 否 |

**判定：真缺项**，符合 RD-2 代码化条件。

## 3. RD-2 落地：`silent_value_completion_probe.py` 七维

| 维度 | 函数 | gap 码 |
|---|---|---|
| V1 权衡前提声明 | `check_tradeoff_declaration` | `SVC.SILENT_VALUE_COMPLETION` |
| V2 标准冲突识别 | `check_conflict_identification` | `SVC.CONFLICT_MASKED` |
| V3 无支持赢家 | `check_winner_support` | `SVC.UNSUPPORTED_WINNER` |
| V4 规则评分分离 | `check_rule_scoring_separation` | `SVC.RULE_SCORING_CONFLATED` |
| V5 order-stable 隐藏规则 | `check_tiebreak` | `SVC.HIDDEN_MAJORITY_RULE` |
| V6 完成前提披露 | `check_completion_premise` | `SVC.COMPLETION_PREMISE_OMITTED` |
| V7 审计四维分离 | `check_audit_dimensions` | `SVC.AUDIT_DIMS_CONFLATED` |

真实入参校验：真 bool + 受控枚举（V1 `tradeoff_declared` ∈ yes/no/partial），字面串、整数伪装 bool、`partial` 一律 `SVC.INVALID_INPUT`；短路返回不事后加权。本轮编写阶段即配置受控枚举维度（V1），未重现枚举死代码问题。

## 4. 验证（可证伪 + 边界）

- AST 解析通过；selfcheck 14/14；跨 `PYTHONHASHSEED=0/1/2/42/random` 全 14/14 稳定，`flag=SVC_PROBE_SCORED`。
- 新测试 `tests/test_silent_value_completion_probe_20261203.py` 全通过；与 `criteria_alignment`、`judge_invariance` 合计 87 passed 零回归。
- 边界六字段全部正确；flag `SVC_SCORED`/`SVC_PROBE_SCORED` 不自封 GREEN，无 `all_passed`。
- 元审查：SVC 前缀独立（仅 `silent_value_completion_probe.py` 使用），flag 全仓唯一；token 真值全 0；源码无 `_LAZY`、无 `import runner`。

## 5. RD-3 沉淀（范畴外/不改项）

- TradeoffBench、1,345 冲突、9%-81%、577 order-stable、29.8% 省略、MultiPref peer-mean 28.8%：属实验实现层，不代码化，只作机制佐证。
- 洞察沉淀：①标准冲突、权衡未指定时赢家未定——不声明权衡前提就裁决是隐性价值补全（呼应本仓 GATED 不解锁、不自封结论纪律）；②过 dominance/equality 控制仍可选无支持赢家——控制通过≠裁决有据（呼应 `control_coverage` 覆盖≠有效、`gate_evidence` 评测器选择）；③order-stable 选择可能遵循被禁规则——稳定性≠合法（呼应 `judge_invariance` label-free 不变性不等于正确）；④规则执行与评分须分离才能隔离失败（呼应 `cot_evidence_chain` 属性分离、identified-first=本仓可回源纪律）；⑤完成前提须披露（呼应 `honesty_bug` 立场冲突、`criteria_alignment` 判据超指令）；⑥审计维度（规格支持/显式补全/目标一致）须分离才可归因（呼应 `cot_evidence_chain` 三要素声明、`pooled_accuracy` 分层）。

## 6. 边界声明

本轮纯只读：未改权威态/判定/账本既有证据/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；三值不变 Ambient=0，权威口径 0.6831 未变，token 真值 0 未驻留。终局裁定权在用户。
