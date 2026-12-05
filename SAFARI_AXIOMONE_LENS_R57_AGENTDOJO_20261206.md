# Safari 轮57 · AxiomOne 架构透镜 × AgentDojo 提示注入动态攻防（原则07 验证者抗颠覆）

> 时间：2026-12-06（夜间 Safari 2h 轮57）。透镜：原则 07（可验证执行 / 抗颠覆）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| ADJ | Debenedetti/Zhang/Balunović/Beurer-Kellner/Fischer/Tramèr《AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for LLM Agents》(arXiv:2406.13352 v3) | 2024-06-19 / 2024-11-24 | 动态可扩展提示注入攻防基准；97 任务/629 安全测试；攻防都非静态 |

> 一手经 arXiv abs 核实。数字 self-reported 仅作背景。

## 1. AgentDojo 核心命题（逐条）

- **威胁**：*"agents are vulnerable to prompt injection attacks where data returned by external tools hijacks the agent to execute malicious tasks"*——外部工具返回的数据劫持 agent 执行恶意任务（**数据即指令的边界混淆**）。
- **框架**：*"not a static test suite, but rather an extensible environment for designing and evaluating new agent tasks, defenses, and adaptive attacks"*——**非静态测试集，是可扩展环境**，因攻防持续演化。
- **规模**：97 真实任务（邮件管理/网银/旅行预订）+ 629 安全测试用例 + 多种攻防范式。
- **发现**：*"a challenge for both attacks and defenses: state-of-the-art LLMs fail at many tasks (even in the absence of attacks), and existing prompt injection attacks break some security properties but not all"*——SOTA 无攻击时也失败很多任务；攻击破坏部分而非全部安全属性。
- **目标**： foster new design principles for agents that solve tasks reliably and robustly。
- **边界**：v3；特定工具场景；攻防快速演化。

## 2. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 07 可验证执行 | 提示注入 = 验证边界被数据污染；动态基准 = 验证须随攻击演化 | 强命中 |

## 3. 本仓对照与 RD 判定

- **"非静态测试集，攻防动态演化"≡ 本仓"攻防共同演化/验证者抗颠覆"（R23 + MASTER§5 第8类 + R55 检测鲁棒性）**：AgentDojo 明确放弃一次性静态测试，采用可扩展动态环境 ≡ 本仓"检查手段不自骗、每轮反向注入、anti-gaming 六层链"——**验证必须随 adaptive adversary 持续更新，不能一劳永逸**。三源（R55/R57/R23）收敛。
- **"数据返回劫持 agent（数据即指令）"≡ 本仓"上下文 hygiene/指令边界"（R24/R37 + §4S502 `safeguard_scope_misread`）**：外部工具数据被当指令执行 ≡ 本仓"上下文投毒、scope 误读、约束须每段复述（Constraint Pinning）"——**不可信数据不得获得指令权限**。
- **"无攻击时 SOTA 也失败很多任务"≡ 本轮 R53 WebArena + R52 AgentBench**：三源共同指向"agent 基础能力不足 + 安全加固"双重挑战——**鲁棒性不能建立在脆弱的能力基座上**。
- **"攻击破坏部分安全属性非全部"≡ 本仓"证据强度分级、不夸大防御"**：部分破坏 ≡ 本仓"不宣称完全防御、六层证据链逐层、存在≠有效性"——**防御有效性须逐属性评估，非二值**。
- **诚实边界（不可外推）**：97/629 是 2024 特定工具场景 self-reported；本仓不做 agent 安全产品、不改权威态（token 真值 0）→ **范畴外，不代码化**。
- **新记录缺口**：「动态攻防基准 + 数据即指令边界」由 R23 + R55 + §4S502 safeguard_scope_misread + R24/R37 覆盖，AgentDojo 属动态基准先例，**非真缺项、不新增探针**。
- 范畴外（不代码化）：97/629 数字、邮件/网银/旅行场景、攻防范式细节。

## 4. 边界声明（固定六字段）

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。

全程：未装/执行外部代码、未改权威态、账本既有证据仅追加、未解锁 GATED、未注册 _LAZY、未改被评 judge、未自封 L3/L5、未开 WMA、未删仓；token 真值全 0 未外泄；遵用户"Safari 期间不推 GitHub"。终局裁定权在用户。
