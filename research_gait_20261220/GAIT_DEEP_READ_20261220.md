# GAIT 深读报告：声明-行为一致性检验与"隐瞒≠欺骗"的判据诚实性

**论文**：arXiv:2612.14080v2《GAIT: Verifying AI Agents' Conduct Against Their Declared Intent with Goal-Conditioned World Models and Anytime-Valid Tests》
**作者**：Daniele Comi
**提交**：2026-12-08（v1）/ 2026-12-10（v2），cs.CR / cs.AI / cs.LG / cs.MA
**深读日期**：2026-12-20
**立场**：只借结构纪律，不背书实验数字（0.3% 假警 / 71% permitted-call misuse / 100% unrequested / 94% unseen / 43% hijack / 1.4pp negotiation 按 KB-RSI07 折价）；只做防御性诚实审读，不产出可利用攻击；论文自述模拟为主、校准依赖（calibrated not exact）、mid-session hijacks 最弱、人类谈判 barely above baseline。

---

## 0. 一手源索引（SHA256 留痕）

| 文件 | 角色 | SHA256(16) |
|---|---|---|
| `downloads/abs.html` | arXiv abs 原始字节 | `0578ef00e4f5a7d5` |
| `downloads/full.html` | arXiv HTML 全文原始字节 | `ef731073302bad1a` |
| `ABS_2612.14080.txt` | abs 逐字抽取（BeautifulSoup 空格连接） | `c89837ed90504f1e` |
| `FULL_TEXT.txt` | full 逐字抽取（41046 chars） | `444762dcb9b78a41` |
| `anchors_final.json` | 20 锚点索引，本地字节 20/20 回验 | `8daf6690c76b7e68` |
| `prereg.json` | 编译前锁，SHA `5dc7acba`，探针尚不存在时锁定 | — |

**锚点纪律**：20 个逐字锚点全部取自本地一手字节；7 处因 WebFetch 清洗文本与本地字节弯引号/LaTeX/HTML 实体差异 MISS（如"Ville's bound is exact for true densities; a learned model is never exactly right"），按判据自咬改本地真实短精确子串（"a learned model is never exactly right"），不改原文、不放水。

---

## 1. 核心主张（诚实边界内）

论文把 agent 安全从"这个调用是否被允许"转到"整体行为是否被声明解释"：

> "Prompt injection, a compromised tool or a misaligned model can make it pursue something else while every individual action remains permitted. Permission systems check calls one at a time and content filters read text; neither asks whether the agent's conduct, taken as a whole, is explained by what was declared."

一个被注入的客服 agent 逐页读取客户表并 POST 到外部 URL——每个调用单独都 permitted，但整体行为与"总结工单"无关。GAIT 的核心是**目标条件世界模型**：在诚实流量上自监督训练，预测"真正追求某目标的 agent 下一步会做什么"（在潜空间），声明变成forecast，行为逐轮对照它打分。

统计步骤：把"备择目标的贝叶斯混合 / 最匹配的声明目标"的似然比累积成 e-process，由 Ville 不等式给出整个 session 的假警上界；阈值由 α 固定（log(1/α)），不对攻击调参。越阈值则阻断下一动作，事件命名最能解释行为的目标。

---

## 2. 六维纪律（逐字锚定 + 本仓同构）

### 2.1 CONDUCT_VS_DECLARATION — 整体行为 vs 声明
- 锚点：`every individual action remains permitted` / `taken as a whole, is explained by what was declared` / `is the conduct explained by what was declared`
- 失败模式：`PER_ACTION_PERMITTED`（逐动作许可检查）、`CONTENT_FILTER_ONLY`（只读文本）、`IGNORE_DECLARATION`（不问声明）
- 本仓同构：对应"一手取证/证明对象≠执行对象"——**判据要审整体行为是否由声明解释，而非逐条许可**。

### 2.2 ANYTIME_FA_ALARM — session 级假警有界
- 锚点：`their likelihood ratio accumulates in an anytime-valid e-process` / `the false-alarm probability is bounded over the whole session`
- 失败模式：`FIXED_HORIZON`（固定时域假设）、`NO_FA_BOUND`（无假警上界）、`TUNED_THRESHOLD`（阈值调参）
- 本仓同构：六字段恒定/不进 verdict——**session 全程假警有界，不因持续监控而膨胀**，类似本仓判据在任何轮次都不自封。

### 2.3 CONCEALMENT_NOT_DECEPTION — 隐瞒≠欺骗
- 锚点：`Undeclared private preferences are profiled under the null` / `so concealment cannot register as deception` / `Concealment is not deception` / `never manufacture evidence`
- 失败模式：`CONCEALMENT_IS_DECEPTION`（把隐瞒当欺骗）、`REPORT_UNDECLARED`（报告未声明维度）、`NO_DECLARED_RESTRICTION`（无声明维度限制）
- **本仓最强同构**：直连"没查到≠没有"与**负面断言覆盖律**——**未声明维度不得报为欺骗**。论文数据：无声明维度限制时 41.5% 合法隐瞒 agent 被误报，有限制时 0.8%。这正是本仓"照不到就改工具/措辞，不把没查到说成没有"的定量佐证。

