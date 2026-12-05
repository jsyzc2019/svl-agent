# Safari 轮5 · AxiomOne 架构透镜 × 沙箱边界 / 记忆工具 / 上下文管理

> 时间：2026-12-04 01:0x（夜间 Safari 4h 轮5）。透镜：AxiomOne 原则 07（目标约束+可验证执行）/ 04（持久智能）/ 05（资源调度）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| H | Anthropic《Beyond permission prompts: making Claude Code more secure and autonomous》 | 2025-10-20 | 沙箱、filesystem+network 双隔离、bubblewrap/seatbelt、代理、凭证隔离 |
| I | Anthropic《Managing context on the Claude Developer Platform》 | 2025-09-29 | context editing、memory tool、性能数据 |

## 1. H 核心命题（沙箱 = 原则07 的结构性约束）

- **问题**：Claude Code 默认 permission-based，只读、改动/运行命令需批准。频繁点批准 → **approval fatigue**（用户不再细看在批什么）→ 更不安全。
- **沙箱解法**：预定义边界内自由工作，比逐动作批准更安全且 prompt 少 84%。两类 OS 级隔离：
  1. **Filesystem isolation**：只能访问/改特定目录，防 prompt-injected Claude 改敏感系统文件。
  2. **Network isolation**：只能连批准服务器，防泄密/下恶意软件。
- **两者缺一不可**（关键洞察）：无网络隔离，被攻陷 agent 可外传 SSH keys；无文件系统隔离，可逃沙箱获网络访问。**必须双管齐下**。
- **实现**：基于 Linux bubblewrap / macOS seatbelt，在 OS 级强制；覆盖直接交互及所有派生脚本/子进程/程序。沙箱内 bash 工具在设定限制内运行；越界立即通知用户选是否放行。网络通过连沙箱外 proxy 的 unix domain socket，proxy 强制域名限制 + 新域名用户确认 + 可自定义出口规则。
- **效果**：即便成功的 prompt injection 也被完全隔离——偷不了 SSH keys、回连不了攻击者服务器。
- **云端 Claude Code on the web**：每个 session 在隔离沙箱；**敏感凭证（git credentials / signing keys）永不进沙箱**。git 交互经自定义 proxy：沙箱内 git client 用 scoped credential 认证，proxy 验证 credential 与交互内容（如只允许推到配置分支）后再附加正确 token 发 GitHub。**凭证不进模型/沙箱 = 本仓 token 真值 0 的同构**。
- **开源**：sandbox runtime 开源，鼓励其他团队采用。

## 2. I 核心命题（记忆工具 = 原则04 持久智能的基础设施）

- **两类能力**：context editing（接近 token 上限时自动清除陈旧工具调用与结果，保留对话流）+ memory tool（通过文件系统在 context window 外存取信息，专用 memory 目录跨对话持久）。
- **memory tool**：Claude 可 create/read/update/delete 文件，**完全 client-side 通过工具调用**；开发者管理存储后端，完全控制数据存哪、如何持久化。agent 能随时间建知识库、跨 session 维护项目状态、引用先前学习而无需全放上下文。
- **context editing**：自动移除陈旧内容提效；Sonnet 4.5 内置 context awareness（全程跟踪可用 token）。
- **性能数据**：memory tool + context editing 比 baseline 提升 39%；单 context editing 提升 29%；100-turn web search 评估中，context editing 让本会因上下文耗尽失败的工作流完成，token 降 84%。
- **用例**：编码（清旧文件读取/测试结果，memory 保调试洞见与架构决策）、研究（memory 存关键发现，context editing 清旧搜索结果）、数据处理（memory 存中间结果，清原始数据）。

## 3. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 07 目标约束+可验证执行 | H 沙箱双隔离、越界通知、proxy 验证分支/目的、凭证隔离 | **结构性命中**：原则07「不可放弃目标约束」在此落成 OS 级边界——不靠模型自觉，靠系统强制（对应本仓六字段不靠 agent 自述） |
| 04 持久智能 | I memory tool 文件系统跨对话持久、client-side 控制、知识库累积 | **强命中**：补本仓「错误经验识别/过时纠正」之外的正向持久基础设施；开发者管后端 ≡ 本仓 sha 回源可审计 |
| 05 资源调度 | context editing 按 token 上限自动清陈旧结果、Sonnet 4.5 跟踪可用 token 动态管理 | 同向：按资源余量动态调度上下文内容，与 defer_loading 同构 |

## 4. 本仓对照与 RD 判定

- H 的「凭证永不进沙箱 + proxy 验证支的」≡ 本仓 token 真值 0、仅内存读取不回显不落账本、终局裁定权在用户——**跨来源独立佐证本仓纪律的正确性**。
- H 的「approval fatigue」提示：逐项批准并非最优，应设结构性边界——本仓六字段边界正是「一次性结构约束」而非每步问人。
- I 的 memory tool「开发者完全控制存储后端」≡ 本仓账本与 artifact 分区（权威态/工作区分离）。
- 新记录缺口（不代码化）：context editing 的「陈旧判定」标准（何谓 stale）与 memory 的 CRUD 审计，本仓探针族无对应维度；若授权借鉴可作候选。
- 范畴外（不代码化）：84%/39%/29% 数字、bubblewrap/seatbelt 产品名、100-turn 评估、Sonnet 4.5。

## 5. 边界声明

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。未改权威态/未自封等级/未推 GitHub。终局裁定权在用户。
