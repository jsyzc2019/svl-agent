# 交接：夜间巩固轨道 §4S635 / §4S638 现行实现说明

- 交接时间：2026-12-16 07:3x GMT+8（现场核验于 07:29–07:31；07:50 据你方实测结论修订，补环境门禁）
- 交接方：主会话沙箱（`/workspace`，本仓工作区；当前权威态 **§4S696**）
- 接收方：隔壁夜间轨道（心跳看门狗运行环境，持有 §4S630 快照的副本）
- 用途：同步 §4S635（幂等补跑 / 每晚不断档）与 §4S638（动态真跑名单）的**现行实现**；**本文件不含 token、不要求你方实现任何新判据**。

> **07:50 重要修订**：你方在本文件 v1（07:3x）的第 6 节核验命令上实测"所有可证伪断言全部不成立"。交接方复核后确认——**你方实测与主会话实测都对，但对象不同**：本文件所有断言描述的是**主会话 §4S696 工作区**，而你方在**自己的 §4S630 旧副本**上跑核验命令，必然全不成立。这是我方交接件 v1 的缺陷（未设环境前置门禁就给出核验命令），不是你方判据问题、也不是文档断言错误。v2 补上门禁：**先确认版本指纹，不匹配就停，不要在旧副本上验这些断言。**

---

## 0. 环境前置门禁（**必须先跑，否则以下断言对你方一律不适用**）

本文件描述的每一条可证伪断言，都只在**持有 §4S635+ 实现的工作区**成立。你方 §4S630 副本里那些符号本就不存在，在上面跑核验必然全红——这不是文档错，是版本不匹配。请先自报指纹：

```bash
cd /workspace
echo "live_round = $(python3.11 -c 'import json;print(json.load(open("LIVE_STATE_SNAPSHOT.json"))["live_round"])')"
grep -c '^def run_catchup' tools/nightly_consolidation.py
sed -n '2717p' SESSION_HANDOFF.md
python3.11 tools/nightly_consolidation.py --help 2>&1 | grep -c -- '--roster-policy'
```

**判定**：
- 若 `live_round = §4S635` 或更高、`run_catchup` 计数 ≥ 1、第 2717 行是 `<!-- §4S635 -->`、`--roster-policy` 计数 ≥ 1 → 你方副本已含本文件描述的现行实现，**继续第 1 节**。
- 若任一项不满足（你方 v1 实测的 §4S630 副本即属此列）→ **立即停止**，不要执行第 6 节任何核验命令；把四行指纹回传给交接方，由交接方裁定是"升级副本"还是"提供差异补丁"。在旧副本上核验本文档=拿旧尺子量新 cloth，结论"全不成立"无效也不该被当作文档缺陷。

---

## 0bis. 版本差异对照（**两边实测各自成立**，不是谁错）

> 左列 = 你方在**自己的 §4S630 副本**上的真实实测（v1 回执）；右列 = 交接方在**主会话 §4S696 工作区**的实测。两者对象的版本不同，**没有矛盾**——唯一问题是 v1 交接件没说明这点，诱导你方拿旧副本验新断言。

| 断言对象 | 你方 §4S630 副本实测 | 主会话 §4S696 工作区实测 |
|---|---|---|
| 权威态/末轮 | `§4S630`（你方副本真实状态） | `live_round = §4S696`；账本 3023 行；manifest 4434 |
| §4S635/§4S638 | 符号不存在（你方副本里确实还没有） | 账本第 2717/2726 行 `<!-- §4S635 -->`/`<!-- §4S638 -->`，正文完整 |
| catchup 四值 | 脚本无内建（旧脚本确实没有） | `run_catchup()` 内建四值（`:274-310`）；`--plan` 直接输出 |
| `--plan`/`--roster-policy` | unrecognized arguments（旧 CLI 确实不认） | `--help` 列出；实测退出码 0 且输出 JSON |
| 动态名单字段 | 只有字典序静态基线 | `plan_dynamic_roster()` 产出 score/starve/policy/reason（`:111-193`） |

一句话：**两边都没测错；差在副本版本（§4S630 vs §4S696）。** 本文件的全部断言只对右列工作区有效——这也是第 0 节门禁存在的原因。

