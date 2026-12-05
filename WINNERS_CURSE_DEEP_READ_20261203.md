# 赢家诅咒与选择集复用深读（2026-12-03 · Safari 狩猎第三轮）

> 承 §4S304。用户“请持续至中午12时”——本轮锁定 arXiv:2610.09239。
> 按 §4S290 RD-1～RD-5，不进判定、不解锁、不自封。

## 0. 一句话结论

arXiv:2610.09239 把自改进的"保留更好版本"这一步建模为**测量噪声下的选择**：从 K 个候选里挑最高分者，其估计被系统性向上偏置（winner's curse）。预注册实验量化：16 项选择集虚高 **13–20 分**、256 项降到 **1–5 分**；而最反直觉的是——**测试过的 acceptance rules（Bayes gate / select-then-confirm）整轮都没跑赢 greedy**。这直接击中本仓"每轮文献→代码化探针"的取舍环节。已落 `winners_curse_probe.py`（6 维、selfcheck 14/14、跨 5 seed 稳定）。

## 1. 证据分级

| 来源 | 级别 | 取证 | 采信 |
|---|---|---|---|
| arXiv:2610.09239 HTML v1（97227 字符） | **S1 一手全文** | 官方 HTML §1/§2/§3 + 摘要 | 模型结构、inflation/overstatement 定义、实证数值、反直觉结论 |
| RSI 清单（ai-pulse-lab） | S2 线索 | 发现入口 | 只提供 ID，数字不采信 |

> 论文数值（13–20 分、6 分、v≈0.03–0.2）**只借机制不映射进判定**（KB-RSI07）。

## 2. 高价值机制（RD-1）

1. **keep-if-better = 噪声下选择**：候选是同一 artifact 的相关重写，共享 incumbent 误差 c（Assumption 1 高斯选择模型）；Δ̂_k=Δ_k+c+η_k。只 discordant items 贡献方差，v_k=q_k−Δ_k²。
2. **两个量**：inflation = 选择集分数 − held-out 准确率；overstatement = 选择集增益 − held-out 增益（最终 inflation − 起始 inflation）。
3. **虚高随选择集缩小而加剧**：预注册研究 greedy 最终选择集分数超 held-out 13–20 分（16 项）/1–5 分（256 项）。
4. **lock-in**：复用集同时定义 incumbent 基准与候选分数，被抬高的 incumbent 改变后续候选的评判基准，错误赢家被锁定传播。
5. **多数后续提案有害**：Qwen 自改指令的 oracle 实验（每个候选也在 600 项 held-out 上打分）显示第一次改写后多数提案有害。
6. **独立集消均值偏差、不消单次偏差**：64 项从未用于选择的集给起始/当前打分可消除 loop 报告增益的平均偏差，但单次估计仍偏约 6 分 → 应报 held-out 增益及其不确定度。
7. **反直觉：门控非银弹**：calibrated Bayes gate 与 select-then-confirm 在整轮上都没跑赢 greedy acceptance。

## 3. 与本仓逐条对照（RD-1 → 分流）

| 他方机制 | 本仓现状 | 判定 | 处置 |
|---|---|---|---|
| 选择集复用虚高（小集更严重） | `evaluation_rigor_probe.delta_vs_noise` 只判单次增益落噪声带 | 真缺项 | RD-2 → W1 |
| 赢家选择噪声/收缩 | 无 | 真缺项 | RD-2 → W2 |
| lock-in（复用集改 incumbent 基准） | 无 | 真缺项 | RD-2 → W3 |
| 独立集消均值不消单次、须报不确定度 | 部分（many probes 用 selfcheck，但不专门约束"报不确定度"） | 真缺项 | RD-2 → W4 |
| 门控非银弹（整轮未必胜 greedy） | 本仓长期倾向"加门禁" | 真缺项(反直觉警醒) | RD-2 → W5 |
| 多数后续提案有害须披露 | `skill_lifecycle_honesty` 判生命周期诚实披露，非此维度 | 真缺项 | RD-2 → W6 |
| 高斯选择模型/Bayes gate 数值 | 本仓不映射论文数字 | 范畴不适配 | RD-3，不代码化 |

**去重**：`evaluation_rigor_probe` / `secondary_source_probe` / `feedback_compounding_probe` 均无 W1–W6 这组语义（多轮复用选择集 → 赢家虚高 → lock-in → 独立集+不确定度 → 门控非银弹），新探针非重复。

## 4. RD-2 落地：`svagent/winners_curse_probe.py`

| 维度 | 函数 | 检出反例 → code |
|---|---|---|
| W1 选择集复用虚高 | `check_selection_reuse_inflation` | 复用集且无 held-out → `SELECTION_REUSE_INFLATION` |
| W2 赢家噪声 | `check_winner_selection_noise` | 最高分直接当最优、无收缩/复测 → `WINNER_UNCORRECTED` |
| W3 lock-in | `check_lockin_baseline` | 复用集同时定 incumbent 基准、无独立基准 → `LOCKIN_BASELINE_DRIFT` |
| W4 不确定度 | `check_uncertainty_reported` | 独立集单点估计当精确真值、不报不确定度 → `POINT_ESTIMATE_CLAIMED` |
| W5 门控非银弹 | `check_gate_not_silverbullet` | 称加门控即安全、无整轮验证 → `GATE_OVERSOLD` |
| W6 有害披露 | `check_harmful_disclosure` | 见有害提案却只报累计增益 → `HARMFUL_HIDDEN` |

纪律：受控枚举 + 真 int（bool 严格排除），字面串/整数伪装/partial 一律 `WCP.INVALID_INPUT`；短路不加权；中文锚点 `_A` 集中；四值边界固定；`WCP_SCORED` 不自封 GREEN；无 `all_passed`。

**验收**：selfcheck 14/14；跨 5 seed 全稳；`tests/test_winners_curse_probe_20261203.py` 21 passed；相关既有（evaluation_rigor/secondary_source/feedback_compounding）合计 **75 passed 零回归**；token 真值 0；未注册 `_LAZY`。

## 5. RD-3 沉淀（不进判定）

1. **"选了最高分"本身是偏的估计**——本仓任何"本轮探针/方案比上轮好"的表述，都要问：分数是在哪个集上选的？那个集被复用了几轮？
2. **门控不是安全的同义词**——论文实证 Bayes gate/select-then-confirm 整轮未胜 greedy。本仓对"加一道门禁就解决了"的直觉要警惕（呼应 §4S300 心跳"三龙治水"教训）。
3. **报增益须带不确定度**——独立集只消平均偏差、单次仍偏约 6 分，这正是本仓"GAP_INCONCLUSIVE 不等于证成"的统计版本。
4. **多数改动可能有害**——第一次改写后多数提案有害；本仓每轮代码化的价值不在"又加了一个探针"，而在"不改判据、可证伪、留痕"。

## 6. 边界

未动权威态/判定/账本证据、未解锁 GATED、未注册 `_LAZY`、未改被评 judge、不自封 L3/L5、未开 WMA、未删仓；三值不变、Ambient=0、权威口径 0.6831 未变、token 真值 0 未驻留。终局裁定权在用户。
