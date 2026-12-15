# SAFARI 深读报告：When Self-Evolution Backfires — 技能污染不可逆与 pre-commit 准入

> 轮次：§4S669（承 §4S668b）｜日期：2026-12-15｜一手源：arXiv:2608.05810v2
> prereg 先锁 `26bbcfc1…`（8 假设 / 7 验收），32 逐字锚点全 HIT，编译探针 SCHG。

## 1. 一手取证（负面断言覆盖律：先声明工具与覆盖）

| 文件 | 字节 | SHA256 | 等级 |
|---|---|---|---|
| `downloads/paper_abs.html` | 44482 | 8a02dc79… | FIRSTHAND_ARXIV_ABS_HTML |
| `downloads/paper_full.html` | 187983 | d632139a… | FIRSTHAND_ARXIV_FULL_HTML（v2 全文） |
| `downloads/paper_text_norm.txt` | 47718 | 5a005416… | FIRSTHAND_EXTRACTED_TEXT（BS4 + 空白规范化） |
| `downloads/abs_text.txt` | 1814 | 5a02ded8… | FIRSTHAND_EXTRACTED_ABSTRACT |

取证工具：`curl -sSL` 直取 arXiv abs/HTML v2（一次取全 187983B，含结论与参考文献）；`BeautifulSoup.get_text(' ')` + 空白规范化提取全文。**覆盖范围**：标题/摘要/引言/方法/实验/消融/回滚分析/跨模型/跨基准/结论/参考文献全部在内。**ID 消歧**：搜索摘要写 `2608.5810` 为截断误写，正确 ID 为 `2608.05810`（v1 2026-08-06，v2 2026-09-17，均为 arXiv 8 位 YYMM.NNNNN 格式）；以 abs 页权威 ID 为准。深度检索后端 403，改用 lite 检索定位后用 curl 直取一手 HTML，未依赖二手转述。

**锚点核验**：32 个逐字连续子串全部在规范化全文中 HIT（生成时断言，无一 MISS；曾有一条大小写差异经短串核验后修正）。`anchors.json` 记录精确 sec + 原文，全部为连续逐字。

## 2. 论文核心（一手锚点，逐字）

### 2.1 现象：能力—污染相变
> "Self-evolving agents accumulate capability by distilling reusable skills ... but ... not monotonic: past a critical pool size, newly added skills degrade performance instead of improving it."

技能库随轮次增长出现**能力—污染相变**：Ungated 在 TB2 上 R1 48% → R2 60% → R3 62%（峰值 k*）→ R4 52% → R5 50%，池从 35 涨到 179 技能，R5 仅比 R1 高 2pp。作者称 R3 峰值即公式(4) 的临界 k*。

### 2.2 三层污染分类（Methodology §3）
| 层 | 定义（逐字锚点） | 判据 |
|---|---|---|
| individual | "a single skill lowers the success rate on its own" | 单技能注入增益 g({s},τ)<0 |
| combinatorial | "skills that are each harmless conflict once injected together" | 逐个 g≥0 但联合 g({sa,sb})<0；须联合评估 |
| systemic | "the macroscopic non-monotonicity the first two produce" | 宏观 P(k) 在 k* 处由增转减 |

关键："Detecting this requires joint evaluation of candidate sets; independent per-skill judgment cannot see the interaction." —— 逐技能判断看不到组合污染。

### 2.3 不可逆性（本轮核心机制）
> "Skills are distilled conditioned on the pool that was live at the time, so a defective skill admitted in round r belongs to the reference context of everything distilled after r. Its flawed reasoning survives in descendants that never name it."

公式(5)：R(M\{s}) < R(M\{s}∪desc(s))——删源严格劣于删源+全谱系。且 "lineage cleanup is out of reach in practice, because existing skill libraries do not record which skills were in context when a given skill was written" → "Post-hoc curation carries a recovery gap that better detection alone cannot close"。实验：12.3pp 峰值→R5 落差中，删 8 个源技能仅恢复 1.7pp，oracle 全谱系多恢复 5.0pp，剩 5.6pp "irrecoverable even under Oracle cleanup"。

> 这正是本仓治理哲学的独立外部佐证：**prereg 先于代码**（pre-commit）、**账本 append-only 不回改历史行**（承认"删源不能抹除后代"）、**一手取证 SHA 落盘 + 谱系**（record which was in context）。论文的 post-hoc 恢复缺口 = 本仓"事后改账本自证无效"的外部理论版本。

