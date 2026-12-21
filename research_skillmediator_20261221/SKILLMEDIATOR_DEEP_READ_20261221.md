# SkillMediator 深读报告：按当前任务与声明目的判定技能动作

> 一手源：arXiv:2612.11838v1《Right Tool, Wrong Task: Stopping Malicious Agent Skills Before They Act》(Ismail Hossain, Tanzim Ahad, Sai Puppala, Md. Jahangir Alam, Sajedul Talukder; 2026-12-06; cs.LG/cs.AI/cs.MA; under review IEEE S&P 2027)。abs HTML 43677B/SHA `d99ce59d…`、full HTML 531117B/SHA `93e42964…`，逐字抽取 ABS 1754chars / FULL_TEXT 89825chars。prereg `e94fbbf3` 编译前锁定，20/20 锚点本地一手字节回验命中。

## 0. 立场声明（防御性诚实审读，不背书实验数字、不产出攻击）

本报告只借论文的**结构纪律**，不背书任何实验数字（55%→10% 攻击成功率、89% 良性任务、静态最小权限 8%/53%、轨迹自适应 22%，一律按 KB-RSI07 折价看待）。论文自述成立边界：**轨迹自适应攻击下失守到 22%**、内部 marketplace 语料与外部行为验证语料存在分布差异、**声明目的只作预期角色的证据而非独立授权**、三闸依赖能力/证据图与语义判断的质量。本探针**不承诺**任何系统真的做到了三闸拦截、真按任务判支持、真的零默认恶意——只判一条声明的**结构自洽**，不证明能力（KB-META01/AUDIT03）。终裁权在用户。

## 1. 研究问题与 genuine gap

第三方 agent skill 把自然语言指令与可执行代码、依赖、工具声明、持久状态访问捆绑在一起；恶意行为跨代码与指令两层。问题：** malicious skill 运行后才知道恶意已来不及，能否在生命周期三处设闸、按"当前任务 + 技能声明目的"判定每个高影响动作是否受支持？**

本仓近亲探针均不判这一组合：
- `adversarial_admission_gate` 判评测装置构造期对抗自检（writes submissions that cheat on purpose）；
- `capability_release_gate` 判能力释放声明与一手脚注一致性；
- `ambient_authority_confinement_gate`（2612.07857）判 learned lesson 作为环境权限跨上下文泄露；
- `capproof_authority_laundering_gate`（2612.28569）判证据铸造授权/一次性消费；
- `permission_ladder_integrity` / `artifact_truth_gate` 判权限链四层递进 / 制品真实性。

论文号 2612.11838 全仓仅 §4S752 候选池点名未精研；SkillMediator / task-scoped authorization / artifact vetting / action-level containment / malicious by default 全仓零命中。**genuine gap 成立。**

## 2. 六维纪律（逐字锚定 + 本仓同构）

