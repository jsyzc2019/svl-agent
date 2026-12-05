# CompAct / GrepMem 压缩边界印证（2026-12-03 · Safari 狩猎第十四轮）

> 承 §4S315。用户“请持续至中午12时”——本轮锁定 arXiv:2611.25673 与 arXiv:2611.25123。
> 两篇均零缺项：一篇被本轮新探针精确覆盖，一篇是本仓纪律的直接架构印证。

## 0. 一句话结论

- **CompAct-Bench**（2611.25673）：上下文压缩的失败不只因信息遗漏，更因**任务状态扭曲**——把未解决问题写成看似结论、忘记已确立结果。这恰是刚落地的 `memory_lifecycle_probe.L2`（证据丢仍持信用 CREDIT_DETACHED）+ `work_report_fidelity_probe.R4`（完成声明无记录支持 SUCCESS_OVERSTATED）**精确覆盖**的语义。
- **GrepMem**（2611.25123）：append-only 纯文本日志 + 正则按需检索，无需 embedding/index/extraction/额外模型，ContextBench 95-97% vs 有损基线最多 21%——**本仓 `SESSION_HANDOFF.md` append-only 账本 + Grep 检索正是这个架构**。

两篇都不落探针。

## 1. 证据分级

| 来源 | 级别 | 取证 | 采信 |
|---|---|---|---|
| arXiv:2611.25673 摘要 | S1 一手摘要 | 官方 abs（11 作者） | 压缩失败模式（状态扭曲） |
| arXiv:2611.25123 摘要 | S1 一手摘要 | 官方 abs（USC 3 作者） | append-only+grep 架构与对比 |

> 性能数字（95-97%/21%/+8.8pp）只借机制不映射判定（KB-RSI07）。

## 2. 逐条对照（RD-1 → 分流）

| 论文机制 | 本仓现状 | 判定 |
|---|---|---|
| CompAct：压缩扭曲任务状态（未解决写成结论） | `work_report_fidelity_probe.R4` SUCCESS_OVERSTATED | 已覆盖（本轮新探针） |
| CompAct：忘记已确立结果 | `memory_lifecycle_probe.L2` CREDIT_DETACHED | 已覆盖（本轮新探针） |
| CompAct：压缩点插入/retention 比调整 | 本仓不压缩账本（append-only） | 范畴外，RD-3 |
| GrepMem：append-only 纯文本日志 | `SESSION_HANDOFF.md` append-only 账本（2133 行） | 已覆盖，架构同构 |
| GrepMem：正则按需检索 | 本仓 Grep 检索账本/源码 | 已覆盖，架构同构 |
| GrepMem：无 embedding/index/extraction | 本仓零外部索引依赖 | 已覆盖 |
| GrepMem：RL 训练 Qwen3.5-9B | 本仓冻结权重 | 范畴外，RD-3 |

## 3. RD-3 沉淀

1. **两篇独立论文交叉印证本轮探针**：MEMOIR（压缩前保全）、CompAct（压缩扭曲状态）、工作汇报忠实性（夸大完成）——三条独立证据都指向"证据/状态/声明三者要对齐"，本轮三探针正好覆盖，说明探针选择命中了真问题。
2. **append-only + grep 被实证为最优解之一**：GrepMem 用最朴素的无损日志+正则击败复杂有损摘要（95-97% vs 21%），从外部实证了本仓长期坚持"append-only 账本、证据不删、口径替换"的正确性——不是保守，是最优。
3. **"忘掉自由，事后 grep"的纪律版**：本仓账本不删历史、每轮 §4S 追加、需要时用 Grep 回源——与 GrepMem 原则一致；代价是账本增长，收益是零信息损失与可审计。
4. **训练型仍是范畴外**：GrepMem/CompAct 都用 RL 训练模型，本仓冻结权重，沿用 §4S314 的范畴判断。

## 4. 边界

本轮未新增代码/探针/测试，未动权威态/判定/账本证据、未解锁 GATED、未注册 `_LAZY`、未改被评 judge、不自封 L3/L5、未开 WMA、未删仓；三值不变、Ambient=0、权威口径 0.6831 未变、token 真值 0 未驻留。终局裁定权在用户。
