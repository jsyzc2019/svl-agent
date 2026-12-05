# RSI 五级术语锚定深读（2026-12-03 · Safari 狩猎第七轮）

> 承 §4S308。用户“请持续至中午12时”——本轮锁定 arXiv:2609.11873。
> 本轮结论：零缺项、不落探针（同 Exo 轮），但收获一个**口径精化**——用论文 L5 三个子项收紧本仓"不自封 L5"红线。

## 0. 一句话结论

arXiv:2609.11873（35 作者综述，含腾讯混元/上海 AI Lab）给出 RSI 的 **B0/L1–L5 六级命名**（摘要称"五级"是指 L1–L5，B0 为基线），其中 **L5 = From Environmental Adaptation to Meta-Improvement**，含三个子项：改进搜索程序、改进后继评估、修订研究目标与策略。本仓长期纪律"不自封 L5"此前是术语红线，本轮把它**锚定到论文的精确边界**：本仓可改判据/harness（L2 层），但**不碰 L5 三子项**——这是可核查的口径精化。

## 1. 证据分级

| 来源 | 级别 | 取证 | 采信 |
|---|---|---|---|
| arXiv:2609.11873 v3 HTML（98820 字符） | **S1 一手全文** | 官方 HTML 目录 §3.1–3.7 + 摘要 | 六级命名、L5 子项、各章标题；正文细节未逐段展开的不臆造 |
| RSI 清单 | S2 线索 | 发现入口 | 只提供 ID |

> 本轮只取目录结构与摘要（正文 98KB 超时），对每级"人类保留什么"的细节**未展开就不写**。

## 2. 六级命名（一手 §3）

| 级别 | 名称（原文） | 掌控范围 |
|---|---|---|
| B0 | In-Task AI Improvement | 任务内改进（基线，非 RSI 循环） |
| L1 | Autonomy over Improvement Execution | 改进执行的自主（数据/训练方法/平台/评估安全/部署优化/应用系统六层） |
| L2 | Autonomy over Improvement Strategies | 改进策略自主（prompt search / agent-harness search / model-training search） |
| L3 | Autonomy over Future Learning Experience | 未来学习经验自主（自适应任务生成/self-play/环境交互练习） |
| L4 | Autonomy in Deployment and Environmental Adaptation | 部署与环境适应自主（轨迹蒸馏/系统迭代修订/更新选择保留部署） |
| **L5** | **From Environmental Adaptation to Meta-Improvement** | **递归元改进（3 子项见下）** |

**L5 三子项（§3.6.1–3.6.3）**：
1. Improving the Search Procedure（改进搜索程序本身）
2. Improving Successor Evaluation（改进后继评估）
3. Revising Research Goals and Policies（修订研究目标与策略）

## 3. 与本仓逐条对照（RD-1 → 分流）

| 论文概念 | 本仓现状 | 判定 |
|---|---|---|
| L2 改进策略自主（harness search） | 本仓 §4S290"文献→代码化探针"=改判据/harness，属 L2 | 范畴内，已运行 |
| L5 改进搜索程序 | 本仓不改搜索/判定程序本身的结构（只填内容） | 红线，拒绝 |
| L5 改进后继评估 | 本仓不自封判定、不进判定、GAP_INCONCLUSIVE | 红线，拒绝 |
| L5 修订研究目标与策略 | 本仓目标/宪法条款变更须用户裁定 | 红线，拒绝 |
| L5 级别声明审计 | `rsi_claim_audit_honesty` + `recursive_gain_probe`（明确"不自封 L5"四维） | 已覆盖 |
| HCI（Headroom-Closed Index） | 本仓无此指数，也不引入（不映射论文度量入判定） | 范畴外，RD-3 |
| RSI 五级自陈 | 本仓无自陈级别，纪律是"不自封" | 已覆盖（纪律层） |

## 4. 为什么不落探针（RD-2 反向纪律）

`rsi_claim_audit_honesty` 与 `recursive_gain_probe` 已把"不自封 L5"编译成会分类的动作（L5 判据四维 + 外部框架印证），再造一个 `rsi_level_probe` 只会语义重叠、并制造"又进步"的错觉（§4S306 gain_attribution 要拦的正是这个）。故判定零缺项，只做口径精化沉淀。

## 5. RD-3 沉淀：收紧 L5 红线口径

本仓"不自封 L5"从一句术语红线，精化为**三条可核查的禁止项**：
1. **不改搜索程序本身**——可以往判据库填探针，但不得改"如何搜索/选择探针"的元程序；
2. **不改后继评估**——不得自封判定、不得把 selfcheck 全绿当能力证成、不进判定；
3. **不改研究目标与策略**——宪法条款/目标变更一律上收用户裁定（呼应 `temporary_authorization_window` 除外条款）。

> 这三条不是新规则，而是把既有纪律锚定到公认术语边界，使其可被外部审计对照。

## 6. 边界

本轮未新增代码/探针/测试，未动权威态/判定/账本证据、未解锁 GATED、未注册 `_LAZY`、未改被评 judge、不自封 L3/L5、未开 WMA、未删仓；三值不变、Ambient=0、权威口径 0.6831 未变、token 真值 0 未驻留。终局裁定权在用户。
