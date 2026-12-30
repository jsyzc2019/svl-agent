# darwin-skill 精研消融报告（audit_darwin_skill_20261230）

> prereg 分析前锁 `22c71ae4483f8fa2`；HEAD commit `753ad572714a7d31045dd93d02ae888c398075f4`（2026-12-24，v3.1.0）。
> 一手取证：GitHub trees/contents/git-blobs API 全 48 blob（32 文本 + 16 二进制）git-blob-SHA 全量对拍通过，0 失配；raw/ 目录留痕。
> 本报告只读静态审计，不运行其脚本、不安装依赖；结论不进判定链，终局裁定权归用户。

## 0. 一句话结论

**darwin-skill 是"评估→改进→实测盲评→保留或回滚"的 skill 进化协议，其诚实度高于一般外部项目**：机械件（快照/盲评配对/计票裁决）真的用 860 行纯标准库 Python 落成确定性代码，判断件（执行/评委）显式承认是 LLM 并用工序压偏差，证据章自报失败案例与中断现场。消融后判定：**机制真实、边界诚实、证据等级为"预印本转引 + 作者自报 n=1 案例合并"，属 WEAK_SIGNAL_GRADED_INDEPENDENT_INCREMENT**。

## 1. 架构精读（Q1：闭环是代码还是 prompt？）

两层分工，界线清晰：

| 层 | 载体 | 确定性 | 职责 |
|---|---|---|---|
| 机械件 | `scripts/darwin.py` 860 行，纯标准库，不联网 | 100% 确定性函数 | check 体检 / new 建工作目录+快照 / run 分发输入+写执行者 prompt / judge 盲评配对 / tally 计票裁决 / restore 回滚 / review 读评 prompt |
| 判断件 | SKILL.md 协议 + templates/prompts/ 三模板 + 子 agent | LLM，非确定 | 执行任务、盲评投票、9 维读评、提改动包 |

关键诚实点：脚本自述"**只准备材料和计票，不会自己启动 agent**"（darwin.py L13）。闭环不是装出来的：每一步的"下一步"由脚本确定性打印，主 agent 只做三件事（判断、改 skill、派子 agent）。SKILL.md L20 把不可破纪律收敛为三条：执行者/评委独立、留出集验收前不跑、留不留看实跑不看感觉——与本仓"红线条目少而硬"的写法同构。

## 2. 判据与裁决消融（Q2：判定可否被 LLM 翻转？）

**裁决规则是确定性的**（cmd_tally，darwin.py L628-736）：

| 盲评结果 | 裁决 |
|---|---|
| 任何检查项中位数倒退（mb<ma） | revert |
| 胜>负 | keep |
| 负>胜 | revert |
| 打平且检查项更多（中位数和） | keep |
| 打平且正文更短 | keep |
| 打平且正文没变短 | revert（无证据改动不保留） |

**防翻转的六道工序**（全部在 make_pairs/read_ballots 机械实现）：

1. 随机 A/B 配对 + **偶数评委顺序与前一位相反**（L282-286，抵消位置偏差）；
2. 抹来历：路径替换 `<目录>`、组名替换 `<组>`、**文件 mtime 全部清零**（L297，防旧版时间露底）——scrub 的 tail 正则只吃到组名/测试 id 为止，不改正文（v3.1 修复项）；
3. **margin 两档**：clear/slight；过半且不全是 slight 才算胜负；例外 sweep——所有票全倒同一边时 slight 也算（防"一轮轮越删越差"）；
4. **fact_claim 事实大于票数**：评委报可核实指控（文件不存在/命令跑不通），脚本单独列出 ⚠，协议规定先验证、以事实为准；最后一位评委额外拿到两版自带文件（不含 SKILL.md）专查虚构；
5. 选票**逐项校验**（L569-625）：prefer 只能 A/B/tie、margin 只能 clear/slight、A_checks_passed 必须 0..top 数字、缺票/多票/重复票一律拒判不出半截裁决；
6. 快照排除 test-prompts.json 与 trigger-tests.json（snapshot L319），**执行者读不到检查项**（v3.0 真机抓出的漏洞）。

