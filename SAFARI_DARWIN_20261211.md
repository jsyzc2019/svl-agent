# Safari 借鉴报告：darwin-skill 达尔文.skill 3.0（alchaincyf/darwin-skill）

- 日期：2026-12-11
- 材料：https://github.com/alchaincyf/darwin-skill（MIT，head `58ec983f`，2026-12-08，stars 7264 快照折价）
- 一手取证：`audit_darwin_20261211/sources.json`——SKILL.md `7adf42df`/26130 字节、scripts/darwin.py `cabda383`/21394 字节、README.md `8cc51cd3`/16643 字节、references/v3-evidence.md `fd628233`/8405 字节，全部 curl 原始字节（二进制级指纹）；prereg 编译前锁 SHA `a0801232`
- 取证分级：S1-S4 全部 curl 二进制级指纹，逐字锚点均经脚本校验逐字命中原始字节文件；GitHub 首页 WebFetch 仅交叉核对不单独取证。下载中途一次 SSL timeout 已重试成功。

## 1. 为什么选它（严格去重）

召回（§9d）：ratchet / 棘轮 / 留出集 / held-out / skill evolution / 行为评估 / 平局归短 / tie shorter / single editable / independent judge / human in the loop / autoresearch / 证据等级 E0 共 13+ 概念——多数 **n=0**；`盲评` n=1 命中 `llm_capability_probe`（异厂模型事实盲评能力，与 darwin 的 skill A/B 盲评裁决非同构）。

逐字扫描（负面断言覆盖律）：ratchet 3（verifier_collapse_probe 的 Double Ratchet + 治理文档）、single editable 2-3（治理文档）、盲评 27（judge_* 系列）、held-out 67、留出集 16、E0 42、E3 45、实跑 19、behavioral 13；行为棘轮 / 平局归短 / 裸模型 / no-op baseline 全 0。

相邻探针核验（避免重复造牙，这是本批关键）：
- `skill_lifecycle_honesty` + `skill_admission_calibration`：技能 trial/active/stable/retired 四态生命周期 + 准入校准——`VERIFIER_COLLAPSE_DEEP_READ` 明注"Ratchet 技能生命周期 已覆盖 RD-3，不重造"；
- `evaluator_independence_honesty`：judge 降级 advisor / 确定性门禁不可覆盖 / frozen holdout canary / evaluator-improver 分离——已覆盖 darwin 的评委独立与留出集冻结；
- `judge_information_set_probe` 等 judge_* 系列：评委信息集隔离、不变性、一致性——已覆盖盲评去线索底层能力；
- `improver_gain_controlled_honesty` + `gain_attribution_probe`：增益受控对照 + 归因——已覆盖"对裸模型增益"的受控思想；
- `verifier_collapse_probe`（Double Ratchet）：verifier + lifecycle 双层保留 lift，主题是验证者坍缩，非 darwin 的平局归短裁决表。

**结论**：棘轮四态裁决（尤其"平局归短"）、行为棘轮与读评分层解耦、E0-E3 执行证据等级报告、先问有没有用——四个维度是真新增量，非重复造牙。

## 2. 精读结论：它把"Skill 优化"做成只能向前转的棘轮

README 定调：受 Karpathy autoresearch 启发，把自主实验循环从模型训练搬到 Skill 优化，"一个只能向前转的棘轮"。核心循环：**评估 → 改进 → 实测验证 → 人类确认 → 保留或回滚**。v3.0（2026-11）的关键变化是棘轮从"评委读文档投票"升级为"评委盲评实跑产出"。与本仓 §9c-§9g（一手取证 / 判据自咬 / 自洽≠有效 / 人在回路终裁）高度同构。

### 棘轮四态裁决（D1）

`darwin.py tally` 原文裁决表（主 agent 不参与掂量）：

| 盲评结果 | 裁决 |
|---|---|
| 严格更好（win>lose），检查项没倒退 | `keep` |
| 打平且新版更短 | `keep`（平局归短的那版） |
| 打平但没变短 | `revert`（没有证据的改动不保留） |
| 更差 / 检查项倒退 | `revert` |

- **检查项倒退一票否决**：即使 win>lose，只要检查项倒退就 revert。
- **平局归短**：每次"差不多就留着"都在让 skill 变长，而长了反而没用（SkillsBench +0.7 vs 精简 +19 点）。
- **分歧复跑**：胜负只差一条且评委有分歧时，那几条两版各重跑一次再裁——"单次运行的波动足以翻盘"。
- **不用绝对总分当棘轮**：换评委总分能摆 ±8；总分只做粗排，裁决看 tally。
- **事实大于票数**：评委提出可核实事实性指控时先验证，成立则以事实为准不看票数。

映射本仓：判据自咬、一手取证、"没查到≠没有"、不靠自评分封等级——脚本按固定规则裁决而非掂量，同构。

### 行为棘轮与读评解耦（D2）

SKILL.md 原文：

> 3.0变的是棘轮量什么：2.x让评委读两版SKILL.md投票，3.0让评委盲评两版skill跑出来的产出。
> 所以3.0的规矩是：读评只用来找毛病，保留还是回滚由实跑决定。

9 维 rubric（总分 100）在 3.0 降级为**诊断和排序**工具；去留只认 E2 实跑盲评。实测表现（23 分）由实跑换算，"没跑E2就没有维度8的分数，总分标注「缺实测，不可比」，不许用推演代替"。依据：NVIDIA/ACES 实测读文档评分与实跑增益相关系数 −0.02/−0.03、JetBrains/Skill Issue 按"看起来完整"选出的文档行为最差。

