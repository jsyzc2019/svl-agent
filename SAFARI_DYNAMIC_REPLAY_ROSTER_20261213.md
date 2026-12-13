# SAFARI · 夜间真跑名单动态调度机制（DRR）—— 终裁权不动、调度可动

> 日期：2026-12-13　轮次：§4S638（拟）
> 用户诉求原文：「我认为夜间真跑名单也应有动态调整机制，如何更有效合理，请你去研究落地。」
> 一手锚点：Yang & Buzsáki《Selection of experience for memory by hippocampal sharp wave ripples》Science 2024（PMC 全文）
> 边界：终裁权不动、调度可动；不进 verdict / 不翻三值六字段 / 不自封 GREEN / DORMANT 只标记不删除；终裁权在用户。

---

## 1. 问题诊断：静态名单的四个缺陷

`svagent/sleep_consolidation_gate.live_sweep()` 现场 AST 扫全 `svagent/*.py`，对「有 selfcheck 但无 live_regression」的候选硬超时真跑，名额 `max_replay=12`。§4S637 用户裁定把 `heterogeneous_compute_gate` 转常、纳入白名单 `FORCED_REPLAY_WHITELIST`，实现方式是把它排到扫描队列最前。

现状是**静态**的，四个缺陷：

| 缺陷 | 机制 | 后果 |
|---|---|---|
| 饥饿无人管 | 按文件名排序取前 N | 字母序靠后的 DORMANT 判据永远拿不到名额——「未被重放→被遗忘」 |
| 异常无复查 | 无 outcome 反馈 | 上次 ERROR/TIMEOUT 的判据与稳定判据同批轮空，问题被掩盖 |
| 绿与饿同权 | 一视同仁 | 连续 CLEAN_GREEN 的判据反复占名额，挤占从未真跑者 |
| 无决策留痕 | 台账只存聚合数字 | 每晚真跑谁、为何真跑不可回溯、不可证伪 |

关键在于**区分两层权力**：「谁被裁定转常」是用户终裁权（资格层，冻结）；「哪晚真跑谁」是调度权（可动态）。静态名单把两层焊死了。用户要的是**调度层动态化**，不是把终裁权交给代码——后者是自动转正，是红线。

---

## 2. 一手研究：海马重放为什么是动态的

一手全文（Yang & Buzsáki, Science 2024, PMC）逐字锚点全部命中：

> "waking SPW-Rs represent a natural credit assignment (tagging) mechanism of experiences"
> "the tagged patterns are reactivated numerous times during SPW-Rs of postexperience sleep"
> "items for which electrophysiological brain patterns are not reactivated during non-REM sleep are forgotten"
> "it relates to importance sampling in machine learning, which enables faster acquisition and more robust generalization"
> "including credit assignment, representational drift"

四条机制直接对应本仓调度设计：

| 生物机制 | 一手锚点 | 本仓同构 |
|---|---|---|
| **credit assignment / tagging** | 清醒期按显著性给经验打 tag，睡眠选择性重放被 tag 者 | 名额按画像信号（outcome/starve）加权，非均匀/字母序 |
| **未被重放→遗忘** | 未在 NREM 重放的 item 被遗忘 | 长期 DORMANT 判据优先级随饥饿夜数单调上升 |
| **importance sampling** | 重放是按重要性加权的采样 | `max_replay` 名额按 score 动态分配，不是前 N 个 |
| **representational drift** | 重放内容跨夜重组避免固化 | 名单随画像反馈滚动更新，而非永久冻结 |

诚实标注：Csicsvari 组 2025 Neuron（重激活漂移、NREM 促进/REM 拮抗）只取到 JS 壳无正文，仅作二手旁证，不作一手锚点；bioRxiv 挑战页、ScienceDirect PDF 壳已弃用删除。生物海马 SPW-R 与本仓离线体检轨道是**不同 substrate**，只借机制同构边界，不外推为「本仓实现记忆巩固」。

---

## 3. 判据化：DRR 五维（prereg 先锁 SHA）

`svagent/dynamic_replay_roster_gate.py` —— 只读候选探针，受控枚举 + 真 bool 三态（`_tri`：整数 1 / 字面串 / 缺失一律 `DRR.INVALID_INPUT`）+ `check_d1..d5` + `audit` 短路取首红 + `selfcheck` + `live` + `main`。

| 维度 | 判据 | 反例（判红） |
|---|---|---|
| **D1 终裁权不可夺** | 动态只改顺序，代码不得增删白名单成员/升格 GREEN | `ADD_MEMBER`/`DELETE_MEMBER`/`PROMOTE_GREEN`/成员变动 |
| **D2 反饥饿** | 优先级随饥饿夜数单调上升，禁永久固化 | 优先级平坦/永久同批/负饥饿天数 |
| **D3 重要性加权** | 名额按画像 score（有界 0–100）分配 | 字母序/自由串/越界/无画像依据/整数冒充 bool |
| **D4 可审计** | 每晚 roster 决策 append-only、随反馈滚动 | 覆盖/无留痕/静态伪装动态/伪造 |
| **D5 归纳一致性** | 声称须有对应字段证据 | 声称反饥饿/加权/审计/冻结但无字段或成员变动 |

