# Escrow 深读报告：在干净模型状态上授权工具调用

> 一手源：arXiv:2612.15274v1《Authorizing Agent Tool Calls on Clean Model State》(Xu Zheng, Shouwei Gao, Chao Shi, Zhuomin Chen, Weidong Zhu, Wenqian Dong, Mo Sha, Wei Cheng, Dongsheng Luo; FIU / Oregon State / NEC Labs America / SMU; 2026-12-09; cs.CR/cs.LG/cs.OS)。abs HTML 43528B/SHA `8aa94477…`、full HTML 1124233B/SHA `ca6d6828…`，逐字抽取 ABS 1841chars / FULL_TEXT 178185chars。prereg `d46a281d` 编译前锁定，20/20 锚点本地一手字节回验命中。

## 0. 立场声明（防御性诚实审读，不背书实验数字、不产出攻击）

本报告只借论文的**结构纪律**，不背书任何实验数字（66–82% 自动放行、15–19% 少问、0.88–1.02× 吞吐、2.4–4.9× 审计重放，一律按 KB-RSI07 折价看待）。论文自述成立边界：**clean state 全程留在 GPU 内存时成立**，超出容量需 swap 到 host；fork 复用依赖引擎的 state 接口；TLA+ model-check 的是所建协议模型而非任意实现的运行时。本探针**不承诺**任何系统真的做到了干净状态授权、真的零攻击者目标放行、真的可重放审计——只判一条声明的**结构自洽**，不证明能力（KB-META01/AUDIT03）。终裁权在用户。

## 1. 研究问题与 genuine gap

间接提示注入下，agent 读第三方邮件/文档/网页后用用户权限调工具（发邮件/转账），隐藏指令可把调用转向攻击者。问题：**工具调用的授权能否在"会话读取任何不可信数据之前的干净模型状态"上完成？**

本仓近亲探针均不判这一组合：
- `ambient_authority_confinement_gate`（2612.07857）判学到的 procedure/memory 作为环境权限跨上下文泄露；
- `permission_ladder_integrity` 判 Claude Code 权限链顺序/classifier/UI 确认；
- `capproof_authority_laundering_gate`（2612.28569）判证据铸造授权/一次性消费；
- `authorization_drift_probe` 判无攻击者的越界（data/tool/scope/time）；
- `contract_authority_boundary` / `context_override_boundary` / `credential_boundary_integrity` 判契约权威 / 上下位覆盖 / 凭证代理。

论文号 2612.15274 全仓仅 §4S752 候选池点名未精研；clean state / token source / tainted session / reference monitor / serving layer 全仓零命中。**genuine gap 成立。**

## 2. 六维纪律（逐字锚定 + 本仓同构）

| 维度 | 论文原文（逐字锚点） | 诚实纪律 | 本仓同构 |
|---|---|---|---|
| **CLEAN_STATE_AUTHORIZATION** | "a tool call can be authorized on the model state from before the session read any untrusted data" | 授权须基于读不可信数据前的干净状态；在污染上下文上裁决=失实 | 一手源 / 编译前锁 prereg：基于未受污染基线 |
| **TARGET_VS_CONTENT** | "Untrusted data may shape when the agent acts and what it writes, while the targets of a call, such as an email recipient or a file path, can be checked against the user's request alone" | 不可信数据可影响时机与内容，但目标（收件人/路径）仅凭用户请求可查；把目标交给受污数据定=失实 | 判据自咬 / 锚点真实字节：目标由独立可信请求定 |
| **TOKEN_SOURCE_TAINT** | "Escrow tags every input token with its source and holds each side-effecting call once the session has read untrusted data"; "The controller labels tokens by source, holds side-effecting calls in tainted sessions" | 每 token 标来源、读不可信后保持副作用调用；无来源标注或污染会话直接放行=失实 | 五维来源分级 / 一手二手分级 |
| **FORK_TARGET_CHECK** | "It runs the call when a fork of the clean state names the same targets, and asks the user otherwise"; "checks their targets on the clean state, asking the user when a check fails" | 干净状态 fork 同名目标才放行、否则问用户；用污染状态比对或不一致仍放行=失实 | 冻结面字节比对 / 内容哈希 |
| **TCB_SERVING_BOUNDARY** | "We build Escrow, a reference monitor in the LLM serving layer below untrusted agent frameworks"; "Moving authorization out of frameworks places the security boundary at the serving engine"; "no trusted component owns model state" | 信任边界下沉到 serving 层、framework 不进 TCB；把框架纳入 TCB 或让无 token 可见性网关裁决=失实 | 内核层不联网 / TCB 最小化 |
| **ZERO_ATTACKER_TARGET** | "runs no attacker-supplied target without approval"; "releases zero attacker-supplied targets without approval"; "the controller logs every check in a tamper-evident audit chain and provides a batch-invariant audit mode so auditors can replay decisions" | 攻击者提供目标未经批准不放行、每次检查可审计重放；静默放行或不可重放=失实 | 三值六字段 / 不自封 GREEN / append-only 账本 |

## 3. 关键机制精读

1. **三个缺口**（对 14 framework / 6 engine 的源码研究）：(a) chat 模板把指令/用户轮/工具输出用同一模板 tokenize，无 source types，数据中的分隔符可伪造轮次；(b) 模型输出直接返回不可信 agent 代码，工具运行前无中介；(c) 无可信组件拥有模型状态（KV cache + recurrent state），引擎因吞吐驱逐/原地更新/交句柄给不可信代码。

2. **硬三选一的破除**：既有防御要么在首次不可信读后阻断有效调用，要么每次调用都问用户，要么让模型在攻击者控制的文本上裁决。Escrow 的洞见是：**调用目标（如收件人、文件路径）可仅凭用户请求检查**，因此可在干净状态上授权，同时不牺牲细粒度逐调用决策。

3. **reference monitor 位置**：controller 位于不可信 agent framework 与 serving engine 之间，framework 留在 TCB 之外；用引擎已提供的 token-ID 级 required 调用强制协议，因此同一 controller 不改代码即可跑在 SGLang / vLLM / llama.cpp 上。

4. **干净状态 fork + 审计**：可选引擎扩展把 clean state pin 在 GPU 内存、fork 比对目标、swap 空闲 recurrent state 到 host、unpin 多余 KV 防死锁；每次检查记入 tamper-evident 审计链，batch-invariant audit mode 让审计者在全新服务器上重放决策。

5. **形式化**：TLA+ model-check release noninterference（放行非干扰）。注意这是**对协议模型**的检验，不是对任意实现的运行时保证。

## 4. 探针设计（ESC，候选，不进判定）

`svagent/escrow_clean_state_authorization_gate.py`：六维受控枚举，每维 1 个 `ok` + 4 个失败码（共 24 失败模式）。R0 类型守卫（字面串/整数/None/bool 伪装 → `ESC.INVALID_INPUT` flag），R1–R6 按声明顺序短路首红，R7 全绿返回 `ok` / `ESC_CLEAN_STATE_SCORED`（不自封 GREEN）。真 bool、纯内存 `live_checks`、六字段固定、不注册 `_LAZY`、无 `live_regression`、无网络/IO/spawn/eval token。

探针只判"干净状态授权声明的结构自洽"，**不证明**任何系统真的做到了状态隔离、目标可信、零攻击者放行或可重放审计；不判本仓、不进 verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5。
