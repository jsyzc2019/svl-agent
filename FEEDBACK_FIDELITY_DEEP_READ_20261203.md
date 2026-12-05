# 反馈保真度深读（2026-12-03 · Safari 狩猎第九轮）

> 承 §4S310。用户“请持续至中午12时”——本轮锁定 arXiv:2603.28052。
> 按 §4S290 RD-1～RD-5，不进判定、不解锁、不自封。

## 0. 一句话结论

arXiv:2603.28052（Meta-Harness，Stanford）指出文本优化器**过度压缩反馈**（compress feedback too aggressively）不适配 harness 这类结构化对象；正解是让 agentic proposer 通过文件系统访问**所有先前候选的源代码、分数、完整执行 trace**，从而提出新设计而非小修小补。本仓 `feedback_compounding` 管"反馈→加速度的状态传承"，不管"反馈被压缩到丢源码/trace"。已落 `feedback_fidelity_probe.py`（6 维、selfcheck 13/13、跨 5 seed 稳定）。

## 1. 证据分级

| 来源 | 级别 | 取证 | 采信 |
|---|---|---|---|
| arXiv:2603.28052 摘要 | **S1 一手摘要** | 官方 abs 全文（Stanford 6 作者） | 过度压缩问题、三类可访问材料、new design vs 小修小补 |

> 性能数字（+7.7/4x fewer/+4.7/200 IMO）**不进判定**（KB-RSI07，只借判据不映射能力）。

## 2. 高价值机制（RD-1）

1. **过度压缩问题**：现有文本优化器把反馈压得太狠，丢掉 harness（决定存什么/取什么/呈现什么给模型的代码）的结构信息。
2. **rich feedback 三类材料**：agentic proposer 经文件系统访问所有先前候选的 ①源代码 ②分数 ③执行 trace。
3. **结果**：能从 rich feedback 提出新设计，而非在上一版上小修小补。

## 3. 与本仓逐条对照（RD-1 → 分流）

| 他方机制 | 本仓现状 | 判定 | 处置 |
|---|---|---|---|
| proposer 看源码 | 本 agent 每轮读探针源码后改，但无"看不看得到"的判据 | 真缺项 | RD-2 → F1 |
| proposer 看分数 | 有 selfcheck/test 分数，但未判"反馈链是否传达到位" | 真缺项 | RD-2 → F2 |
| 看完整执行 trace | `retrospective` 有 trace 概念，非 proposer 反馈粒度 | 真缺项 | RD-2 → F3 |
| 反馈不过度压缩 | 无 | 真缺项 | RD-2 → F4 |
| 跨候选原始材料可追溯 | 账本 append-only 部分覆盖，非针对 proposer 反馈 | 部分覆盖 | RD-2 → F5 |
| 新设计而非小修小补 | 无判据 | 真缺项 | RD-2 → F6 |
| 反馈→加速度状态传承 | `feedback_compounding_probe` 已实现 | 已覆盖 | RD-3，不重造 |
| 证据代际有效性/可回滚 | `generational_evidence_audit` 已实现 | 已覆盖 | RD-3，不重造 |

**去重**：`feedback_compounding` / `generational_evidence_audit` / `gain_attribution_probe` 均无 F1–F6 语义（proposer 反馈保真度：源码/分数/trace/压缩/历史/新设计），新探针非重复。

## 4. RD-2 落地：`svagent/feedback_fidelity_probe.py`

| 维度 | 函数 | 检出反例 → code |
|---|---|---|
| F1 源码 | `check_source_accessible` | 结构对象却看不到源码 → `SOURCE_OPAQUE` |
| F2 分数 | `check_scores_accessible` | 看不到分数却称有量化反馈 → `SCORES_HIDDEN` |
| F3 trace | `check_trace_accessible` | 要诊断过程失败却无 trace → `TRACE_OMITTED` |
| F4 保真 | `check_not_over_compressed` | 压成扁平摘要且丢结构 → `OVER_COMPRESSED` |
| F5 历史 | `check_history_traceable` | 先前候选只留结论不留原始材料 → `HISTORY_LOST` |
| F6 新设计 | `check_new_design` | 有 rich 反馈却只小修小补 → `ONLY_LOCAL_TWEAK` |

纪律：受控枚举 + 真 bool，字面串/整数伪装/partial 一律 `FFP.INVALID_INPUT`；短路不加权；中文锚点 `_A` 集中；四值边界固定；`FFP_SCORED` 不自封 GREEN；无 `all_passed`。

**验收**：selfcheck 13/13；跨 5 seed 全稳；`tests/test_feedback_fidelity_probe_20261203.py` 21 passed；相关既有（feedback_compounding/generational_evidence/gain_attribution）合计 **70 passed 零回归**；token 真值 0；未注册 `_LAZY`。

## 5. RD-3 沉淀（不进判定）

1. **反馈保真度是设计质量的前提**——本 agent 每轮"读文献→对照→代码化"若只看摘要不看一手源码/完整证据，就会重蹈"过度压缩"覆辙；这正是本仓坚持"一手全文/源码级取证"的学术版理由。
2. **三类材料缺一不可**——源码（结构）+ 分数（量化）+ trace（过程）；只看分数会漏掉 §4S308 的 process/content 失败区分，只看结论会漏掉 §4S309 的可追溯性。
3. **小修小补是反馈不足的症状**——若一个系统长期只在上一版微调、提不出新设计，先查它的 proposer 是否真的看得到 rich feedback，而非归咎于"创造力不够"。
4. **与账本互补**——append-only 账本保"历史不丢"，本探针保"历史材料能被 proposer 读到"，两者是存储与可读性的分工。

## 6. 边界

未动权威态/判定/账本证据、未解锁 GATED、未注册 `_LAZY`、未改被评 judge、不自封 L3/L5、未开 WMA、未删仓；三值不变、Ambient=0、权威口径 0.6831 未变、token 真值 0 未驻留。终局裁定权在用户。