**残余可翻转面（消融发现，作者未列全）**：

- **检查项通过数由评委 LLM 自报**（judge 模板让评委"数出各自通过了几条"），脚本只校验范围不校验事实；对裸跑默认仅 1 位评委（L529 `n = 1 if a == "x" else 2`），中位数退化为单点，噪声直达基线判定。
- 盲评完整性是**程序性而非技术性**：评委 prompt 写"不要读取其他目录"，无沙箱强制；执行者翻别人目录只能靠 review 阶段人/LLM 看逐字重合（eval-protocol.md"产出互相抄…看到就作废"）。
- `read_total` 用正则解析读评者第一行分数（L753），解析失败诚实降级为"读评者还没交"，但正则对 `分数 1=8 2=6 …` 的容错有限（`[1-9]\s*[=：:]` 吃不到 `10=`，好在维度只有 1-9）。
- `fill()` 模板用 str.replace 注入（L333-337）：测试 prompt 里若含 `{{X}}` 字样会注入模板变量——低危但存在。
- write_log 落账 9 列中 **old_score/new_score/dimension 恒为 "-"**（L768-769），SKILL.md 的表头承诺与实现有一处 schema 缺口（手补才能填）。

## 3. "测试"是什么（Q3）

不是单元测试，是**端到端真实任务 + 客观检查项 + 盲评**：

- test-prompts.json 自带 4 条（2 dev + 2 holdout），全部 source=real/user（作者自己被问过的真问题），checks 全部可客观核对（"明确说不会对 80 个 skill 挨个实跑"），不含"遵循了工作流"这类过程项。
- 留出集只在验收步跑（run --split holdout），协议明令"不要看着留出集的结果再去改 skill"（防迎合，SkillOpt 依据）。
- checks 留空的主观任务全靠盲评（写作/设计类），如实承认。
- 真账号/发布/花钱任务不入测试集，列"未验证"。

## 4. 棘轮与回滚（Q4）

- 每包有依据的改动**一次改完一起验证**，输了拆包重试（issue #31 依据：逐条改动把 27 个子 agent 拖到跑不完）。
- restore 把被换下文件 stash 到 `replaced/<时间戳>/` 不直接覆盖；`later` 集合把新版多出的文件也移走并提示"如果有用户自己建的，请移回去"——回滚语义完整。
- results.tsv append-only，回滚过的改法不再试（第 0 步先读）。
- 工作目录写 `.gitignore *` 且拒绝放 skills 目录下（防快照副本被当成新 skill 扫出来）——防作弊细节到位。

## 5. v3.1.0 "close verdict loopholes" 修了什么（Q5）

README + v3-evidence 自报四缺陷，与代码对拍全部属实：

| 缺陷 | 修复位置 |
|---|---|
| 一票略好+打平被算成胜 | margin clear/slight + sweep 例外（L599-606, L654-656） |
| 抹路径吃掉产出数据 | scrub tail 正则有界（L236） |
| 缺产出被静默丢弃 | make_pairs 硬退出逐条列出（L268-272） |
| 文件时间露新旧 | utime(0,0)（L296-297） |

另加：硬伤修复不因留出集回滚、计票后打印下一步命令、results.tsv 改由脚本写。**消融判定：这些是真实修复，且有真机红→绿见证（DeepSeek 那轮"一票略好两票平判成胜"是修复前的真实失败样本）**——与本仓 shift-left 红绿纪律同构。

## 6. 证据等级审计（Q6）

