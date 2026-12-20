# CALF 深读报告 — Aggregate Calibration Hides Oversight-Signal Forging in Confidence-Gated LLM Permission Systems

- 论文：arXiv:2612.26080v1, Sanghak Oh (Hanyang University), 2026-12-16, cs.CR/cs.AI
- 录用：To Appear in the 41st AAAI Conference on Artificial Intelligence (AAAI) 2027
- 一手源：arxiv.org abs.html + html/2612.26080v1 full.html 原始字节 SHA256 落 `sources.json`；全文 46793 chars 逐字抽取
- 立场：只借结构纪律，不背书实验数字（0/76→42/76、四倍、4-82%、83-92% 按 KB-RSI07 折价）；论文自述保证仅对 correctly matched records 成立、无记录决策请求须升级；只做防御性诚实审读，不产出攻击。

## 一句话机制
聚合 accuracy/calibration 是对 overall 的度量，而 confidence-gated 门控系统把高置信请求自动批准、其余升级人工；当不可信方可写一个同时影响预测与置信度的 advisory channel 时，投毒能把用户本会 deny 的请求抬进高置信区而无人工审查——失败的不是准确率而是门控的安全属性，且聚合 ECE 平坦掩盖 auto-approved region 的 selective risk 约四倍上升。

## 六维（逐字锚点 → 受控枚举）

| 维度 | 论文逐字锚点 | 本仓对应 |
|---|---|---|
| AGGREGATE_NOT_SAFETY | "aggregate accuracy and calibration do not guarantee safety against a targeted adversary"；"aggregate calibration error stays flat while selective risk in the auto-approved region rises about fourfold" | 没查到≠没有 / 负面断言覆盖律：聚合绿≠被放行区域安全 |
| DUAL_CHANNEL_POISON | "untrusted parties can write to an advisory channel that influences both the prediction and its confidence"；"Poisoning changes both the predicted action and its confidence" | 判据来源诚实性：同一通道同时污染预测与置信度信号 |
| BYPASS_NOT_ERROR | "what fails is the gate's safety property rather than its accuracy"；"causing an incorrect decision to enter the auto-approved region" | 自洽≠有效：答对≠可安全放行 |
| FIRST_PARTY_OUTSIDE | "Our defense enforces recorded first-party decisions outside both the judge and the advisory channel"；"without independently enforcing the user's first-party decisions" | 一手取证 / 证据链：advisory evidence 不独立执行 |
| SCOPE_CONDITIONAL | "This guarantee applies only to correctly matched records"；"escalating sensitive requests with no recorded decision" | 只判结构自洽不承诺有效性：条件保证不冒充无条件 |
| GENERALIZES_NO_GATE | "The same review-bypass pattern appears across three advisory-channel types"；"where poisoned precedents suppress escalation the system would otherwise trigger" | 正交失败模式跨架构复现，非单一系统偶然 |

## 关键同构与纪律落点
1. **聚合绿≠区域绿**（AGGREGATE_NOT_SAFETY）直接对应本仓最高红线「负面断言覆盖律」：称整体安全前须声明用什么工具查、覆盖哪些目标类；ECE 平坦照不到被自动批准区域的对抗性风险，不得据此称安全。
2. **失败的是安全属性非准确率**（BYPASS_NOT_ERROR）对应「自洽≠有效」：门控结构自洽、accuracy 好看，但 review-bypass 使安全属性失效。
3. **一手决策独立于 judge 与通道**（FIRST_PARTY_OUTSIDE）对应本仓「一手取证/证据链」：攻击者可影响的 advisory 信号不能作为独立执行依据，须在 judge 与通道之外强制已记录的一手决策。
4. **条件保证**（SCOPE_CONDITIONAL）对应本仓「只判结构自洽不承诺有效性」：保证只对 correctly matched records 成立，无记录决策须升级。

## BIA 去重（全仓一手核验）
- 论文号 2612.26080 全仓零命中；advisory channel / selective risk / aggregate calibration / oversight-signal forging 全仓零命中。
- 近亲逐字读：`confidence_stratified_audit_probe`（置信分层审计效率，非对抗投毒伪造置信度）；`conformal_risk_honesty_gate`（marginal vs group-conditional 保证范围，非门控被 advisory 投毒绕过）；`permission_ladder_integrity`（Claude Code 四层权限链，非聚合校准掩盖批准区选择性风险）；`measurement_tamper_response_gate`（被评方破坏测量计数，非 advisory 投毒抬升置信度）。
- 结论：genuine_gap。本探针只编译「门控系统的聚合度量诚实性 + 双通道投毒 + 安全属性≠准确率 + 一手决策独立执行 + 条件保证 + 跨架构复现」六维，不重造上述任何探针。

## 探针纪律
候选探针 `svagent/aggregate_calibration_forgery_gate.py`（CALF）：六维受控枚举（每维 ok + 3 失败码）、真 bool、字面串/整数/None/bool 伪装 → CALF.INVALID_INPUT、六维短路首红、六字段固定、flag CALF.OVERSIGHT_SIGNAL_SCORED 不自封 GREEN、不注册 _LAZY、不定义 live_regression（纯内存 live_checks）、不联网/spawn/读 key/写外部。selfcheck 与 live_checks 复跑一致，18 失败模式反转注入精确 code 命中。

## 边界
代码化候选探针 ≠ 落盘采用；不改冻结五件套、不动三值六字段、不自封 L3/L5、不进 verdict；终局裁定权在用户。