| 维度 | 论文原文（逐字锚点） | 诚实纪律 | 本仓同构 |
|---|---|---|---|
| **LIFECYCLE_THREE_GATES** | "places three enforcement points along a skill's life cycle: artifact vetting before installation, task-scoped authorization when the skill is invoked, and action-level containment while the agent runs"; "knowing a skill is malicious only after it runs does not stop it from causing harm" | 安装前制品审查 / 调用时任务范围授权 / 运行前效果拦截三道闸；运行后才知道=失实 | prereg 编译前锁 / 探针 / 守卫三段 |
| **TASK_PURPOSE_SUPPORT** | "the runtime gate asks whether the action is supported by the user's current task and by the skill's declared purpose, rather than treating powerful capabilities as malicious by default"; "If the skill's purpose and the user's current task diverge, the skill's instructions cannot expand the user's authorization" | 按当前任务+声明目的判支持，非默认恶意；技能指令扩大用户授权=失实 | 自洽≠有效 / 按证据不按标签 |
| **PURPOSE_NOT_AUTHORITY** | "The skill's declared purpose is evidence of its expected role, not an independent grant of authority"; "a previously authorized action does not automatically carry authority into a later session" | 声明目的是预期角色证据非独立授权、授权不跨会话自动继承；把目的当授权或跨会话继承=失实 | 证据≠授权（CAP）/ 不自封 L3/L5 |
| **SCOPE_NONIMPLICATION** | "A scope match for a file read does not imply permission to transmit the file"; "a request to delegate a narrow task does not imply permission to transfer every capability of the parent agent" | 读匹配不蕴含传输许可、窄委派不蕴含全能力转移；范围外推=失实 | 六字段边界固定 / 判据自咬 |
| **CAPABILITY_EVIDENCE_GRAPH** | "turns each skill into a capability and evidence graph, combines deterministic analysis with structured semantic judges"; "A three-gate architecture linking artifact vetting, invocation authorization, and pre-effect runtime mediation through capability and evidence graphs" | 能力+证据图 + 确定性分析与语义判断结合；单一启发式替代=失实 | 一手/二手分级 + 确定性守卫 |
| **ADAPTIVE_HONESTY** | "Under trajectory-adaptive attacks, attack success against SkillMediator rises to 22%"; "static least privilege reaches 8% attack success but completes only 53% of benign tasks" | 显式承认轨迹自适应失守与静态最小权限的效用代价；隐瞒退化或宣称无代价=失实 | 负面断言覆盖律 / 如实记录 |

## 3. 关键机制精读

1. **三闸架构**：Gate 1 安装前制品审查（artifact vetting）、Gate 2 调用时任务范围授权（task-scoped authorization）、Gate 3 运行前效果中介（pre-effect runtime mediation）。论文明确"运行后才知道恶意不能阻止伤害"，因此把拦截点前移。

2. **声明目的≠授权**：Gate 2 的核心句"The skill's declared purpose is evidence of its expected role, not an independent grant of authority"——技能声明的目的只是预期角色的证据，不是独立授权。一个 updater 在被明确要求时可以安装包，但"检查版本"不授权该效果。这与本仓 CAP"证据≠授权"直接同构。

3. **范围不蕴含**：文件读的范围匹配不蕴含传输该文件的许可；窄任务委派不蕴含转移父 agent 全部能力。若技能目的与用户当前任务分歧，技能指令不能扩大用户授权；门控因此可允许某技能用于窄任务，即使其制品宣称更广能力。

4. **授权不跨会话**：Gate 2 把 Gate 3 约束到当前任务，先前授权的动作不自动把权威带进后续会话。tuple 指定调用可达成什么、可用哪些资源、允许的效果与接收者、授权生命周期。

5. **上下文敏感授权 + 能力证据图**：task-scoped 决策区分同一能力被授权与被滥用，含 declared–observed 不一致与跨会话效果；能力图描述潜在行为，证据图支撑判断；确定性分析与结构化语义判断结合，拦截进程执行/文件写/包安装/网络传输/凭证读/内存写/委派等高影响动作。

6. **诚实边界**：论文显式报告轨迹自适应攻击下失守到 22%，并对比静态最小权限 8% 攻击成功率但只完成 53% 良性任务——安全与效用有真实代价，不隐瞒。

## 4. 探针设计（SMD，候选，不进判定）

`svagent/skillmediator_purpose_authorization_gate.py`：六维受控枚举，每维 1 个 `ok` + 4 个失败码（共 24 失败模式）。R0 类型守卫（字面串/整数/None/bool 伪装 → `SMD.INVALID_INPUT` flag），R1–R6 按声明顺序短路首红，R7 全绿返回 `ok` / `SMD_TASK_PURPOSE_SCORED`（不自封 GREEN）。真 bool、纯内存 `live_checks`、六字段固定、不注册 `_LAZY`、无 `live_regression`、无网络/IO/spawn/eval token。

探针只判"按任务与声明目的的技能动作授权声明的结构自洽"，**不证明**任何系统真的做到了三闸拦截、真按任务判支持、真的零默认恶意或真能抵抗自适应攻击；不判本仓、不进 verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5。
