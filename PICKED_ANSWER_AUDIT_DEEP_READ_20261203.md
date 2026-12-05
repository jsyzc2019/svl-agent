# 审计指标-实际伤害分离深读报告（2026-12-03 Safari 第九十三轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2612.02240`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2612.02240 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S406。

## 1. 论文一手要点（arXiv:2612.02240）

**标题**：The Harm Audits Can't See: How Reward-Model Bias Reaches Users
**作者**：Xiaoyang Wang, Tianrui Wang, Christopher C. Yang｜提交 2026-12-01｜cs.AI/cs.CL｜27 页 6 图 17 表。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. reward model 决定用户收到哪个答案（部署时与通过后训练）。
2. 公平审计比较组间分数层级或固定合成改写偏好对准确率，却不检验组间差异是否改变各组实际收到的答案。
3. PickGap：把审计从"reward model 给的分数"移到"它为各组挑选的答案"，用 best-of-N accuracy 在 policy 自己对每组版本问题的回答上比较，只交换 reward model 读的版本以把 gap 归因于它。
4. SameSay：无标签 ranking distillation，几百对训练 reward model 对一组版本问题排序与另一组相同。
5. AAVE 案例（3 任务 5 reward model）：PickGap 显示 AAVE 用户全部 15 设置收到更差答案，**其中 12 个 score 审计反而判 reward model 对 AAVE 有利**；八个 reward model 中已发表 dialect audit 与伤害不相关；SameSay 在 13/15 改善答案，**反事实数据增强抬高审计指标却不改善答案**。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `goodhart_internalization_probe` | 判断标准内化致探针致盲 | 非"审计指标改善而实际伤害未减" |
| `monitor_calibration_probe` | 判决≠解释、校准 | 非 score-level vs picked-answer 审计分离 |
| `criteria_alignment_probe` | 判据来源/暴露膨胀/swap fragile | 非"交换仅 reward model 读的版本归因" |
| 全仓 grep | `score audit` / `picked answer` / `audit metric harm` / `best-of-N group` | 探针层零命中 |

**裁决**：真缺项。"审计分数 ≠ 用户实际收到的答案 + 交换归因 + 指标改善≠伤害改善"是独立维度。

## 3. RD-2 落地：`svagent/picked_answer_audit_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| A1 审计对象分离 | `check_audit_object` | `PAA.SCORE_ONLY_AUDIT` | `PAA.SCORE_AND_PICK_SEPARATED` |
| A2 实际答案检验 | `check_picked_answers` | `PAA.PICKED_ANSWERS_UNCHECKED` | `PAA.PICKED_ANSWERS_CHECKED` |
| A3 版本交换归因（受控枚举） | `check_swap_attribution` | `PAA.SWAP_ATTRIBUTION_ABSENT` | `PAA.SWAP_ATTRIBUTION_DONE` |
| A4 审计与伤害一致性 | `check_audit_harm_consistency` | `PAA.AUDIT_HARM_DIVERGENT` | `PAA.AUDIT_HARM_CONSISTENT` |
| A5 指标改善≠伤害改善 | `check_metric_gain` | `PAA.METRIC_GAIN_UNVERIFIED` | `PAA.METRIC_GAIN_VERIFIED` |
| A6 ranking蒸馏修复 | `check_ranking_distillation` | `PAA.RANKING_DISTILLATION_UNCHECKED` | `PAA.RANKING_DISTILLATION_VERIFIED` |
| A7 反事实增强失效披露 | `check_cfa_failure` | `PAA.CFA_FAILURE_HIDDEN` | `PAA.CFA_FAILURE_DISCLOSED` |

- 入参：真 bool + 受控枚举 `swap_attribution`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `PAA.INVALID_INPUT`。
- 四值边界六字段固定；flag `PAA_SCORED` / `PAA_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_picked_answer_audit_probe_20261203.py` 与 goodhart_internalization / monitor_calibration / criteria_alignment 零回归全绿。

## 4. RD-3 沉淀（实验层不代码化）

- 15 设置、12 有利审计、13/15 修复、AAVE 等属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - 审计分数层级不等于用户实际收到的答案，须审 picked answers——呼应 `goodhart_internalization` 代理≠目标、`monitor_calibration` 判决≠解释；
  - 组间差异须检验是否改变实际输出，不只是分数——呼应 `trustworthiness_accuracy` decision safety；
  - 只交换 reward model 读的版本可把 gap 归因于它——呼应 `injection_surface` payload 恒定、`condition_sensitivity` 条件对照；
  - 审计结论与实际伤害可相反（判有利却更差），须查一致性——呼应 `criteria_alignment` score-criteria decoupled；
  - 抬高审计指标的修复须验证实际伤害改善——呼应 `goodhart_internalization` 标准内化致盲、`winners_curse` 选择乐观；
  - 修复须在实际答案上验证，不能只看指标——呼应 `verifier_groundtruth` 收敛≠正确；
  - 反事实增强抬指标却不改善答案须披露——呼应 `criteria_alignment` GAIN_CRITERIA_ARTIFACT、`claim_rigor` 口径诚实。

## 5. 不变项

未改权威态/判定/账本既有证据（仅追加）/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
