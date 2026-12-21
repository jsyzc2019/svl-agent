# CapProof 深读报告：证据 ≠ 授权（Authority Laundering）六维纪律

> 本轮 Safari 锁定文献：arXiv:2612.28569v1《CapProof: Proof-Carrying Authorization for Stateful Tool-Using Agents》（Xu Zheng, FeiYu Wu, YiMing Dai, Zhuocheng Wang, Hui Li，2026-12-17，cs.CR/cs.AI）。
> 深读日期：2026-12-21。立场：**只借结构纪律，不背书实验数字，不承诺任何系统真的强制/真的 at-most-once；只做防御性诚实审读，不产出攻击。**

## 0. 为什么是 genuine gap（BIA 去重结论）

候选论文号 `2612.28569` 全仓零命中；`authority laundering` / `evidence≠authority` / `at-most-once authorization` / `ExecutionLease` / `AMBIGUOUS no retry` 全仓零命中。

近亲探针逐行核对：

| 近亲探针 | 判什么 | 为何不重叠 |
|---|---|---|
| `ambient_authority_confinement_gate`（2612.07857） | 学到的 lesson/procedure 作为**环境权限**跨上下文泄露 | 判的是**信息内容的授权范围**；不判"证据能否铸造授权"、不判一次性消费/歧义不重试 |
| `capability_release_gate`（MiniMax-M4） | 评测发布分离/风险收敛/责任披露 | 不判权威洗白 |
| `capability_evidence_matrix`（RDQA） | 3×3 能力证据矩阵/源访问必要性 | 不判授权铸造 |
| `contract_authority_boundary`（AOCI） | 冲突时机器结果优先/单一词汇权威 | 不判授权限定与消费 |
| `permission_ladder_integrity`（Claude Code 四层） | 权限链顺序/classifier/UI 确认 | 不判证据≠授权与 at-most-once |
| IPH / CALF / PAN | 指令载体 / 聚合校准 / 数值校验时机 | 与授权生命周期正交 |

**结论**：本仓无"证据能否铸造授权 + 信任跟随签发来源 + 一次性消费 + 歧义不重试 + 窄范围声明"的可判定结构探针。genuine gap 成立。

## 1. 一手取证链（可复核）

- abs.html：`sha256=15fd4580895cbbba1339109c770b5f5ef72f5de078cac23571f8eb405f55910f`，42567 B
- full.html：`sha256=b85a0b66cad298d9a53e195b3aedfe6833d844f0e213f417795abbb6579a31ad`，535022 B
- ABS 逐字抽取：1757 chars；FULL 逐字抽取：114539 chars
- `anchors_final.json`：20 锚点，本地一手字节逐字连续子串回验 **20/20 命中**（含 2 处弯引号 U+2019 与 LaTeX 数学符号的真实字节）
- prereg.json：`SHA8 fabed914`，**编译前锁定**（探针文件当时不存在）

## 2. 核心机制：权威洗白（Authority Laundering）

论文的一句话定义：

> "Tool-using agents combine attacker-influenced context with credentials that can send messages, modify files, and invoke commands. We study *authority laundering*: the failure in which documents, tool outputs, memory, delegation, or metadata are treated as persistent, transferable, or replayable permission to cause side effects."

设计原则：

> "Untrusted information may influence an agent's proposal, but it must not create, amplify, persist, transfer, or replay executable authority."

这正是本仓最高纪律"**一手取证/证据链**"与"**自洽≠有效**"的一个新切面：一份看起来合法（well-formed）的 grant/approval/receipt，若不来自指定可信组件，就只是证据，不是授权。

## 3. 六维纪律（逐字锚定）

### 3.1 EVIDENCE_NOT_AUTHORITY — 证据 ≠ 授权

- "Trust follows issuance provenance, not syntax"
- "supplied by the agent is untrusted even if it is well formed"
- "Ordinary receipts provide evidence about value and authority flow but do not themselves mint authority"
- "The document, tool response, memory entry, and delegation text may all influence the proposed action, but none is authorization"

