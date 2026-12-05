# AppSci-Bench / EmbodiedMonitor 边界印证（2026-12-03 · Safari 狩猎第十五轮）

> 承 §4S316。用户“请持续至中午12时”——本轮锁定 arXiv:2611.25360 与 arXiv:2611.37053。
> 两篇均零缺项：前者被本轮已有探针覆盖，后者范畴外。

## 0. 一句话结论

- **AppSci-Bench**（2611.25360）：模型像应用科学家搭建 agent 时，"65% 情况下刷满自己设计的内部评测、却过不了 held-out 任务"——这是 §4S304 verifier_collapse（score 不能认证 verifier）+ §4S305 winners_curse（选择集虚高）+ §4S306 gain_attribution（validation 不足）三探针的交叉实证，已覆盖。
- **EmbodiedMonitor**（2611.37053）：具身 agent 的 self-monitoring 校准（progress overestimation / overconfidence / missed regressions）——本仓无具身环境、无模型置信度概念，范畴外。

## 1. 证据分级

| 来源 | 级别 | 取证 | 采信 |
|---|---|---|---|
| arXiv:2611.25360 v3 摘要 | S1 一手摘要 | 官方 abs（10 作者） | 65% 自评刷满现象、7 领域、构建 agent 设定 |
| arXiv:2611.37053 v1 HTML | S1 一手正文 | 官方 HTML §1/§2 | self-monitoring 四类评估、失败模式 |

> 性能数字（59.1%/65%/41321 tasks）只借机制不映射判定（KB-RSI07）。

## 2. 逐条对照（RD-1 → 分流）

| 论文机制 | 本仓现状 | 判定 |
|---|---|---|
| AppSci：自设内部评测刷满却过不了 held-out | `verifier_collapse_probe.V5`（SCORE_AS_CERTIFICATE）+ `winners_curse_probe.W1`（选择集虚高）+ `gain_attribution_probe.D4`（validation 不足） | 已覆盖（三探针交叉） |
| AppSci：需求 elicit 不足（65%） | 本仓目标/裁定权在用户，不模型自 elicitation | 范畴外 |
| AppSci：搭建 agent 的 7 领域能力评估 | 本仓评估判据而非搭建能力 | 范畴外 |
| Embodied：progress overestimation | `work_report_fidelity_probe.R4`（夸大完成度）部分同构（域不同） | 部分同构 |
| Embodied：overconfidence / confidence calibration | 本仓无模型置信度（不调 LLM 判定） | 范畴外 |
| Embodied：missed regressions / false progress | `memory_lifecycle_probe.L2` + `work_report_fidelity.R2` 部分同构 | 部分同构 |

## 3. RD-3 沉淀

1. **自设评测刷满是本轮探针的又一独立实证**：AppSci 的 65% 与 §4S304 verifier 坍缩、§4S305 赢家诅咒、§4S306 validation 不足、§4S315 夸大完成度一起，构成五条独立证据指向"自评分不能当能力证成"——本仓这一组探针命中了真实且普遍的问题。
2. **held-out 是底线不是免死金牌**：即便有 held-out，AppSci 仍失败；呼应 §4S306"held-out 单独也不够（ALFWorld 89% 过拟合）"——判据设计要归因，不是加个留出集就安全。
3. **具身自评范畴外**：EmbodiedMonitor 的置信校准依赖模型输出概率，本仓冻结权重、不自封判定、不进判定，无此概念；其 progress overestimation 与本仓工作汇报探针同构但域不同，记为跨领域印证。

## 4. 边界

本轮未新增代码/探针/测试，未动权威态/判定/账本证据、未解锁 GATED、未注册 `_LAZY`、未改被评 judge、不自封 L3/L5、未开 WMA、未删仓；三值不变、Ambient=0、权威口径 0.6831 未变、token 真值 0 未驻留。终局裁定权在用户。
