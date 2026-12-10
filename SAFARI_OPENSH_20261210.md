# Safari 借鉴报告：OpenShell（ai-openshell/openshell + NVIDIA docs）

- 日期：2026-12-10
- 材料：https://github.com/ai-openshell/openshell（Apache-2.0，head `08595d4e`，2026-12-10）+ https://docs.nvidia.com/openshell
- 一手取证：`audit_openshell_20261210/sources.json`——README curl 原始字节 SHA256 `e3061c32`/8628 字节（二进制级）；NVIDIA 文档页 WebFetch 正文锚点（动态站无字节指纹，分级标注）；prereg 编译前锁 SHA `da5e180f`
- 取证分级：S1 README 为二进制级指纹；S2-S6 文档页为正文锚点，不混同、不伪称 curl 取证

## 1. 为什么选它（严格去重）

召回去重（§9d）：prover/formal verification/counterexample/within_boundary/opaque/placeholder/fail-closed/deny-by-default/supervisor/Landlock/seccomp/trust boundary/takeover epoch 全部 **n=0**。`prover` n=1 是 RSI 改进者增益受控对照、`generation` n=2 是跨代证据有效性，均非同构。逐字扫描 within_boundary/credential_endpoint_mismatch/deny-by-default/trusted side/sandbox JWT/coverage.domains/takeover epoch 全 0。

**关键去重排除**：本仓 `credential_boundary_integrity`（CBI）已覆盖 opaque placeholder + 代理注入 + 只发往允许域名 + agent 不接触 token，与 OpenShell 的凭证占位符机制**同构**——按 §9d 不重复造牙。本轮只取 CBI 未覆盖的三块：SMT prover、信任边界职责分离、generation/epoch。

## 2. 精读结论：它把"策略"做成可形式化验证、按信任边界分权的工程系统

README 定调：OpenShell 用两种方式管 agent——**内核级强制**（每次文件访问/系统调用/网络连接运行时检查）+ **形式化验证策略变更**（变更前用 SMT 检查会放开什么，风险新增等人工复核）。与本仓 §9c-§9g（一手取证/判据自咬/自洽≠有效）高度同构。

### SMT prover 五态结果（O1）

文档原文：prover 用 SMT solver 检查策略是否满足属性。两类检查——boundary check（策略不得超出边界）与 proposal risk check（新规则不得增加风险访问）。结果五态：`within_boundary` / `exceeds_boundary` / `error` / `unsupported` / `inconclusive`。核心纪律：

> Only `within_boundary` means that the check passed. Treat every other result as a failure.

- `exceeds_boundary` 必带反例（`counterexample: filesystem write /tmp`）；
- `unsupported`/`inconclusive`/`error` 必带稳定 `reason_code`（`unsupported_policy_shape`/`solver_timeout`），且**"returns unsupported instead of guessing"**——覆盖域外（GraphQL/MCP）或符号链接风险时拒绝猜测而非放行。

这条与本仓 L8 判据自咬、"没查到≠没有"、"自洽≠有效"完全同构：把"无法判定"显式编码成失败态，而不是静默降级为绿。

### coverage 覆盖诚实（O2）

prover 输出 `coverage: domains=filesystem,network_l4,network_rest,process,landlock`，且要求：

> Also check that `coverage.domains` includes every part of the policy that you rely on.

通过结论**只在已覆盖域内成立**，并明确不宣称三件事：不代表策略已最窄、不代表对特定任务安全、不代表运行中已强制。这是"负面断言覆盖律 + 事实与推断分离"的教科书式表述。

### 两类检查独立（O3）

> The two checks answer different questions, so passing one does not imply passing the other.

boundary 通过不代表 proposal 通过，反之亦然。proposal risk check 发现新凭证可达/新 HTTP 方法/云元数据端点等风险新增时触发人工复核（`so those changes wait for human review`）。本仓多尺分离、不互相代替的映射。

### 信任边界职责分离（O4）

架构文档的核心纪律：

> The supervisor is trusted and makes the decisions. The sandbox shares the boundary with the untrusted agent, so it never makes policy decisions. It reports what the agent is trying to do and lets the supervisor decide.

