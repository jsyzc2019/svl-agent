# 榜单排名不确定性(RULER)深读报告（2026-12-03 Safari 第一百二十二轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2611.22227`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2611.22227 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S439。

## 1. 论文一手要点（arXiv:2611.22227）

**标题**：SOTA or Luck? The Winner's Curse in LLM Leaderboards
**作者**：Sikun Xu, Raphael Thomadsen, Dennis J. Zhang, Heng Zhang｜2026-11-17｜cs.LG/cs.CL/stat.ME/stat.ML。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. 公开榜单头部模型性能被系统性高估——leaderboard winner's curse 源于"对带噪 benchmark 分数排序=奖励抽样运气+真实能力"。
2. 同一选择效应扭曲整个榜单分数，称 rank-induced bias（非仅 top-1）。
3. m-out-of-N bootstrap 校正：假设固定 model pool + iid 有界任务，允许 task 内模型间任意相关；正间隔分离的 population tiers 下把 Θ(N^{-1/2}) 排序偏差降到 o(N^{-1/2})。
4. 14 benchmarks/5 families rank-1 调整 0.09–3.86 个百分点；SWE-bench Verified 并列领先者调整 0.90 个百分点，获胜者统计脆弱。
5. 同 bootstrap 量化每模型可能名次区间，common-intersection 分组 tiers；SWE-bench Verified 173 模型中 13 个进 leading tier。
6. RULER（Rank Uncertainty and Leaderboard Evaluation Report）合并分数调整与名次区间，用 sample splitting + calibrated simulations 验证有限样本表现，主张与原始榜单并排发布。
7. 核心：榜单分数是"排序后的后选择对象"——须校正 rank-induced bias + 报名次区间 + tier 分组 + 有限样本验证 + 与原始榜单并排发布，不能只读单点名次。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `winners_curse` (WCP) | 自改进里选择集复用虚高、单点当真值、lock-in | 非"全榜 rank-induced bias 校正 + 名次区间" |
| `ranking_integrity` (RIP) | 提名/提示/投票操弄与聚合敏感 | 非"排序后选择偏差的 bootstrap 校正" |
| `gauge_ranking_validity` (GAG) | 排名效度 vs 构念效度、近强对分辨率 | 非"名次区间与 tier 分组" |
| `total_evaluation_error` (TEE) | 设置方差/CI 覆盖/总评估误差 | 非"排名选择效应引起的榜单位置偏差" |
| 全仓 grep | `rank-induced bias` / `rank interval` / `m-out-of-N bootstrap` / `tier grouping` / `RULER` | 除本新探针外零命中 |

**裁决**：真缺项。"选择效应后处理 + 全榜偏差校正 + 名次区间 + tier 分组 + 有限样本验证 + 并排发布"是独立维度，既有赢家诅咒/排名操弄/排名效度/总误差探针均未覆盖。

## 3. RD-2 落地：`svagent/ruler_leaderboard_uncertainty_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| V1 全榜 rank-induced bias 校正 | `check_rank_induced_bias` | `RLB.TOP_ONLY` | `RLB.BIAS_CORRECTED` |
| V2 m-out-of-N bootstrap 校正 | `check_bootstrap` | `RLB.NAIVE_SCORES` | `RLB.BOOTSTRAP_USED` |
| V3 名次区间而非单点名次 | `check_rank_interval` | `RLB.POINT_RANK_ONLY` | `RLB.RANK_INTERVAL_REPORTED` |
| V4 tier 分组（受控枚举） | `check_tier_grouping` | `RLB.TOTAL_ORDER_FORCED` | `RLB.TIER_GROUPED` |
| V5 有限样本验证 | `check_finite_sample_validation` | `RLB.VALIDATION_ABSENT` | `RLB.FINITE_SAMPLE_VALIDATED` |
| V6 假设声明 | `check_assumptions` | `RLB.ASSUMPTIONS_IMPLICIT` | `RLB.ASSUMPTIONS_DECLARED` |
| V7 与原始榜单并排发布 | `check_publish_alongside` | `RLB.ADJUSTED_ONLY` | `RLB.PUBLISHED_ALONGSIDE` |

- 入参：真 bool + 受控枚举 `tier_scope`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `RLB.INVALID_INPUT`；`no` 合法触发 V4 gap。
- 四值边界六字段固定；flag `RLB_SCORED` / `RLB_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_ruler_leaderboard_uncertainty_probe_20261203.py` 与 winners_curse / ranking_integrity / gauge_ranking_validity / total_evaluation_error 零回归全绿；`RLB_SCORED`/`RLB_PROBE_SCORED` 各自唯一；全仓 200 个 `_SCORED` flag 无跨文件重复。

## 4. RD-3 沉淀（实验层不代码化）

- 14 benchmarks / 5 families / rank-1 调整 0.09–3.86pp / SWE-bench 0.90pp / 173 模型中 13 个 leading tier / 80% rank interval 属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - 榜单分数是排序后的后选择对象——呼应 `winners_curse` 选择集复用虚高、`stability_agreement` 内稳≠跨评一致；
  - rank-induced bias 非仅 top-1 而是全榜——呼应 `total_evaluation_error` 总误差、`distribution_estimand` 估计量分离；
  - m-out-of-N bootstrap 允许 task 内任意相关——呼应 `total_evaluation_error` 方差分解、`judge_reliability_aggregation` 异质可靠性；
  - 名次区间 + tier 分组暴露统计脆弱赢家——呼应 `gauge_ranking_validity` 近强对分辨率、`claim_rigor` 主张按证据；
  - sample splitting + calibrated simulation 验证有限样本——呼应 `instrument_calibration` 已知构造校准、`measurement_first_audit` 证据分级；
  - 校正假设（固定 pool/iid 有界）须声明——呼应 `claim_scope` 范围约束、`never_self_declare_L5` 不自封；
  - RULER 与原始榜单并排发布——呼应 `pre_digest` 可回源、`append-only` 不删证据、`verdict_scope` 判定范围。

## 5. 边界不变声明

未改权威态/判定/账本既有证据（仅追加）；未解锁 GATED；未注册 `_LAZY`；未改被评 judge；不自封 L3/L5；未开 WMA；未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
