# Multi-LLM 语义坍缩（Nature Machine Intelligence）深度研读与借鉴（2026-12-15）

> 用户指令：「研究并借鉴：论文 https://www.nature.com/articles/s42256-026-01345-2，代码 https://github.com/TeerryKkkk/semantic-collapse-replication」。
> 纪律：一手取证、prereg 先锁、逐字锚点、BIA 去重、append-only、不碰冻结面、不翻三值六字段、不自封等级、终裁权在用户。

## 0. 权威态（开局 QUICK）
冻结五件套 `b030e858 / fe56291b / 5f7a2584 / 0f3ccb13 / b7a34ffd` 零漂移；三值 `GAP_INCONCLUSIVE / l3=false / absolute=false` 未动；manifest 4356 全等。

## 1. 一手取证（SHA 留痕）
- 论文：Nature 官方文章页 HTML `dcdd835a`（336430B）+ BeautifulSoup 净文本 `4625b8e6`（591 行）。Nature Machine Intelligence，2026-12-01，DOI 10.1038/s42256-026-01345-2，作者 Weiyi Kong / Shiyang Lai / Jinghua Piao / James Evans（U Chicago / U Toronto / Tsinghua / SFI）。
- 代码仓：官方 README 原文 `652d013d`（3108B），MIT（v1.0.0 via Zenodo）。GitHub tree API 遇 rate limit（279B 报错残件已删除，**不以残件充数**），代码语义只据 README 明示模块结构。
- 证据等级：PRIMARY_PAPER + OFFICIAL_CODE_REPO。README 明示**无 API key 存储**，脚本从环境变量读凭据；本轮不下载权重/数据/key，执行细节留白不臆造。

## 2. prereg 先锁与逐字锚点
- 主 prereg `fb85bb7e`、gate `29b4d5db`，锁于 `2026-12-15T21:50:53+08:00`，先于锚点定稿与探针代码；现场校验非未来。
- 逐字锚点 `anchors_final.json`（`b82a065a`）：初签 16/17，A8_withinrun 漏抄尾部从句 `of the same trajectory` miss，按「锚点 miss 改措辞不放水」以一手精确连续原文修正，**prereg 不回改、判据未动**，复核 17/17。
- 关键数字（作者自报）两源交叉核对。三自咬 S1（来源锚定）/S2（数字不映射判定）/S3（不臆造执行细节）全绿。

## 3. 核心机制（只借语义，不照搬领域）
- **语义坍缩定义**：`semantic collapse, manifest by systematic convergence in semantic representations despite apparent lexical variation, with no retraining or weight updates`。多个交互 LLM 系统在**无重训、无权重更新**下，表层词汇持续膨胀，语义表征却系统性收敛。跨模型家族、持续 200–1000 轮。
- **词汇爆炸 ≠ 语义多样**：`cumulative lexical diversity continues to increase, whereas the semantic diversity and Vendi measures generally stabilize after their initial changes`。词汇多样性上升不代表语义多样性上升。
- **13 类干预均失效**：解码参数 / prompt 设计 / agent 组成 / 激活工程 / 强化学习等 13 种干预「did not reliably restore semantic diversity」。表层干预「shift lexical diversity but fail to attenuate semantic convergence」；深层干预也「do not reliably restore coherent semantic diversity」。
- **机制归因**：`not solely attributable to the alignment or conformity biases ... but consistent with intrinsic properties of autoregressive generation`——不能简单归因于对齐/从众偏差，与自回归生成内在属性一致。
- **度量方法**：within-run semantic diversity（每个非重叠 200-token 窗口与首窗口的 cosine distance）、divergence degree（相邻 10 轮区间 cosine distance）、normalized Vendi score、UMAP 可视化、五分类模型身份探针（1000 轮识别概率 0.724–0.966）。

## 4. BIA 去重（逐项核实，不笼统判 gap）
| 既有探针 | 覆盖范围 | 与本论文关系 |
|---|---|---|
| `metric_diversity_gate` | 单指标 vs 多指标交叉验证（决策门） | 非「词汇指标 vs 语义指标偷换」，不同维度 |
| `context_collapse_guard` | 上下文整块重写 / 简洁偏置 | 非语义表征收敛 |
| `feedback_compounding_probe` | 反馈→加速度的状态传承 | 非推理时无权重更新坍缩 |
| `verifier_collapse_probe` | verifier 自身演化坍缩 | 非多 agent 生成语义收敛 |
| `evaluation_rigor_probe` / `pooled_accuracy_probe` | 评估集噪声 / 聚合假平均 | 非语义-词汇指标分离 |

三个核心维度（词汇/语义指标分离、表层干预不可冒充语义恢复、推理时坍缩非权重退化）在 svagent 探针层零命中 → `genuine_gap`。

## 5. 机制代码化
- `svagent/semantic_collapse_gate.py`（SEMCOLLAPSE）：
  - **S1** 词汇/语义指标分离：把词汇多样性上升当语义多样性证据→flag。
  - **S2** 表层干预不可冒充语义恢复：表层干预只改词汇却宣称恢复语义→flag。
  - **S3** 推理时坍缩非权重退化：把推理时无权重更新的收敛误报为参数退化→flag。
- 纪律：三维受控枚举、字面串/整数/None/True 伪装→flag（R0）、R0-R4 优先级短路不事后加权、六字段固定、flag `SEMCOLLAPSE_SCORED` 不自封 GREEN、selfcheck 反例必红、不注册 `_LAZY`、不定义 `live_regression`（盲区 98/98/98）、AST 真实节点无网络/spawn/文件IO/exec-eval。
- 守卫 `tests/test_semantic_collapse_gate_20261215.py`：32 项全绿（含 prereg SHA 锁、锚点 17/17、六字段固定、AST 无网络、真空纪律、短路优先级、dataclass frozen、不复制邻探针维度）。

## 6. 诚实边界
- 13 干预 / 200–1000 轮 / Vendi / 0.966 模型识别概率均为**作者自报**，按 KB-RSI07 折价；本仓未独立复现，不背书「语义坍缩必然发生」或「干预一定无效」（KB-META01 / AUDIT03）。
- 探针只判**声明结构诚实**，不证明坍缩真实发生、不证明干预一定无效；「结构自洽」≠「现象为真」。
- 「语义坍缩」与「模型 collapse（递归训练数据退化）」「上下文坍缩」「verifier 坍缩」是不同机制，本探针不混同。
- 不判本仓、不进 verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。

## 7. 状态
知识增量、账本 §4S691、manifest 重建与全量回归详见 result.json 与 SESSION_HANDOFF.md。本轮为攒批新借鉴，按推送纪律不单独推送 GitHub。
