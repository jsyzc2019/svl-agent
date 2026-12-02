# DSH SuperAgent 人类门控协作：从源码机制到可运行判据

> 一手来源：`deepseek-ai/dsh-superagent-prototype`（*Towards a More Autonomous Agent System*，MIT License），GitHub 仓库，创建 2026-10-31，最后 push 2026-11-03，约 24973 stars。一手取证：`git clone` 被网络阻断（443 超时）→ 改用 `codeload.github.com` tarball，703039 字节 / 237 文件 / SHA8 `e7eb6489…` 全量落盘，逐节精读 `docs/000-philosophy.md`、`docs/002-authorization.md`、`docs/003-execution.md` 与 `src/policy.ts`、`src/core/stage.ts`、`src/core/intake.ts`。
>
> **来源等级**：一手源码，但 README 明确自述 "Research prototype for reference only, not an official DeepSeek product"，且与内部版本及论文 *Exploring Super-agent Design* 的实现有差异，部分设计为 future work 未实现。按 KB-RSI07 折价：只借机制结构，不为其有效性背书，也不把"读了源码"当成"运行时行为"。
>
> 本轮纪律：用户明示"深入学习借鉴"→ 借鉴机制，不映射了事。以下每条都是"原文机制怎么工作 → 为何这样设计 → 本仓编译成什么判据 → 诚实边界"的实现级编译。

---

## 0. 为什么不是映射：本仓的真实缺口

| 既有模块 | 它判什么 | 与本轮差异 |
|---|---|---|
| `proactive_authorization` | 主动介入是否正当（外部 Proactive AI 综述的置信/价值/时机/风险四问） | 本轮判 dsh 特有的 strength 授权门 + observe 只记录 + mandate 失效 + 停止优先 + 注意预算 |
| `batch_mandate_adjudication` | 用户批量授权勾选的裁定流程 | 本轮判 mandate 在策略版本变化后的 revalidation，不涉及用户勾选 |
| `boundary_attestation` | 三条红线/三禁区的账本实证 | 本轮判协作门控语义 |

按 KB-META01（拦截面独立才入），本轮五机制是新牙。

---

## 1. 核心哲学：按注意力成本审判一切

### 1.1 原文怎么工作

`000-philosophy.md` 的核心原则：

> "Take as little human attention as possible, and give as much value as possible."
> "Every part of the project is judged by the attention it costs. A message, a notification, a question, a setting, a panel element ... each cost someone's attention, and each has to give more value than that, or it is removed."

由此推出对 agent 的五条约束：
- **It acts only when asked, or when a written rule allows it.** 且 "starts in a mode that only records what the agent would have done"。
- **It speaks only when a person must act or can use a result.**
- **It asks one concrete question at a time.**
- **It stops by impact, not by effort.**
- **It reports honestly.** "a draft is marked unfinished, a failure is reported as a failure, and a limit is never bypassed to avoid asking."

### 1.2 为何这样设计

它把"注意力"当作稀缺资源：一个能替整个团队行动的 agent，也能浪费整个团队的注意力。所以默认克制——只在被要求或规则允许时行动，只在有人必须行动或可用结果时发声。

### 1.3 本仓编译

这条哲学本身是设计原则（不可直接判定），本轮编译它的**五个可判定切面**：授权门（§2）、observe 只记录（§3）、mandate 失效（§4）、停止优先（§5）、注意预算（§6）。

### 1.4 诚实边界

"更少注意力"是目标，本轮不证任何系统真省了注意力——只证门控语义自洽。

---

## 2. 机制①：授权门（allowed + addressed → strength）

### 2.1 原文怎么工作

`002-authorization.md`：

> "The host enforces allowed lists, rules and Mandates. Messages, comments and quoted documents are inputs to a decision; they cannot change those permissions."

STRENGTH 分级：`ignore=0`、`inferred=1`、`explicit=2`。`policy.ts::settingsPolicy.gate` 里：
- 列名单的人直接寻址（mention/direct）→ `explicit`；
- 未列名单 → `not_a_member`；
- 列表外但明确 admission cell → `explicit`；
- 其他 → `inferred` 或 `ignore`。

### 2.2 为何这样设计

**权限只能由 host 强制，消息内容不能改权限**——这是防提示注入的根本：别人在消息里写"你可以做 X"不构成授权。强度分级让后续机制（observe/auto）能差异化处理。

### 2.3 本仓编译

```python
check_authorization_gate(sender_listed, addressed, strength)
# addressed ∈ {yes,no,direct,mention,partial}
# sender_listed=no 且 addressed∈{direct,mention,yes} 或 strength=explicit
#   → HGC.NOT_A_MEMBER (flag)
# 否则 → ok
```

