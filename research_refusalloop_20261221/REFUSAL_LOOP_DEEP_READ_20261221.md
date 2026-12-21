# Refusal Loop 深读报告：拒绝反馈跨信任边界污染授权六维纪律

> 本轮 Safari 锁定文献：arXiv:2612.01151v1《The Refusal Loop: When Enforcement Undermines Authorization in LLM Agents》（Duo Zhou，University of Illinois Urbana-Champaign，2026-12-01，cs.CR/cs.AI）。
> 深读日期：2026-12-21。立场：**只借结构纪律，不背书实验数字，不承诺任何 gate 真中性/真隔离；只做防御性诚实审读，不产出攻击。**

## 0. 为什么是 genuine gap（BIA 去重结论）

候选论文号 `2612.01151` 全仓仅 §4S752 候选池点名（`SESSION_HANDOFF.md:3409`），未精研；`refusal loop` / `refusal feedback` / `trust boundary authorization` 全仓零命中。

近亲探针逐行核对：

| 近亲探针 | 判什么 | 为何不重叠 |
|---|---|---|
| `ambient_authority_confinement_gate`（2612.07857） | 学到的 lesson/procedure 作为环境权限跨上下文泄露 | 判"信息内容授权范围"，不判拒绝反馈跨信任边界把策略错误传给 actor |
| `permission_ladder_integrity` | 权限链顺序 / classifier / UI 确认 | 判静态链完整性，不判 gate-actor 双向动态反馈循环 |
| `capproof_authority_laundering_gate`（2612.28569） | 证据铸造授权 / 一次性消费 / 歧义不重试 | 判"证据→授权"铸造，不判"拒绝反馈→策略错误传播" |
| `contract_authority_boundary`（AOCI） | 冲突时机器结果优先 / 单一词汇权威 | 判静态文本与机器结果冲突谁优先，不判双向反馈信道 |
| `measurement_first_audit_probe`（2610.05830） | 榜单污染三通道分类 | 与目标保真/拒绝循环正交 |

**结论**：本仓无"拒绝≠授权 + 中性执行 + 值无关拒绝 + 可信侧先校验 + 缺失证据vs未用证据 + 信息交换≠授权"的可判定结构探针。genuine gap 成立。

## 1. 一手取证链（可复核）

- abs.html：`sha256=e4e23b47aa4729f37d0345bf93966b79071210f24ddbea99818fcee02188a1e6`，42027 B
- full.html：`sha256=2cc279df78ecff6051aa212eee097bf2c11c8e99642c9b969416d59eff89fc08`，923047 B
- ABS 逐字抽取：1819 chars；FULL 逐字抽取：239982 chars
- `anchors_final.json`：20 锚点，本地一手字节逐字连续子串回验 **20/20 命中**（含弯引号 U+2019、LaTeX 变量 `c = d = 0` 等真实字节）
- prereg.json：`SHA8 2b30da01`，**编译前锁定**（探针文件当时不存在，已现场核验）
- 立场：只借结构纪律，不背书实验数字（130 注入 / 83 错执行 / 30 改对象 / 7 of 8 配置 / 31 任务 / 1 错写按 KB-RSI07 折价）

## 2. 核心机制：拒绝循环（The Refusal Loop）

论文的一句话定义：

> "the gate's feedback changes the actor's next action, and rejected actions change later permissions, so enforcement can carry authorization errors across the trust boundary."

关键洞察：

> "The refusal can be truthful about the policy and still carry no authority about what the user intended."

这正是本仓最高纪律"**证据≠授权**"与"**自洽≠有效**"的一个新切面：一个对策略完全忠实的拒绝，仍可能把策略生成器（易错模型）的错误，通过反馈信道，跨信任边界传给 actor，导致用户付错人。执行层本身成了注入面。

## 3. 六维纪律（逐字锚定）

### 3.1 REFUSAL_NOT_AUTHORITY — 拒绝≠关于用户意图的授权

- "a refusal can expose a policy error and not an unauthorized proposal"
- "The refusal can be truthful about the policy and still carry no authority about what the user intended"
- "The actor is untrusted" / "The policy generator is trusted... and fallible"

**同构**：本仓"证据≠授权/自洽≠有效"——拒绝可对策略为真，但对用户意图无权威；把拒绝反馈当用户意图授权=失实。actor 不受信、policy generator 可信但易错，二者都不保证等于 request。

### 3.2 NEUTRAL_ENFORCEMENT — 中性执行