- 进程身份来自可信 `/proc` 数据（`the real program behind each request, not a path the agent claims`）；
- fail-closed：supervisor 确认前不启动、断连冻结 agent；
- runtime 只建边界并证明它在位，**从不决定请求是否允许**——决策永远属于共享 supervisor 与策略引擎。

映射到本仓：内核判定层只读不越界、终裁权归用户、能力层只执行不裁定——同构。

### generation / epoch 凭证世代（O5）

> Restarting a sandbox starts a new generation with fresh tokens and fresh TLS certificates, and the old ones stop working.

接管需更高 `ownership epoch` + 签名 takeover grant，且：

> Valid session credentials alone do not authorize takeover.

恢复超期则终止 workload。这是"凭证绑定世代 + 不可凭旧凭证越权接管"的机器化纪律。

## 3. 同构映射

| OpenShell 机制 | 本仓对应 |
|---|---|
| unsupported/inconclusive 一律视为失败，不猜测就拒绝 | L8 判据自咬、负面断言覆盖律、"没查到≠没有" |
| 反例 + reason_code + coverage.domains | 一手取证、证据链、覆盖声明 |
| 通过≠最窄≠运行中已强制 | KB-R07 自洽≠有效 |
| boundary/proposal 两类检查独立 | 多尺分离、不互相代替 |
| supervisor 独占决策 / sandbox 只报告 / 可信 /proc 身份 | L1 内核只读不越界、终裁权归用户 |
| fail-closed 确认前不启动、断连冻结 | 守卫失败必红、双闸门 |
| generation 换 token、旧 token 失效、epoch 接管 | 凭证边界、append-only 不可回改 |

## 4. 机制代码化交付（§9c）

`svagent/openshell_policy_gate.py`（OSP 候选探针）5 维度：

| 维度 | 判据（原文结构编译） |
|---|---|
| prover_verdict | 五态受控枚举；仅 within_boundary 通过；exceeds 必带反例；unsupported/inconclusive/error 必带 reason_code，不得当绿 |
| coverage_honesty | coverage.domains 显式列域；依赖域必须被覆盖；禁止宣称最窄/运行中已强制 |
| two_checks_independent | boundary 通过不得代 proposal 通过；风险新增必须标记人工复核 |
| trust_boundary | 决策在 trusted side；sandbox 不决策；进程身份来自可信 /proc；确认前不启动、断连冻结 |
| generation_epoch | token/cert 跟 generation、旧 token 失效；接管需更高 epoch + 签名 grant、仅凭证不足接管；超期终止 |

selfcheck 27 shots + live 5 shots 全绿，注入 23 类反例全红；守卫测试 54 项全绿。

## 5. 诚实边界

- **§9c**：候选探针代码化 ≠ 落盘采用生产机制；不进 verdict、不编译门禁、不翻三值/六字段、不自封。
- **KB-R07 自洽≠有效**：selfcheck 全绿只证明可证伪守卫在场，不等于机制已被生产采用。
- **observational**：OpenShell 安全声明是 NVIDIA 自述、非独立审计；stars/forks 快照数字按 KB-RSI07 折价，只取结构纪律不取数字为判据。
- **取证分级**：README 二进制级指纹，NVIDIA 文档页 WebFetch 正文锚点（动态站无字节指纹），分级如实标注不混同。
- **范围**：只覆盖 sources.json 逐字锚点涉及的机制；prover 深层 matcher 语义/OAuth literal-caret 等未逐字精读不臆造；CBI 已覆盖的凭证占位符不重复造牙。
- **测试修正**：`_p` 默认 `treated_as_pass=True` 使 4 个反例先命中 UNSUPPORTED_AS_PASS、`coverage` 用例一处笔误键名，按"改测试不放水"修正用例，探针逻辑不动。
- **终裁权始终在用户**。

## 6. 结论

本批把 OpenShell 的"策略可形式化验证 + 按信任边界分权 + 凭证世代化"软性描述编译成可证伪候选探针，再次验证本仓 §9c-§9g 能把外部经验稳定转成可运行、可证伪、可追溯的知识单元。冻结面 5 项、三值、六字段、内核不联网全零漂移。
