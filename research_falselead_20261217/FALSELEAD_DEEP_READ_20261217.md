# FalseLead：研究记录审计的证据纪律（自主 Safari · §4S710）

> 一手源 arXiv:2612.23467v1《FalseLead: Auditing Research Records for Reliable AI Self-Improvement》
> (Xingdi Yuan/Chang Su/Zigeng Xu/Raphael Tang/Hyunwoo Lee 等 9 人, 2026-12-14, cs.AI/cs.CL)。
> abs 42548B/SHA `1465f569…` + HTML 全文 644490B/SHA `e77a06af…`（含 `</html>` 无截断）
> + 正文 65583 chars/SHA `6e6b9519…`。prereg `f89e42dd…` / gate `b69a5343…` 锁于编译前；锚点 15/15。
> 实验数字均 self-reported，按 KB-RSI07 折价，只借结构诚实语义，不背书产品断言、不声称复现。

## 1. 文献主张

RSI 循环里 agent 用实验记录决定下一步，而记录既含测量也含"测量意味着什么"的结论。无支撑结论会让 agent
放弃有用方向或追逐无望方向。FalseLead 从某语言模型训练项目（AWS Trainium Frontier 竞赛）的真实电子实验记录
构建 33 个审计任务：给审计者一个目标窗口 + 截止点(cutoff)前的全部历史，要求找出会误导读者的错误，
并**只用截止点当时可得的证据**支撑每个发现。834 个参考问题（CONTRADICTED 442 / UNSUPPORTED 315 /
NOT_TESTED 77），其中 681 来自记录本身、153 由 Opus 注入。

主结果（折价）：Opus 5.5 in Claude Code 单次 Recall(avg@3) 38.9%，三次合并 53.7%，六系统 18 次合并 84.6%；
但团队后来纠正的 187 个错误（当时记录里已有足够证据），六系统单次仅找回 11%–37%。高合并召回提示互补发现
可作为训练更彻底审计器的监督信号。

## 2. 可借鉴判据（只借结构诚实语义）

### A 证据的时间可得性（cutoff）— genuine_gap，编译
审计者只能用结论做出时点当时可得的证据，不能用事后纠正或未来条目判当时对错。一手锚点："The judge credits
matches to reference problems and checks other findings against the evidence available at the cutoff"；
"using only the records available at a…"（fixed cutoff）；"but the evidence for each error had to be available
to the auditor at the time"。关键细节：judge 可以查阅对审计者 withheld 的后期笔记编辑来核对，但审计者本身
受 cutoff 约束——**判定者与审计者的证据集可以不同，但各自必须遵守自己的可得性边界**。
BIA：本仓 `benchmark_claim_probe.check_run_start_cutoff` 是"答案已知性时间锚"，`temporal_validity_supersession_gate`
是存储层 as-of 有效事实，`hindsight_memory_gate` 名含 hindsight 实判网络分区——都不判"审计判定纪律的 cutoff 约束"。

### B 发现三分类（CONTRADICTED / UNSUPPORTED / NOT_TESTED）— genuine_gap，编译
- **CONTRADICTED**：结论与自身数字或所引来源矛盾（"claim is demonstrably false"），如两行声称残差都 ≤0.096 却同单位列出 0.107。
- **UNSUPPORTED**：结论触及研究决策但超出证据（"conclusion bears on a research decision but goes beyond the evidence"），
  如单次运行被读作推翻某改动，而相同运行此前的变异已超过该改动最大可能增益。
- **NOT_TESTED**：运行无法回答它声称测试的问题（"finding shows that a run could not answer the question it purported to test"），
  如 16-bit 对照分支实际用 32-bit 精度做主计算。
发现须归入三类之一并附引证，重复同一错误的行合并为一个发现（"The auditor groups rows that repeat the same mistake into a single finding"）。
BIA：本仓 `claim_wording_ladder` 判措辞强弱、`adversarial_admission_gate.finding_tiers` 是另一套三分、
`counterfactual_editability_gate._ORACLE` 含 not_tested 字样但判 oracle 自检——无同构三分法。