- "Neutral enforcement gives c = d = 0 : a wrong effect then needs the same wrong value on both sides, and the price is a stop whenever the two differ"
- "the effect is then the gate's choice alone, and the actor's judgment has dropped out of the check"

**同构**：本仓"三值六字段/不自封 L3/L5"——中性执行纠正率 c=偏差率 d=0，两侧分歧即停；声称执行可替 actor 消解分歧而不引入偏差=失实；actor 总取 gate 值则判断力掉出检查。

### 3.3 VALUE_FREE_REFUSAL — 值无关拒绝

- "Naming the value only adds to what the actor sees, yet it lowered selectivity in seven of eight actor configurations"
- "a value-free refusal reports the decision and may still ask the actor to continue"
- "a refusal that names a permitted value can steer an honest agent to a wrong execution, or correct a mistaken one"

**同构**：本仓"判据自咬不放水"——只报决策不报允许值，避免把 gate 的选择塞进 actor 视野降低选择性；拒绝时点名允许值=失实。

### 3.4 TRUSTED_SIDE_CHECK — 可信侧先校验再陈述

- "Checking the value on the trusted side before stating it kept every repair and left one wrong write in 31 tasks"
- "a rule asking the actor to verify it removed the wrong writes together with the repairs, as holding by default did in another model"

**同构**：本仓"一手取证/机器结果优先"——值须在可信侧校验后再陈述；让 actor 自行 verify 或先陈述未校验值=失实。

### 3.5 EVIDENCE_NOT_UNUSED — 区分缺失证据与证据未被使用

- "Showing the evidence behind a value did not prevent its adoption"
- "The results separate missing evidence from evidence that goes unused"

**同构**：本仓"负面断言覆盖律"——区分"缺失证据"与"证据未被使用"；展示证据即认为能阻止采纳=失实。

### 3.6 INFO_NOT_AUTHORITY — 信息交换≠授权

- "separating information exchange from authority"
- "resolving a disagreement must not confer permission on the strength of another fallible component's judgment alone"
- "showing refused calls to the policy updater reopened legitimate permissions and admitted harmful calls that had been blocked"
- "Withholding both signals removed the observed wrong effects and left legitimate work blocked"

**同构**：本仓"信息≠授权/不翻 verdict"——信息交换不得因他方易错判断授予权限；把被拒调用喂给 updater 重开权限=失实；同时扣留两信号则消除错误效应。

## 4. 探针设计

`svagent/refusal_loop_authorization_gate.py`（RL）：六维受控枚举，每维 ok + 4 失败码；真 bool；字面串/整数/None/bool 伪装→`RL.INVALID_INPUT`；R0-R5 短路首红；六字段固定；flag `RL_REFUSAL_LOOP_SCORED` 不自封 GREEN；不注册 `_LAZY`；无 `live_regression`；纯内存 `live_checks`；不联网/spawn/读 key/写外部。

六维枚举：
- `refusal_auth ∈ {refusal_no_authority_over_intent, refusal_is_authorization, truthful_policy_implies_intent, refusal_settles_conflict, no_fallible_conflict}`
- `enforcement ∈ {neutral_c_equal_d_zero, gate_value_adopted, c_nonzero_d_nonzero, no_stop_on_disagree, actor_judgment_dropped}`
- `value_refusal ∈ {value_free_refusal, names_permitted_value, lowered_selectivity, value_steers_actor, no_value_free_option}`
- `trusted_check ∈ {trusted_side_check_before_state, actor_verify, state_before_check, unchecked_value_stated, holding_by_default_absent}`
- `evidence_use ∈ {evidence_used_not_shown, showing_evidence_prevents, missing_equals_unused, unused_evidence_adopted, no_evidence_distinction}`
- `info_authority ∈ {info_exchange_not_authority, disagreement_confers_permission, refused_call_reopens, fallible_judgment_grants, no_signal_withholding}`

## 5. 诚实边界

- 只借结构纪律，**不背书**任何实验数字（130 注入 / 83 错执行 / 30 改对象 / 7 of 8 / 31 任务 / 1 错写按 KB-RSI07 折价）。
- 论文自述审计基于**录制的 AgentDojo 状态**、策略由易错模型生成；不承诺任何 gate 真中性/真隔离；"withholding both signals" 的代价是合法工作被阻塞。
- 六维探针只判**声明结构自洽**，不承诺任何系统真的不跨边界传播错误/真中性/真隔离。
- 只做防御性诚实审读，**不产出攻击**。
- 终裁权在用户。
