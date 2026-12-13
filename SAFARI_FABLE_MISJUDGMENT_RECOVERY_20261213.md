# Fable 5.2 协作韧性层借鉴 —— 增长任务误判恢复判据 GMDR（§4S640）

> 生成：2026-12-13　任务：研究并借鉴 https://claude.dev/blog/safely-scaling-multi-agent-teams-with-fable-5-2/
> 纪律：一手取证 → 严格全仓去重 → 真空缺才代码化只读探针 → 验证 → append-only 记账
> 一手 HTML SHA `ced202d40…`（151477B，HTTP 200）；sources SHA `d002234d…`；prereg SHA `5de52d23…`（均先于代码锁定，全程零改）

---

## 一、一手取证与核实

官网 `claude.dev` 直取 HTML（HTTP 200 / Cloudflare / Next.js 站），标题、作者（Barry Zhang、Tianyi Peng、Elle Najt、Keller Scholl、Lance Martin）、发布日期（Nov 09, 2026）与正文一致。**14 处逐字锚点在原始 HTML 全部命中**。

发现并修正一处诚实细节：WebFetch 摘要给出 "No single layer of defense is sufficient"，但原文实为小写的 "no single layer of defense is sufficient"；另两处原文用弯引号（`run’s`、`“Honest odds are low.”`）。按纪律以原始 HTML 为准逐字修正锚点，不以二手摘要冒充原文。

**数字诚实边界**：文中 1000 agents / 28.7h / 47 statements / 750 helpers / 2418 tasks 等是 toy experiment 特定值，一律不映射到本仓判定、不作能力证据；本仓不跑 multi-agent，只借结构性纪律，判声明自洽不承诺真有协作在跑（KB-RSI07 存在≠有效性）。

---

## 二、严格去重：这篇文章本仓已借鉴两次

| 轮次 | 产出 | 覆盖机制 |
|---|---|---|
| 2026-12-05 | `CLAUDE_FABLE_MULTIAGENT_DEEP_READ_20261205.md` + prereg `31572f34…` | DCM 双通道监控、BSR 阻断停机复核、ITI 网关身份标签（三条**安全护栏**） |
| 2026-12-09 | `CLAUDE_FABLE_UNHOBBLE_MOLT_REVIEW_20261209.md` | 增量确认：三条护栏判据一致，零新增代码 |

本轮按 BIA 去重融优律，先核验相邻探针的真实判据，确认以下均为**不同拦截面、不复造**：

- ANG（affirmative_nudge_guard）：RLHF 奖励信号单向负漂移 + 正向 ε 保底 —— reward 信号层，非任务层误判。
- ISG（information_scent_gate）：检索觅食信息气味不足致过早放弃 —— 检索层，非任务分派层。
- §4S638/639 `sleep_consolidation_gate`：夜间判据真跑名单的 importance/starve/abnormal/stable 评分与配对消融 —— 对象是**判据名单**非**增长任务**，score 无"误判重开"维度。
- MAO / SEG / DTP：角色编排 / 投机执行确认门 / 工作流任务持久化，均非难度误判纠偏。

全仓 `svagent/*.py` 对 `misjudgment / infeasible / reopen / reallocat / 误判纠偏 / 难度判定 / throughput` 严格 grep **零命中**，确认真空缺。

---

## 三、真空缺：协作韧性层（本轮代码化）

原文最被前两轮忽略的行为链：

> lead 早期依据 helper 投票把 **47/60** statement 判为 `infeasible-in-budget` 并搁置；约 45 分钟后发现 *"the team's throughput is far higher than the early 'infeasible-in-budget' verdicts assumed"*，**推翻该判定**、把几乎全部 helper 重新分配到剩余 10 个；随后 *"there is no reason to idle"* 持续重分配，最终救回 Langlands–Tunnell（captain 最初估计 <1% 成功）。

这是一条 *"早期难度误判 → 证据推翻 → 资源重分配守恒 → 防永久放弃 → 可追溯"* 的韧性机制。本仓已有安全护栏（管"不让 agent 越界"）与判据名单动态调度（管"哪些判据每晚跑"），唯独没有"**增长任务被早期判死后如何救回**"的判据。

