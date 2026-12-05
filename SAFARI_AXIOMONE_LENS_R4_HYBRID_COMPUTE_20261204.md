# Safari 轮4 · AxiomOne 架构透镜 × 按需加载 / 代码执行 / 混合计算

> 时间：2026-12-04 00:5x（夜间 Safari 4h 轮4）。透镜：AxiomOne 原则 05（混合计算架构，本仓空白）/ 02（分层自治）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| F | Anthropic《Code execution with MCP: Building more efficient agents》 | 2025-11-04 | 工具定义过载、中间结果过载、按需加载、token 效率、隐私 tokenize、状态持久化 |
| G | Anthropic《Introducing advanced tool use on Claude Developer Platform》 | 2025-11-24 | Tool Search Tool / Programmatic Tool Calling / Tool Use Examples |

## 1. F 核心命题（代码执行式 MCP = 混合计算的具体形态）

- **两个浪费模式**：① 工具定义过载上下文（连数千工具时，读请求前就要处理几十万 token）；② 中间工具结果消耗 token（一次 Google Drive→Salesforce：完整 transcript 流过两次，2 小时会议多 50,000 token；更大文档超窗口直接断流程；跨工具拷贝数据易错）。
- **解法**：把 MCP server 当**代码 API**而非直接工具调用。agent 写代码交互，只加载需要的工具、在执行环境里处理数据后再回传模型。把工具生成文件系统树（`servers/<service>/<tool>.ts`），agent 靠探索文件系统发现工具（列目录→读需要的工具文件）。**token 从 150,000 降到 2,000，省 98.7%**。Cloudflare 称 "Code Mode"，核心洞察相同。
- **收益**：progressive disclosure（按需读工具定义 / `search_tools` 带 detail level 参数 name-only / name+desc / full schema）；context-efficient 结果（代码里 filter 10,000 行只回 5 行；聚合/跨源 join/字段抽取不入上下文）；更强控制流（循环/条件/错误用代码，省 model 逐次评估的 time-to-first-token）。
- **隐私保护**：中间结果默认留在执行环境，agent 只见显式 log/return 的；MCP client 自动 tokenize PII（email/phone/name → `[EMAIL_1]` 等），数据从 Sheets 流到 Salesforce 但**从不经过模型**，还能定义确定性安全规则（数据流向白名单）——**对应本仓 token 真值 0、仅内存读取**。
- **状态持久化与 skills**：写中间结果到文件可 resume；把成功代码存为可复用函数 + SKILL.md = 结构化 skill，逐步累积高阶能力、演化 scaffolding。
- **诚实代价**：代码执行引入自身复杂度——需**安全沙箱、资源限制、监控**，这些运维开销与安全考量是直接工具调用所无的；收益须与实现成本权衡。

## 2. G 核心命题（三个特性 = 原则05「动态路由/数据分类/资源调度」的制度化）

- **问题规模**：五 server 配置（GitHub 35 工具~26K token、Slack 11~21K、Sentry 5~3K、Grafana 5~3K、Splunk 2~2K）= 58 工具约 55K token，对话未始已近 100K；Anthropic 见过工具定义吃 134K token。且最常见失败是**选错工具/参数错**，尤当工具名相似（`notification-send-user` vs `notification-send-channel`）。
- **Tool Search Tool**：`defer_loading: true` 标记工具延迟加载——只在需要时搜索、返回引用再展开为完整定义。对比：传统 50+ 工具 upfront ~72K + 其它 = ~77K；Tool Search 只加载搜索工具 ~500 token + 按需 3-5 工具 ~3K = ~8.7K，**保留 95% 上下文、token 降 85%**；准确率 Opus 4 从 49%→74%、Opus 4.5 从 79.5%→88.1%。关键：**不破坏 prompt caching**（延迟工具完全不进初始 prompt）。何时用：工具定义 >10K token 时 ROI 最佳。
- **Programmatic Tool Calling**：在沙箱执行环境里用代码编排工具（写脚本调用多工具、处理输出、控制什么进上下文），并行执行；分析 10MB 日志只让摘要进上下文，而非全文件。
- **Tool Use Examples**：JSON schema 只定义结构有效，无法表达使用模式（何时含可选参数、哪些组合合理、API 约定）——用示例教会正确用法。

## 3. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 05 混合计算（本仓空白） | defer_loading 按需 vs upfront 全载 = 调度决策；代码执行环境 vs 模型推理 = 本地/云协同的具体形态；数据敏感度决定 tokenize 边界（Data Classification）；>10K token 阈值触发 Tool Search（Resource Scheduling 的启发式） | **直接命中且给出工程实例**：AxiomOne 原则05 是抽象命题，F/G 给出「什么该进模型、什么留在执行环境、按什么阈值路由」的可操作答案 |
| 02 分层自治 | 按任务在 code execution 与 inference 间选择；简单高频工具 defer_loading:false 常驻、长尾工具按需 | 同向：自治/加载级别按工具使用频率与任务需求分层 |
| 04 持久智能 | 执行环境写文件 resume、成功代码存 skill 累积 | 同向：能力外部沉淀而非一次性 |
| 07 目标约束 | 数据流向白名单、沙箱、资源限制、PII tokenize | 同向：不可逆/敏感操作需结构性约束 |

## 4. 本仓对照与 RD 判定

- 本仓无「工具按需加载 / 代码执行沙箱 / 数据 classify-tokenize」类机制（前几轮 RD-2 已粗扫）。原则05 确认为本仓真实架构空白。
- 但按用户「夜间 Safari 不推 GitHub」指令，本轮只沉淀不代码化。
- 与本仓已有纪律的呼应：G 的 `defer_loading` 不破坏 prompt caching ≡ 本仓 append-only 前缀稳定（可缓存/可重放）；F 的 tokenize PII 数据流白名单 ≡ 本仓 token 真值 0、不回显不落账本；F 的沙箱资源限制 ≡ 本仓不改权威态、受控枚举。
- 范畴外（不代码化）：98.7%/85%/49→74% 等实测数字、50K/134K/10K token 阈值、具体 server 工具数、Cloudflare Code Mode 产品名、TypeScript/Python 代码模板。

## 5. 边界声明

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。未改权威态/未自封等级/未推 GitHub。终局裁定权在用户。
