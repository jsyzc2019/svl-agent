# Safari 轮1 · AxiomOne 架构透镜 × Anthropic 有效 Agent / ACI

> 时间：2026-12-04 00:28→00:3x（夜间 Safari 4h 轮1）。透镜：AxiomOne 八原则 01/02/07。
> 纪律：一手取证，仅知识沉淀；本轮不新增探针、不改权威态、不推 GitHub（遵用户指令）。

## 0. 一手来源

| # | 来源 | 日期 | 取证方式 |
|---|---|---|---|
| S1 | Anthropic《Building effective agents》 | 2024-12-19（页面标注 tooling 已变，指向 2026 managed agents） | 官方页面全文 |
| S2 | Anthropic《Writing effective tools for agents — with agents》 | 2025-09-11 | 官方页面全文 |

## 1. S1 核心命题（逐条）

- **架构分野**：workflows = LLM 与工具按预定义代码路径编排；agents = LLM 动态主导自己的流程与工具使用。统称 agentic systems，但架构上根本不同。
- **最成功实现**：不是复杂框架或专用库，而是 **simple, composable patterns**。
- **何时用**：先找最简单方案，仅在必要时加复杂度；可能根本不建 agentic system。agentic 用延迟/成本换任务表现。workflows 给可预测性与一致性；agents 在需要规模化灵活性与模型驱动决策时更优。很多场景「单 LLM 调用 + 检索 + in-context 示例」就够。
- **框架警告**：框架简化底层但增加抽象层、遮蔽 prompt/response、更难 debug，且诱使在简单够用时加复杂度。建议从直接用 LLM API 开始；用框架须理解底层代码。**「错误假设底层发生什么」是常见客户错误来源。**
- **五 workflow 模式**：
  1. Prompt chaining：任务分解步骤序列，每步处理上一步输出；中间可加 programmatic gate 检查是否 on track。适合能干净分解为固定子任务、以延迟换精度。
  2. Routing：分类输入导向专门后续任务；分离关注点。例：简单问题路由到小模型（Haiku），难/罕见问题路由到强模型（Sonnet）——**直接对应 AxiomOne 原则05 动态路由**。
  3. Parallelization：分解并行提速，或多视角/多尝试提高置信。多考量任务让每个考量由独立 LLM 调用处理。
  4. Orchestrator-workers：中央 LLM 分解、委派、综合结果。
  5. Evaluator-optimizer：一个 LLM 生成、另一个给反馈，循环迭代。适合有明确评价标准、迭代改进有可测价值——**对应 proposer-reviewer / 外部验证**。
- **Agents 循环**：从用户命令/交互讨论起步；任务清晰后独立规划运行，可回头找人要信息/判断。执行中每步从环境获取 **ground truth**（工具结果、代码执行）评估进展；在 checkpoint 或遇阻时暂停要人反馈；常有 stopping conditions（如最大迭代数）维持控制。 autonomie 代价：成本高、错误复合；建议沙箱充分测试 + guardrails。
- **三条核心原则**（原文）：Maintain **simplicity**；Prioritize **transparency**（显式展示规划步骤）；Carefully craft **ACI**（工具文档与测试）。

## 2. S2 核心命题（逐条，ACI 精华）

