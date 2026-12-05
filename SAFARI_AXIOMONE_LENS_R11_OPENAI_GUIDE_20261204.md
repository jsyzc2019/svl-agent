# Safari 轮11 · AxiomOne 架构透镜 × OpenAI 官方 Agent 构建指南（跨厂商对照）

> 时间：2026-12-04 01:1x（夜间 Safari 4h 轮11）。透镜：AxiomOne 八原则跨厂商对照（尤其 02/07）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 取证 | 要点 |
|---|---|---|---|
| T | OpenAI《A practical guide to building agents》（34 页官方 PDF） | cdn.openai.com 官方 PDF 下载 + pdftotext（sha16=4b975a125f388444） | agent 定义、三组件、编排、护栏、人工介入 |

注：初检 openai.com 网页 URL 已 404（返回无关诗歌内容，疑似站点变更），改用官方 PDF 直链取证。

## 1. T 核心命题（逐条，官方原文要点）

- **agent 定义**：能独立代表用户完成任务的系统。LLM 作为「大脑」管理工作流、做决策、判断流程何时完成；有「工具箱」获取信息（查库/读文档/上网）与执行动作（发邮件/改记录/调软件），动态选择工具。简单聊天机器人、单轮 LLM、情感分类器等「集成 LLM 但不控制工作流执行」的不算 agent。
- **何时该用（三条标准）**：① **Complex decision-making**（细微判断/例外/上下文敏感决策，如客服退款审批）；② **Difficult-to-maintain rules**（规则集繁杂、更新昂贵易错，如供应商安全审查）；③ **Heavy reliance on unstructured data**（解释自然语言、从文档抽取意义、对话交互，如家庭保险理赔）。**构建前先验证用例确实满足，否则确定性方案即可**。（与 Anthropic「先最简单方案」一致。）
- **三大核心组件**：Model（推理决策的 LLM，**复杂任务用大模型、简单任务用小模型**——AxiomOne 原则05 动态路由的又一厂商背书）、Tools（数据查询/动作执行/调用其他 agent）、Instructions（清晰结构化指令，覆盖边界情况、减少歧义）。
- **编排模式**：单 agent（工具少、逻辑简单，维护方便）→ 多 agent。多 agent 两种：① **Manager（agents as tools）**——中心 manager 通过 tool call 协调专门 agent，适合「只有一个 agent 控制工作流且能访问用户」；② **Decentralized（agents handing off）**——peer agent 按专长相互 handoff 执行。建模成图：manager 模式边=tool call，去中心模式边=handoff。**无论哪种：保持组件灵活、可组合、由清晰结构化 prompt 驱动**。（对应 AxiomOne 原则08 跨模型协同。）
- **护栏（Guardrails）= 分层防御**：单一护栏不足，多个专门护栏叠加才鲁棒（LLM-based + 规则 regex + moderation API 组合审查输入）。护栏须配合认证授权、严格访问控制、标准软件安全措施。**护栏类型**（官方列出）：Relevance classifier（确保不跑题，flag 无关查询）、Safety classifier（检测 jailbreak/prompt injection）、PII filter、rules-based protections（字符限制/blacklist/regex）、moderation API。**护栏可做成函数或 agent**，执行 jailbreak 预防、相关性验证、关键词过滤、黑名单、安全分类；tripwire 触发时抛异常。
- **人工介入（Plan for human intervention）**：部署早期尤其重要（识别失败、发现边界、建立评估循环）。两种主要触发：① **Exceeding failure thresholds**（设重试/动作上限，超过即升级人工）；② **High-risk actions**（敏感、不可逆、高风险动作——取消订单、授权大额退款、付款——触发人工监督直到对可靠性有信心）。
- **结论**：从单 agent 起步、仅在必要时演进到多 agent；护栏是关键组件。（与 Anthropic 同构。）

## 2. AxiomOne 八原则跨厂商对照（Anthropic + OpenAI 一致性分析）

| 原则 | OpenAI 指南 | Anthropic 材料 | 一致性 |
|---|---|---|---|
| 01 探索性 | agent 用于复杂判断/非结构化（确定性方案不够时） | agent 用于开放式、无法硬编码路径 | 一致 |
| 02 分层自治 | 简单任务用小模型、复杂用大模型；单→多 agent 渐进 | workflow/agent 二分、按复杂度缩放投入 | 一致 |
| 03 可靠闭环 | 护栏 tripwire + 失败阈值升级人工 + 评估循环 | ground truth 每步、resume/checkpoint | 一致 |
| 04 持久智能 | 本指南较少涉及（偏工程入门） | memory tool / compaction / 外部记忆 | Anthropic 更详 |
| 05 混合计算 | 明确「复杂任务大模型、简单任务小模型」 | Routing 简单→Haiku 难→Sonnet、defer_loading | **两家一致明确背书** |
| 06 价值导向 | 护栏确保品牌对齐/相关性（价值约束） | 评产物非路径、outcome 终态 | 部分一致 |
| 07 目标约束+可验证 | 护栏分层防御 + 高风险动作人工介入 + 失败阈值 | 沙箱双隔离、不可逆动作人批准、抗篡改 eval | **一致且互补** |
| 08 复杂问题协同 | Manager / Decentralized handoff 多 agent 编排 | orchestrator-worker、90.2% 提升 | 一致 |

**跨厂商结论**：AxiomOne 八原则中至少 01/02/03/05/07/08 六项被 OpenAI 与 Anthropic 两家官方材料**独立共同背书**——说明这些不是某家偏见，而是行业收敛的系统架构共识；其中原则05（按难度分流模型）两家都有明确表述，进一步坐实本仓该维度空白的真实性。

## 3. 本仓对照与 RD 判定

- OpenAI「高风险动作触发人工监督直到有信心」≡ 本仓 GATED/LAZY 门控 + 终局裁定权在用户 + 权威态零触碰。
- OpenAI「护栏分层防御、单一不足」≡ 本仓六字段 + 多探针族 + 多 seed 验证构成的分层防线。
- OpenAI「失败阈值升级人工」≡ 本仓 API 截断/限流假阴性当场自纠、超阈值不轻信结论。
- OpenAI「复杂任务大模型/简单小模型」= 原则05 本仓空白的又一权威背书（R4 已记）。
- 新记录缺口（不代码化）：OpenAI 的「Decentralized handoff 与 Manager 两种编排模式的图建模（边=tool call vs handoff）」本仓多探针协作未显式区分；若授权借鉴可作候选。
- 范畴外（不代码化）：gpt-4o-mini、34 页具体页码、Agents SDK 代码示例、moderation API 产品名。

## 4. 边界声明

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。未改权威态/未自封等级/未推 GitHub。终局裁定权在用户。
