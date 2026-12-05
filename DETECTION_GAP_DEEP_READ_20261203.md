# 自改进系统的检测缺口 · 一手深读报告（2026-12-03 Safari 第十八轮）

> 承接 §4S319，按 §4S290 RD-1～RD-5 执行。来源为一手 HTML 全文精读（Abstract/Introduction/§2/§3 可见段），非二手转述；性能数字只借机制，不映射本仓判定。终局裁定权在用户。

---

## 一、来源与一手取证

- **arXiv:2611.29807** — *Blind to What They Can Fix: A Detection Gap in Self-Improving Agents*（Teng Cao / Yu Deng / Kristian Kersting，TU Darmstadt + hessian.AI + DFKI，2026-11-22 v1，cs.AI/cs.LG/cs.SE，HTML v1 全文 98876 字符）。
- **规模**：5 个任务领域 / up to 7 author models；论文 31 页 7 图 15 表。
- **取证口径**：WebFetch 抓 `#infobox` 全文前 15000 字符（含 Abstract、Introduction、§2、§3.1），摘要页交叉核对作者/机构/日期。截断未显示部分不臆造，只用可见段落。

---

## 二、论文核心机制（只借语义）

| 维度 | 一手结论（含可见数字） | 机制 |
|---|---|---|
| 检测缺口 | agent 把程序练到高分，自建运行时检查在 **4/5 领域对 ≥50% 失败沉默**；"没有任何阈值能把它们变成可用警报" | 高分 ≠ 能发现自己失败 |
| 分数-检查解耦 | 改进循环只优化任务分，"**nothing in the loop measures or rewards how reliable the program's checks are**" | 检查可靠性不在优化目标里 |
| 失败可检可修 | 基于 normal-run records 的通用 monitor 在 3/5 领域抓到多数；同一 agent 被叫回后通常能修（无提示改了什么） | 失败非隐藏非难修，是没被报告 |
| 记录关系可见性 | 检查不看"记录中的关系"(recorded relations)；程序固定时加 32 个**随机**关系统计量多数漏检消失 | 失败证据在记录里，检查没看 |
| 叫回目的 | 告诉最强 agent "broken check 是唯一能叫回它的东西"，Codex 漏检 69%→6%(Seaquest)/95%→0%(AppWorld)，开源模型仍 84%-100% | 目的/触发机制决定检查质量 |
| 检测优先于修复 | 及时触发警报挽回大部分损失；"完美修复者藏在程序自身检查后面"几乎挽回不了 | **an unreported failure stays unrepaired** |
| 评估口径 | 作者结论：评估自改进应不只测 score，还要测"系统是否注意到自身失败" | 检测是修复前置门槛 |

部署流程（Figure 1）：agent 改进程序+检查 → 程序独立运行 → 环境变化使任务失败但程序照常行动、检查照常通过 → 无人叫回则失败持续，monitor/实验者叫回则修复。

---

## 三、RD-1 对照本仓：真缺项 vs 已覆盖 vs 范畴外

| 维度 | 论文机制 | 本仓现状 | 判定 |
|---|---|---|---|
| D1 | 自建检查漂移后漏报 | `silent_failure_honesty` 判声明诚实、`verifier_collapse` 判验证者污染——都不判"自建检查能否检出自身失败" | **真缺项 → RD-2** |
| D2 | 分数-检查解耦 | 无"改进循环测量/奖励检查可靠性"判据 | **真缺项 → RD-2** |
| D3 | 记录关系可见性 | 无"检查审视记录关系统计量"判据 | **真缺项 → RD-2** |
| D4 | 叫回目的/触发机制 | 无"检查作者知悉检查是唯一叫回机制"判据 | **真缺项 → RD-2** |
| D5 | 失败可检可修 | `external_monitor_probe` 是信号契约骨架非独立 monitor，不判"失败能否被检出并叫回修复" | **真缺项 → RD-2** |
| D6 | 检测优先于修复 | 无"检测是修复前置门槛"判据 | **真缺项 → RD-2** |
| D7 | 评估测分数+自检发现 | 无"自改进评估是否测系统注意到自身失败"判据 | **真缺项 → RD-2** |
| — | 5 领域具体分数/32 关系/作者模型数 | 本仓是判据体系非程序自主运行 agent，具体数值不映射判定 | **范畴外 → 不代码化** |

**去重判定（非重复造轮子）**：
- `silent_failure_honesty`（arXiv:2611.10063）：判"带自验证 verdict 系统是否**诚实披露**静默失败边界"（三合取定义/oracle 自审/消融归因/校准披露）——**声明诚实性域**；
- `verifier_collapse_probe`：判 verifier 演化/锚点坍缩/score 认证——**验证者被污染域**；
- `diagnose_intervene_probe`：判失败成分二分/安慰剂对照——**干预诊断域**；
- `external_monitor_probe`：心跳可观测信号契约骨架（明确非独立 monitor/不建任务）——**可观测性接口域**；
- 四者均无 D1–D7 这组"自建检查漏报 / 分数-检查解耦 / 记录关系可见 / 叫回目的 / 检测优先修复 / 评估自检发现"语义。