- **工具新契约**：传统函数是确定性系统间契约；工具是**确定性系统与非确定性 Agent 之间**的契约。必须为 agent 设计，而非照搬给开发者的 API。
- **评估驱动闭环**：先快速原型 → 生成大量 grounded 真实任务（需多工具调用、几十次；避免过简 sandbox）→ 每个 prompt 配可验证 outcome（verifier 从精确字符串比对到 LLM judge，避免过严拒正确）→ 跑 eval（while-loop 交替 LLM/工具调用）→ 收集 accuracy + runtime + 调用数 + token + 工具错误 → 分析（含 agent 省略的内容、raw transcripts、prompt-engineering 错误反馈）→ held-out 测试集防过拟合。**这整套就是 AxiomOne 原则03 的「验证—偏差检测—纠错」在工程层的实例化。**
- **工具选择**：更多工具不总更好；别只包一层现有 API。LLM context 有限而内存廉价——搜索联系人应 `search_contacts` 而非 `list_contacts` 全量返回逐个 token 读。合并多步操作：用 `schedule_event` 取代 list_users+list_events+create_event；用 `search_logs` 取代 read_logs；用 `get_customer_context` 取代三个分散查询。每个工具清晰独立目的；太多/重叠工具会干扰。
- **命名空间**：按服务（`asana_search`/`jira_search`）与资源（`asana_projects_search`/`asana_users_search`）分组；前缀 vs 后缀命名对 eval 有非平凡影响，按自己的 eval 选。
- **返回高信号上下文**：优先上下文相关性而非灵活性；避开低层标识符（uuid/256px_image_url/mime_type），用 name/image_url/file_type；把任意字母数字 UUID 解析为语义可解释语言或 0-index ID 能显著提升精度、降幻觉。用 `response_format` enum（detailed/concise）让 agent 控制详略——concise 约 1/3 token。响应结构 XML/JSON/Markdown 无通用最优，按任务 eval 选。
- **token 效率**：分页/范围/过滤/截断 + 合理默认；Claude Code 默认工具响应上限 25,000 token。截断要给 helpful 指令引导小步定向搜索；错误响应要 prompt-engineer 成具体可操作的改进建议而非不透明错误码/traceback。
- **工具描述 prompt 工程**：像给新员工描述一样；显式化隐含上下文（专用查询格式、术语、资源关系）；严格数据模型强制输入输出；参数名无歧义（`user_id` 而非 `user`）。Claude Sonnet 3.5 精修工具描述后在 SWE-bench Verified 达 SOTA。MCP tool annotations 披露哪些工具需 open-world 访问或破坏性变更。
- **Poka-yoke 防呆**（对应掘金二手文第3条，但这里是 Anthropic 一手）：SWE-bench 中模型用相对路径出错，改为**强制绝对路径**后完美使用。「把参数改成更难犯错」。
- **结论**：有效工具 = 有意清晰定义 + 审慎使用 agent context + 可在多样 workflow 中组合 + 让 agent 直觉解决真实任务。

## 3. AxiomOne 透镜对照

| 原则 | Anthropic 材料对应 | 判断 |
|---|---|---|
| 01 探索性智能 | agent 用于开放式、不可预测步数、无法硬编码路径的问题；需对决策有信任 | 同向：探索性 = agent 相对 workflow 的核心增量 |
| 02 分层自治 | workflow（可预测）vs agent（灵活）二分；checkpoint 暂停要人反馈；stopping conditions | 同向且更细：S1 给出「自治级别按任务确定性连续取值」的工程刻度，补强原则02 的「动态调自治级别」 |
| 03 可靠闭环 | 每步 ground truth、evaluator-optimizer、评估驱动迭代、held-out 防过拟合、错误复合警告 | **强同向**：S2 的评估闭环是原则03 六环（Goal→Plan→Exec→Verify→Detect→Correct）在工具工程层的完整实例 |
| 07 目标约束+可验证执行 | 每 prompt 配可验证 outcome；verifier；人工 review 关键；stopping conditions；guardrails | 强同向：提供「外部验收标准」的具体实现（verifier + held-out） |
| 05 混合计算（本仓空白） | Routing 明确把简单问题给小模型、难题给强模型 | **直接命中原则05「动态路由」**：Anthropic 一手支持按难度分层模型，佐证该架构维度真实且主流 |

## 4. 本仓对照与 RD 判定

- 本仓已有 `verdict_unchanged / consumed / is_gate_verdict / ambient_still_zero / enters_verdict / never_self_declare_L5` 六字段边界、SRI/ISC/PXE/NRG/RGI 等探针族，覆盖「外部验证不依赖模型更聪明」。
- 本轮 S1/S2 的核心增量是 **ACI（工具契约层）** 与 **评估驱动的工具迭代闭环**。RD-2 粗扫：本仓 svagent/ 下是否已有 ACI/工具防呆判据需下一轮 grep 确认；即便缺，按用户「夜间 Safari 不推 GitHub」指令本轮只沉淀不代码化。
- 范畴外（不代码化）：具体模型名（Haiku/Sonnet）、25,000 token 上限、SWE-bench 数字、MCP 命令、name 空间英文词。

## 5. 边界声明

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。未改权威态/未自封等级/未推 GitHub。终局裁定权在用户。
