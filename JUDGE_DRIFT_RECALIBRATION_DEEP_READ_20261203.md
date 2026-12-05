# judge 漂移与闭环重校准（PromptOps）深读报告（2026-12-03 Safari 第一百二十四轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2611.07123`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2611.07123 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S441。

## 1. 论文一手要点（arXiv:2611.07123）

**标题**：PromptOps: Iterative Prompt Optimization for LLM-as-a-Judge Systems
**作者**：Sven Kleinkop, Tamás Janusko, Ricardo Bochnia, Gunnar Hempel, Steffen Tomschke, Jürgen Anke, Maik Thiele｜2026-11-04｜cs.AI/cs.LG｜CONVERSATIONS 2026。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. LLM 作自动 judge 评估 chatbot 行为，部署中与预期人类评估策略的一致性会随用户交互和分数分布变化而退化。
2. 现有自动提示优化多为静态开发集上的一次性过程，对长期维护 judge 指导有限。
3. 把该问题框为 judge drift，提出 PromptOps 闭环框架做监控与迭代重校准。
4. 解耦四个操作决策：何时优化、用哪种优化过程、用哪些反馈记录、如何更新 judge prompt。
5. 五种提示优化方法：GEPA、SIMBA、Rubric Synthesis、模拟退火/TPE 选 exemplar。
6. 迭代提示优化能在参考分数分布受控漂移后重校准 judge、恢复性能。
7. 但有效维护本质 context-dependent：优化算法选择与更新时机都不普遍泛化。
8. 核心：部署中的 judge 一致性会漂移，须闭环监控 + 迭代重校准 + 四决策解耦 + 承认方法/时机不通用，不能一次性优化后永久信任。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `monitor_calibration` (MCP) | 监控器判定/解释/证据一致性 | 非"部署中 judge 随分布漂移的重校准" |
| `authorization_drift` (ADP) | agent 越界漂移 | 非"judge 提示词迭代优化" |
| `instrument_calibration` | 已知构造 foil 校准工具 | 非"闭环 judge drift 监控" |
| `benchmark_maintenance_debt` (BMD) | 基准随模型进步的维护债 | 非"judge 与人类策略一致性退化" |
| `judge_task_dependence` (JTD) | judge 鲁棒性任务类型依赖 | 非"提示优化算法/时机不通用" |
| 全仓 grep | `judge drift` / `recalibrat` / `when to optimize` / `feedback record` / `iterative prompt optim` | 零命中 |

**裁决**：真缺项。"judge 漂移承认 + 闭环重校准 + 四决策解耦 + 迭代性能恢复 + 反馈记录使用 + 方法/时机不通用披露"是独立维度，既有监控校准/越界漂移/工具校准/维护债/任务依赖探针均未覆盖。

## 3. RD-2 落地：`svagent/judge_drift_recalibration_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| V1 judge 漂移承认 | `check_drift_monitored` | `PDR.ONE_SHOT_ASSUMED` | `PDR.DRIFT_MONITORED` |
| V2 闭环重校准 | `check_closed_loop` | `PDR.NO_RECALIBRATION` | `PDR.CLOSED_LOOP_RECALIBRATED` |
| V3 四决策解耦（受控枚举） | `check_decisions_decoupled` | `PDR.DECISIONS_ENTANGLED` | `PDR.DECISIONS_DECOUPLED` |
| V4 迭代性能恢复 | `check_recovery` | `PDR.RECOVERY_ASSUMED` | `PDR.RECOVERY_DEMONSTRATED` |
| V5 反馈记录使用 | `check_feedback` | `PDR.FEEDBACK_ABSENT` | `PDR.FEEDBACK_RECORDS_USED` |
| V6 算法选择不通用披露 | `check_algorithm_contingency` | `PDR.ALGORITHM_OVERSOLD` | `PDR.CONTEXT_DEPENDENCE_DISCLOSED` |
| V7 更新时机不通用披露 | `check_timing_contingency` | `PDR.TIMING_UNIVERSAL_CLAIMED` | `PDR.TIMING_CONTINGENT` |

- 入参：真 bool + 受控枚举 `recalib_scope`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `PDR.INVALID_INPUT`；`no` 合法触发 V3 gap。
- 四值边界六字段固定；flag `PDR_SCORED` / `PDR_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_judge_drift_recalibration_probe_20261203.py` 与 monitor_calibration / authorization_drift / instrument_calibration / judge_task_dependence / benchmark_maintenance_debt 零回归全绿；`PDR_SCORED`/`PDR_PROBE_SCORED` 各自唯一；全仓 204 个 `_SCORED` flag 无跨文件重复。

## 4. RD-3 沉淀（实验层不代码化）

- 五种优化方法（GEPA/SIMBA/Rubric Synthesis/SA/TPE）、受控分布漂移、恢复幅度属实验层数字与方法名，不映射本仓判定。
- 洞察沉淀：
  - judge 与人类策略一致性随交互与分布漂移——呼应 `benchmark_maintenance_debt` 维护债、`monitor_calibration` 判定≠解释；
  - 一次性静态优化不足、须闭环迭代——呼应 `condition_sensitivity` 边界重检、`continuous_validation`（BMD）持续验证；
  - 四决策解耦使维护过程可审计——呼应 `claim_rigor` 主张按证据、`pre_digest` 可回源；
  - 受控漂移后性能恢复须有证——呼应 `instrument_calibration` 已知 foil 校准、`cva` 构念敏感度二维效度；
  - 反馈记录驱动更新、数据来源可查——呼应 `measurement_first_audit` 证据分级、`trajectory_provenance` 轨迹溯源；
  - 优化算法选择 context-dependent——呼应 `judge_task_dependence` 任务依赖、`no_free_lunch` 无免费午餐；
  - 更新时机不普遍泛化——呼应 `no_free_lunch` 调度依赖、`scope_strength` 边界强度。

## 5. 边界不变声明

未改权威态/判定/账本既有证据（仅追加）；未解锁 GATED；未注册 `_LAZY`；未改被评 judge；不自封 L3/L5；未开 WMA；未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