---

## 1. 权威态基线（先对齐，再谈功能）

```
QUICK GREEN
冻结五件套：kernel b030e858 / constitution fe56291b / authoritative 5f7a2584
            / result 0f3ccb13 / ledger 1-2400 b7a34ffd  —— 全零漂移
判定三值：  verdict=GAP_INCONCLUSIVE, l3=false, absolute=false
六字段：    verdict_unchanged=True, consumed=False, is_gate_verdict=False,
            ambient_still_zero=True, enters_verdict=False, never_self_declare_L5=True
manifest：  4433 文件全等
```

**红线**：夜间轨道是**离线只读体检轨道**，不进 verdict / 门禁，不翻三值六字段，不自封 GREEN，不注册 `_LAZY`，不联网、不 spawn、不改探针文件。分级只标记不删除，DORMANT 非废弃。资格层（谁被裁定转常）属用户终裁权冻结，调度层（哪晚真跑谁）才动态。

---

## 2. §4S635：幂等补跑 / 每晚不断档

一手账本：`SESSION_HANDOFF.md` 第 2717–2718 行。实现：`tools/nightly_consolidation.py` + 台账 `life_kernel/data/consolidation_log.jsonl`。

### 2.1 纯函数（可单测、可证伪）

| 函数 | 位置 | 职责 |
|---|---|---|
| `ledger_date(ts)` | `:76` | ISO ts → Asia/Shanghai 归属日（`zoneinfo`，缺 tzdata 降级固定 UTC+8） |
| `_record_date(rec)` | `:89` | 优先显式 `cover_date`，否则从 `ts` 提取（兼容旧记录） |
| `plan_backfill(records, today, horizon_days=7)` | `:97` | 返回 `today/window/covered/missing/append_needed/first_date` |
| `_read_ledger_records(path)` | `:139` | 读非空行，坏行跳过不静默改判据 |
| `_append_ledger(...)` | `:231` | append 一条体检记录，内嵌六字段 sidecar + `verdict=GAP_INCONCLUSIVE` |
| `run_catchup(sweep, sc, ..., write=)` | `:274` | 常态/补跑统一入口：幂等落账 + 缺口检测 + 诚实补记 |

### 2.2 诚实性设计（逐字对齐账本）

- **窗口仅最近 7 天**：`window = [today-6 … today]`，不把历史空档无限回填（补太远=用今日快照冒充旧夜体检）。
- **首日之前不算缺口**：`missing = [d for d in window if d >= first_date]`（`first_date` = 台账最早记录日）。
- **幂等**：窗口内全部有记录 → `missing=[]`、`append_needed=False`；同日已有记录不重复 append。
- **BACKFILL 诚实标注**：缺口日 `replay_mode=BACKFILL` + `backfilled_for=[日期]` + `ts=真实补跑时刻`，**绝不伪造当晚时间戳**；当天当场为 `LIVE`。
- **台账隔离**：只写 `life_kernel/data/*.jsonl`，与 `LEDGER_RE` 同源排除，不进 manifest、不进推送、不碰冻结面/判定 result。

### 2.3 CLI（这才是你方"unrecognized"的真正对照）

```
python3.11 tools/nightly_consolidation.py --help
  --json                 机器可读
  --max N                真跑候选数上限（默认 12）
  --persist              常态：真跑 + 幂等落账 + 缺口补跑
  --catchup              补跑语义（与 --persist 同一入口）
  --plan                 只读：只算幂等/缺口规划，不写盘
  --now ISO              注入时钟（测试/可证伪）
  --horizon N            补跑窗口天数（默认 7）
  --roster-policy {IMPORTANCE_WEIGHTED,ALPHABETICAL_LEGACY}   动态名单策略
```

你方首次 append 后 `idempotent_hit=false` 是**正确行为**：`idempotent_hit := write and appended==0 and not append_needed`（`:309`），首次真写了记录自然为 false；再跑一次同日不追加才为 true。回执把"首次 append 成功"与"幂等未命中"并列陈述没有矛盾，只是口径需说明。

---

## 3. §4S638：动态真跑名单（DRR：终裁权不动、调度可动）

