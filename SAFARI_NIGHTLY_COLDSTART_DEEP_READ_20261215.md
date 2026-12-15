# 隔离沙箱夜间巩固轨道报告深读借鉴 — 反馈闭环冷启动自举死锁（§4S666）

> 日期：2026-12-15 · 一手来源：用户转述隔离沙箱巡检报告 + 本仓现场只读复现
> 取证目录：`research_nightly_coldstart_20261215/`（6 源 SHA，prereg `952bb315`，21/21 逐字锚点）
> 候选探针：`svagent/feedback_coldstart_gate.py`（FCB）· 边界：候选代码化≠采用（§9c）

## 0. 结论先行

隔离沙箱报告断言——"今晚真跑实为字母序 + max12 静态选取，无饥饿度反馈，故'饥饿叫醒 / 异常复查 / 稳定绿让位'无法确认"——经本仓现场只读复现**成立**，且定位到更深根因：**反馈闭环冷启动自举死锁**。

关键区分：**三机制的代码本就有效**（对照喂入历史画像后，异常复查 64 > 饥饿44天 58 > 稳定绿 34 排序正确）；失效的是**反馈数据的供给侧**——首夜无历史 → 候选空 → 落账 `modules=[]` → 次夜仍空 → 永久退化 legacy 字母序。三机制不是"坏了"，是**从未拿到输入**，故"无法确认"。

## 1. 一手取证与复现（现场只读，未写盘）

| 证据 | 值 |
|---|---|
| 台账记录数 | 4 |
| 唯一带 `roster_decision` 的记录 | 2026-12-14 LIVE，`policy=IMPORTANCE_WEIGHTED`，`n_modules=0` |
| `build_history` 重建候选数 | **0** |
| `plan_dynamic_roster` 选出 | `roster=[]`（n_selected=0） |
| `live_sweep(roster_plan=[])` | `rank={}` → 排序键 `(big, 文件名)` → **字母序** + `max_replay=12` 截断 |
| 对照（喂历史画像） | zeta(ERROR,64) > mid(饿44d,58) > alpha(CLEAN_GREEN,34) |

取证全程：未 `--persist`、未写台账、未联网、未 spawn。`report_verbatim.txt`（用户报告逐字）、`consolidation_log_snapshot.jsonl`（台账原始 4 行）、`repro_output.txt`（复现输出）、`live_sweep_json.txt`（真跑画像）、两代码文件 SHA 全部落盘。

## 2. 根因链：冷启动自举死锁

```
首夜：台账无 roster_decision 记录
  → build_history() 只从 roster_decision.modules 重建候选 → candidates=[]
  → plan_dynamic_roster([]) → roster=[]  →  落账 modules=[]
次夜：台账仍无有效 roster_decision.modules（上一夜落的是空）
  → candidates=[]  →  roster=[]  →  ...永久循环
```

`live_sweep` 收到空 `roster_plan` 后，动态排序键 `rank.get(mod, big)` 对所有模块都返回 `big`，稳定排序退化为按文件名（字母序），再被 `max_replay=12` 截断——这就是报告观察到的"字母序 + max12 静态选取"。

代码 docstring 已声明"历史缺失就是缺失，不伪造"，这是诚实的；但落账的 `modules=[]` 未显式标注"冷启动退化/三机制本轮不可确认"，下游读账者可能误以为反馈已生效。**字段声明对（`policy=IMPORTANCE_WEIGHTED`）≠ 机制本轮生效（roster 空）**——又一例 KB-R07"自洽≠有效"。

## 3. BIA 逐维去重（§9h）

| 维 | 判类 | 依据 |
|---|---|---|
| H1 冷启动空输入退化 | partially_covered_non_isomorphic | DRR D3 判 `score_basis` 声明维度；DRA 识别"旧记录无 roster_decision 反馈未验证"但判的是配对消融结论，均不判运行时冷启动空输入退化 |
| H2 三机制可确认性 | partially_covered_non_isomorphic | KB-R07/DRA-D2 判"不自封动态更优"，非"本轮零输入→UNCONFIRMABLE 须显式标注" |
| H3 声明≠生效 | partially_covered_non_isomorphic | DRR D4 `STATIC_CLAIM_DYNAMIC` 判**声明字段矛盾**；本探针判**运行时 policy/roster_mode/roster 三联状态**，substrate 不同 |
| H4 退化显式标记 | partially_covered_non_isomorphic | OCP P1/memory_provenance 判台账诚实/append-only/溯源，非"空 modules 须标 DEGRADED" |

全仓 `grep` 扫描 `svagent/*.py` 的 `cold-start/冷启动/自举/空输入退化/退化无信号`：命中均为别的 substrate（价值自举 axiology、统计 bootstrap、退化比较 autopoiesis），**无一判"反馈名单冷启动空输入退化"**（负面断言覆盖律：本轮扫描覆盖该目录）。四维均非同构 → 落 FCB 候选探针。

## 4. 候选探针 FCB（四判据）

| 判据 | 代码 | 拦什么 |
|---|---|---|
| C1 冷启动可确认性 | `FCB.UNCONFIRMABLE` / `FCB.SELFDECLARED_CONFIRMED` | 无历史或候选空却声称机制已确认 |
| C2 策略声明与生效一致 | `FCB.POLICY_INERT` | 声明 IMPORTANCE_WEIGHTED 却 roster 空/legacy 模式 |
| C3 退化显式标记 | `FCB.DEGRADATION_HIDDEN` | 退化发生且空 modules 却无显式 DEGRADED 信号 |
| C4 三机制非自封 | `FCB.SELFDECLARED_CONFIRMED` | 无本轮实测证据却声称机制 confirmed |

设计要点：C3 的 `degraded_observed` 由调用方注入，与 C1 的冷启动判定解耦——避免两判据因同一 `candidates` 字段重叠导致 audit 里 C3 永被 C1 先红掩盖（这是本轮开发中发现并修正的一处判据设计缺陷）。

纪律：真 bool + 受控枚举（字面串/整数伪装 `FCB.INVALID_INPUT`）、audit 短路取首红不事后加权、六字段边界固定、flag `FCB_PROBE_SCORED` 不自封 GREEN、不注册 `_LAZY`、无 `live_regression`、不联网不 spawn 不写盘。selfcheck 22/22、live 4/4、守卫测试 50 项全绿。

## 5. 遗留供裁定

**生产链路工程债（未修，供用户裁定）**：`build_history` 只信 `roster_decision.modules`，首夜空则永久空。可选修复方向（本轮不实施）：冷启动时回退到 `live_sweep` 产出的当夜画像作为初值，或在首夜落账时写入带画像的候选而非空 modules。修 `tools/nightly_consolidation.py` / `svagent/sleep_consolidation_gate.py` 属用户裁定范围，本轮仅以 FCB 沉淀判据、如实记账。

## 6. 边界声明

候选探针代码化≠采用（§9c）；报告为隔离沙箱转述、复现为本仓现场一手，均不作能力证明。不进 verdict/门禁、不翻三值六字段、不自封 GREEN、不联网不 spawn、不涉凭据。终裁权在用户。