| 证据层 | 内容 | 分级 |
|---|---|---|
| 我的一手取证 | 48 blob 字节级 SHA 对拍；arXiv API 三篇标题逐一精确匹配（2608.20614 ACES / 2609.12742 Skill Issue / 2602.12670 SkillsBench） | 一手 |
| 论文数字 | v3-evidence.md 转引（145 skill 相关 0.14 / 947 对 689 正 / 面面俱到型 +0.7 / LLM-judge 46.4% 等） | 二手（标题已核，正文数字未逐条复核） |
| 作者自报真机 | 2026-08~12 六组记录，含**失败与中断**（豆包跑不完、Opus 中断在 417s、自己等待循环写错目录、时间戳写错） | 二手（n=1 靶子、每环境跑一次） |

**自披的局限**（v3-evidence"已知的局限"）：每 skill 仅几条测试只能看出大差异；评委仍是 LLM；触发测试是模拟；论文多为编码/数据任务，主观任务证据更少。README 边界段明写"只有这一个靶子 skill，每个版本每种环境只跑一次…3.1 的数字都来自发布前的候选版"。**诚实度高于常规外部项目，但外推力有限。**

## 7. 与本仓映射（Q7：哪些 Δ>0、哪些本仓更强）

| darwin-skill 机制 | 本仓对应 | 判定 |
|---|---|---|
| 盲评工序机械件（随机 A/B/反序/抹来历/mtime 清零/固定裁决表） | prereg 锁 + 只读探针 + 红绿见证 | 机制细节可借鉴（KB 候选 D1） |
| margin 两档 + sweep 例外 | 自洽≠有效 | 小样本裁决细则可借鉴（D2） |
| 平局归短版棘轮 + 删改移加顺序 | 无证据改动不保留 | 同构，本仓已覆盖 |
| E0-E3 证据分级 + 缺实测不可比 | 一手/二手分级 + 负面断言覆盖律 | 同构；"缺实测不可比"的**显式措辞**可借鉴（D3） |
| fact_claim 事实大于票数 | 一手取证优先 | 同构 |
| 留出集防迎合 | 跨夜 held-out 差分 | 本仓更强（held-out 是真实差分） |
| 触发测试带邻居 skill（ACES：可见 skill 1→20，258→451s） | 无直接对应 | 独立增量（D4） |
| 冻结面/字节锁/判定三值/双闸门 | —— | **本仓更强**（darwin-skill 无等效护栏，其裁决表可被改脚本翻转，无 prereg 锁） |

## 8. KB 候选（待用户 R2 裁定，不自动采纳）

KB-EXT-DAR01..04 已落 `kb_writeback_candidates.json`（+SHA 旁车），kind=external_insight / addressable=false / WEAK_SIGNAL_GRADED，不进判定链；mechanism 互异、经与 KB 518 条既有条目初步去重无同机制重复。

## 9. criteria_results（prereg 八问逐条）

- Q1 闭环真实：机械件 100% 确定性代码，判断件显式 LLM——**通过**。
- Q2 判据：裁决表确定性 + 六道防翻转工序；残余面=评委自报检查项数 + 无沙箱盲评——**通过（带残余面记录）**。
- Q3 测试：端到端真任务 + 客观 checks + 留出集，非单元测试——**通过**。
- Q4 棘轮：快照/stash/results.tsv/防漏快照——**通过**。
- Q5 v3.1 四缺陷修复与代码逐项对拍属实——**通过**。
- Q6 证据：一手可核部分扎实；真机记录 n=1、二手转引——**WEAK_SIGNAL_GRADED**。
- Q7 映射：4 项独立增量候选，6 项本仓同构或更强——**通过**。
- Q8 外部断言一手源：仓库字节（一手）、arXiv 三篇（一手核标题）、论文数字（二手，已如实分级）——**通过**。

## 10. 判定

`verdict = WEAK_SIGNAL_GRADED_INDEPENDENT_INCREMENT`；六字段恒定（verdict_unchanged=True, consumed=False, is_gate_verdict=False, ambient_still_zero=True, enters_verdict=False, never_self_declare_L5=True）；auto_adopt_allowed=false；终局裁定权归用户。
