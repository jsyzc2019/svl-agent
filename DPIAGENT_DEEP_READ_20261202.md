# DPIAgent 深度精读与承接层编译（2026-12-02）

> 一手来源：arXiv:2608.23341 *DPIAgent: Divide, Protocol, Isolate for Agentic Reproduction Test Generation*，2026-08-24 提交，cs.SE。
> 纪律：借鉴**机制**，不映射论文数字、不为论文指标背书。论文未开源（项目页 "Code Coming Soon"），其 success rate 无法在本仓复现，只作背景事实引用。

---

## 0. 证据分级（先声明，防止把二手当一手）

| 证据 | 等级 | 取得方式 |
|---|---|---|
| 标题、11 位作者、提交日期、分类、摘要全文 | **一手** | arXiv abs 页直接抓取 |
| 机构 `Microsoft`（Jie Wu 兼 `Tsinghua University`） | **一手** | arXiv PDF 首页片段（WebSearch 返回的正文首段） |
| 项目页存在、`Code Coming Soon`、9 条录制 demo、官方榜单链接 | **一手** | 项目主页直接抓取 |
| Divide/Protocol/Isolate 三原则细节、`ready_to_write_test` 六字段、工具名、test selection 机制 | **二手** | 两份独立论文解读站交叉一致（papernotes.org / HF deepsummaries） |
| "NeurIPS 2026" 会议归属 | **二手** | 解读站标注，非 arXiv 一手确认 |
| **消融表逐项数字、limitations 原文** | **未取得** | PDF 两次下载均被网络截断（`%%EOF` 计数 0，xref 损坏），未能一手核；**不编造** |

一句话：**方法骨架可信（一手摘要 + 双源交叉），具体消融与局限我没读到，不在本报告下结论。**

---

## 1. 论文解决什么：复合目标 → 目标漂移

论文的诊断很锋利：现有 agentic 方法把"复现测试生成"当成**一个 monolithic loop**，但这个任务天然由两个性质不同的子任务构成——

1. **诊断根因**（探索仓库、定位 bug）；
2. **写 fail-to-pass 测试**（在 buggy 代码上失败、打上 golden patch 后通过）。

没有显式分离时，agent 面对一个**复合目标 + 未指明的中间里程碑**，于是 goal drift：还没定位 bug 就过早调用编辑工具、探索与碎片化改测试交织、在臃肿工具集里被无关工具带偏。

> 锚点（一手摘要）：*"Without explicit separation, the agent faces a compound objective with underspecified intermediate goals, leading to goal drift."*

这与本仓反复处理的"绿灯只证明一件事""验证边界诚实性""自指循环"是同一类病：**把多个目标揉进一个回路，中间态没有可核验的交接物，agent 就会自己把目标降级或替换。**

---

## 2. DPI 三原则 + 一个可选层（机制内核）

| 原则 | 论文机制（二手交叉，摘要一手支撑） | 解决什么 |
|---|---|---|
| **Divide** | 拆成两个单目标 phase：Defect Exploration（缺陷探索）→ Test Generation（测试生成）。探索阶段**禁止创建/修改测试文件**，只做诊断。 | 复合目标 → 单一里程碑 |
| **Protocol** | 离开探索阶段必须显式调用 `ready_to_write_test`，产出 **200–2000 字符、六字段**诊断摘要：Bug Location / Root Cause / Expected vs Actual Behavior / Reproduction Strategy / Reference Tests / Test Plan。静默换 prompt 被禁止。 | context loss → 结构化交接物 |
| **Isolate** | 阶段切换时**物理换工具集**：剥离探索专用的图搜索工具 `search_code`（预计算仓库图），只暴露编辑 + 执行工具。 | 工具臃肿 → 无关工具误导 |
| **Test Selection**（可选，非 DPI 本体） | 生成 6 个候选（1 原文 + 5 重写），用 3 个 surrogate patch 过滤无 F2P 行为者，按"能让多少 surrogate 从 fail 翻 pass"排序，coverage 仅作 tiebreak。 | 候选方差 → 鲁棒性信号 |

关键设计哲学（一手摘要 + 二手一致）：**只在阶段边界施加结构约束，phase 内部仍保留 agent 的试错自主性**；它不是把推理换成固定脚本，也不是拆成多个互相重新找上下文的独立 agent。

数字（**论文自报、未开源不可复现，仅背景**）：SWT-Bench Verified 433 个 validated Python 实例；backbone 为 GPT-5-Mini / GPT-5 / Claude-Opus-4.5；DPI 单独在 GPT-5 上 81.76%（称开源方法最高），在 GPT-5-Mini 上比最强 baseline 高最多 11.88 点；加 test selection 到 86.17%。作者结论：架构结构与 backbone 能力是**互补轴而非替代**。

---

## 3. 与本仓已有机制的严格映射（同构，不是套皮）

