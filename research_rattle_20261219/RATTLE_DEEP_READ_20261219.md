# Rattle 深读报告（github.com/anthropics/rattle @ 3237c149）

> 精研日期 2026-12-19｜Safari 一轮「阅读并借鉴」｜一手源见本目录四文件（SHA256 留痕于 sources.json）
> 立场：**只借结构纪律，不背书"已证明安全"声明**。项目自述 research preview / 未安全审计 / 多 known holes / 无 person 逐行读 AnTT 内核，按 KB-RSI07 折价，仅作"该设计声称什么"的一手断言记录。

## 1. 项目主张（一手锚定）

Rattle 是 Anthropic 的 Rust-like 依赖类型语言，目标是对通用程序做**从源码到目标处理器可执行字节的端到端验证**：函数带 `requires`/`ensures` 契约（用 AnTT 书写），契约提升为 MIR 上的证明义务，编译器经已验证后端把 MIR 降为 x86 Linux 可执行文件。仓库含三大产物：`rattle/`（语言/编译器/程序逻辑）、`antt/`（依赖类型理论与证明助手）、`x86-model/`（x86 与 Linux 的形式模型）。

但 README 与 THREAT_MODEL 用大量篇幅**自我设限**：
- "Rattle defends against a wrong proof. It doesn't defend against a wrong specification, a bug in its own trusted parts, or an attacker on the build machine."
- "Given a correct trusted base" —— 所有保证以信任基正确为前提。
- "no person has read the kernel line by line" —— AnTT 内核无人逐行读过。
- "Every search has found something, so expect more." —— 每次攻击审计都找到东西，预期还有更多。

> 边界声明：本探针只借其**验证诚实性的结构纪律**，不采信其性能数字（zlib 1.5x / 10x 编译 / <100ms 增量）、不采信"已证明安全"、不把 GRH 证明翻译等当作本仓能力证据。

## 2. 六维结构纪律（本轮采纳为候选探针骨架）

逐字锚点出自 README / THREAT_MODEL / THREAT_MODEL_DETAILS / SKILL.md（见 prereg.json，17/17 命中，编译前锁 SHA 407b0b17）。

| 维度 | 一手依据（逐字短语） | 纪律内核 | 失败模式 |
|---|---|---|---|
| **TRUSTED_BASE_EXPLICIT** | "Given a correct trusted base" / "What is trusted" / "no person has read the kernel line by line" | 任何"已验证"声明必须显式列出信任基与边界，并承认信任基未逐行核验 | no_trusted_base / implicit_trust / kernel_assumed_audited |
| **MIR_BOUNDARY_HONESTY** | "Proofs are about MIR" / "The front end isn't proved correct" / "the binary that you run is built with no verdict" | verdict 只覆盖被证明对象(MIR)，前端 lowering 与运行二进制的信任落差须明说 | scope_overclaimed / frontend_assumed_proved / binary_verdict_claimed |
| **CONTRACT_MISLEAD_GUARD** | "Contracts that mislead" / "The compiler accepts each of these with no warning" / "Checking what a contract says" | 判据须防"读起来强、实则说得更少"的模式绑定陷阱，并需独立重述校验 | pattern_bind_trap / self_attested_contract / unchecked_contract_claim |
| **FALSIFICATION_BY_BREAK** | "break the body on purpose and check that the build refuses it" / "A contract can be too weak and still prove" / "Every search has found something, so expect more" | 故意破坏实现后构建必须拒绝；只跑正例不够；每轮默认还有漏洞 | positive_only / no_break_test / claim_exhaustive |
| **NO_WEAKENING_UNDER_PRESSURE** | "Never get a pass by weakening a contract" / "if a claim can't be proved, say which goal is open and why" | 压力下不得弱化契约/加强 requires/加公理刷过；卡住须报未决目标 | contract_weakened / requires_strengthened / axiom_pad |
| **VACUOUS_TRUTH_AWARENESS** | "overflows its stack immediately satisfies any contract" / "a program can break some of them itself" / "A library that builds may still have a false contract" | 警觉空洞真值：前提不可能满足时契约自动成立；环境假设运行时无人检查；build≠proved | vacuity_ignored / env_assumption_hidden / build_equals_proved |

## 3. 与主仓治理的同构点（为什么值得借鉴）