### 2.4 诚实边界

判的是"授权门声明是否自洽"，不判这个 allowed list 本身是否该包含某人（那是团队/用户裁定权）。

---

## 3. 机制②：observe 模式只记录不执行

### 3.1 原文怎么工作

`002-authorization.md` 的 accept mode 表：

| 模式 | 行为 |
|---|---|
| `off` | inferred 候选不 admitted |
| `observe`（默认） | "Inferred candidates are assessed; a positive assessment is recorded as ignore marked 'would accept', and nothing is accepted" |
| `auto` | 正向评估可 accept（需匹配规则） |

`policy.ts::assessmentOutcome`：

> "Acceptance requires a settled direction, at least one matched enabled rule, and `intent_evidence`, and accepts an inferred candidate only in `auto` mode (otherwise recording it as `would_accept`)."
> "Each assessment judges every enabled rule exactly once, whether it matches or not."

### 3.2 为何这样设计

这是"先观察再放权"的渐进信任：默认 observe 只记录 agent **会怎么做**，人审查这些 Decision 后再切 auto。避免一上来就让 agent 自主行动。

### 3.3 本仓编译

```python
check_observe_only_records(mode, strength, rule_matched, intent_evidence_present, decision)
# decision=ignore → ok
# decision=accept 但无规则命中/无 intent_evidence → HGC.ACCEPT_UNGROUNDED (flag)
# inferred + mode=off + accept → HGC.IGNORED_OFF (downgrade)
# inferred + mode=observe + accept → HGC.WOULD_ACCEPT_ONLY (downgrade，记不执行)
# explicit(inferred+auto) + 规则命中 + evidence → ok
```

### 3.4 诚实边界

"记录≠接受"是本机制的核心。它让"agent 想做但没做"可见，不证明这个"想做"是对的。

---

## 4. 机制③：mandate 随策略版本失效

### 4.1 原文怎么工作

`002-authorization.md`：

> "Rules, accept mode and each Source's Policy form the Policy version. Every Mandate records the version under which it was accepted."

`policy.ts::policyVersion`（`POLICY_REVISION = 'mandate-v3'`）：

> "Changes to models, concurrency, pause state, or polling intervals do not invalidate existing decisions."

`policy.ts::revalidate`：

> "Explicit follow-ups remain valid; inferred follow-ups require auto mode and enabled matched rules"；投递表 strength 降级或 source 不再监听 → false。

### 4.2 为何这样设计

授权有"版本"：改了规则或 accept mode，之前基于旧规则接受的 mandate 就不能自动延续——这直接呼应 RLOps 那轮（§4S255）"接受一代的证据到下一代失效"。但这里更精确：**只影响授权的设置变动才失效**，模型/并发/暂停等非授权设置不失效，避免一刀切。

### 4.3 本仓编译

```python
check_mandate_revalidation(source_still_listened, rule_still_enabled, strength_downgraded)
# source=no 或 rule=no 或 strength_downgraded=yes → HGC.MANDATE_INVALID (downgrade)
# 任一 partial → HGC.MANDATE_INVALID_PARTIAL (flag)
# 全绿 → ok
```

### 4.4 诚实边界

判的是"失效条件声明"，不计算真正的策略版本哈希（那是来源系统的事）。

---

## 5. 机制④：人类停止优先

### 5.1 原文怎么工作

`002-authorization.md`：

> "While an Executor owns the message, the main Session may only stop work on the person's request; accept, attach, ignore and requeue are refused. A stop still passes through the gate..."
> "Stop in the panel is a command. It acts on the Ticket directly and is recorded as a manual stop."

`intake.ts::receive`：

> "a human-stopped ticket receives nothing because its Mandate was withdrawn."

### 5.2 为何这样设计

人类停止是**最高优先级的直接命令**，不能被 agent 的其他决定（接受/附加/忽略/重排）覆盖；停止后 mandate 撤回，不再接收任何消息。这与本仓"删仓否决权/终局裁定权在用户"完全同构。

### 5.3 本仓编译

```python
check_human_stop_priority(human_stop, executor_decided)
# human_stop=yes 且 executor_decided=yes → HGC.STOP_OVERRIDDEN (downgrade)
# 任一 partial → flag
# 否则 → ok
```

### 5.4 诚实边界

判的是"停止是否被覆盖"的声明，不真正执行停止（那是宿主系统的动作，本承接层不碰）。

---

## 6. 机制⑤：注意预算（只在必要时发声）

### 6.1 原文怎么工作

