# 基准维护债与持续验证深读报告（2026-12-03 Safari 第一百一十四轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2611.08417`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2611.08417 SESSION_HANDOFF.md` = 0，未重复入账。
- 候选 `arXiv:2611.21315`（Benchleaking）`grep -c` = 4 已入账且 `benchleaking_honesty` 探针已覆盖 Anti-Hack score，跳过。
- 本探针入账后章节：§4S431。

## 1. 论文一手要点（arXiv:2611.08417）

**标题**：Benchmarks as Software: Terminal-Bench and the Case for Continuous Benchmarks
**作者**：E. Kelly Buchanan, Crystal Zhou, Scott W. Linderman, Christopher Ré｜2026-11-05｜cs.AI。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. coding agent 是最具经济后果的 LLM 部署，可靠评测日益重要。
2. 即使发布时仔细验证的 benchmark 也会 stale：模型进步会发现现有 verifier 拒绝的有效解，评测基础设施变化使任务与测试内嵌假设失效。
3. 由此积累的缺陷称 benchmark maintenance debt：benchmark 分数与意图测能力间的 growing gap。
4. continuous validation 流程结合社区报告/任务产物/agent traces/自动 oracle checks/人工门控修复。
5. 应用到 Terminal-Bench 2.0（发布前已广泛人工与 LM 辅助审查 + red-teaming），审计发现约 30% 基准有问题，修复发布为 2.1。
6. 修复改变评测结果：准确率 +10 百分点以上，榜单名次最多变三位，尽管整体排序仍高度相关（Spearman rho=0.958）。
7. 资源分配塑造 benchmark 结论：固定 wall-clock 可实质改变 agent 性能，延长时限弥合 GPT5.4 上 20pp harness gap、把 GPT5.4 mini 上 30pp gap 缩到 5pp。
8. 结论：benchmark 维护不仅是修任务产物，资源预算是测量规格的一部分须与任务一并验证；随模型进步评测假设与资源设置都须重新验证。
9. 核心：发布时干净不等于长期有效，维护债须披露、持续验证、资源预算入规格。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `benchmark_claim` (BCP) | 主张匹配任务/截止/盲重标/新颖性 | 非"分数与能力累积漂移的维护债" |
| `gate_evidence` (GEP) | 门控 digest/误拒/评测器选择 | 非"benchmark 随模型进步 stale" |
| `evaluation_rigor` | 评测严谨度 | 非"资源预算是测量规格的一部分" |
| 全仓 grep | `maintenance debt` / `benchmark staleness` / `continuous validation` / `resource budget as measurement spec` / `verifier rejects valid solution` | 探针层零命中 |

**裁决**：真缺项。"维护债披露 + staleness 复检 + 持续验证流程 + 资源预算入规格 + 修复后榜单变动 + verifier 拒有效解 + 修复可溯源"是独立维度。

## 3. RD-2 落地：`svagent/benchmark_maintenance_debt_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| V1 维护债披露 | `check_maintenance_debt` | `BMD.DEBT_ASSUMED_ABSENT` | `BMD.MAINTENANCE_DEBT_DISCLOSED` |
| V2 staleness 复检 | `check_staleness` | `BMD.STALENESS_UNCHECKED` | `BMD.STALENESS_RECHECKED` |
| V3 持续验证 | `check_continuous_validation` | `BMD.ONE_TIME_VALIDATION` | `BMD.CONTINUOUS_VALIDATION` |
| V4 资源预算入规格（受控枚举） | `check_budget_spec` | `BMD.BUDGET_OMITTED` | `BMD.BUDGET_IN_SPEC` |
| V5 修复后榜单变动 | `check_post_repair` | `BMD.POST_REPAIR_HIDDEN` | `BMD.POST_REPAIR_REPORTED` |
| V6 verifier 拒有效解 | `check_rejected_valid` | `BMD.REJECTION_UNMEASURED` | `BMD.REJECTED_VALID_SOLUTIONS` |
| V7 修复可溯源 | `check_repair_traceability` | `BMD.REPAIRS_UNTRACEABLE` | `BMD.REPAIRS_TRACEABLE` |

- 入参：真 bool + 受控枚举 `budget_scope`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `BMD.INVALID_INPUT`；`no` 合法触发 V4 gap。
- 四值边界六字段固定；flag `BMD_SCORED` / `BMD_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_benchmark_maintenance_debt_probe_20261203.py` 与 benchmark_claim / gate_evidence / evaluation_rigor 零回归全绿；flag 唯一；全仓 184 个 `_SCORED` flag 无跨文件重复。

## 4. RD-3 沉淀（实验层不代码化）

- 30% / +10pp / rho=0.958 / 20pp/30pp→5pp gap 属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - 发布时干净不等于长期有效，维护债（分数与能力 gap）须披露——呼应 `benchmark_claim` 主张匹配、`claim_rigor`；
  - 随模型进步复检任务与假设，stale verifier 拒绝有效解须发现——呼应 `gate_evidence` 误拒、`construct_sensitivity_validity` 构念漂移；
  - 持续验证（报告/产物/trace/oracle/人工门控）使维护非一次性——呼应 `measurement_transparency` 人工修正、`memory_lifecycle` 持续治理；
  - 资源预算是测量规格一部分，wall-clock 改变性能——呼应 `evaluation_rigor` 分母、`condition_sensitivity` 条件边界；
  - 修复后榜单变动须报，整体排序高度相关仍可掩盖名次变动——呼应 `prompt_ranking_stability` top-1 身份、`winners_curse` 点估计；
  - verifier 拒有效解（假阴性）须测，不只查假阳性——呼应 `gate_evidence` 误拒、`trustworthy_verdict` 准确性；
  - 修复可溯源到版本与证据——呼应 `measurement_transparency` 标签附证据、`claim_rigor` 可回源。

## 5. 边界不变声明

未改权威态/判定/账本既有证据（仅追加）；未解锁 GATED；未注册 `_LAZY`；未改被评 judge；不自封 L3/L5；未开 WMA；未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