| DPI 机制 | 本仓对应物 | 同构点 | 差异/边界 |
|---|---|---|---|
| Divide 单目标分相 | `brain_e2e.py` 的 `execute_agenda` → `verify_fix_effect` 分步 | 一个模块判一件事，阶段间不混职责 | 本仓是**内核函数级**分相，DPI 是 **agent 会话级**分相；粒度不同，不可直接搬 |
| Protocol 结构化交接 | §4S269 P0-2 修复：`verify_fix_effect_evidence` 强制 `source="execute_agenda 真实返回体"`，杜绝编造输入 | **核心同构**：都要求交接物是显式、可溯源、非静默的结构化对象 | DPI 的六字段是自然语言摘要；本仓的交接物是**机器可校验的返回体**——本仓更硬 |
| Isolate 工具集隔离 | 只读探针不写外部/不读 key；GATED 冻结区；判定三值隔离 | 能力最小化，边界外工具不暴露 | 本仓的隔离是**纪律 + 模块契约**，非运行期动态换 toolset；实现强度弱于 DPI |
| Test Selection 多重独立信号 | §4S277 统一 flip 重跑、对抗性 re-split、外部锚双评 | **核心同构**：单一 acc 不可信，用多次独立随机化/独立判据交叉 | DPI 的 surrogate patch 有客观 F2P 反馈；本仓纯规则无此 oracle，只能靠 re-split |

结论：**本仓已在三个原则上各有对应实现，DPI 的价值不是"新机制"，而是给这些分散做法提供了一个统一命名和理论基础（DPI 三元组），并补上一条我们较弱的运行期工具集隔离。**

---

## 4. 三层结论

### 4.1 可借鉴（理念级，且本仓已有）
- **把"分相 + 交接 + 隔离"作为显式的架构词汇**，用于未来任何多阶段 agent 流程的设计审查：有没有复合目标？中间里程碑是否可核验？阶段切换是否静默？工具集是否随阶段变化？
- **"结构约束只加在边界、phase 内部保留自主"**——这正是本仓"围墙内自由飞"的学术版表述：不替 agent 做决定，但把它的动作空间约束在可审计边界内。

### 4.2 需本仓化改造（不能直接搬）
- **运行期工具集隔离**：本仓目前靠模块契约 + 纪律声明实现"只读/不进判定/不读 key"。若要达到 DPI 的强度，需要在 agent 框架层做**阶段→工具白名单**的动态切换（探索期只读、验证期只写测试、判定期无工具）。这是**设计草案，本轮未落代码、未注册 `_LAZY`**，待用户裁定。
- **六字段 handoff**：可借鉴其字段思想，但本仓交接物应保持机器可校验（返回体 hash + source 字段），不要退化成纯自然语言摘要——后者不可证伪。

### 4.3 不可照搬（边界）
- **不为论文指标背书**：数字是论文自报，项目页明确 `Code Coming Soon`，无仓库、无脚本、无数据集链接，本仓无法复现。不把 81.76%/86.17% 当成本仓任何判据的目标或证据。
- **这不是判据、不是 gate verdict**：DPI 是 agent 架构脚手架，不是"判据是否具备通用辨别力"的判据。判定三值 `GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False` 不变，`Ambient=0`。
- **F2P oracle 本仓没有**：论文有 golden patch 提供客观 fail→pass 信号；本仓的"通用对抗辨别力"问题没有这样的 oracle，只能靠外部锚 + re-split 近似。把 test selection 当成通用解会犯 §4S271 那类 GT 错位的错。

---

## 5. 若落地，判据草案（仅设计，本轮不实现）

| 判据名（前缀） | 触发条件 | 返回标签 |
|---|---|---|
| `check_compound_goal_split` | 多阶段 agent 流程存在未指明的中间里程碑 / 阶段间静默切换 | `GOAL_DRIFT_RISK` / `PHASE_BOUNDARY_OK` |
| `check_handoff_protocol` | 阶段交接物为自然语言或不可溯源，无结构化字段 | `HANDOFF_UNVERIFIABLE` / `HANDOFF_SOURCED` |
| `check_action_space_isolation` | 探索期暴露编辑工具 / 验证期仍暴露搜索工具 / 判定期暴露任何写工具 | `TOOLSET_LEAK` / `ISOLATION_OK` |

三条均为只读、纯规则、不发网络、不读 key；selfcheck 应校验"能否检出反例"而非"流程自洽"。**是否落地由用户裁定，本轮不动。**

---

## 6. 验收与不变项

- 守恒基线：`total=100/pass=94/noc=6/viol=0`，盲区 `98/98/98`，三值 `True/False/False`，`Ambient=0`——零漂移。
- 未新建/修改任何判据模块、未注册 `_LAZY`、未解锁 GATED、未进判定、未改被评 judge、未改任何锁证据。
- 报告零外链、零 script、零 token 明文；token 未动、未驻留环境变量。
- 删仓否决权完好，终局裁定权在用户。