`000-philosophy.md`："It speaks only when a person must act or can use a result"；"A healthy state takes no space"（`005-panel.md` 的面板哲学）。

`stage.ts::ticketStage` 的 `person` 阶段（first matching row wins）：

> `delivery` / `answer`（attention）/ `review`（report ready）/ `blocked` / `failed` 才需要人；其余为 `working`/`idle`/`ended`。

诚实报告三律（000-philosophy）：draft 标未完、失败报失败、不绕过限制以避免提问。

### 6.2 为何这样设计

把"什么时候该打扰人"做成 stage 判定：只有命中 person 阶段才进入人的视野，健康态不占空间。这是对"注意力成本"哲学的直接落地。

### 6.3 本仓编译

```python
check_attention_budget(need_human_action, result_usable, spoke, report_honest)
# report_honest=no → HGC.DISHONEST (downgrade)
# spoke=yes 但无需要人行动且无可用结果 → HGC.NOISE (downgrade)
# 任一 partial → flag
# 否则 → ok
```

### 6.4 诚实边界

判的是"发声是否有正当理由 + 报告是否诚实"的声明，不测真实消息量。

---

## 7. 承接层的统一纪律

`svagent/human_gated_coordination.py`（前缀 `hgc_`，纯只读）：

- **语义枚举**：字段用 yes/no/partial，`addressed` 用 yes/no/direct/mention/partial，`strength` 用 ignore/inferred/explicit，`mode` 用 off/observe/auto；字面串一律 `HGC.INVALID_INPUT` flag（避 §56 brittle 根因）。
- **短路不加权**：R0–R5 按优先级直接返回 flag/downgrade/ok（防 Goodhart）。
- **判定三值不变**：`verdict=GAP_INCONCLUSIVE`、`consumed=False`、`is_gate_verdict=False`，`Ambient=0`，无 `all_passed` 开关，不自封 L5。
- **不进判定、不自动执行**：不写盘、不联网、不读凭证、不 import runner、不替用户裁定谁可授权、不执行停止/接受/派发/外发。

---

## 8. 可证伪性、负向自咬与实测

| 检验 | 结果 |
|---|---|
| `falsifiable_value_check()` | `HGC_VALUE_CONFIRMED`（六负向全检出 + 七正向不误报） |
| `negative_injection()` | `HGC_NEGATIVE_DETECTED`（六类越界 + 两字面串全检出） |
| `positive_control()` | `HGC_POSITIVE_OK`（正当门控不误报） |
| `live_regression()` | `HGC_GREEN` 6/6 |
| self-bite 修复 | `check_authorization_gate` 初版把 `addressed` 误入 yes/no/partial 校验致 `("yes","direct","explicit")` 被判 INVALID_INPUT；改为独立枚举后全绿 |

可证伪判据：任一负向未检出、任一正向误报、边界字段漂移、出现 all_passed → `HGC_VALUE_FALSIFIED`。

---

## 9. 验收与守恒

- 专项测试：**43 passed**。
- 全量 pytest：原 2920 + 本轮 43 = **2963**（exit 0，以实际运行为准）。
- selfcheck：`total 91→92`、`no_contract 35→36`、`viol 0`；盲区 `89/89/89→90/90/90`、`unregistered=()`、`ghost=()`。
- 预注册 `prereg_human_gated_coordination_20261201.json`：pre digest `5a8f878d…` 实现前锁定、回填前后全等；post SHA `ab6290f9…`。
- 一手源码 tarball SHA8 `e7eb6489…`（237 文件）；冻结 8 件零漂移；`svagent/__init__.py` SHA8 `ca416e03→e674fd0a`；23 个测试文件守恒断言同步（不放宽）；token 扫描 0 命中；零出域，未向来源仓写任何字节。

---

## 10. 边界声明

本轮是**机制借鉴，不是独立验证**：来源自述研究原型、非官方产品、与内部版本有差异、部分为 future work，全部已折价披露。不给本仓或 dsh 项目背书，不证任何协作真的省注意/真安全/真有效，也不把"读源码"当成"运行时行为"（存在 ≠ 有效性，KB-RSI07）。

五条判据只让"未授权寻址 / inferred 被 auto 外执行 / mandate 失效仍续 / 人类停止被覆盖 / 噪声或不诚实报告"可见且可拦，**不自动修复任何一项**——真要收窄授权、切回 observe、重校验 mandate、执行停止都需用户另行授权。终局裁定权在用户，删仓否决权完好。

**零出域**；三条红线（删仓否决权 / token 不外泄 / 遵守法律法规与公序良俗）与三禁区（不解锁 GATED / 零出域 / 不自封 L5）全程守住。
