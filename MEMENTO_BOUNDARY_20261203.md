# MEMENTO 范畴边界深读（2026-12-03 · Safari 狩猎第十二轮）

> 承 §4S313。用户“请持续至中午12时”——本轮锁定 arXiv:2611.00244。
> 结论：范畴不适配 + 已覆盖，零缺项、不落探针（RD-3）。

## 0. 一句话结论

arXiv:2611.00244（MEMENTO）训练 agent 学会压缩上下文（写有效笔记），核心是 RL + 后见之明标注的 note-taking。本仓冻结模型权重、只改判据/harness，RL 训练 note-taking 属**范畴外**；而"句柄穿越压缩不丢失"已有 `async_delegation_lifecycle.survives_compaction`、"留存量冒充巩固质量"已有 `memory_consolidation_governance_honesty` 覆盖。零缺项。

## 1. 证据分级

| 来源 | 级别 | 取证 | 采信 |
|---|---|---|---|
| arXiv:2611.00244 v1 摘要 | **S1 一手摘要** | 官方 abs（Columbia 4 作者） | 机制定义、范畴判断 |

> 性能数字（36.9%→67.8%、GPT-5.5 13.1%、成本 1/50）**不进判定**。

## 2. 高价值机制与范畴判断（RD-1）

| MEMENTO 机制 | 本仓对照 | 判定 |
|---|---|---|
| RL 训练 note-taking（合成轨迹后见标注 + 质量启发式奖励 + 置信校准） | 本仓冻结权重、不训练模型 | 范畴外，RD-3 |
| compaction（历史换成自生成笔记） | `async_delegation_lifecycle.survives_compaction`（句柄不随压缩丢失） | 已覆盖 |
| 置信度回溯/context folding（测试时涌现） | 本仓无模型置信度概念（不调 LLM 判定） | 范畴外，RD-3 |
| "off-the-shelf 模型写无效笔记" | `memory_consolidation_governance_honesty`（留存量冒充巩固质量） | 已覆盖 |
| 超长输入 2.5M tokens 处理 | 本仓账本 append-only 分节，非单一 context window | 范畴外 |

## 3. RD-3 沉淀

1. **训练型 vs 判据型是范畴分界**：MEMENTO 用 RL 改模型行为；本仓冻结权重、靠判据/探针约束声明。两者是不同范式，不强行代码化对方机制。
2. **压缩产物质量已有守门员**：`memory_consolidation_governance_honesty` 拦"留存量冒充巩固质量"，与 MEMENTO "写无效笔记"问题同构但本仓以判据而非训练解决。
3. **survives_compaction 已覆盖句柄保全**：async 任务的 non-message state channel 判据已在，MEMENTO 的 compaction 场景不新增缺失。

## 4. 边界

本轮未新增代码/探针/测试，未动权威态/判定/账本证据、未解锁 GATED、未注册 `_LAZY`、未改被评 judge、不自封 L3/L5、未开 WMA、未删仓；三值不变、Ambient=0、权威口径 0.6831 未变、token 真值 0 未驻留。终局裁定权在用户。