映射本仓 KB-R07 自洽≠有效：读起来自洽 ≠ 跑起来有效；evaluator_independence 的 judge 降级 advisor 同构。

### E0-E3 证据等级报告（D3）

| 等级 | 含义 | 用途 |
|---|---|---|
| E0 体检 | 脚本读文件、不花 token | 格式/路由/体积/引用/安全硬伤 |
| E1 读评 | 独立评委 9 维读 SKILL.md | 先改谁、毛病在哪 |
| E2 实跑 | 独立 agent 照 skill 干活、盲评产出 | 有没有用、改动留不留 |
| E3 真机 | 在真实操作环境跑一遍 | 可交付 |

> keep或revert至少要E2。操作真实系统的skill（填表、发布、控制设备）没到E3，报告里必须写「未在真实环境验证」。

每结论固定三段：**已验证 / 未验证 / 剩余风险**。映射本仓 L7 证据链分级、一手/二手分级、诚实边界（不臆造、折价自述数字）。

### 先问有没有用（D4）

> 进化之前先让带 skill 的 agent 和裸模型各跑一遍。裸模型已经会的，告诉你这个 skill 在这些任务上看不出价值；帮倒忙的，先删再说。
> 裸模型一次就能做对的题，测不出skill的价值。

映射本仓 improver_gain_controlled_honesty / gain_attribution 的增益受控——但 darwin 多了"裸模型已会→标无可证价值""帮倒忙→先删/收窄"这两个前置决策，本仓相邻探针未直接判这两条。

### 人在回路

三处 🔴 暂停：测试集确认、基线评分卡与方向确认、每个 skill 进化完的人审 diff（尤其涉及 shell/git/凭证/发布）。映射本仓终裁权归用户、推送双闸门。

## 3. 与本仓 §9c-§9g 的同构映射

| darwin 机制 | 本仓同构锚点 | 判据 |
|---|---|---|
| 棘轮四态裁决 + 脚本 tally 不掂量 | §9c 判据自咬/一手取证 | 平局未短 keep 即红；总数裁决即红 |
| 行为棘轮量产出不量文档 | KB-R07 自洽≠有效、事实与推断分离 | 仅读评 keep 即红；缺实测未标注即红 |
| E0-E3 + 已验证/未验证/剩余风险 | L7 证据链分级、诚实边界 | 低等级 keep 即红；真机缺 E3 标注即红 |
| 先问有没有用（裸模型对照） | improver_gain_controlled / gain_attribution | 无裸基线即红；帮倒忙不删即红 |
| 平局归短 + 体积增长要失败证据 | 不放水、精简、改工具不改规则 | 平局短版才 keep |
| 事实大于票数 | 判据自咬、一手/二手分级 | — |
| 人在回路三处暂停 | 终裁权归用户、推送双闸门 | — |

## 4. 交付物

| 文件 | 内容 |
|---|---|
| `svagent/darwin_skill_gate.py` | DAR 候选探针，4 维度机制代码化：ratchet_verdict / behavioral_ratchet_decoupling / evidence_grade_report / ask_if_useful_first；5 受控枚举；六字段真 bool 恒等；selfcheck 28 shots + live 全绿，18 类反例必红 |
| `tests/test_darwin_skill_gate_20261211.py` | 51 项可证伪守卫（含一手 SHA 完整性 + 逐字锚点 + 冻结面 + _LAZY 22 守恒） |
| `audit_darwin_20261211/` | sources（S1-S4 二进制级指纹 + 逐字锚点逐字校验）/ prereg（编译前锁 `a0801232`）/ result（带顶层 verdict） |
| 本报告 | 精读结论 + 同构映射 + 诚实边界 |

## 5. 自我纠错（如实记录）

守卫用例 `test_d1_side_data_mismatch` 原构造 `win=1/lose=2/verdict=keep`，探针先命中 `WORSE_NOT_REVERTED`（短路顺序正确、非缺陷）。按"改测试不放水"改为 `verdict=revert`（与 expected 一致、仅 side 背离）才走到 side_ok 检查。探针逻辑不动。

另承袭 §4S609 教训：新建 `result.json` 已带顶层 `verdict=CODE_INTEGRATED_CANDIDATE`，避免污染内核真实数据探针（question_marks / gap_clusters）。

## 6. 诚实边界

- 候选探针代码化 ≠ 落盘采用生产机制（§9c）：不进 verdict、不编译门禁、不翻三值六字段、不自封 GREEN、不注册 _LAZY、不联网、不 spawn。
- 自洽≠有效（KB-R07）：selfcheck 全绿只证明可证伪守卫在场，不等于机制已被生产采用。
- 被引论文与作者自述数字（−0.02/−0.03、+19/−0.7、33 次、体积 −31%）与 stars 7264 为快照/自述，按 KB-RSI07 折价，只取结构纪律、不取数字为判据。
- SkillOpt / ACES / Skill Issue / SkillsBench 等被引论文**未逐字精读原文**，只按 darwin 文档转述借鉴，不臆造论文细节。
- 软描述编译为受控枚举/真 bool 是解释性离散化，离散边界如实标注。
- S1-S4 全为 curl 二进制级指纹；GitHub 首页 WebFetch 仅交叉核对不单独取证；逐字锚点经脚本校验全部命中原始字节。
- 终裁权始终在用户。
