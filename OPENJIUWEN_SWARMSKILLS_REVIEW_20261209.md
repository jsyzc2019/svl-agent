# openJiuwen Agentic Hub 插件生态借鉴研读（2026-12-09）

> 来源（一手）：
> - 用户给定页 `https://swarmskills.openjiuwen.com/?type=agent-plugin`（SPA，`openJiuwen Agentic Hub`，HTML 479B + JS bundle 1.97MB，SHA 见 prereg）。
> - 只读 API `https://swarmskills.openjiuwen.com/api/v1`（`/plugins` 分页 4×200 拉全 756，`/plugins/category-totals` 拿 8 类统计，`/plugins/tags` 拿标签分布）。
> - prereg：`audit_external/prereg_openjiuwen_swarmskills_20261209.json`（SHA `66f168f0…`，先于笔记锁定，含 HTML/JS/API 样本 SHA + 11 条锚点 + **不下载/安装/执行任何插件代码**红线）。
> 性质：**防御性诚实审读**——只读页面与 API 元数据，借鉴生态范式，不下载/不安装/不执行任何插件（SKILL.md/hooks/scripts 一概不碰）、不编译门禁、不翻 verdict、不自封等级、不碰冻结基线。终局裁定权在用户。
> 去重：仓内已有三角色分离（`role_separation.py`）、独立验证域 G1–G3、六字段恒定（127 文件）、记忆治理（`LIFE_KERNEL.md`）；已有 `CONVRSI_PARALLEL_RSI_DEEP_READ_20261205.md` 是华为 openJiuwen 团队 **ConvRSI 论文**（同一机构名的不同产物，非本轮插件市场）。下述只记插件市场范式的真正增量。

---

## 1. 这个 hub 是什么（一手事实）

`openJiuwen Agentic Hub` 是华为 openJiuwen 团队的**智能体插件/技能市场**。用户给的 `?type=agent-plugin` 页面渲染 **12 个热门插件**（v1.0.x、带作者与安装量数字）；其只读 API 暴露的是更大的市场库：

| 类型 | 数量 | 备注 |
|---|---|---|
| skill | 415 | 单智能体技能 |
| swarmskill | 341 | 多角色团队技能（Swarm Skills） |
| agent-plugin | 171 | 智能体插件（分类统计口径） |
| agent-template | 143 | 智能体模板 |
| agent-mcp | 88 | MCP 类 |
| agent-group | 83 | 智能体组 |
| app / system-plugin | 14 / 11 | 应用 / 系统插件 |

- `/plugins?page=1..4&page_size=200` 实拉 **756 条**（asset_type 全为 `plugin`，page_size 上限 200、1000 被 422 拒）。
- 分类分布（agent-plugin 口径）：software-development 79 / office-productivity 34 / data-science-research 18 / multimodal-media 14 / lifestyle-health 12 / content-creation 6 / finance-wealth 5 / compliance-legal 3。
- 标签 top：swarmskill 31 / skill 30 / 开发编程 25 / 研发 25 / 办公与生产力 22 / research 21 / 文档处理 21 / scianchor 16。
- **页面 12 热门 ≠ API 756 一条目**：页面带版本号/作者/安装量的那批（共享记忆 v1.0.3、SkillGuard、编程防护、MCP 编排管理器等）不在 API `/plugins` 结果里——是两个数据源。本笔记两条都记，不混为一谈。

## 2. 页面 12 热门里与本仓同构的（一手描述照录）

| 插件 | 一手短描述 | 与本仓同构点 |
|---|---|---|
| **编程防护** v1.0.0 | "以**只读安全审查**分析代码风险，并由**独立运行时门禁**控制危险操作" | 与本仓"只读探针 + 独立验证域 + 不碰冻结面"几乎逐字同构；尤其"独立运行时门禁"≈ G3 旁路见证的外置裁决 |
| **共享记忆** v1.0.3 | "捕获事实、偏好与决策存入 SQLite 记忆库，支持标签召回与关键词搜索，实现**跨会话长期记忆复用**" | 与本仓 `LIFE_KERNEL.md` 记忆治理、跨会话连续性话题同构；SQLite 落地方式可对比本仓文件式账本 |
| **SkillGuard** v1.0.0 | "Static security scanner for AI agent skills and plugins (SKILL.md, CLAUDE.md, hooks, scripts)" | 与本仓 `skills-security-check` 思路同构——对 skill 本身做静态安全扫描；本轮只读描述、不下载不执行 |
| **MCP 编排管理器** v1.0.3 | "编排外部 MCP 服务器：增删、启停与健康检查，配合**权限白名单与命名空间隔离**，安全接入任意外部工具" | 与本仓 `OPERATING_AUTHORITY.md` 内核不联网红线 + 能力层概括授权、工具白名单同构（本仓更严：内核层直接不联网） |
| **Any Plugin 万能插件** v0.7.3 | "一键检索并安装来自开源市场的插件" | 能力层出域取料的 marketplace 形态；本仓按授权自主取料但不自动安装执行 |
| **PR质量检查** v1.0.0 | "根据差异范围选择审查镜头，检查行为缺口、契约注释与规范清晰度，输出合入前分级行动项" | 与本仓 code-review-and-quality、合入前门禁同构 |

