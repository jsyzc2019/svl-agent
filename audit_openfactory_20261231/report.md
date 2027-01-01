# OpenFactory 精研消融报告（github:AgentlyLabs/OpenFactory）

- 日期：2026-12-31；prereg 分析前锁 `prereg.json`（SHA256 `ace595ea…b112ed93`）
- 取证方式：仅 GitHub API/raw 只读 GET（未 clone 大仓、未 npm install、未跑对方代码）；一手源 10 件落 `sources/`，SHA256 见附录 A
- 对象：AgentlyLabs/OpenFactory，main @ 2026-12-31（仓库创建 2026-12-24，7 天 1448 星，JavaScript，0 依赖，MIT）。自称「AI 工厂开放标准」：一个终端接入 Claude Code/Codex/Grok 等，一个 AI 构建、另一个评审、人做决策
- 判定：**CODE_INTEGRATED_CANDIDATE**（1 个候选探针落地 + 独立收敛证据 3 处）；advisor-only，不进判定链，冻结面/三值未触碰

---

## 1. 它是什么：三层结构

1. **标准层（STANDARD.md / SPEC.md）**：九行判据、四站（Find/Build/Check/Ship）。行只说「必须为真」，不说「怎么做」；RFC 2119 措辞；SPEC 是 checker 的精确契约。
2. **检查器层（openfactory CLI）**：`npx` 即跑，只读审计，逐行给出证据文件，`--json` 出机器可读报告（schema 化）。
3. **编排层（factory/ 文件夹）**：角色（lead/builder/reviewer/security-reviewer）+ 工作流（可朗读的 markdown 页，`By:`/`Next:`/`Asks:` 每事实一行，程序可解析）+ 团队自定义行（expects）。

**核心设计判断**：把「AI 工厂治理」做成**纯文件 + 确定性 checker**，不做成平台、不联网、不依赖特定 agent——与本仓「治理层 = 文件 + 守卫测试」同构。

## 2. 九行标准拆解（Find→Build→Check→Ship）

| 站 | 行 | 判据要点 | 一手样例（rows.md） |
|---|---|---|---|
| Find | upkeep | 定时 CI 任务唤醒 agent 找活（flaky 测试/死代码/过期文档） | 「No scheduled job in the repo starts an agent」 |
| Find | tools | agent 能看到团队看到的错误/数据/讨论；文件里不许有可识别的明文 key | `${ERRORS_TOKEN}` 占位符形式 |
| Build | principles | 产品/设计/安全三原则必须在仓内（agent 猜不出这些） | 「空标题不算，标题下有一行说明才行」 |
| Build | **instructions** | **AGENTS.md 点名的命令/导入/设置必须真实** | 「Says to run npm run lint, but no package.json script is called lint」 |
| Build | safety | 安全动作免点击、危险动作必停；**上次 commit 还在、这次没了的护栏配置也算 fail** | 「permissions.defaultMode auto has no effect in a project file」 |
| Build | fresh-copy | git+remote+lockfile+CI 跑测试（笔记本合盖也能干活） | — |
| Check | self-check | agent 能端到端测自己的活；**审计止步于此，setup 用「把程序弄坏一个副本看检查是否变红」补足** | 「A check an agent may switch off proves nothing」 |
| Check | second-review | 第二个 agent 评审每个改动，**工作流里不许有绕过路径** | 「The one that wrote it is the worst judge」 |
| Ship | merge | agent 跟进改动到终点；谁有权 merge 写在文件里 | 「The owner decides every merge」 |

**答案（answers）机制**：仓外才可判定的行（如「排程在某人账号里」）由团队在 `.openfactory.json` 答辩，带 `on` 日期、**180 天过期**、**不许改 problem 行**（「A broken thing stays broken: an answer can't hide it」）、报告里与 checker 自查结果分开计数（`onWord`）。

## 3. BIA 四环节逐维比对（AC2）

| # | OpenFactory 维度 | 本仓既有覆盖 | 判定 | 处置 |
|---|---|---|---|---|
| 1 | instructions 行：路标文档点名路径/命令真实性检查 | `instruction_placement_honesty_gate`（管载体选择）、`call_site_integrity`（管代码调用点）、anchor 族（管外部引用字节锁）——**无人管仓内文档引用存在性** | **structural_gap** | ✅ 候选探针 OFI 落地（§4） |
| 2 | 五级 finding（problem/missing/ask/warn/info）+ 确定性 verdict 伪代码 | 本仓探针多为二值/枚举 flag，无统一五级证据分级 | partial_covered（GAP_INCONCLUSIVE/GAP/OK 有类似语义，未分级未统一） | 融优：OFI 采用 PROBLEM/WARN 两级 + 「查找了什么」字段 |
| 3 | 「false alarm is a defect of the checker」+「message MUST say what it looked for」 | §1.6 负面断言覆盖律逐字同义 | **fully_covered（语义）** | 不重造；作为**独立收敛证据**记入报告（两个独立体系长出同一条纪律） |
| 4 | answers 答辩 + 180 天 TTL + 不许掩盖 problem | historical sidecar attest（§4S893 补录 43 条）**无 TTL**；onWord 式分开计数无 | partial_covered | 报告记录为治理建议（attested 行加过期复核），本轮不改台账语义 |
| 5 | setup「把程序弄坏一个副本证明检查有效」 | shift_left 红→绿见证逐字同机制 | **fully_covered** | 不重造；独立收敛证据 #2 |
| 6 | 消融测量（24 sessions 两臂 with/without setup）+ 诚实零结果发表 | 消融纪律（audit_skill_ablation26、§7 判据） | **fully_covered（方法）** | 数据转述（§5），不重跑 |
| 7 | safety 行「护栏配置被删也算 fail」（护栏回归检测） | 冻结面字节锁保护权威文件；但**普通守卫配置被删无自动检测** | partial_covered | 记录为候选方向（本轮不建，避免一次塞多机制） |
| 8 | second-review 无绕过路径检查 | CRP 评审流水线 + §9 流程 review 不算检查 | partial_covered | 不重造 |

