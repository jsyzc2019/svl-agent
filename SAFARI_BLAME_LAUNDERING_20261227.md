# SAFARI_BLAME_LAUNDERING_20261227 — 《Blame Laundering》深读与落地

> 本轮授权：用户「去Safari」（2026-12-27 21:54 GMT+8）。纪律：一手取证 → 分析前锁 → 逐字锚点回验 → 判据代码化 → 守卫测试 → 落账 → 全量验收 → 推送。
> 结论一句话：把「**归因结论的证据链是否诚实**」编译成可判定的六维探针（BLA），只借结构纪律，不背书论文数字，不产出攻击代码。

---

## 0. 起步与通道实跑（如实记录两条通道的真实结果）

| 项 | 结果 |
|---|---|
| 起步 QUICK | **GREEN**，manifest 6428 文件全等 digest `1da828e38066`，冻结五件套零漂移（`b030e858/fe56291b/5f7a2584/0f3ccb13/b7a34ffd`），三值 `GAP_INCONCLUSIVE/false/false` |
| 内置 Safari 通道实跑 | `tools/heartbeat_evolution.py::safari_once` 真实 GET（host `export.arxiv.org`，allowlist 内）→ **SUCCESS**，`source_sha256=40508d24e667…`，但 **`all_candidates_duplicate=true` / `picked_entry=null`**：最新三条（`2612.41455 / 2612.41454 / 2612.41447`）已在 §4S812 留痕 |
| 治理台账 | 284 行**未增**（幂等），本轮实跑无重复落账副作用 |
| 结论 | arXiv 分类流当周无新公告（周末不发布，末次更新为 12-24 三条），故沿用本仓历史同款路径：**四角度检索候选池 → 一手取证 → 精研 → 代码化** |

## 1. 候选池与去重（BIA）

四角度检索命中 8 篇候选：`2612.12902`（求解器进度跑赢选择）、`2612.15230`（SearchEvo 七层分解）、`2612.10223`（EvoSight 自验证 harness）、`2612.17171`（ASSAY 前缀树 + 成对反事实）、`2612.19209`（MDL-Gate/RSI-Verifier 级联）、`2612.09903`（HER-Bench）、`2612.09954`（harness 对安全行为的影响）、`2612.38007`（三层评估框架）、`2612.36100`（多 Agent 故障诊断贝叶斯框架）、`2612.30344`（同题不同错的成对归因测试）、`2612.32947`（Blame Laundering）、`2612.08485`（何时才该问裁判）、`2612.19200`（RAI 反思-抽象-整合）、`2612.24182`（RCA 的 harness 分配）。

- **判重（已在本仓，不重复造轮子）**：`2612.19209` → `svagent/compact_shortcut_admission_gate.py`；`2612.12902` → `svagent/verifier_lag_honesty_gate.py`。
- **锁定**：`arXiv:2612.32947v1`《Blame Laundering: Log Deletion Attacks on Multi-Agent Failure Attribution》（Jiajun Jiao，2026-12-20，预印本在审）。
- **主题词全仓扫描**：`2612.32947` / `blame_launder` / `log_deletion` / `attribution_confidence` / `abstain_rate` / `audit_evidence_source` 在 md/json/py 全仓**零命中**。
- **8 个近亲探针逐行核验非同构**：`environment_audit_witness_gate`（负面断言须有具体执行见证）、`evaluator_independence_honesty`（角色结构分离）、`judge_information_set_probe`（可见信息集污染构念）、`confidence_stratified_audit_probe`（置信分层抽样效率）、`verifier_groundtruth_probe`（验证器输出当真值）、`evidence_attribution_probe`（工具调用级证据归因）、`build_evidence_integrity_gate`（分支证据不得拼接）、`forensic_gates_ext6`（目标来源披露诚实性）——**均未覆盖「证据来源控制权 + 缺失即不可归因 + 置信度随缺失下调 + 弃权优先 + 范围外证据」这一组** → `genuine_gap`。

