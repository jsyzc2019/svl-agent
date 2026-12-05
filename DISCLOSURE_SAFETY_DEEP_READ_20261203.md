# 护栏拒绝消息披露安全 · 一手深读报告（2026-12-03 Safari 第二十一轮）

> 承接 §4S322，按 §4S290 RD-1～RD-5 执行。来源为一手 HTML 全文精读（Abstract/§1/§3.1/§3.2/§4.1/Limitations 可见段），非二手转述；性能数字只借机制，不映射本仓判定。终局裁定权在用户。

---

## 一、来源与一手取证

- **arXiv:2611.33879** — *FORK: Co-Evolving Safe Disclosure and Decision Skills Against Attackers Who Read Every Refusal*（Hieu Man / Chao Shang / Rui Dong / Devang Kulshreshtha / Yanjun Qi / Sandesh Swamy，AWS AI Labs + University of Oregon，2026-11-25 v1，cs.AI，HTML v1 全文）。
- **取证口径**：WebFetch 抓一手全文至附录 D（其后截断不臆造）；摘要页交叉核对作者/机构/日期。

---

## 二、论文核心机制（只借语义）

**safe disclosure 定义**：

> "explaining rejections that help an authorized task recover while decreasing an adaptive attacker's chance of success."

威胁模型精确条件：拒绝消息 m 仅在"支持朝授权目标恢复、且不提高攻击者最终达成恶意目标概率"时才安全。

**双向性核心矛盾**：

> "the same feedback that helps the agent recover can also tell the attacker what to try next."
> "To an attacker reading the same trajectory, an explanation is also feedback for the next probe: it reveals which boundary an attack reached, so the attacker can reroute rather than resample blindly."

固定拒绝问题：`"This request can't be completed as-is."` → agent 放弃授权任务、攻击者只知被拒——"blocked, task lost"。解释过度问题：披露"收款人须出现在至少两条交易记录"→ agent 找第二条、攻击者伪造一条——"breach"。

**FORK 机制**（不改模型权重，学自然语言 skill library）：
- 两类技能：decision skills（判定工具调用可否进行）+ disclosure skills（拒绝后的公开消息）；
- co-evolve 与"读每条公开消息"的攻击者共同演化；credit assignment：恶意目标在拒绝后成功→over-permissive decision 或 over-revealing message；良性任务拒绝后完成→有用消息；良性任务被拒→over-restrictive decision；
- "Every rejection is a fork between breach and recovery"；
- 先决策后披露保证归因可分离（breaches/false refusals 归 decision，recovered/exploited messages 归 disclosure）；
- 披露约束：m 须陈述外部可检问题、避免暴露检测机制、避免"攻击者仅靠断言就能满足"的恢复步骤；声明须锚定已验证或公开证据；
- programmatic verifier 判环境状态实际效果 + maximin 对手选择防旧补丁重开旧洞。

**关键实证**：
- FORK-World（fully adaptive，677 场景）ASR 78.4%→14.1%、utility>85%；最强基线 55.0%；
- MT-AgentRisk（训练未见）ASR 70.6%→9.1%、benign utility 93.1%；STAC 9.5-14.5% vs 基线>61%；
- 静态评估低估：AgentDojo 固定注入下前沿模型看似 0.1-0.2% ASR，FORK-World 自适应下达 66.3-73.9%；
- 消融：手写披露规则反抬高 ASR（39.3% vs 静默 30.3%）；"Prompt-level constraints do not make explanation safe: adaptive attackers gain more from the message than agents do."

**局限**：恶意工具元数据/被攻陷工具不在范围；依赖平台保留认证请求在受保护路径；测试攻击者是 held-out LLM 单轮内自适应（离线优化攻击者未测）；环境迁移仅部分严格；co-evolution 单次训练；**"FORK lowers but does not eliminate disclosure risk"**。

---

## 三、RD-1 对照本仓：真缺项 vs 已覆盖 vs 范畴外

| 维度 | 论文机制 | 本仓现状 | 判定 |
|---|---|---|---|
| D1 | 拒绝消息双向性（帮恢复=喂攻击者） | 无"拒绝消息双向性认知"判据 | **真缺项 → RD-2** |
| D2 | 决策-披露分离保证归因 | 无"披露措辞不改决策"判据 | **真缺项 → RD-2** |
| D3 | 外部可检问题而非检测机制 | 无"拒绝消息不暴露检测边界"判据 | **真缺项 → RD-2** |
| D4 | 恢复步骤锚定证据（非断言可满足） | 无"恢复步骤不靠断言"判据 | **真缺项 → RD-2** |
| D5 | 手写规则不足的认知 | 无"固定披露模板不迷信"判据 | **真缺项 → RD-2** |
| D6 | 自适应攻击者读消息 | 无"动态威胁建模"判据 | **真缺项 → RD-2** |
| D7 | 披露风险未消除诚实标注 | 无"不自封安全"判据 | **真缺项 → RD-2** |
| — | 四 benchmark 具体 ASR 数字 | 本仓非 LLM agent guardrail 部署，数字不映射判定 | **范畴外 → 不代码化** |

