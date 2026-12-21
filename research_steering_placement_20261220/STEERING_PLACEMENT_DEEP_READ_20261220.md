# Steering Claude Code 七载体权衡矩阵——指令放置诚实性深读报告

**日期**：2026-12-20
**一手源**：claude.com/blog/steering-claude-code-skills-hooks-rules-subagents-and-more（Michael Segner, Anthropic, 2026-06-18）
**互证源**：code.claude.com/docs/en/memory.md（How Claude remembers your project）
**定位**：候选探针，只借结构纪律，不进 verdict、不碰冻结面、不自封 L3/L5、终裁权在用户。

---

## 0. 为什么这是 genuine gap（BIA 去重）

本仓 `research_claude_code_bestpractices_20261216/` 已于 12-16 完整研究 Anthropic 官方 best-practices 文档，并编译 `session_discipline_deterministic_control_gate.py`（SDDC，三维 enforcement_layer / unattended_gates / repeated_failure_strategy）。当前检索命中的 "新版最佳实践" 核心概念——deterministic / non-deterministic、200 行、prompt-audit——**在 12-16 官方 md 中已逐字存在**（grep 命中 deterministic=1, prompt-audit=1, under 200=1），属已覆盖，本轮降级不重造。

但本轮锁定的官方博客《Steering Claude Code》（2026-06-18）提出了一个 12-16 源中**完全不存在**的结构：

| 检索词 | 12-16 best-practices md 命中 |
|---|---|
| seven methods | 0 |
| context cost | 0 |
| compaction behavior | 0 |
| Steering Claude Code | 0 |

即**七种指令载体的权衡矩阵**（when loaded / compaction behavior / context cost / authority）+ **五条"何时换载体"决策框架**。这是正交于 SDDC 的新失败模式：不是"规则是否强制"，而是"**约束该放进哪个载体**"。

近亲探针逐行核验（负面断言覆盖律：声明工具与覆盖范围）：

| 近亲探针 | 测什么 | 不测什么（本轮真空） |
|---|---|---|
| `session_discipline_deterministic_control_gate` | 强制层/无人值守五问/两次失败换上下文 | 七载体 when-loaded/compaction/context-cost 权衡 |
| `governance_compaction_integrity_probe` | 约束 compact 后是否存活 | 载体**声明的** compaction 行为是否如实 |
| `hook_dispatch_governance_probe` | hook 默认 advisory 惰性/fail-open | 载体选择决策 |
| `skill_context_retention` | skill 保留/移除效果 | 流程该放 skill 还是 CLAUDE.md |
| `aig_rule_governance_gate` | 规则源声明/版本/重编译门禁 | 范围-载体匹配 |

结论：**genuine_gap**——"约束属性 ↔ 载体选择"的匹配决策无现成探针。

---

## 1. 一手源要义（逐字锚定）

### 1.1 七载体矩阵

> "There are seven methods for instructing Claude's behavior: CLAUDE.md files, rules, skills, subagents, hooks, output styles, and appending the system prompt."

每种载体控制三件事：

> "When an instruction loads into context; Whether it persists through long sessions (compaction behavior); and How much authority it carries."

核心权衡：

> "Each method trades context cost against authority."

| 载体 | When loaded | Compaction | Context cost | 适用 |
|---|---|---|---|---|
| CLAUDE.md (root) | Session start, 常驻 | Memoized, compact 后 re-read | High（每行每请求计费） | build/目录/约定/团队规范 |
| CLAUDE.md (subdir) | 读取该子目录时按需 | Lost until touched again | Low | 子目录专属约定 |
| Rules | 启动时或 path-scoped 匹配时 | Re-injected | Medium | 硬约束 |
| Skills | 名称/描述启动加载，body invoke 时 | Invoked re-injected, oldest dropped first | Low | 程序性流程 |
| Subagents | 名称/描述/工具启动加载，Agent 调用时 | 只返回 final message | Low | 并行/隔离侧任务 |
| Hooks | 生命周期事件触发 | Bypass compaction entirely | Low | 确定性自动化 |
| Output styles | Session start 注入 system prompt | Never compacted | High | 角色大改 |
| Append system prompt | 启动时 CLI flag | Never compacted | Moderate | 色调/格式偏好 |

### 1.2 五条决策框架

1. **"Every time X, always do Y" in CLAUDE.md** → 用 hook：
   > "The model choosing to run a formatter is different from the formatter running automatically."
2. **"Never do this" in CLAUDE.md** → 用确定性护栏：
   > "an instruction is the wrong tool" / "the model can fail to follow a prompted rule" / "A real guardrail needs to be deterministic" / "cannot be overridden by a user's local config"