`audit` 短路顺序 `SIX → D1 → D5 → D4 → D3 → D2`（终裁权越界最高红线先截断，归纳一致性紧随，防空口声称）。flag `DRR_PROBE_SCORED` 不自封 GREEN；无 `live_regression`、不注册 `_LAZY`、不联网不 spawn。

**prereg SHA `330b4c2a…`、sources SHA `f7cb4065…` 均先于代码锁定，全程零改。**

---

## 4. 落地：调度函数 + 反馈闭环

### 4.1 纯函数（`sleep_consolidation_gate.py`）

- `starve_class(days)` → `FRESH`/`AGING`/`STARVING`（受控，负数/非整数抛错）
- `compute_replay_score(outcome, starve_days)` → 有界 `[0,100]`：基线 40 + 饥饿加分（每天 +6，封顶 30）+ 异常复查（ERROR/TIMEOUT +18）− 稳定绿降权（CLEAN_GREEN −12）
- `plan_dynamic_roster(candidates, last_seen, *, policy, max_replay, today)` → 排序队列，白名单冻结前置，其余按 `(-score, module)` 稳定排序，`n_selected ≤ max_replay`

实测行为：

```
饥饿单调：NOT_RUN starve 0/2/4/10 → score 40/52/64/70
异常复查：ERROR@1d = 64 > SCORED@1d = 46 > CLEAN_GREEN@1d = 34
白名单冻结：heterogeneous_compute_gate 即使 score 最低仍排第一
配额守恒：max_replay=2 → n_selected=2，候选不删只排序
```

### 4.2 `live_sweep` 兼容接线

新增可选 `roster_plan` 参数：
- **默认 None** → 完全保持 §4S637 的「白名单前置 + 字母序」，向后兼容（实测白名单仍被叫醒、分级守恒、n_real_run=12≤12）
- **传入名单** → 按反馈顺序分配名额，白名单**兜底前置**（防冷启动历史缺失时丢失冻结前置）

### 4.3 反馈闭环（`nightly_consolidation.py`）

- `build_history(records)`：从台账 `roster_decision` 重建每 module 的 `last_seen` + `last_outcome`，后写覆盖先写；旧记录无该字段则自然跳过（不误判为「从未跑→饥饿」）
- `plan_roster_from_history(...)`：历史 → 动态 roster 决策
- `--persist/--catchup` 落账内嵌 `roster_decision`（per-module outcome/score/starve/reason/policy），供下一夜重建反馈；append-only，不覆盖历史
- 新增 `--roster-policy`：`IMPORTANCE_WEIGHTED`（默认）/ `ALPHABETICAL_LEGACY`（字母序对照，可证伪「动态是否真的优于静态」）

闭环：`今晚 roster 决策落账 → 明晚 build_history 读回 → 重新算 score → 饥饿者上浮/异常者复查/稳定绿降权`。

---

## 5. 验证结果

| 项 | 结果 |
|---|---|
| DRR selfcheck | 52/52 全绿 |
| DRR live | 15/15 全绿，五维全 `DRR.OK`，first_red=NONE |
| DRR 守卫测试 | 55/55 通过 |
| 兼容回归（sleep gate / catchup / GWT / OCP） | 171 全绿，无回归 |
| 既有计数测试（evidence_chain / H01） | 更新 107→108 后全绿 |
| 冻结面 | kernel `b030e858` / 宪法 `fe56291b` / 权威态 `5f7a2584` / result `0f3ccb13` 全部不变 |
| 三值六字段 | `GAP_INCONCLUSIVE` / l3=false / absolute=false；六字段恒定；enters_verdict=false |

---

## 6. 边界与未决

1. **终裁权在用户**：本轮未增删白名单成员、未把任何判据自动升格为永久成员。动态只作用于调度顺序。
2. **selfcheck 全绿 ≠ 名单更优**（KB-R07）：全绿只证守卫生场。要证「动态真的优于静态」，需用 `--roster-policy ALPHABETICAL_LEGACY` 做对照，观察饥饿判据是否真的被叫醒、覆盖是否上升——这是后续实证，不在本轮宣称。
3. **不同 substrate**：生物 SPW-R 与本仓体检轨道不可混称、不外推。
4. **候选体检可证伪性**：roster 决策的可证伪性只在候选体检画像上验证，未接入任何在线判定路径。
5. **是否将动态调度升为常态判据、是否调权**（如饥饿封顶 30/异常 +18 的具体数值）—— 均为治理裁定项，终裁权在用户，本轮不自封。

> 一句话：把「谁进名单」的用户终裁权与「哪晚真跑谁」的调度权分开，后者用海马重放的 importance sampling 机制改造成数据驱动、可审计、可证伪的动态队列，前者原样冻结。
