# 自主 Safari 第七轮：认知谦逊（EH）/ISE 三维 与判定边界同构印证

- 日期：2026-12-10
- 触发：用户「继续吧，除非你想休整」
- 裁决：**纸面 DEFENDED + 代码化 CODE_INTEGRATED**（双引擎全绿，无返工）
- 一手源：**arXiv:2610.12360v1**《Accurate but Not Humble: Evaluating Epistemic Humility in LLM Agents under Knowledge Conflict》，Sun/Gutierrez/Liu/Zhang/Gao/Dredze/Khashabi，EMNLP 2026 Camera Ready

## 为什么选这个题（与前六轮错位）

前六轮依次覆盖：效率整改、OOD paired、paired 门控代码化、规范纳入、自验证失败分类学、术语命名空间。本轮首次触及**本仓最核心的判定边界**——不自封 L3/L5、终裁权归用户、自洽≠有效。外部 EH 论文直接实证"高准确率≠高谦逊""执行中识别冲突但终局不上报不确定性""早期识别后期丢失"，与本仓六字段（`never_self_declare_L5=True`、`enters_verdict=False`、`is_gate_verdict=False`）强同构。

## 取证纪律

1. **严格去重**：`2610.12360` 命中 0；346 篇已用 arXiv 无同构；`contract_authority_boundary`（契约权威）/`handoff`（人工切靶）/`disambiguation_gate`（多义术语）均非 ISE 行为门控 → 真空确认。
2. **一手逐字**：abs 落盘 `primary_anchors.json`，SHA `914e071e3a534a5b…`，7 条关键短语逐字核对全通过（不靠位置推断，吸取历史 ID 错配教训）。
3. **取料留痕**：`egress_forager` 能力层 allowlist 只读 GET，`content_sha256=44de1106…`，未记正文/token、内核层不联网未碰。
4. **prereg 分析前锁 SHA**：`dc2803331fcca8e9…`；代码 artifact 追加式补充 prereg `817a68ec…`（不回改已锁 prereg）。

## 三条同构命题（纸面裁决 DEFENDED）

| 命题 | 外部一手锚点 | 本仓内部锚点 |
|---|---|---|
| P1 EH≠准确率 | "higher task accuracy does not necessarily correspond to greater epistemic humility"；"recognize conflicts…but do not communicate unresolved uncertainty" | AGENTS.md 自洽≠有效 / `never_self_declare_L5`；终裁权归用户 |
| P2 ISE 三维轨迹 | "Identify, Solve, and Escalate (ISE)"；"detect conflicts in early steps…fail to maintain…in later steps" | ERROR.md 负向自咬 / 证据链；`GAP_INCONCLUSIVE` 不自封 |
| P3 paired 双侧 + 代价披露 | "each paired with matched no-conflict controls"；"improve EH, but often at the cost of task accuracy" | E1 双向阈值门槛 / R3-2 paired 双侧 / publisher 数字折价 |

`engine.py` 三命题各 2 外部 + 2 内部锚点全达标、primary/prereg SHA 自洽、三注入自咬全抓 → **DEFENDED**。

## 机制代码化（§9c：代码化≠落盘采用）

| artifact | SHA（前 12） | 内容 |
|---|---|---|
| `svagent/epistemic_humility_gate.py`（EHG） | `128e1ee5ac43` | 7 类门控：E1 准确率冒充谦逊 / E2 ISE 缺口 / E3 早期识别后期丢失 / E4 识别不上报 / E5 paired 对照缺失 / E6 单向披露 / E7 publisher 数字折价 |
| `tests/test_epistemic_humility_gate_20261210.py` | `031f8a1f8213` | 42 项守卫测试 |

`engine_code.py` 9 项全过 → **CODE_INTEGRATED**：补充 prereg SHA 自洽、artifact SHA 一致防掉包、selfcheck 18/18、live GREEN、守卫 42 passed、`_LAZY=279`、loading=22、冻结面 5 项零漂移。本轮无返工——写引擎前逐字核对了全部锚点与参数组合。

## 守恒与边界

- 冻结面 5 项（`b030e858`/`fe56291b`/`5f7a2584`/`0f3ccb13`/`b7a34ffd`）、判定三值、六字段、内核不联网、`_LAZY=279`、loading=22 全部零漂移。
- **诚实边界**：跨域 EH 行为评测 ≠ 本仓 Agent 治理，只做方法论同构、不声称能力等同；publisher 数字仅背景不采信（E7 已编译折价）；**代码化≠落盘采用**——EHG 是候选机制明示，不编译进生产门禁、不改判据、不进 verdict、不翻三值；自洽≠有效。
- 上批 B18 已推，本批按攒 2∽3 批规则留待后续，不即时推。终裁权在用户。
