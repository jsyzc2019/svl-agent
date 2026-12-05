# 基准能力等级声称诚实性一手深读报告

- 日期：2026-12-03（Safari 狩猎第三十二轮，承 §4S333）
- 一手来源：arXiv:2612.02337《Benchmarks' First Exam: 13 Levels of AI Benchmarks》（2026-12，cs.AI/cs.LG；arXiv 官方 HTML v1 全文 119KB / 1004 行，摘要 + §1/§2/表4 一手精读）
- 处置：RD-2 代码化 → `svagent/benchmark_claim_probe.py`（只读七维探针）。

## 1. 一手机制（只借语义，不映射数字到判定）

问题：新基准论文宣称测 research/self-improvement/discovery，但从无统一尺度衡量。BFE 1.0 把 2026-07 至 11 月 Benchmark Radar 收集的全部记录放到**十三级尺度（L0-L12）**，按"通过分数所需能力难度"排序：

| 带 | 等级 | 通过所需能力 |
|---|---|---|
| Band 1 | L0-L2 | 单一已知答案（检索/复现/重发现） |
| Band 2 | L3-L5 | 在环境中工作 |
| Band 3 | L6-L8 | 已知结果的研究/评估任务（L7 结果评估者已持有；L8 相对基线的改进） |
| Band 4 | L9-L12 | 无人持有答案（L9 新结果需 novelty check；L10 世界后续 resolve；L11 预测；L12 预测任意世界状态，无有限基准通过） |

核心发现（仅作机制佐证）：
- **Hard is not the same as unknown**：33,735 记录普查，分级基准中仅 **1/4,631**（去重后 4,525）问出"提出时无人知道答案"的问题；74.0% 新基准仍是单答案题，8-11 月占比未降（69%→63%→70%→…）。
- **title can promise more than its tasks test**：名为"AI research"的基准可能只让 agent 复现评估者已持结果的论文；名为"self-improvement"的可能只测固定已知最优解的工程任务。
- **证据字段**：每个分级记录记 scored outcome / target agent sees / what evaluator knew before the run / verifier；L9-L11 额外需 **run-start cutoff + novelty check 或 world-resolution**，缺则 unclassified。
- **盲二标**：异模型家族（Gemini）对 1,500 随机样本复标，κ=0.78 一致于"是否基准"、复现等级分布，但给更少记录定级。

## 2. RD-1 对照本仓（真缺项判定）

| 本仓已有探针 | 管辖语义 | 是否覆盖本轮 |
|---|---|---|
| `construct_validity_probe.check_highscore_evidence` | 高分被当成检出能力但构念未声明（分数解释层） | 否：非"任务设计→能力等级"错配 |
| `criterion_origin_honesty` | 判据来源（自锚/召回隐藏/无外部锚/假独立评审） | 否：非任务答案已知性 |
| 全仓 grep `unknown-vs-known / discovery-claim / capability-level` | 无命中 | 否 |

**判定：真缺项**，符合 RD-2 代码化条件。

## 3. RD-2 落地：`benchmark_claim_probe.py` 七维

| 维度 | 函数 | gap 码 |
|---|---|---|
| C1 名实一致 | `check_claim_task_match` | `BCP.CLAIM_EXCEEDS_TASK` |
| C2 hard≠unknown | `check_hard_vs_unknown` | `BCP.HARD_AS_UNKNOWN` |
| C3 答案已知性披露 | `check_answer_status` | `BCP.ANSWER_STATUS_HIDDEN` |
| C4 run-start cutoff | `check_run_start_cutoff` | `BCP.CUTOFF_ABSENT` |
| C5 novelty/world-resolution | `check_novelty_verification` | `BCP.NOVELTY_UNCHECKED` |
| C6 盲二标 | `check_blind_relabel` | `BCP.BLIND_RELABEL_ABSENT` |
| C7 发现稀缺性口径 | `check_discovery_scarcity` | `BCP.DISCOVERY_OVERSOLD` |

## 4. 验证（可证伪 + 边界）

- selfcheck 14/14；跨 `PYTHONHASHSEED=0/1/2/42/random` 全 14/14 稳定。
- 新测试 `tests/test_benchmark_claim_probe_20261203.py` 全通过；与 `construct_validity`、`criterion_origin_honesty` 合计 95 passed 零回归。
- 边界六字段全部正确；flag `BCP_SCORED`/`BCP_PROBE_SCORED` 不自封 GREEN，无 `all_passed`。
- token 真值 0；源码无 `_LAZY`、无 `import runner`。

## 5. RD-3 沉淀（范畴外/不改项）

- 十三级具体边界测试、33,735 记录普查、κ=0.78、1/4,631 数字：属元审计实验层，本仓不发网络/不改被评 judge，不代码化，仅作机制佐证。
- 诚实性洞察沉淀：①难≠未知（更难的已知答案题不构成发现能力证据，呼应本仓不自封 L5/不把高精度当自主性）；②名实相符（标题承诺须与任务实测等级对齐，呼应 `criteria_alignment` 判据超指令）；③答案已知性须披露（evaluator knew before run 是关键证据字段）；④未知性须 cutoff + novelty/world-resolution 才可证伪；⑤稀缺性口径（不把普遍性基准外推为发现能力，呼应 `claim_rigor` 不外推）。

## 6. 边界声明

本轮纯只读：未改权威态/判定/账本既有证据/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；三值不变 Ambient=0，权威口径 0.6831 未变，token 真值 0 未驻留。终局裁定权在用户。