### 2.4 VaG 机制
Cold→Warm→Hot 渐进信任层级。Gate1 三异构 critic：SchemaCritic（确定性格式）、ExecCritic（单技能 held-out A-B replay）、AgentCritic（LLM 语义审查：虚构/矛盾/不安全）。"the three inspect disjoint properties (format, behavior, meaning)"、"each critic intercepts a largely disjoint class of harmful skills, so none substitutes for another"。Gate2 marginal-gain greedy：因 "f is not globally monotone"，从空集贪心加候选且仅当严格改善联合 held-out 性能才保留。作者诚实声明："This is a heuristic rather than an algorithm with a worst-case optimality guarantee"。

### 实验数字（self-reported，KB-RSI07 折价，只作结构锚点）
| 配置 | R1 | R2 | R3 | R4 | R5 | 池 |
|---|---|---|---|---|---|---|
| Ungated | 48% | 60% | 62%(峰) | 52% | 50% | 35→179 |
| VaG | 52% | 58% | 62% | 68% | 72% | 5→37 |

- post-hoc 删源仅恢复 17%（摘要口径）/ 1.7pp（Figure4 口径），oracle cleanup 6.7pp，剩 5.6pp 不可恢复；VaG 超 oracle 15.3pp。
- 消融（R5）：去 schema −2pp、去 replay −10pp（最大）、去 semantic −4pp、去 marginal-gain −8pp（池 37→58）。
- 跨 backbone：冻结 Hot 池在 DeepSeek-V4-Pro/GPT-5.4/Claude Sonnet4.5/Qwen3.6 上 +8~16pp；跨 benchmark InterCode NL2Bash 69% vs Ungated 65.5% vs Seed 57.5%。
- 诚实局限（作者自陈）：Event-50 是蒸馏集故其数字是乐观上界，Test-25 才是诚实 held-out；95% Wilson CI 宽 ≈30pp，单轮点检验欠功效，结论靠轨迹形状差异；"not head-to-head baselines: backbone, task suite, and round budget all differ"。

## BIA 去重（独立增量判断）
| 既有探针/机制 | 判什么 | 与本探针关系 |
|---|---|---|
| selfmod_poison_probe | scaffold/tool 自修改投毒链（论文明确 "rather than agent memory"） | 不同构：攻击面是 scaffold，非技能库累积污染/谱系不可逆 |
| skill_admission_calibration | EvoSteer 序贯检验+共享 alpha 预算+退役 | 不同构：判统计校准，非三层污染/不可逆/联合边际评估 |
| skill_lifecycle_honesty | SkillForge trial/active/stable/retired 状态诚实 | 不同构：判状态流转，非污染相变/pre-commit 边界 |
| memory_provenance_honesty / lineage_guard | 记忆溯源/谱系打折 | 邻接但不同：非"技能库 post-hoc 删除恢复缺口"这组判据 |
| 全仓 grep | capability–contamination / recovery gap / pre-commit gating / combinatorial contamination / marginal-gain greedy 于 svagent/*.py 零直接命中 | 负面断言覆盖律：本轮扫描覆盖该目录 |

结论：genuine_gap，编译为新探针 SCHG，八维判据不重复既有 424 探针。

## 可编译性判断
八维均可动作化为"声明是否自洽"的受控枚举/真 bool 判据（相变披露/三层分类/不可逆诚实/谱系缺口/pre-commit 边界/三 critic 互补/联合边际/heuristic 诚实），addressable=True，编译门禁；不承诺真有技能蒸馏引擎在跑（存在≠有效 KB-RSI07）。

## 诚实边界
- 一手全文取全（HTML 187983B + 规范化全文 47208 字符），32 锚点生成时断言逐字 HIT；abs 与全文 SHA 落盘。
- 所有实验数字作者 self-reported，按 KB-RSI07 折价；本探针只借"结构判据"，不把 72%/17% 等数字当本仓能力证据。
- 论文自身承认 marginal-gain greedy 无最坏保证、Event-50 乐观上界、CI 宽欠功效、非 head-to-head——这些诚实锚点本身编译进 H8（禁过度声明）。
- 探针不判本仓、不进 verdict/门禁、不自封等级；终裁权在用户。

## 同构治理价值（为什么喂北极星）
论文从实证+理论两侧证明"post-hoc 清理存在不可闭合的恢复缺口 → pre-commit 是结构必需"。这与本仓"prereg 先锁、账本 append-only、一手取证不可回改"是同构的自组织/自我验证治理哲学，作为独立外部佐证加固 P0「自我验证/知边界」与「记忆治理」两条主线，但不翻 verdict、不改冻结基线。