**BIA 结论**：8 维中 2 个 fully_covered（独立收敛证据）、4 个 partial（3 个只记录不建）、**1 个 structural_gap 落地为探针**、1 个 partial 带出治理建议（attest TTL）。符合「融优聚优不重造」。

## 4. 候选探针：OFI（svagent/openfactory_instructions_gate.py）

- **机制**：扫描本仓面向 Agent 的路标文档（默认 AGENTS.md + REPOSITORY_MAP.md），提取反引号内命中仓内前缀白名单的路径/命令引用（142 个），逐一验证存在性；死引用 → PROBLEM（带文件+行号+「查找了什么」）；缺席文档本身 → PROBLEM。
- **验收**：①selfcheck 可证伪 6 项 GREEN（真死引用必抓/全真引用零误报/缺席文档上报/六字段/纯函数无写）；②守卫测试 7/7 passed；③红→绿见证 `witness_run_ofi.json` **WITNESS_PROVEN**（一次过，阉割存在性验证→红臂断言失败 exit 1）；④**真实台账演练：AGENTS.md 15 + REPOSITORY_MAP.md 127 个引用全部真实，零死引用**（路标健康度一手证据，status.py 权威态之外的又一路标守卫）。
- **诚实边界**：白名单外引用不查不报（false alarm = checker 缺陷）；只验证存在性，不验证内容正确性（与其 SPEC §9 自承「passes on form where form is all a file can show」同一边界，如实声明）。
- 调试自咬：selfcheck 首跑 RED 抓到 _CMD_RE 终止符排除反引号+不容忍尾部参数的缺陷（红→绿自证），修复后 GREEN，判据未改。

## 5. 消融数据转述（AC1，一手 measurements.md，未复现）

他们发布了**自己工具的两臂消融**，含零结果，纪律与本仓同构：

| 设置 | Claude Code with setup | without | Codex with | without |
|---|---|---|---|---|
| 运行了应用（自检） | 6/6 | 4/6 | 5/6 | **0/6** |
| 第二 agent 评审了改动 | 6/6 | 0/6 | **0/6** | 0/6 |
| 为新功能补了测试 | 4/4 | 4/4 | **0/4** | 0/4 |
| 交付符合要求 | 6/6 | 6/6 | **4/6** | 5/6 |
| 六会话总耗时 | 571s | 150s | 261s | 253s |

- **「4 against 5 is within chance」**——他们把主要功能指标（任务成功率）如实判为随机水平，只主张机制在「自检/评审/测试」过程行上的效应。这正是本仓「不以看起来更先进判定」的英文版。
- 代价诚实：with setup 慢 3.8 倍（571s vs 150s）——过程纪律有价，不隐藏。
- agent 差异诚实：Codex 从未自评、从未被评审且「不报告这一缺口」；他们的结论是**改措辞没用，机制要兜住**（本仓 §8 同一结论：一句话只是请求，失败的检查才是约束）。
- 边界诚实：「Pull requests, CI and merging are not tested」「one small app, two sessions per case」——样本量与未测面全数披露。

## 6. 对本仓的三条独立收敛证据（BIA 聚优）

两个无交集的体系（本仓 300+ 轮自主演化 vs OpenFactory 7 天 1448 星）独立长出同三条纪律：

1. **负面断言必须声明查找方式**（本仓 §1.6 ↔ 其 SPEC §3 MUST say what it looked for）；
2. **检查有效性靠「弄坏一个副本」证明**（本仓 §8 红→绿见证 ↔ 其 setup self-check 证明步骤）；
3. **护栏缺失回归也算 fail**（本仓 witness 旁车核验 ↔ 其 safety 行 deleted-since-last-commit 检测）。

收敛是机制真实性的旁证：不是我们的偏好，是问题结构本身的解。

## 7. 治理建议（记录，不落盘）

- G1：historical sidecar attest 行加 TTL（对标 answers 180 天），到期自动降级为 ask——属台账语义变更，须用户裁定。
- G2：普通守卫配置（非冻结面）的被删检测——candidate 方向，新 prereg 后再议。
- G3：本仓知识库写回候选：OFI 探针卡 + 「instructions 真实性」元原则（消费路径：路标文档变更时必跑 test_07）。

## 附录 A：一手源 SHA256

```
7c1ec90739cc626d… README.md       ea22bc7bb13362a9… SPEC.md
836675a64f8ec62b… STANDARD.md     f19da103703805ad… AGENTS.md
cfb162e5ae74b04b… ROADMAP.md      sources/rows.md / measurements.md /
factory_doc.md / software_factory.json / tree_root.json 见 sources/ 目录 sha256sums
```

## 附录 B：诚实边界汇总

- 未跑对方代码、未复现其消融数字（只转述一手披露值）；
- 本仓 live 演练零死引用是**当日快照**，不是持续保证（持续保证由 test_07 守卫承担）；
- 1448 星/7 天为热度信号不是质量信号，判定只基于一手文本。