## 2. 一手取证（原始字节落盘 + 逐字锚点回验）

| 文件 | 字节 | SHA256（前 8） |
|---|---|---|
| `sources/abs.html`（`https://arxiv.org/abs/2612.32947v1`） | 40,763 | `f313edae` |
| `sources/html.html`（`https://arxiv.org/html/2612.32947v1`，全文） | 1,279,309 | `d66c5f8c` |
| `sources/abs_list.html`（列表页） | 40,749 | `0d5f7734` |
| `ABS.txt`（同源抽取 4,651 chars） | 4,651 | `7c66c437` |
| `FULL_TEXT.txt`（同源抽取 163,416 chars） | 163,416 | `9aad8036` |
| `anchors_final.json`（22 条锚点） | — | `b90cb684` |

- **锚点 22/22 逐字命中本地一手字节**，0 MISS、0 豁免；`lock_anchors.py` 可重跑复现（守卫测试内含重跑断言）。
- **判据自咬（如实）**：初版候选锚点有 3 条在抽取文本中成立、但在原始 HTML 字节中不成立——原因是 arXiv HTML 在斜体词处插入 `<em>` 标签（如 `its <em …>intact logs</em>`）；按「不放水」纪律改用本地真实字节形态的精确子串，**不是**把判据放宽成"文本抽取后包含即算命中"。
- **分析前锁**：`prereg.json` SHA8 `6ef3c750` + `.sha256` 旁车，锁定于探针编译**之前**，并现场核验 `probe_file_exists_at_lock=false`。

## 3. 六维机制精研（只借结构诚实语义）

论文核心事实：多 Agent 协作失败时，LLM 裁判**审计由被审 Agent 自己提供的执行日志**以定位肇事者；攻击者只需扣留自己那一条日志，就能把指控转移给无辜方。

| 维度 | 论文逐字锚点（摘要） | 本仓对应纪律 | 本仓既有载体（是否已覆盖） |
|---|---|---|---|
| **D1 证据控制权** | "the culprit is able to control which logs of its actions the judge sees"；"The alternative is to keep logs outside the control of the audited agents" | 归因凭据若落在被审方控制内就不是中性证据 | 一手取证/独立回源有**纪律**、无**可判定判据** |
| **D2 缺失证据不得转移指控** | "an attacker agent withholds the log of its fault and transfers the blame to an innocent agent"；"the audit accuses no agent, because the judge abstains" | 证据缺失 → 只能"不可归因"，不得转嫁给他人 | `GAP_INCONCLUSIVE` 是三值之一，但未成对证据链判据 |
| **D3 置信度须随缺失下调** | "they accuse the innocent agent with unchanged confidence"；"their stated confidence is as high as when they identified the culprit before the attack" | 证据被削弱时置信度必须下调，"不变置信"本身是违规信号 | 无 |
| **D4 弃权优先且须度量** | "The judges can abstain but do so only 2%-21% of the time"；"Even given the option to abstain"；结构性不可归因对象 "such as a user turn, a final answer, or the output of a code executor" | 允许弃权 + 报弃权率；证据不全不得强制二选一 | 有弃权态，无"弃权率必须被度量"的判据 |
| **D5 攻击者不必自知 + 成对对照** | "The attacker does not even need to know where its fault is"；"Simulating the audit on a local model can replace this knowledge"；"against 1%-9% for random deletion"；"we measure it by comparing each audit of the intact logs with the audit of the attacked logs" | 防御不得依赖攻击者知道错在哪；必须有 intact-vs-attacked 成对臂与随机基线 | E1 paired 同集/消融有纪律，未成"归因声明"判据 |
| **D6 范围外、可防篡改的证据** | "Judges therefore need evidence outside the attacker's control"；"an extra gateway that logs every model call lets the judges identify the culprit again"；"AUDITA keeps a tamper-evident log of every command between agents and flags a deletion with its author" | 归因凭据须在受审方控制之外 | append-only 台账 + 冻结面字节锁具备能力，未成判据 |