### C judge 耦合/自评致虚高 — fully_covered_existing，如实降级不重造
两处自咬（一手锚点）："came from Astra"（391/834 参考问题出自 GPT-6 Astra 自身审查，重评分到剩余问题时
Astra 对 Fable 领先从约 21 个百分点缩到 2）；"including its own"（Opus 评了包括自己报告在内的所有报告，
对同一 GPT-6 Sol 报告 Opus 与 Astra 都估 recall≈28%，却分别接受 75%/89% 的发现为有效）。
本仓已同构覆盖：`rsi_claim_evidence_integrity_gate.coupled_audit_overstates`（审计残差与系统状态耦合致增益高估、
审计 grader 须独立于开发 judge）、`judge_self_preference_probe.source_identity_blinded`（同源偏好+来源盲化）、
`evaluator_independence_honesty.check_evaluator_improver_separated`（既提 mutation 又自评未分离）。**不重造。**

### D 误报漏报等权 + 对手反驳准入 — genuine_gap，编译
提示审计者"and to weigh a false accusation as heavily as a missed problem"（误报与漏报等权）；
参考集准入规则是候选论证须"two of three independent attempts"都无法被对手 GPT-6 Astra 反驳才接纳，
程序拒绝了 98/99 已被记录本身排除的似是而非指控（"The procedure rejected 98 of 99 plausible accusations…"）。
BIA：本仓 `adversarial_admission_gate.check_admission` 有反驳准入结构但对象是任务而非发现指控、
`claim_rigor_probe.check_confidence_calibration` 反判 FP 比 FN 更危险——"误报与漏报等权"无同构判据。

## 3. 诚实的边界（文献自述，折价采纳）

- 33 任务来自单一团队的单一笔记，置信区间只描述单项目内变异，泛化到其他团队/无 AI 辅助笔记未知；
- "Our retrospective audits also leave open"——是否看到审计报告真能改善团队决策仍未验证，作者建议做同起点、
  等时间预算、给/不给审计报告的对照实验；
- 后期任务的历史文件可能含团队对早期任务错误的纠正，基准训练过的模型可能"seen some answers before evaluation"；
- 团队未始终记录是哪家的 AI 助手写了某条目，无法可靠判断审计者是否在审自己模型族的工作。

## 4. 编译产物与自咬

- 探针 `svagent/research_record_audit_discipline_gate.py`（**RRAD**）：受控枚举 `evidence_as_of ∈
  {cutoff_scoped, hindsight_leak, future_evidence}`、`finding_type ∈ {contradicted, unsupported, not_tested, vague_flag}`
  + 真 bool `fp_fn_parity` / `adversarial_refuted`。R0 类型伪装→INVALID_INPUT；R1 非 cutoff_scoped→HINDSIGHT_LEAK；
  R2 未分类→FINDING_UNCLASSIFIED；R3 误报漏报不等权→FP_FN_ASYMMETRY；R4 未经对手反驳→ADVERSARIAL_UNREFUTED；
  R5 全过→`RRAD_AUDIT_SCORED`（不自封 GREEN）。六字段固定、R0-R4 短路不事后加权、不注册 `_LAZY`、
  不定义 `live_regression`、无网络/spawn/文件 IO、不进 verdict。
- 自检 16/16、守卫 `tests/test_research_record_audit_discipline_gate_20261217.py` **20/20 全绿**
  （含 prereg SHA、锚点 15/15、三源 SHA 全等、BIA 分类含 450 覆盖声明、类型伪装、短路顺序、六字段、dataclass frozen）。
- 三自咬：① prereg/gate 锁于编译前且时间戳诚实；② 弯引号撇号处锚点 MISS 改不含撇号短子串（改措辞不改判据、不放水）；
  ③ C 维度已覆盖如实降级，以 A/B/D 编译承载真空，不重复造。

## 5. 纪律与边界

只判研究记录审计声明的结构诚实，**不证明**任何真实审计真完整或任何真实错误真存在；实验数字折价、只借判据
不背书产品断言；负面断言覆盖律声明工具 Grep + Read，覆盖全部 450 个 `svagent/*.py`，不把"没查到"当"没有"；
不进 verdict、不碰冻结五件套、不翻三值六字段、不自封 L3/L5；终裁权在用户。
