# Safari/借鉴：编码 Agent 时代的评审流水线（7 份材料）

日期：2026-12-10
触发：用户"请阅读借鉴"（Claude 官方博客 ×2、产品页 ×3、文档 ×2 + Harvard/Jellyfish 企业研究 PDF）
纪律：§9c 借鉴项必须机制代码化 + §9d 知识自循环
证据：`audit_code_review_pipeline_20261210/`（sources.json + prereg.json + result.json）

## 0. 取证与去重

- **一手逐字锚点**：7 份材料全部 WebFetch/curl 抓取，逐字引用落 `sources.json`。PDF（Harvard Job Market Paper《Artificial Intelligence in the Firm: Bottlenecks in Software Production》）断点续传至完整 2,959,420 字节，SHA256 `56cdeb6df4f0da87`。
- **prereg 先锁**：机制编译前锁死 SHA、claim 清单、判定规则、诚实边界（§9c 最小交付①）。
- **严格去重**：`knowledge_cycle --recall` 精确机制名（Approvals/observe mode/outer loop/merge queue/risk tier/branch protection）全部 n=0；相邻探针 `agent_report_diff_guard`/`clause_review_board`/`block_stop_review_gate` 只判报告 diff、条款评审、停审，非同构。真缺项。

## 1. 七份材料的核心洞察

| 来源 | 核心事实（一手） |
|---|---|
| **S1** Our PRs doubled every 45 days | PR 约每 45 天翻倍、23 周合并变更增 12 倍；"加一个 AI reviewer 不够——人仍须审每件，人仍是瓶颈"；按风险分级审批；嵌套策略；intent/shape 变才重审；外层闭环；回滚率降 2/3、合并量增 7 倍 |
| **S2** Jellyfish/Harvard JMP | 445M 工作事件、655 企业、720,542 工人；AI 提代码产出但评审成瓶颈：提交→合并 **+56.1%**、backlog 等待 +59.9%、review productivity **−7.0%**、comments +38.6%；**79.1% 企业已用 AI review 仍人在环** |
| **S3** How Claude Code does code review | 七层评审（提交前自检→AI review→安全 review→自动检查→按风险人审→merge queue→快速回滚）；"变更定档，不是作者定档"；"agent approval 永不算人的"；"审批绑具体 commit，新 commit 需重审"；findings 经多 agent 验证+投票；"每个 finding 必须被回答" |
| **S4** Claude Ship/Approvals | 三 agent 分工（Code Review/PR Steward/Approvals）；策略写进仓库文件；自定义 classifiers 超越路径判断；**observe mode**：先只发布判断不批准，与人工一致再 enforce |
| **S5** Code Review 产品页 | findings 分级 Important/Nit/Pre-existing；发布前验证；Quick/Standard/Deep 三档；REVIEW.md 调优；只读不改仓 |
| **S6** Claude Security 文档 | **补丁三条件担保**：修该 finding / 不引新漏洞 / 不改其他行为，不能担保则写说明不产补丁；补丁在 scratch copy 生成、独立 agent 审查、用户手动 apply；`--no-sandbox`/connectors/不可信 PR 弱化信任边界 |
| **S7** PR Steward 文档 | **不 approve 不 merge**，靠 branch protection 保证审批；自动处理 failing check/merge conflict/review feedback，但设计上不越审批权 |

## 2. 为什么这批值得机制代码化

这批材料与本仓治理结构**高度同构**，不是泛泛借鉴：

- S1 的"不信任任何单一部件、每部分有 guard、用历史数据调 eval + 外层闭环" ≡ 本仓 §9e KNA + §9f 凝炼 + §9g 元反馈闭环 + 判据自洽一手源；
- S3 的"审批绑 commit、intent/shape 变则重审" ≡ 本仓冻结面字节锁 + append-only 账本 + 推后独立回源；
- S6 的"补丁三条件担保，不能担保写说明不产补丁" ≡ 本仓"改工具不放水、如不能担保如实记录"；
- S7 的"steward 不 approve/不 merge" ≡ 本仓"不自封等级、终裁权归用户"；
- S4 的"observe mode 先判断不执行" ≡ 本仓"--sync/--auto 默认只读预览，--apply 才写盘"。

同构不等于照搬——本仓红线（内核不联网、三值、六字段）不动，只把机制编译为**候选探针**验证理解。

## 3. 机制代码化交付（§9c 最小交付②③）

`svagent/code_review_pipeline_gate.py`（CRP），七个可证伪维度：

1. **G1 风险分级**：受控枚举 low/medium/high；敏感路径（billing/user_data/security/credentials/login）强制 high；
2. **G2 审批绑定**：审批绑 commit sha、intent/shape 变则重审；高风险/敏感需 ≥2 人审、中风险 ≥1、低风险信号全绿可自动过；
3. **G3 finding 处置**：受控枚举 open/answered/dismissed，open 阻塞 merge；
4. **G4 补丁担保**：三条件全真才产 patch，否则 note（诚实降级）；
5. **G5 角色边界**：steward 不 approve/不 merge、agent approval 不算人、谁发起谁负责；
6. **G6 observe mode**：默认只发布不执行，enforce 需显式；
7. **G7 外层闭环**：每部分有 guard、不信任单一信号。

固定六字段边界、受控枚举 + 真 bool + 真 sha 串、字面串/整数伪装一律 `CRP.INVALID_INPUT`。

**可证伪验证**：selfcheck `CRP_SELFCHECK_GREEN`（clean + 11 反例全红）、live `CRP_LIVE_GREEN`（clean + 9 反例全红）；守卫测试 27 项含 8 类注入反例必红。

## 4. 自我纠错（如实记账）

守卫 `test_source_readonly_no_network` 初版用子串 `requests` 判网络，被探针 docstring 里逐字锚点 "merge pull requests" 误命中。按"判据自咬、锚点 miss 改工具不放水"——**改测试判据**为 AST import 集合检查（不放水、不改探针逐字锚点），复跑绿。这是子串口径的假阳性，不是真越界。

## 5. 诚实边界

- **候选 ≠ 生产**：按 §9c，机制代码化 ≠ 落盘采用为生产机制；CRP 是候选探针明示，**不编译进门禁、不改判据、不翻三值/六字段、不进 verdict**。是否采用另走立项 + prereg + 用户授权。
- **自洽 ≠ 有效**：按 KB-R07，代码化只证明"理解了并能复现机制"，不承诺在真实任务上有效。
- **纯只读**：不联网、不写外部、不注册 `_LAZY`、不碰冻结面、不自封等级；终裁权在用户。
- **未经证实的借鉴不夸大**：Jellyfish 是 observational 研究（企业采用时间差识别）， correlation/因果边界按论文自述；本仓不据此声称"AI review 必然有效"，只取"评审成瓶颈"这一被数据支持的结论作为动机。

## 6. 守恒

冻结面 5 项、判定三值、六字段、内核不联网、`_LAZY=279`、loading=22 全零漂移；守卫 27 项全绿。