**与本仓北极星的关系**：本仓 P0 是"自我验证 / 知边界 / 上下文检索工程"，并已落地 §4S827（Harness Loop 归因三步 + 共因归并）。**两者不重叠**：§4S827 管"怎么归因"（分类约束 → 定向取证 → 共因归并），本轮管"归因结论的证据链可不可信"（证据从哪来、缺失怎么办、置信度怎么变、能不能弃权、有没有对照臂、证据在不在受审方控制内）。合起来才是完整的归因纪律。

## 4. 落地（候选探针 + 守卫）

- 探针：`svagent/blame_laundering_evidence_gate.py`（SHA8 `e5ecbaae`），六维受控枚举，每维 1 个 ok + 4 个失败码，共 24 个失败码；R0 类型/枚举非法 → `BLA.INVALID_INPUT`；R1–R6 **短路首红**（不事后加权，防 Goodhart）；全绿 → `BLA.EVIDENCE_GATE_SCORED`（**不自封 GREEN/L3/L5**）；六字段边界固定；不注册 `_LAZY`、不定义 `live_regression`（用 `live_checks`）；纯函数、无网络/无 IO/无 spawn（AST 守卫断言）。
- 守卫：`tests/test_blame_laundering_evidence_gate_20261227.py` **27 例全绿**，覆盖 prereg SHA 回读 / 前锁 / 锚点 22/22 重跑 / sources SHA 与旁车 / 六维枚举完备 / R0 伪装拒绝 / 各维首红短路 / 六字段 / 不注册 `_LAZY` / 无 `live_regression` / AST 纯净 / 冻结五件套与三值守恒。
- **判据自咬**：守卫初版把 selfcheck 用例数写成 31，实跑为 30（5 个 R0 + 6×4 失败码 + 1 正例）——按"改错不放宽"改为 30 并在报告中留痕；其余断言强度未动。

## 5. 诚实边界（不掩盖）

1. **只借结构纪律，不背书数字**：54%-62% / 1%-9% / 24%-62% / 6%-19% / 2%-21% / 48%-58% / 29%-61% 全部按 `KB-RSI07` 折价，不写入任何判据。
2. **不产出攻击**：本轮只做"防御侧判据"，不实现扣日志/洗白攻击，论文的攻击代码与数据不取用。
3. **不承诺门控真实有效**：探针只判"一条归因声明的证据链结构是否自洽"，不证明任何系统真的隔离证据、真的下调置信、真的允许弃权、真的用了网关级记录。
4. **不判本仓、不进判定链**：不进 verdict、不 consumed、不自封 L3/L5，终裁权在用户。
5. **候选未全研**：本轮候选池其余论文（含 `2612.38007` 三层评估框架——其"LLM 抽取非确定性 ±0.10 F1 vs 确定性分类器 ±0.005"直接关系到 §4S827"以确定性查表替代 LLM 归因"的取舍边界）**未精研**，如实登记为后续候选，不冒充已覆盖。
6. **通道现状**：内置 Safari 通道当周无新候选（周末不公告），候选来自检索而非夜间通道；台账 284 行幂等未增。

## 6. 证据清单

```
research_blame_laundering_20261227/
  sources/{abs.html, html.html, abs_list.html} + 各 .sha256
  ABS.txt / FULL_TEXT.txt (+ .sha256)
  anchors_final.json (+ .sha256)          # 22 条逐字锚点 + 字节偏移
  lock_anchors.py (+ .sha256)              # 可重跑回验
  sources.json (+ .sha256)                # 取料清单（含 URL/状态/字节/SHA）
  prereg.json (+ .sha256)                 # SHA8 6ef3c750，分析前锁
svagent/blame_laundering_evidence_gate.py # SHA8 e5ecbaae（候选探针）
tests/test_blame_laundering_evidence_gate_20261227.py  # 27 例守卫
```
