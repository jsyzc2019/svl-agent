# 跨 provider judge 复现可信度深读报告（2026-12-03 Safari 第一百二十轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2611.04090`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2611.04090 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S437。

## 1. 论文一手要点（arXiv:2611.04090）

**标题**：Swapping the Judge Changes the Ranking: A Preregistered Study of Cross-Provider Replication in LLM-Judged System Comparisons
**作者**：Sangdo Han, Moonsoo Kim（CEO Business School）｜2026-11-03｜cs.CL/cs.AI/cs.CY｜10 页 2 图（代码与 judge verdicts 作 ancillary files 提供）。

**核心机制**（只借语义，不映射数字到本仓判定）：

1.  practitioners 用 LLM judge 比较系统且无人工标签时，常用另一 provider 的 judge 重跑结论来检查；本文测该检查能多大程度被信任。
2. 预注册研究（含对"注册后减少 judge set"的披露）：五 judge 模型、三 provider 重判 4,000 场 Chatbot Arena battles（九系统、33 系统对），每场两种回复顺序。
3. verdict 级与人工投票一致度低（中位 Cohen's kappa = 0.22），系统排名换 judge 后不存活（与人工排名的 Kendall's tau 0.17–0.89，中位 0.67），预注册"排名稳定"假设未获支持。
4. 两个低成本、跨 provider judge 复现的结论比单 judge 更常匹配人工结论（precision +0.10），但增益来自过滤掉一个对齐较差的 judge；涉及该 judge 的复现仅 35% 比较留下结论。
5. 与人工一致的 judge 不需比人工投票更多 verdict 即稳定；其余 judge 在测试样本量下（每对至多 100 verdict）有 26–70% 系统对不收敛。
6. 与人工投票的分歧在各 judge 间共现远超独立预测，但每场单个人工投票无法分离"共享 judge 偏差"与"投票者噪声"。
7. 核心：跨 provider 复现不是天然验证——precision 增益须归因、共享偏差须披露、稳定性须预注册检验、verdict 与排名两级须分离。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `judge_panel_agreement` | 面板一致性与人类对齐 | 非"跨 provider 复现增益归因" |
| `judge_information_set` (JIS) | 信息集构念污染 | 非"共享偏差共现" |
| `stability_agreement` (STA) | 内稳 vs 跨评一致 | 非"复现作为验证手段的有效性" |
| `judge_reliability_aggregation` (JRA) | judge 异质可靠性聚合 | 非"换 judge 排名反转 + 不收敛披露" |
| 全仓 grep | `cross-provider replication` / `shared judge bias` / `replication precision attribution` / `preregistered stability` / `convergence failure` | 除本新探针外零命中 |

**裁决**：真缺项。"跨 provider 复现 + 预注册与偏差披露 + verdict/排名两级一致分离 + 复现增益归因 + 共享偏差共现 + 收敛性 + 单票不可分离披露"是独立维度，既有 judge 一致性/稳定性/可靠性探针均未覆盖。

## 3. RD-2 落地：`svagent/cross_provider_replication_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| V1 跨 provider 复现 | `check_cross_provider` | `CPR.SINGLE_PROVIDER` | `CPR.CROSS_PROVIDER_REPLICATED` |
| V2 预注册与偏差披露 | `check_deviations` | `CPR.DEVIATIONS_HIDDEN` | `CPR.DEVIATIONS_DISCLOSED` |
| V3 verdict/排名两级分离（受控枚举） | `check_two_levels` | `CPR.SINGLE_LEVEL_REPORTED` | `CPR.BOTH_LEVELS_REPORTED` |
| V4 复现增益归因 | `check_gain_attribution` | `CPR.GAIN_MISATTRIBUTED` | `CPR.GAIN_ATTRIBUTED` |
| V5 共享偏差共现 | `check_shared_bias` | `CPR.INDEPENDENCE_ASSUMED` | `CPR.SHARED_BIAS_CHECKED` |
| V6 收敛性 | `check_convergence` | `CPR.CONVERGENCE_ASSUMED` | `CPR.CONVERGENCE_REPORTED` |
| V7 单票不可分离披露 | `check_single_vote` | `CPR.SINGLE_VOTE_OVERCLAIMED` | `CPR.SINGLE_VOTE_LIMITATION` |

- 入参：真 bool + 受控枚举 `replication_scope`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `CPR.INVALID_INPUT`；`no` 合法触发 V3 gap。
- 四值边界六字段固定；flag `CPR_SCORED` / `CPR_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_cross_provider_replication_probe_20261203.py` 与 judge_panel_agreement / stability_agreement / judge_information_set 零回归全绿；`CPR_SCORED`/`CPR_PROBE_SCORED` 各自唯一；全仓 198 个 `_SCORED` flag 无跨文件重复。

## 4. RD-3 沉淀（实验层不代码化）

- 4000 battles / 九系统 / 33 系统对 / kappa 0.22 / Kendall tau 0.17–0.89 / precision +0.10 / 35% / 26–70% 属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - 换 judge 排名不存活、预注册稳定假设被否——呼应 `stability_agreement` 内稳≠跨评一致、`judge_task_dependence` 任务类型依赖；
  - 复现 precision 增益来自过滤差 judge 而非复现本身——呼应 `gain_attribution` 归因纪律、`instrument_calibration` 已知 foil 独立校准；
  - 与人工一致的 judge 不需更多 verdict 即稳定、其余不收敛——呼应 `judge_reliability_aggregation` 异质可靠性、`sample_efficiency` 样本效率；
  - 分歧跨 judge 共现超独立预测、共享偏差须披露——呼应 `judge_information_set` 构念污染、`total_evaluation_error` 方差分解；
  - 单票无法分离共享偏差与 voter noise、不得过度主张——呼应 `claim_rigor` 主张按证据、`ambiguity_audit` 误差 vs 歧义分解；
  - 注册后减少 judge set 须披露——呼应 `preregistration_discipline` 预注册、`benchmark_maintenance_debt` 维护债透明。

## 5. 边界不变声明

未改权威态/判定/账本既有证据（仅追加）；未解锁 GATED；未注册 `_LAZY`；未改被评 judge；不自封 L3/L5；未开 WMA；未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