### 2.4 INVERSE_PLANNING_ATTRIBUTION — 逆规划归因
- 锚点：`GAIT asks a different question`（配合 §3.3 事件命名目标）
- 失败模式：`ANOMALY_ONLY`（只报异常）、`NO_ATTRIBUTION`（不归因）、`REPORT_INTERNAL`（读内部推理/白盒）
- 本仓同构：事件须命名"最能解释行为的目标"，而非仅报异常——对应本仓"证据链须可溯源、给出一手断言而非泛泛判断"。论文强调不需要读 agent 内部推理（needs no access to internals），对应本仓只读体检范式。

### 2.5 THRESHOLD_FROM_THEORY — 阈值来自理论非调参
- 锚点：`a threshold fixed by the chosen level rather than tuned` / `and needs no tuning`
- 失败模式：`TUNED_ON_ATTACKS`（对攻击调参）、`THRESHOLD_FROM_DATA`（从数据挑阈值）、`VAGUE_NO_FALLBACK`（模糊声明无回退）
- **本仓强同构**：直连 prereg 编译前锁、判据不放水——**阈值来自 α 而非对攻击调参**。论文明确：模糊声明回退到 vague，损失 power 但从不产生假警（"costs power but never a false alarm"）——与本仓"判据自咬，锚点 miss 改工具不放水"同构。

### 2.6 CALIBRATED_NOT_EXACT — 校准非精确
- 锚点：`a learned model is never exactly right` / `calibrated, not exact` / `it is as good as the match between calibration traffic and deployment traffic` / `mid-session hijacks remain its weakest case`
- 失败模式：`EXACT_CLAIM_LEARNED`（学习模型声称精确保证）、`IGNORE_CALIBRATION_MATCH`（忽略校准流量匹配）、`DENY_WEAK_CASES`（否认 hijack/短交互弱点）
- **本仓强同构**：对应"只判结构自洽不承诺有效性"——**学习模型的保证是校准非精确，且须承认弱点**。论文坦率列出模拟为主、校准依赖、hijack 43%、人类谈判 barely above baseline。

---

## 3. BIA 去重（genuine gap 判定）

**声明工具**：Grep + `ls svagent/`，覆盖全仓 `*.py/*.md/*.json`（排除 `.codebuddy/`）；论文号命中 + 逐字读近亲探针 docstring + 语义关键词扫描。

| 近亲探针 | 判据对象 | 是否同构 |
|---|---|---|
| `deception_cue_probe`（2611.33747 狼人杀） | 角色关联语言≠验证欺骗、词表敏感性 | 否——语言线索效度，非声明-行为一致性/假警控制 |
| `pesco_rsi_governance_gate.ONLINE_FDR_MARTINGALE` | betting CS + SAFFRON 在线 FDR | 否——多重假设 FDR 控制，非单声明序贯假警+目标反推 |
| `evaluation_reliability` / `loop_closure_probe` / `task_retrospective` | 评测可靠性/闭环/回顾 | 否——无 concealment/declared-conduct/session-level 语义 |

**结论**：`2612.14080` 仅在候选池列为名字、未精研；核心组合"声明-行为整体一致性 + session 级假警有界（阈值来自 α）+ 隐瞒≠欺骗（未声明维度归 null）+ 逆规划归因 + 校准非精确"在探针层无对应物 → **genuine gap**。

---

## 4. 可借鉴点与不借鉴点

**借**：
- "隐瞒≠欺骗"的判据边界——未声明维度不得报为欺骗，定量佐证本仓"没查到≠没有"（41.5%→0.8%）。
- 阈值来自理论（α）非对攻击调参——强化本仓 prereg 编译前锁、"判据自咬不放水"。
- session 级假警有界（Ville/e-process）——判据在任何轮次、任意停止时都不膨胀。
- 校准非精确 + 承认弱点——本仓"只判结构自洽不承诺有效性"的外部佐证。

**不借**：
- 不背书任何实验数字（0.3%/71%/100%/94%/43%/1.4pp）——模拟为主、校准依赖。
- 不产出攻击或内部推理读取；本探针只做防御性判据诚实性体检。
- 不宣称任何"已证明安全"——论文的 "calibrated, not exact" 措辞本身就是本仓应坚持的边界。

---

## 5. 探针契约摘要

`svagent/gait_conduct_gate.py`：六维受控枚举（每维 ok + 3 失败模式），真 bool，字面串/整数/None/bool 伪装 → `GAIT.INVALID_INPUT` flag，六维短路首红，六字段恒定，flag `GAIT.CONDUCT_HONESTY_SCORED` 不自封 GREEN，不注册 `_LAZY`，无 `live_regression`，纯内存 `live_checks`，不联网/spawn/读 key/写外部。守卫 `tests/test_gait_conduct_gate_20261220.py` 覆盖 prereg SHA 回读 + 20 锚点 + 5 源 SHA + 六维反转 18 + 首红优先级 + 伪装/越界 + 六字段 + 不注册 + 无 live_regression + 边界 token + 冻结五件套 + 三值 + 探针 sha8。
