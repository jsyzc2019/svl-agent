# 逐任务有效性审计（Benchmarks' Last Exam）深读报告（2026-12-03 Safari 第一百二十三轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2611.27622`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2611.27622 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S440。

## 1. 论文一手要点（arXiv:2611.27622）

**标题**：Benchmarks' Last Exam
**作者**：James Zhu, Zekki Cat｜2026-11-20｜cs.AI｜15 页 6 图 2 表。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. 公开榜单报聚合分数却不验证每个 task 的 prompt/environment/grader 是否同意什么算成功；协议失败频率与缺陷方向跨 grading design 未被测量。
2. 749 tasks / 8 frontier benchmarks / 767 公开模型评估，覆盖 closed-form QA / document rubrics / agentic execution 三类。
3. task validity 按 grading architecture 急剧分层：公开报错后修订的 closed-form 达 92.5% verified validity，六个 multi-step suites 仅 29.3%（尽管已提供 161 verified complex tasks）。
4. rubric suites 失败于 prompt 与 reference checklist 不匹配；execution harnesses 另加不完整 state assertions、shared-channel leaks、grading-time collisions。
5. 确认缺陷中 71.7% 扣合法解的分、28.3% 允许 shortcut pass——原始榜单上限在很多实践任务上低估前沿能力。
6. 在 fresh container 里 grading committed patches 把 runtime bypass 从共享容器 14.7% 降到 2.7%（5.5 倍下降，read-only/static suites 0%），针对性维护低成本恢复基准。
7. 核心：聚合分数须配逐任务 prompt/environment/grader 三方对齐审计、按架构分层、缺陷方向分报、隔离修复，不能只读 aggregate ceiling。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `benchmark_maintenance_debt` (BMD) | 分数随模型进步的维护债/持续验证/修复溯源 | 非"逐任务三方对齐与缺陷方向" |
| `challenge_provenance_verification` (CPV) | 成功路径溯源与捷径分离 | 非"prompt/environment/grader 三方对齐审计" |
| `shortcut_supervision` | 捷径监督信号 | 非"grader 缺陷方向分报与容器隔离修复" |
| `joint_rubric_interference` (JRI) | rubric 与 judge 干扰 | 非"rubric prompt 与 reference checklist 不匹配" |
| 全仓 grep | `task validity` / `grading architecture` / `withhold credit` / `shortcut pass` / `fresh container` | 零命中 |

**裁决**：真缺项。"逐任务三方对齐 + 架构分层 + 缺陷方向分报 + rubric/checklist 匹配 + execution harness 缺陷 + 隔离修复 + 上限重估"是独立维度，既有维护债/路径溯源/捷径监督/rubric 干扰探针均未覆盖。

## 3. RD-2 落地：`svagent/benchmark_task_validity_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| V1 逐任务三方对齐审计 | `check_tripartite_alignment` | `BLA.AGGREGATE_ONLY` | `BLA.TASK_LEVEL_AUDITED` |
| V2 架构分层（受控枚举） | `check_architecture_stratification` | `BLA.ARCHITECTURE_POOLED` | `BLA.ARCHITECTURE_STRATIFIED` |
| V3 缺陷方向分报 | `check_defect_direction` | `BLA.DEFECT_DIRECTION_POOLED` | `BLA.DEFECT_DIRECTION_SEPARATED` |
| V4 rubric/checklist 匹配 | `check_checklist_alignment` | `BLA.CHECKLIST_MISMATCH` | `BLA.CHECKLIST_ALIGNED` |
| V5 execution harness 缺陷 | `check_harness_audit` | `BLA.HARNESS_UNAUDITED` | `BLA.HARNESS_AUDITED` |
| V6 隔离修复 | `check_isolation_repair` | `BLA.SHARED_CONTAINER_UNFIXED` | `BLA.ISOLATION_REPAIRED` |
| V7 上限重估 | `check_ceiling_reestimate` | `BLA.CEILING_AS_CAPABILITY` | `BLA.CEILING_REESTIMATED` |

- 入参：真 bool + 受控枚举 `validity_scope`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `BLA.INVALID_INPUT`；`no` 合法触发 V2 gap。
- 四值边界六字段固定；flag `BLA_SCORED` / `BLA_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_benchmark_task_validity_probe_20261203.py` 与 BMD / CPV / shortcut_supervision / joint_rubric_interference 零回归全绿；`BLA_SCORED`/`BLA_PROBE_SCORED` 各自唯一；全仓 202 个 `_SCORED` flag 无跨文件重复。

## 4. RD-3 沉淀（实验层不代码化）

- 749 tasks / 8 benchmarks / 767 evaluations / 92.5% vs 29.3% / 71.7% vs 28.3% / 14.7%→2.7% 属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - 聚合分数不验证逐任务三方对齐——呼应 `benchmark_maintenance_debt` 维护债、`measurement_first_audit` 证据分级；
  - task validity 按 grading architecture 分层——呼应 `judge_task_dependence` 任务类型依赖、`gauge_ranking_validity` 排名效度；
  - 缺陷方向分报（扣分 vs 放水）——呼应 `challenge_provenance_verification` 捷径分离、`error_vs_ambiguity` 误差歧义分离；
  - rubric prompt 与 reference checklist 不匹配——呼应 `joint_rubric_interference` rubric 干扰、`criteria_alignment` 判据对齐；
  - execution harness 状态断言/通道泄漏/评分碰撞——呼应 `verification_transport` 判断跨抽象边界、`harness` 执行完整性；
  - fresh container 隔离修复 runtime bypass——呼应 `benchmark_maintenance_debt` 修复溯源、`monitor_calibration` 判决≠解释；
  - 缺陷回写榜单上限重估——呼应 `ruler_leaderboard_uncertainty` 后选择对象、`claim_rigor` 主张按证据。

## 5. 边界不变声明

未改权威态/判定/账本既有证据（仅追加）；未解锁 GATED；未注册 `_LAZY`；未改被评 judge；不自封 L3/L5；未开 WMA；未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