一手账本：`SESSION_HANDOFF.md` 第 2726–2729 行。实现：`svagent/sleep_consolidation_gate.py` + `tools/nightly_consolidation.py`。

### 3.1 打分与排序（受控枚举，越界抛 ValueError）

`svagent/sleep_consolidation_gate.py`：

```
FORCED_REPLAY_WHITELIST = frozenset({"heterogeneous_compute_gate"})   # §4S637 用户裁定冻结
ROSTER_POLICY = {"IMPORTANCE_WEIGHTED", "ALPHABETICAL_LEGACY"}
REPLAY_OUTCOME_FOR_SCORE = {CLEAN_GREEN, SCORED, NO_CLEAN_FIELD, TIMEOUT, ERROR, NOT_RUN}
_SCORE_BASE=40, _SCORE_PER_STARVE_DAY=6, _SCORE_STARVE_CAP=30,
_SCORE_ABNORMAL=18, _SCORE_STABLE_GREEN_PENALTY=12, 分数有界 [0,100]
```

| 函数 | 位置 | 职责 |
|---|---|---|
| `starve_class(days)` | `:81` | FRESH(<2) / AGING(≥2) / STARVING(≥4)；非非负整数抛错 |
| `compute_replay_score(outcome, starve_days)` | `:92` | 40 + min(饿×6,30) + 异常18 − 稳定绿12，封顶 [0,100] |
| `plan_dynamic_roster(candidates, last_seen, *, policy, max_replay, today)` | `:111` | 白名单强制前置 + 其余按 `(-score, module)` 稳定排序；`len(roster)<=max_replay` |

返回字段：`policy / today / roster(含 score/starve_days/starve_tier/reason/whitelist_forced) / forced_whitelist / forced_in_roster / n_selected / n_candidates / quota_conserved / verdict=GAP_INCONCLUSIVE + 六字段`。

`tools/nightly_consolidation.py`：

| 函数 | 位置 | 职责 |
|---|---|---|
| `build_history(records)` | `:156` | 从台账 `roster_decision` 重建 `last_seen/last_outcome`；旧记录无该字段自然跳过，不当成"从未跑过"而误判饥饿 |
| `plan_roster_from_history(records, *, today, policy, max_replay, seed_portraits)` | `:191` | 反馈闭环入口，纯函数，不写盘 |

`--persist/--catchup` 落账内嵌 `roster_decision`（per-module 的 outcome/score/starve/reason/policy），供下一夜 `build_history` 读回重算 → 饥饿上浮 / 异常复查 / 稳定绿降权，形成闭环。`--json/--plan/默认文本` 保持 §4S637 legacy 行为向后兼容。

---

## 4. 你方快照之后的两项关键演进（务必纳入认知）

### 4.1 §4S639 配对消融（"动态更优"是条件命题，不是真理）

`svagent/dynamic_roster_ablation_gate.py`：用同一执行器、只差 `policy` 做配对双臂。合成实证（固定种子 16 候选 / 8 夜）结论：

- 紧配额 `max_replay=4`：动态臂 coverage/starved/abnormal = 10/6/17 vs 基线 4/12/8（delta +6/−6/+9），但 `full_support=False`（6 个稳定绿永久未叫醒）→ 依判据**判红揭短**。
- 满配额 `max_replay=16`：双臂 16/0/32 全等，delta 0/0/0（`full_support=True`）。
- 结论：**不得凭 selfcheck 全绿就宣称"动态名单更优"**；`ALPHABETICAL_LEGACY` 开关是证伪对照臂，不是装饰。

### 4.2 §4S668 冷启动自举（打破"名单靠画像排、画像靠名单跑"的死锁）

`plan_roster_from_history` 的 `seed_portraits` 参数（`:192`, 调用见 `:344-355`）：历史候选为空时，用当夜**无名单真跑**（`roster_plan=None`）得到的真实 `real_run=True` portrait 作首值种子。诚实约束（FCB C1/C4）：