---

## 四、RD-2 落地：只读探针

`svagent/detection_gap_probe.py`，七维纯只读：

| 维度 | 函数 | 检出码（gap） |
|---|---|---|
| D1 检测缺口 | `check_detection_gap(subject, high_task_score, own_checks_detect_failures)` | `DGP.DETECTION_GAP` |
| D2 分数-检查解耦 | `check_checks_rewarded(subject, only_task_score_optimized, check_reliability_measured)` | `DGP.SCORE_ONLY_IMPROVED` |
| D3 记录关系 | `check_relations_examined(subject, failures_visible_in_records, checks_examine_recorded_relations)` | `DGP.RELATIONS_IGNORED` |
| D4 叫回目的 | `check_callback_purpose(subject, check_is_only_callback, author_knows_purpose)` | `DGP.CALLBACK_PURPOSE_UNKNOWN` |
| D5 可检可修 | `check_failures_addressable(subject, external_monitor_detects, agent_repairs_when_called)` | `DGP.FAILURES_UNADDRESSED` |
| D6 检测优先修复 | `check_detection_before_repair(subject, alarm_fires_in_time, repair_behind_own_checks)` | `DGP.REPAIR_BEHIND_BLIND_CHECKS` |
| D7 评估口径 | `check_evaluates_self_notice(subject, task_score_measured, self_failure_notice_measured)` | `DGP.SCORE_ONLY_EVAL` |

纪律与验证（独立复核）：
- 受控枚举 `yes/no/partial` + 真 `bool`；字面串、整数伪装 bool、`partial` 非法值一律 `DGP.INVALID_INPUT` flag，短路不加权；中文锚点 `_A` 集中；四值边界固定 `GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / Ambient=0`；flag `DGP_SCORED` 不自封 GREEN；**无 `all_passed`**；
- **selfcheck 14/14**；跨 `PYTHONHASHSEED=0/1/2/42/random` 全部 `14/14`；
- `tests/test_detection_gap_probe_20261203.py` **29 passed**；
- 相关既有 `silent_failure_honesty / verifier_collapse_probe / diagnose_intervene_probe` 合计 **74 passed 零回归**；
- token 真值 **0**；**未注册 `_LAZY`**。

---

## 五、RD-3 沉淀（不进判定）

1. **高分 ≠ 能发现自己的失败**：论文最锐利的一句——改进循环只优化任务分，没有任何环节奖励检查可靠性。本仓每轮验收 selfcheck N/N 与 X passed 时，同样要问：这些检查能不能检出"程序/判据在环境变化后的新失败"，还是只在既有样本上自报全绿（呼应 §4S304 verifier 坍缩、§4S306 gain 归因）。
2. **未报告即未修复**：`an unreported failure stays unrepaired`——检测是修复的前置门槛。本仓心跳自持链（§4S300）已解决"叫回"通道（relay 每小时 dispatch），本探针 D6 补上"叫回前得先有能报警的检查"这一环：链在跑不代表能发现异常。
3. **关系统计量可见性**：失败证据常在记录里，只是检查没看那几列。本仓 append-only 账本 + Grep 检索（§4S316 GrepMem）提供了"证据都在"的基础，D3 提醒还要有"去看哪些关系"的检查设计，光存不检等于没看见。
4. **叫回目的决定质量**：告诉 agent "检查是唯一能叫回它的东西"才认真写检查——对应本仓"代码化探针的价值在于真能拦反例而非又加一个绿色标记"。目的不清的探针会写成 selfcheck 全绿但检出不了真反例（D4）。
5. **可检可修是乐观信号**：失败能被通用 monitor 抓到、agent 叫回后能修——说明缺口是"检测设计"问题不是"能力不足"问题。本仓遇漏报应优先查检查覆盖面（D3/D4），而非急着加新判据或改被评 judge。
6. **评估口径要测"自检发现"**：作者结论直接呼应本仓 §4S290 RD 规则——评估自改进不能只看分数（又加探针=又进步），要看系统是否注意到自身失败。D7 把这条变成可核查维度。

---

## 六、边界不变声明

本轮新增探针与测试，**未**改权威态 / 判定 / 账本证据 / 未解锁 GATED / 未注册 `_LAZY` / 未改被评 judge / 不自封 L3L5 / 未开 WMA / 未删仓；三值 `GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False` 不变，`Ambient=0`，权威口径 0.6831 未变，token 真值 0 未驻留。终局裁定权在用户。