1. **信任基显式化 ≈ 冻结五件套 + 三值六字段**：Rattle 所有保证以 "Given a correct trusted base" 为前提并显式列 "What is trusted"；本仓 kernel/宪法/权威态/result/账本前 2400 行字节锁，判定三值 + 六字段边界固定，改前必停。
2. **MIR 边界诚实 ≈ 自洽≠有效 / 存在≠有效**：Rattle 承认 verdict 只覆盖 MIR、前端未证、二进制无 verdict；本仓 KB-R07 "自洽 vs 有效"、AUDIT03 "存在≠有效性"，判据只判声明结构自洽不承诺能力真达标。
3. **契约误导防护 ≈ 负面断言覆盖律 + 判据自咬**：Rattle "Contracts that mislead" 列举模式绑定变量使 `Some LIMIT` 匹配任意 Some、"编译器无警告接受"；本仓"凡称无/没有/0，先声明用什么工具查、工具是否覆盖目标类"，锚点 miss 改工具/分级不放水。
4. **故意破坏反证 ≈ 负向反转注入逐类被抓**：Rattle skill "break the body on purpose and check that the build refuses it"；本仓守卫测试对每个新探针做负向反转注入、首红短路、橡皮图章检出。
5. **不放水 ≈ 判据自咬不改规则**：Rattle "Never get a pass by weakening a contract, strengthening a requires, or adding axioms"；本仓"锚点 miss 改工具/分级，不放水、不改规则、如实记录"。
6. **空洞真值警觉 ≈ ambient_still_zero + 不自封 L3/L5**：Rattle "overflows its stack immediately satisfies any contract"（前提不可满足则契约空真）、"A library that builds may still have a false contract"（build 不等于 proved）；本仓六字段 `ambient_still_zero=True, never_self_declare_L5=True`，不把"绿灯"当能力证据。

这组同构正是把 Rattle 判为 **genuine_gap 值得代码化** 的理由：它把本仓治理层遵循、但尚无独立体检探针的"验证诚实性六维纪律"落成可反转注入的受控枚举。

## 4. 去重结论（BIA，避免重复造轮子）

- **一手源全仓零命中**：`rattle` 词在 /workspace 的 .md/.py/.json 中 0 命中，无 `research_rattle_*` 目录（现场核验）。
- **近亲探针核验（不同构，弃用为本轮骨架）**：
  - `criterion_origin_honesty.py` 判"自评估系统是否披露判据可信度前提"（声明层），非判形式化验证信任基/证明范围。
  - `validation_honesty_gate.py` 判"校验-修复循环的执行期错误处理"（读失败≠零字），对象不同。
  - `verifier_lag_honesty_gate` / `proof_boundary_honesty` / `verification_boundary_honesty` 判 verifier 进步滞后 / 证明边界，均非"误导性契约 + 故意破坏反证 + 不放水 + 空洞真值"四机制组合。
- **结论**：**genuine_gap**，编译候选探针 `svagent/rattle_verification_honesty_gate.py`（RATTLE，sha8 见账本）。

## 5. 候选探针与边界

- 六维受控枚举，每维 ok + 3 失败模式，真 bool；字面串/整数/None/bool 伪装 → `RATTLE.INVALID_INPUT`；六维短路首红；整体 flag `RATTLE.VERIFICATION_HONESTY_SCORED`，**不自封 GREEN**。
- 六字段恒定：`verdict_unchanged=True, consumed=False, is_gate_verdict=False, ambient_still_zero=True, enters_verdict=False, never_self_declare_L5=True`。
- 不进 verdict/门禁、不注册 `_LAZY`、不定义 `live_regression`（纯内存 `live_checks`）、不联网/不 spawn/不读 key/不写外部。
- selfcheck 覆盖 18 失败模式 + 正例 + 伪装 + 六字段 + 优先级；守卫测试覆盖 prereg SHA、17 锚点、4 源 SHA、六维反转、冻结五件套、三值守恒。
- **不改冻结面/三值六字段，不自封 L3/L5，终裁权在用户。**

## 6. 一手索引

| 文件 | 说明 | SHA256 |
|---|---|---|
| README.md | 项目定位/威胁模型摘要/开放问题 | 61596a24… |
| THREAT_MODEL.md | 信任基/保证边界/机器假设/已知漏洞摘要 | d7aae082… |
| THREAT_MODEL_DETAILS.md | 误导性契约逐条/已知漏洞全文/攻击审计结论 | 14ce90a2… |
| SKILL.md | 给 AI 模型的验证工作流/反证纪律/不放水条款 | fefc5a2e… |
| prereg.json | 编译前锁（SHA 407b0b17…） | — |