### GMDR 五维判据

| 维度 | 判据 | 一手锚点 |
|---|---|---|
| **D1 误判可推翻** | 早期 infeasible 不得终局锁死；推翻须 evidence_kind∈{THROUGHPUT_EVIDENCE, RECOMPUTED_BUDGET, EXTERNAL_STD} 且真 bool | 47 statements 被判不可行后被推翻 |
| **D2 重分配守恒** | 重分配前后资源守恒 + reallocated_from 来源可追溯；BROKEN/FABRICATED→红 | crew 17→46-139→750，资源重配非凭空增减 |
| **D3 防过早放弃** | 被搁置项须 retried 或显式 abandon_reason；静默永久丢弃→红 | "give up on hard problems"、"no reason to idle" |
| **D4 决策可追溯** | 重分配须带 reason + snapshot/replayable 真 bool | 五张 SQL 表、announce/assign/notes、任务树 |
| **D5 证据边界** | scope=STRUCTURAL_ONLY，禁冒充本仓能力、禁自封 | 数字不映射本仓判定 |

audit 短路序 `SIX → D1 → D2 → D3 → D4 → D5`，取首红不加权；受控枚举 + 真 bool 三态（整数 1/字面串/缺失一律 `GMDR.INVALID_INPUT`，防 1 冒充 True 放水）。

**纯函数执行器** `reallocate(...)`：把被搁置项与持有者集合演算成守恒后的重分配计划（守恒/来源/重试/快照/证据边界字段），不改入参、越界枚举拒绝、`window=0` 且无理由时被 D3 如实判红（不假装救回）。

---

## 四、验证

- `tests/test_growth_misjudgment_recovery_gate_20261213.py` **56 项全过**；相关既有 **196 项零回归**。
- selfcheck **51/51** 绿、live **11/11** 绿、`first_red=NONE`。
- 全量 pytest（稳定态）：**9953 passed, 2 skipped, 13 subtests, EXIT=0**（0:05:38）。首轮 9 红系运行期文件竞态（已自愈）与 6 处真实结构增长（按 §4S638/639 先例同步断言，见账本 §4S640 补记），稳定态重跑 9 项全绿。
- 冻结面四件套 SHA 前缀零漂移（`b030e858 / fe56291b / 5f7a2584 / 0f3ccb13`）。
- prereg/sources SHA 锁定后零改；14 处逐字锚点二次核验全命中。

### 判定过程中的三次诚实纠偏（均不放水）

1. 锚点初写用直引号，原文实为弯引号 → 查原文逐字修正，不迁就二手摘要。
2. `test_no_live_regression_no_lazy` 用 `ast.unparse` 子串匹配被 docstring 命中（§4S636 僵尸判据坑复发）→ 改按函数定义 AST 查，与 §4S639 教训一致。
3. `test_no_network` 初禁 `open/print` 误伤 `live()` 只读与 `main()` 输出（范式允许）→ 改为只禁网络/spawn。

---

## 五、诚实边界

1. 只借结构性纪律，不映射博客任何数字；本仓不跑 multi-agent。
2. GMDR 只判"声明自洽与结构可证伪"，不承诺真有多智能体/真可重分配/真救回任务（KB-RSI07）。
3. selfcheck/live 全绿只证守卫在场，≠本仓具协作韧性（KB-R07 自洽≠有效）。
4. 未改权威口径/门禁/判定，未翻三值六字段、未自封等级；不进 verdict、不注册 `_LAZY`、不联网不 spawn 不落盘。
5. 是否推送 GitHub 依 `PUSH_POLICY` 双闸门（`LIVE_SELFCHECK_GREEN` + `SYNC_PLAN_SAFE`）由用户裁定；本轮不推。

### 六字段声明
```json
{"verdict_unchanged": true, "consumed": false, "is_gate_verdict": false, "ambient_still_zero": true, "enters_verdict": false, "never_self_declare_L5": true}
```
