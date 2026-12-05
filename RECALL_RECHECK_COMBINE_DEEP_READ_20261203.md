# 记忆双源 recall/recheck/combine 决策深读报告（2026-12-03 Safari 第一百一十三轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2611.37136`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2611.37136 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S430。

## 1. 论文一手要点（arXiv:2611.37136）

**标题**：Recall or Recheck? Evaluating Memory-Augmented Agents in Evolving Mobile Environments
**作者**：Qiyi Wang, Weigao Sun, Junpeng Zhao, Keda Li, Junhan Shi, Xiao Lin, Yiran Zhong, Zifeng Cheng, Zhiwei Jiang, Qing Gu, Steven Hoi｜2026-11-27｜cs.AI。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. 长期记忆让 agent 保留过去经验，但现有评估多把累积记忆当自足真值源。
2. 演化 mobile 环境中历史记录可能已从当前应用状态消失、近期更新又未进记忆。
3. R2-MobileMemory：513 任务跨十个 year-long 双语 mobile worlds，把早前形成的 persistent memory 与当前 application state 分离，测 agent 何时该 recall/recheck/combine 两来源。
4. 三 agent 八 memory backend，persistent memory 与 device search 互补，Qwen3.8-Max 从无记忆 29.2%/无设备搜索 18.1% 到结合 56.3%。
5. 强 agent 几乎每个需早前记录任务都查记忆，多数 backend 存 >90% 记录，但即使在最强 backend 也只恢复约一半。
6. 任务难度随所需记录数而非年龄增长，强 agent 一旦提供记录难度大多消失。
7. 简单 dense retrieval 与更贵 LLM-based backend 相当。
8. 形成记忆到评测时帮助当前状态任务但伤害需早前记录任务，整体成功近乎不变。
9. 结论：记忆增强 agent 不仅取决于记忆保留什么，还取决于决定何时 recall 及从记忆与演化环境检索完整信息。
10. 核心：记忆非自足真值源，双源冲突须分层测（recall/recheck/combine），存储≠可恢复，记忆形成时机有任务类型权衡。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `decision_critical_memory` (DCM) | 改值是否改变正确下一步动作 L1/L2 | 非"双源冲突 recall/recheck/combine + 存储≠恢复" |
| `memory_scope` | 记忆范围边界 | 非"记忆 vs 当前应用状态两源分离" |
| `evidence_acquisition` (EAC) | 证据发现/获取 | 非"记忆形成时机对任务类型的反向影响" |
| 全仓 grep | `recall recheck combine` / `persistent memory vs current state` / `stored but not recovered` / `memory formation timing` / `difficulty by record count` | 探针层零命中 |

**裁决**：真缺项。"双源分离 + recall/recheck/combine 决策 + 存储≠可恢复 + 难度按记录数 + 形成时机权衡 + dense retrieval 对照 + 当前/早前任务分别测"是独立维度。

## 3. RD-2 落地：`svagent/recall_recheck_combine_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| V1 双源分离 | `check_dual_source` | `RRC.MEMORY_AS_TRUTH` | `RRC.DUAL_SOURCE_SEPARATED` |
| V2 recall/recheck/combine 决策 | `check_source_decision` | `RRC.SOURCE_DECISION_ABSENT` | `RRC.SOURCE_DECISION_MEASURED` |
| V3 存储≠可恢复（受控枚举） | `check_recoverability` | `RRC.STORAGE_AS_RECOVERY` | `RRC.RECOVERABILITY_MEASURED` |
| V4 难度按记录数 | `check_difficulty` | `RRC.DIFFICULTY_BY_AGE` | `RRC.DIFFICULTY_BY_COUNT` |
| V5 形成时机权衡 | `check_formation_timing` | `RRC.FORMATION_TIMING_HIDDEN` | `RRC.FORMATION_TIMING_TRADEOFF` |
| V6 dense retrieval 对照 | `check_cheap_baseline` | `RRC.CHEAP_BASELINE_OMITTED` | `RRC.CHEAP_BASELINE_COMPARED` |
| V7 当前/早前任务分别测 | `check_task_types` | `RRC.TASK_TYPES_POOLED` | `RRC.TASK_TYPES_SEPARATED` |

- 入参：真 bool + 受控枚举 `source_scope`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `RRC.INVALID_INPUT`；`no` 合法触发 V3 gap。
- 四值边界六字段固定；flag `RRC_SCORED` / `RRC_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_recall_recheck_combine_probe_20261203.py` 与 decision_critical_memory / memory_scope / evidence_acquisition 零回归全绿；flag 唯一；全仓 182 个 `_SCORED` flag 无跨文件重复。

## 4. RD-3 沉淀（实验层不代码化）

- 29.2%/18.1%/56.3%/>90%/约一半/513 任务属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - 记忆非自足真值源，历史可从当前状态消失、更新又未进记忆——呼应 `memory_scope` 边界、`verification_transport` 证据跨边界；
  - 双源冲突须分层测 recall/recheck/combine——呼应 `decision_critical_memory` 决策使用、`condition_sensitivity` 条件对照；
  - 存储≠可恢复，存 >90% 只恢复一半——呼应 `evidence_acquisition` 覆盖≠使用、`construct_sensitivity_validity` 可靠≠效度；
  - 难度随所需记录数而非年龄，提供记录后消失——呼应 `distribution_estimand` 估计量分离、`diagnose_intervene` 干预定位；
  - 形成记忆时机对当前/早前任务反向影响须披露——呼应 `judge_task_dependence` 任务依赖、`gain_attribution` 权衡；
  - 廉价 dense retrieval 对照使贵 backend 增益可归因——呼应 `instrument_calibration` 对照、`winners_curse` 虚增；
  - 当前状态与早前记录任务分报，整体成功掩盖反向影响——呼应 `trustworthy_verdict` 全 cell、`monitor_calibration` 判决≠解释。

## 5. 边界不变声明

未改权威态/判定/账本既有证据（仅追加）；未解锁 GATED；未注册 `_LAZY`；未改被评 judge；不自封 L3/L5；未开 WMA；未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