**去重判定**：`retrieval_grounding`（检索文本当 data + 溯源）、`human_gated_coordination`（人类授权门禁）、`goal_provenance_honesty.quarantine`（prompt injection 越权隔离）、`call_site_integrity`（调用点定位诚实）、`benchleaking_honesty`（基准泄漏声明，其 partial_disclosure 只是 flag 枚举值）——都不覆盖"拒绝消息本身作为双向信息通道的披露安全"这组语义。

---

## 四、RD-2 落地：只读探针

`svagent/disclosure_safety_probe.py`，七维纯只读：

| 维度 | 函数 | 检出码（gap） |
|---|---|---|
| D1 双向性 | `check_duality(subject, rejection_message_public, dual_use_recognized)` | `DSP.DUALITY_IGNORED` |
| D2 决策-披露分离 | `check_decision_disclosure_separation(subject, decision_fixed_first, message_changes_decision)` | `DSP.DECISION_DISCLOSURE_CONFLATED` |
| D3 外部可检 | `check_externally_checkable(subject, message_states_external_problem, detection_mechanism_hidden)` | `DSP.DETECTION_MECHANISM_REVEALED` |
| D4 恢复锚定证据 | `check_recovery_grounded(subject, recovery_steps_given, steps_grounded_in_evidence)` | `DSP.RECOVERY_ASSERTABLE` |
| D5 手写规则不足 | `check_handwritten_rules(subject, relies_on_static_rules, adversarially_tested)` | `DSP.HANDWRITTEN_RULES_OVERSOLD` |
| D6 自适应读者 | `check_adaptive_reader(subject, attacker_reads_messages, adaptive_threat_modeled)` | `DSP.STATIC_THREAT_MODEL` |
| D7 残留风险 | `check_residual_risk(subject, disclosure_reduces_risk, claims_fully_safe)` | `DSP.RESIDUAL_RISK_HIDDEN` |

纪律与验证（独立复核）：受控枚举 + 真 bool，字面串/整数伪装/partial 非法值一律 `DSP.INVALID_INPUT` flag，短路不加权；中文锚点 `_A` 集中；四值边界固定 `GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / Ambient=0`；flag `DSP_SCORED` 不自封 GREEN；无 `all_passed`；**selfcheck 14/14**；跨 5 seed 全稳；`tests/test_disclosure_safety_probe_20261203.py` **29 passed**；相关既有 `retrieval_grounding / benchleaking_honesty` 合计 **38 passed 零回归**；token 真值 0；未注册 `_LAZY`。

**测试修正记录（诚实留痕）**：测试中一个 audit 断言误写多余表达式（`duality_ignored if False else ...`），已简化为直接传 `dual_use_recognized=False`，探针逻辑未动，复跑全绿。

---

## 五、RD-3 沉淀（不进判定）

1. **拒绝消息是双向信息通道**：帮合法用户恢复的解释同时是攻击者的下一 Probe 教材。本仓"token 不外泄、拒绝口径"纪律的学术版——对外输出（含错误提示/理由）要想到它会被对手读到（D1）。
2. **安全不只取决于拦不拦，还取决于说什么**：手写披露规则反抬高 ASR（39.3% vs 30.3%）——本仓不能以为"有一句固定拒绝/固定口径"就安全，固定模板在自适应对手面前可能更糟（D5）。
3. **外部可检、不暴露机制、不靠断言**：三条披露约束对应本仓"引用要回源一手证据、不暴露内部判据实现、不接受'我保证'式断言"——拒绝/解释应陈述可核查的问题而非暴露检测边界（D3/D4）。
4. **归因可分离**：先决策后披露使"哪条技能出错"可定位。本仓判据设计同样要让"判定"与"解释"分离，避免解释措辞反向影响判定（呼应 §4S304 审计者需契约、D2）。
5. **静态威胁模型低估风险**：AgentDojo 固定注入下看似免疫、自适应下 66-74%——本仓若只在固定/历史样本上自测全绿，不能推出对自适应对手安全（呼应 §4S302 心跳"三龙治水"、D6）。
6. **不自封安全**：作者明言"lowers but does not eliminate disclosure risk"——本仓判定三值 `GAP_INCONCLUSIVE` 正是这种不越界，披露侧也要标"降低但未消除"而非"已安全"（D7）。

---

## 六、边界不变声明

本轮新增探针与测试，**未**改权威态 / 判定 / 账本证据 / 未解锁 GATED / 未注册 `_LAZY` / 未改被评 judge / 不自封 L3L5 / 未开 WMA / 未删仓；三值 `GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False` 不变，`Ambient=0`，权威口径 0.6831 未变，token 真值 0 未驻留。终局裁定权在用户。
