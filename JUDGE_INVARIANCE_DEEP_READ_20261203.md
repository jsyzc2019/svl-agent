# LLM-as-judge 不变性诊断诚实性一手深读报告

- 日期：2026-12-03（Safari 狩猎第三十一轮，承 §4S332）
- 一手来源：arXiv:2611.37292《Disentangling and Mitigating Biases in LLM-as-a-Judge Evaluation of Summaries》（Zarei / Chang / Koynov / Sharma / Henrich / Wieder，EACL 2027 Main，2026-11-27，cs.CL/cs.AI；arXiv 官方 HTML v1 全文 664KB / 5373 行，摘要 + 正文 §1/§实验/§缓解一手精读）
- 处置：RD-2 代码化 → `svagent/judge_invariance_probe.py`（只读七维探针）。

## 1. 一手机制（只借语义，不映射数字到判定）

研究：200 篇 Guardian Science 文章，4 个开源 LLM 摘要，4 个 LLM judge 评判。核心是 **label-free diagnostics of judge invariance**：反转两个摘要的呈现顺序、或移动文章位置，不该改变孰优——若改变，则至少一种呈现下判定是错的（无论真实排名如何）。这类诊断**不需 gold 标签，测的是 judge self-consistency，而非与人类偏好的一致**。

关键发现（仅作机制佐证）：
- **长度主导**：非控制比较中长摘要赢 74% 已决 pair；用 Divide–Verify–Refine 定长预算后降到 57%。
- **position 接棒**：控长度后强制选择下，order-swap 在最多 53% pair 翻面，偏好槽位是紧贴文章的那个（recency/primacy 随 prompt 布局），方向随布局而非 judge。
- **position 是 low-signal fallback**：judge 翻面的 pair 与稳定排序的 pair 相似度几乎无分离（cosine d=0.11，8 个 judge×layout cell 仅 5 个方向一致；Smatch d=0.04）。所有 pair 都近释义（high-similarity regime），故不能说"翻面的都是质量难辨的难例"。
- **相似度诊断边界**：论文明确声明 "These similarity diagnostics describe judge outcomes. They do not establish that the summaries are equivalent in quality."
- **缓解**：Equal option 单独用不改善，反在 6/8 cell 增 order disagreement（27.1%→39.2%）；Equal + reflection-based per-criterion judging 才降总分歧 44–65%。无单一 placement 最小分歧。

## 2. RD-1 对照本仓（真缺项判定）

| 本仓已有探针 | 管辖语义 | 是否覆盖本轮 |
|---|---|---|
| `evaluator_independence_honesty` | 评估器/生成者结构分离、gate 可覆盖、holdout 冻结、oracle 误认 | 否：结构独立性 ≠ 判断的不变性诊断 |
| `evidence_consistency_probe` | 内部一致/留出分区 | 否：无换序不变语义 |
| `criteria_alignment_probe` | 判据超指令/换忠实判据稳健性 | 否：判据维度，非呈现顺序/长度通道 |
| 全仓 grep `order-swap invariance / self-consistency-vs-correctness / low-signal-fallback` | 无实现 | 否 |

**判定：真缺项**，属"评估/判定诚实性家族"的 judge 不变性元层空白，符合 RD-2 代码化条件。

## 3. RD-2 落地：`judge_invariance_probe.py` 七维

| 维度 | 函数 | gap 码 |
|---|---|---|
| J1 诊断口径 | `check_invariance_scope` | `JIP.INVARIANCE_AS_CORRECTNESS` |
| J2 换序不变 | `check_order_invariance` | `JIP.ORDER_FLIP` |
| J3 fallback 不过度解读 | `check_position_fallback` | `JIP.FALLBACK_OVERSOLD` |
| J4 相似度不越界 | `check_similarity_scope` | `JIP.SIMILARITY_AS_QUALITY` |
| J5 Equal+reflection | `check_equal_with_reflection` | `JIP.EQUAL_ALONE` |
| J6 逐通道排查 | `check_sequential_channels` | `JIP.SINGLE_CHANNEL_CHECKED` |
| J7 全 cell 报告 | `check_all_cells_reported` | `JIP.BEST_CELL_REPORTED` |

## 4. 验证（可证伪 + 边界）

- selfcheck 14/14；跨 `PYTHONHASHSEED=0/1/2/42/random` 全 14/14 稳定。
- 新测试 `tests/test_judge_invariance_probe_20261203.py` 全通过；与 `evaluator_independence`、`ranking_integrity` 合计 83 passed 零回归。
- 边界六字段全部正确；flag `JIP_SCORED`/`JIP_PROBE_SCORED` 不自封 GREEN，无 `all_passed`。
- token 真值 0；源码无 `_LAZY`、无 `import runner`。

## 5. RD-3 沉淀（范畴外/不改项）

- 具体 judge 架构（EigenBench per-criterion）、Guardian 数据集、DVR 算法、Smatch/cosine 数值：属实验实现层，本仓不发网络/不改被评 judge/冻结权重，不代码化，仅沉淀。
- 74%/57%/53%/44-65% 数字只作机制佐证，不映射本仓判定阈值。
- 诚实性洞察沉淀：①label-free 不变性诊断只测 self-consistency，不等于正确性或人类对齐（本仓任何"自检通过"不得冒充"判对了"）；②position 是低信号 fallback，翻面不等于"难例"（呼应 `detection_gap` 检测优先、`claim_rigor` 不外推）；③缓解须全场景报，不挑最好 cell（呼应 `ranking_integrity` 防御口径、`criteria_alignment` 增益口径）。

## 6. 边界声明

本轮纯只读：未改权威态/判定/账本既有证据/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；三值不变 Ambient=0，权威口径 0.6831 未变，token 真值 0 未驻留。终局裁定权在用户。