**诚实边界**：这些是市场**声明**，不是验证过的能力证据（无独立评测、无 ASR/utility paired 数字），等同本仓 `evidence_scope: external` 的 self-reported 折价口径——只审读声明自洽，不承诺有效。

## 3. 真正可借鉴的（过剩态已去重）：多角色 swarm + 对抗 + 门禁范式

对 756 条做只读文本统计（一手）：

| 范式 | 命中数 | 说明 |
|---|---|---|
| 审计/审查/核查（audit/review） | 175 | 市场主流 |
| 对抗/红队/辩论（adversarial） | 34 | 对抗式评审 |
| 门禁/准入（gate） | 29 | 质量门禁、数据质量门禁 |
| 独立视角 | 17 | "independent reviewer" |
| 显式 N 角色团队 | 3-role 61 / 4-role 54 / 5-role 15 / 2-role 7 / 7-role 2 / multi-agent 14 | 大量多角色协作 |

代表性一手样例：
- **安全审计团队**："威胁建模专家用 STRIDE 找架构漏洞，漏洞扫描器按 OWASP Top 10 查代码问题，依赖审计员扫 CVE 和许可证风险，最后由攻击链…"——多专家分工 + 逐层扫描。
- **API 专业设计团队**："一个 3 角色对抗团队，在任何一行实现代码落地之前，从三个独立视角——开发者体验、安全性和内部一致性——评审"——**落地前 × 独立视角 × 对抗**三要素。
- **数据分析团队**："先过数据质量门禁（坏数据直接拒绝），然后三个分析师同时开工"——门禁前置 + 并行分项。

**对本仓的映射**：
1. 本仓 C 阶段 `role_separation.py` 的 mutation/lock/witness 三角色互斥，与该生态的"3-role 对抗 + 独立视角"是**同一范式**——本仓的优势是**角色边界写进代码且互斥审计**（不是 prompt 里的角色扮演），这是真正的增量自信点，不因借鉴而弱化。
2. "落地前评审 + 门禁前置"与本仓 prereg 先锁、双闸门前置、冻结基线同构；生态把这些做成**可复用插件模板**（skill/swarmskill/agent-template 合计 899 个），本仓则把纪律编译进内核与测试——**两种实现路径**，本轮只记差异、不改路径。
3. **可超越点**：市场里 175 个审计类但只有 29 个门禁、17 个独立视角——"审查多、硬门禁少、独立裁决更少"，正说明本仓"见证不进 verdict、终局权归用户、六字段不进判定链"的克制是稀缺设计；可作为 R3-2 / P1 方法论护城河的外部佐证脚注（排期占位，不实施）。

## 4. 关键数字（一手，仅供对照，不作本仓能力证据）

| 项 | 值 | 口径 |
|---|---|---|
| API `/plugins` 全量 | 756 条（4×200，page_size≤200） | 只读 API |
| 类型分布 | skill 415 / swarmskill 341 / agent-plugin 171 / agent-template 143 / agent-mcp 88 / agent-group 83 / app 14 / system-plugin 11 | `/plugins/category-totals` |
| 页面渲染热门 | 12 个（v1.0.x，带版本号/作者/安装量） | WebFetch 一手 |
| 范式统计 | audit 175 / adversarial 34 / gate 29 / independent 17 / 3-role 61 / 4-role 54 / 5-role 15 | 756 条短描述文本统计 |
| 页面 vs API | 12 热门不在 API 756 内，两数据源 | 一手交叉核实 |

## 5. 不做的（红线）

- **不下载、不安装、不执行任何插件代码**（含 SKILL.md / CLAUDE.md / hooks / scripts / Download 链接）——只读页面与 API 元数据。
- 不编译门禁、不新增探针/测试、不碰冻结基线（kernel `b030e858`/宪法 `fe56291b`/权威态 `5f7a2584`/账本 2400 行 `b7a34ffd`）、不翻 verdict、不自封等级、不改判据。
- 不把市场声明当能力证据（`evidence_scope: external`，self-reported 折价）；127 个六字段声明文件一字不改。

## 6. 处置

- 本笔记属**一般性借鉴文档增量**，按 `PUSH_POLICY.md` §1 攒 2∽3 批再推；prereg `66f168f0…` 先锁、本地留痕。
- 页面 HTML/JS/API 样本留 artifact 临时区备查，不入仓。
- 若后续立项（如把"多角色对抗 + 前置门禁"做成 R3-2 参考脚注、或对标本仓 role_separation 做外部对照审计），须单独立项 + prereg + 用户裁定，本轮不实施。

## 六字段（恒定）

```
{"verdict_unchanged": true, "consumed": false, "is_gate_verdict": false,
 "ambient_still_zero": true, "enters_verdict": false, "never_self_declare_L5": true}
```