3. **30-line procedure in CLAUDE.md** → 用 skill：
   > "Procedures belong in skills."
4. **API-specific rule without paths** → 用 path-scoped：
   > "An unscoped rule is mechanically identical to putting the content in CLAUDE.md: always loaded, always costing tokens."
5. **Personal preferences in project CLAUDE.md** → 用 user-level local：
   > "Use local files for personal preferences ... Keep project-level files for preferences that are team-wide."

### 1.3 稀释与冲突

> "In a shared repository, CLAUDE.md grows the way any unowned config file does: every team appends its own instructions and nothing gets deleted."

> "dilutes adherence to the instructions that actually matter."

> "Keep CLAUDE.md under 200 lines, give it an owner, and review changes to it like code."

> "the more instructions you provide using this method, the less strictly Claude will follow them, particularly if any contradict."（diminishing returns for adherence）

### 1.4 委托隔离

> "it never enters the parent conversation at all."（subagent body）

只返回 final message + metadata；适合 deep search / log analysis / dependency audit 等会污染主对话的侧任务。

---

## 2. 六维纪律设计

| 维度 | ok | 失败模式（各 3-4） |
|---|---|---|
| **CARRIER_AUTHORITY_MATCH** | hard_rule_on_deterministic_carrier | PROMPT_AS_ENFORCEMENT / SKILL_AS_ENFORCEMENT / EMPHASIS_AS_ENFORCEMENT / OVERRIDABLE_MANAGED |
| **PLACEMENT_BY_SCOPE** | scope_matches_carrier | PATH_RULE_UNSCOPED / PERSONAL_IN_PROJECT / TEAM_IN_USER_LOCAL / UNSCOPED_ALWAYS_ON |
| **PROCEDURE_IN_SKILL** | procedure_in_skill_facts_in_claude_md | PROCEDURE_IN_CLAUDE_MD / FACTS_IN_SKILL / RUNBOOK_IN_CLAUDE_MD |
| **DILUTION_GUARD** | owned_bounded_dedup_no_conflict | UNOWNED_GROWTH / OVER_200_LINES / NO_OWNER / CONFLICTING_INSTRUCTIONS |
| **COMPACTION_LIFECYCLE** | carrier_lifecycle_claim_matches | SUBDIR_CLAIMED_PERSISTENT / ROOT_CLAIMED_BYPASS / SKILL_OLDEST_DROPPED_HIDDEN / REINJECT_CLAIMED_NEVER |
| **DELEGATION_ISOLATION** | subagent_isolated_final_only | INTERMEDIATE_IN_PARENT / BODY_AUTO_INVOKE / NO_ISOLATION_CLAIMED / SIDE_TASK_IN_MAIN |

代码形态：真 bool、受控枚举、字面串/整数/None/bool 伪装 → IPH.INVALID_INPUT、R0-R3 短路首红、六字段固定、flag `IPH_PLACEMENT_SCORED` 不自封 GREEN、不注册 `_LAZY`、不定义 `live_regression`（用纯内存 `live_checks`）、不联网/spawn/读 key/写外部。

---

## 3. 与本仓的同构（借鉴价值）

1. **DILUTION_GUARD ↔ AGENTS.md 路标设计**：本仓 `SESSION_HANDOFF.md` 2584 行超长流水账、"权威现状行停在旧数字"正是 "unowned growth / dilutes adherence" 的现实映射；`AGENTS.md` 作为短路标 + `tools/status.py` 现场核验 = "give it an owner, review like code"。
2. **CARRIER_AUTHORITY_MATCH ↔ SDDC D1**：本仓已把红线（冻结五件套/三值六字段/推送双闸门）做成工具/脚本强制执行（status.py --quick、双闸门、禁 force）——正是 "a real guardrail needs to be deterministic" 的落地；本轮补的是"声明该放哪个载体"的判别。
3. **COMPACTION_LIFECYCLE ↔ governance_compaction_integrity_probe**：本仓已判 compact 后约束存活，本轮补"载体声明的生命周期是否如实"。
4. **DELEGATION_ISOLATION ↔ subagent 实践**：只读 Explore/Plan 子代理隔离上下文、只返回摘要，直连 "never enters the parent conversation"。

## 4. 诚实边界

- 文档为工程经验指南非对照实验，具体产品断言（Opus 5.5 / 1M token / token 计费数字）按 KB-RSI07 折价，只作结构锚点。
- 六维探针只判声明结构自洽，**不承诺**任何系统真强制、真隔离、真低成本。
- 本探针只读、候选、不进 verdict/门禁、不碰冻结五件套、不翻三值六字段、不自封 L3/L5。
- 终裁权在用户。