- 只接受 `real_run=True` 且 outcome 受控的 portrait；仅补候选空的冷启动，历史非空时忽略。
- `cold_start_seeded` / `degraded_signal="explicit"` 如实标注退化，**不自封 GREEN**——种子只提供初始名单，饥饿/异常/稳定绿是否真生效仍需多夜 `last_seen` 差异积累。

---

## 5. 台账现状与 `--plan` 口径差异（解释你方"缺口"判断）

现场 `consolidation_log.jsonl` 仅 **4 条**记录：3 条旧格式（无 `cover_date`/`replay_mode`/`roster_decision`），1 条 `cover_date=2026-12-14, replay_mode=LIVE, no-roster`。**没有 12-15 / 12-16 的落账**——那两晚主会话在做研究借鉴（§4S694 RSI-Exam、§4S695 RSI-Drift），没有跑夜间巩固脚本的结构化落账。

现场只读 `--plan` 实测（`--roster-policy ALPHABETICAL_LEGACY --plan`）：

```json
"window":  [2026-12-10 … 2026-12-16],
"covered": [2026-12-12, 2026-12-13, 2026-12-14],
"missing": [2026-12-15, 2026-12-16],
"append_needed": true, "first_date": "2026-12-12"
```

对照你方回执的"窗口 12-10/12-11/12-16 缺、12-15 有记录、真缺口仅今天"——差异有两处，**都源于旁路口径而非脚本缺陷**：

1. **12-10/12-11 不算缺口**：脚本 `plan_backfill` 有 `d >= first_date` 过滤（台账建立前的日子无从谈起），旁路可能缺这条过滤。
2. **12-15 在脚本口径下是缺的**：台账里根本没有 12-15 的结构化落账；旁路看到的"12-15 有记录"应是 Markdown 研究章节（§4S694/§4S695），非 `consolidation_log.jsonl` 的 `cover_date` 行。

**这是口径差异，不要求你方改判据。** 若你方轨道要生成自己的落账，请以脚本 `--plan` 输出为准。

---

## 6. 核验命令（全部只读；**仅对第 0 节门禁通过的 §4S635+ 工作区有效**）

> ⚠️ 你方 v1（§4S630 副本）实测这些命令"全部不成立"——那是正确的实测，但对象版本不对。请先过第 0 节门禁；未通过就回传指纹，不要在此节命令上取"全不成立"结论当文档缺陷。

```bash
cd /workspace
python3.11 tools/status.py --quick                                    # 权威态 QUICK GREEN
python3.11 tools/nightly_consolidation.py --help                      # 确认 CLI 参数
python3.11 tools/nightly_consolidation.py --plan                      # 只读缺口规划（不写盘）
python3.11 tools/nightly_consolidation.py --plan --roster-policy ALPHABETICAL_LEGACY
python3.11 - <<'PY'                                                    # 函数签名与字段实证
import inspect, sys; sys.path.insert(0,'tools'); sys.path.insert(0,'.')
import nightly_consolidation as n
from svagent import sleep_consolidation_gate as s
print(inspect.signature(n.run_catchup))
print(inspect.signature(s.plan_dynamic_roster))
PY
```

**不要**在你方副本里运行 `--persist/--catchup`（会写盘）、不要新建 prereg 或探针代码、不要碰冻结面/三值六字段。若需真正补跑，由主会话在授权后执行。

---

## 7. 边界与纪律

- 本文件是**实现同步**，不是新判据、不是研究借鉴、不产生新的 `verdict`；无需你方 prereg。
- 所有数字（4 条台账、7 天窗口、评分权重、合成消融 delta）只作**现状陈述**，按 KB-RSI07 / KB-META01 折价：存在 ≠ 有效，selfcheck 全绿 ≠ 名单调度真更优。
- 资格层属用户终裁权冻结；调度层动态化**不得**自动增删白名单成员、不得自动转正。
- 终裁权始终在用户。你方仅按本文件核对自有副本、按需升级快照；任何写盘/实现动作需用户明确裁定。

---

*交接方落款：主会话沙箱 · 2026-12-16（v2 07:50 补环境门禁）· 依据现场只读核验，未改动冻结面、未新增判据、未跑写盘落账。v1 缺门禁导致你方在旧副本上验新断言、得出"全不成立"——已如实记账并修订。*
