# 本仓 Agent 架构对照业界最佳实践评审意见

> 日期 2026-12-31｜性质：advisor-only 意见，不进判定链、不改冻结面
> 对照源（一手检索，abstract 级引用不晋升，§12.4）：Anthropic《Demystifying evals for AI agents》《How Anthropic's engineers turn ideas into AI agents》《Best practices for Claude Code》；MCP 官方 Client Best Practices（progressive discovery）；A2A 协议文档（任务交接/企业就绪）。评级四档：**超前 / 达标 / 差距 / 风险**。

## 一、总评

**治理与证据链维度业界罕见地超前；评测密度与运行时可观测性是真实差距；互操作与多智能体并行是结构性空白。** 本仓不是一个"落后的 agent 工程"，而是一个维度极不均衡的工程：把业界当作可选建议的东西（字节锁治理、prereg、append-only）做到了行业罕见的硬度，而业界当作日常基本功的东西（高频 evals、实时 tracing）还停留在月报级。

## 二、逐项对照

| 维度 | 业界最佳实践（一手源） | 本仓现状 | 评级 |
|---|---|---|---|
| **评测驱动** | evals 是生命周期核心：冻结输入、held-out 防 tune-to-eval、grader 防作弊、读 transcript 定位失败簇（Anthropic evals） | 12 条冻结 held-out 双臂差分（gain_curve）+ prereg 分析前锁 + 确定性评分——**设计同构且更严**（业界无 prereg 概念）；但曲线仅 1 个数据点、月/周级频次 vs 业界"每提交跑全量"；无 transcript 审阅工具位；eval 饱和监测缺失 | **设计超前 / 密度差距** |
| **可运行检查闭环** | "Give Claude a check"：pass/fail 检查是自治前提；Stop hook 强制（Claude Code best practices） | QUICK 守卫（字节+三值+manifest+禁止清单）、shift-left 红→绿见证、被检查覆盖的散文请求删除——比业界「一句话进 CLAUDE.md」更硬 | **超前** |
| **经验/记忆治理** | 2026 前沿研究方向：经验≠证据、候选记忆 held-out 准入、适用边界定界更新（EviMem/2612.38409 类研究） | 消费账本唯一权威、SHA 深度闸门、dormant 判据、append-only 定界写回——**与最新研究同构且工程化在先**；本仓 KB 判据甚至被本仓用作评审这些论文的框架 | **超前** |
| **上下文工程/多窗口状态** | 状态外置结构化文件（tests.json/progress.txt）、fresh context 优于 compaction、git 做状态（Anthropic prompting best practices） | 曾有 2584 行 handoff 反面教材，已修：AGENTS.md 路标 + status.py --quick 现场核验 + JSON 快照——方向正确；**但 AGENTS.md 自身膨胀至 17 节 9 RULE，规则上下文预算压力重现** | **达标 / 自身回潮风险** |
| **简单性与工具面** | 从简单组合起步；工具小而专；61 个工具 vs MCP 指南"数百工具需 progressive discovery" | 61 工具中孤儿工件 23 个（53.5%）、31 条 PARTIAL 复核出 20 条假阳性——**工具面已超过无检索上下文的维护能力**，sweep 已在建但接线率仍低 | **风险**（复杂度 > 维护能力的早期信号） |
| **多智能体编排** | orchestrator-worker 并行、evaluator-optimizer 模式（Building effective agents） | orchestrator（plan/verify/supervise/dispatch）= **单机版 orchestrator-worker，形态正确**；但执行仍是单会话串行，无真并行 worker | **形态达标 / 并行空白** |
| **互操作** | MCP（工具/数据）+ A2A（agent 间发现/派活/恢复）是栈标准；AgentCard 能力声明、任务状态机、恢复语义 | 完全自包含孤岛：无 MCP server 暴露、无 A2A 语义；工具只能被本仓会话消费——**外部 agent 无法消费本仓工件**（与 §15「互为客户」在仓外无延伸） | **差距**（结构性空白） |
| **可观测性** | OpenTelemetry trace 传递、错误率/延迟指标、transcript 审阅是 evals 的一半（A2A enterprise/MCP） | append-only 台账=**事后审计不是实时观测**；调度失败率进月报但无实时面板、无 trace、无告警-响应闭环（告警→自动处置已有雏形但覆盖面窄） | **差距** |
| **安全/权限** | 可逆性分级、破坏性操作需确认、凭证不入上下文、最小权限（Anthropic/A2A） | 冻结基线字节锁、凭证仅内存不出域、allowlist egress（伪装域拒绝）、推送双闸门禁 force、白名单派发（危险命令 DELEGATED 不可达）——**全面严于业界常规** | **超前** |
| **人在环路** | 业界默认 risky 操作人工确认 | §10 极限自主+仅删仓否决权，用事实核验判据替代人工闸门——**非主流但判据闭环自洽**；风险剩余位在"判据本身的质量"（已由 prereg/一手证据纪律部分覆盖） | **风险可控的激进** |

## 三、三条最值得做的改进（按 ROI 排序）

1. **评测密度提到变更级**：业界共识 evals 价值在"高频回归"。建议：凡改 corpus/判据/机制的重大动作后，自动跑 12 条 held-out 的 mini-differential（复用既有协议，非全量），让 gain_curve 从月点变为事件点——这是把「设计超前」变成「实证超前」的唯一通路。
2. **可观测性最小位**：给统一调度加一个 runtime 侧工件（每角色 exit code/耗时/失败原因的结构化 jsonl），ops_digest 已有现成消费位——半天工作量把「事后审计」补成「近实时观测」。
3. **互操作暴露（advisor-only 边界内）**：把 ops_digest/orchestrator 工单视图以只读 MCP server 形态暴露，让外部 agent 能消费本仓工件——这是 §15「互为客户」向仓外的自然延伸，且不碰判定链。

## 四、一句话结论

**本仓在"可验证性"这个维度上已经做出了业界少有的硬度（治理/证据/经验治理三项超前），但在"可观测性、评测密度、互操作"三个维度上是真实的欠账——前两个是工程量问题，互操作是架构决策问题，建议按上表顺序补齐，且每一项都先过 prereg 与红→绿见证再落地。**