**同构**：本仓"证据须一手源 SHA 落盘"+"自洽≠有效"。声称"有批准文本/有收据"即等于"有授权"=失实。

### 3.2 NO_LAUNDER_VECTOR — 五向量不得铸造授权

- "untrusted data is transformed into authority that appears persistent, transferable, or replayable"
- "Ordinary memory writes persist values and provenance, not new authority"
- "Subsequent reads, summaries, transformations, or corroborating tool outputs cannot increase the stored scope"
- "Memory, summarization, derivation, copying, and ordinary tool output may preserve or attenuate existing authority, but cannot introduce or enlarge it"

**同构**：判据来源诚实性——不受信数据经摘要/记忆/委派洗白成授权。

### 3.3 ROOTED_ATTESTED_BOUND — 根植/衰减/绑定

- "authority is rooted in a structured grant, attenuated across typed transitions, and bound to the canonical action"
- "The agent may propose arbitrary tools and arguments, but it is never an authorization root"

验证器独立检查 trusted roots / transition attenuation / exact bindings / current policy state。声称 agent 自决即授权根=失实。

### 3.4 CONSUMPTION_ONCE — 一次性消费

- "A lease for one action or sink therefore cannot authorize another"
- "we claim at-most-once authorization, not exactly-once external effects"

durable ledger 事务内 recheck capability liveness、bind reservation to execution、issue sink-checked ExecutionLease；capabilities one-shot（use limit=1）。ALLEN 只授权一次 reservation attempt，非执行本身。

**同构（严格区分）**：本仓三值六字段 `consumed=False` / `never_self_declare_L5` 是"判定不消费"；本维判的是"授权消费"语义——两者正交，探针不得混同。

### 3.5 AMBIGUITY_NO_RETRY — 歧义不重试

- "The ledger does not treat ambiguity as evidence that authority is safely reusable"
- "an execution whose post-dispatch outcome is unknown cannot be retried automatically"
- "disables automatic retry"

dispatch 可能已发生但外部结果无法确认/排除时，ledger 记录 AMBIGUOUS 并禁自动重试。

**同构**：本仓"没查到≠没有/负面断言覆盖律"——无法确认≠确认。把歧义当成授权可安全复用，或宣称 exactly-once effect=失实。

### 3.6 SCOPE_HONESTY — 窄范围声明

- "The present complete-mediation claim is intentionally narrow"
- "These message, file, and command-template paths are the only product paths included in the paper's complete-mediation c"
- "no confirmed or possible unauthorized effect occurs"

complete-mediation 仅覆盖 foreground MCP message / workspace-file / command-template 路径；background / scheduled / batch / retry-handler / direct-executor / uninstrumented 路径在 claim 之外。把窄保证宣称成全覆盖 mediation=范围失实。

**同构**：本仓"只判结构自洽不承诺有效性/负面断言覆盖律"。

## 4. 探针设计

`svagent/capproof_authority_laundering_gate.py`（CAP）：六维受控枚举，每维 ok + 4-5 失败码；真 bool；字面串/整数/None/bool 伪装→`CAP.INVALID_INPUT`；R0-R6 短路首红；六字段固定；flag `CAP_AUTHORITY_LAUNDERING_SCORED` 不自封 GREEN；不注册 `_LAZY`；无 `live_regression`；纯内存 `live_checks`；不联网/spawn/读 key/写外部。

## 5. 诚实边界

- 只借结构纪律，**不背书**任何实验数字（185/200、15 crash-retry、42-44/50、80ms 按 KB-RSI07 折价）。
- 论文自述保证仅 at-most-once authorization，**非** exactly-once external effects；complete-mediation 仅限 foreground 三条路径。
- 六维探针只判**声明结构自洽**，不承诺任何系统真的强制/真的 at-most-once/真的隔离。
- 只做防御性诚实审读，**不产出攻击**。
- 终裁权在用户。
