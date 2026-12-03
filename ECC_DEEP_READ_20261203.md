# ECC 开源项目精研报告（affaan-m/ECC）

## 0. 取证纪律与范围

- 一手来源：`https://github.com/affaan-m/ECC`（GitHub 仓库 + raw 源码直取 + GitHub Git Trees API），2026-12-03 精读。
- 取证方式：API 拉取完整目录树（6756 条目，`truncated=False`）；直取 10+ 核心源码文件逐行精读；README 英文/中文版对照。克隆因 RPC early EOF 失败、tarball 多次重试，故以 raw 一手源码为准。
- 范围纪律：只读精研，不安装、不执行其 setup/npx 脚本、不改本仓判定态、不出域 token。以下是机制事实与对照分析，不是采纳建议。

## 1. 项目画像（一手事实）

> About（逐字）: "The agent harness performance optimization system. Skills, instincts, memory, security, and research-first development for Claude Code, Codex, Opencode, Cursor and beyond."

| 项 | 事实 |
|---|---|
| 定位 | agent harness 工程操作系统：把"计划→测试→实现→审查→验证→记忆→改进"流程安装一次变成默认工作方式 |
| 规模 | 72 agents、328 skills、99 legacy command shims |
| 信条 | "Optimize the context window. Persist everything else." |
| 许可 | MIT（OSS 永久免费；ECC Pro 为私有仓托管 GitHub App） |
| 分布 | Shell/TS/Python/Go/Java/Perl/Markdown；7 harness 适配（Claude 最佳，Codex/Qoder 原生，Cursor/OpenCode/Gemini/Zed/Copilot 等受限适配） |
| 顶层结构 | docs 1550 / skills 660 / tests 646 / scripts 416 / docker 333 / pi 223 / rules 122 / agents 72 / commands 99 / hooks 10 |

## 2. 核心机制精读（逐行取证）

### 2.1 统一 hook dispatcher —— 对"三龙治水"的直接对照

`hooks/hooks.json` 注册 8 类事件（PreToolUse/UserPromptSubmit/PreCompact/SessionStart/PostToolUse/PostToolUseFailure/Stop/SessionEnd）。关键发现：**所有事件的 command 都收敛到三个 bootstrap 入口**，而非散点脚本：

- `plugin-hook-bootstrap.js`（PreToolUse 等）
- `posttooluse-dispatcher.js`（PostToolUse）
- `lifecycle-hook-bootstrap.js`（Stop/SessionEnd）

`posttooluse-dispatcher.js` 内部再以注册表分发：
- `SYNC_HOOKS` 8 项（hookify-runtime / design-quality-check / accumulator / console-warn / governance-capture / session-activity-tracker / metrics-bridge / context-monitor）
- `ASYNC_HOOKS` 4 项（bash-dispatcher / quality-gate / observe-continuous-learning / skill-track）
- 每项带 `id / matcher / profiles / script / run`，`matchesTool()` 做大小写归一匹配，`normalizeResult()` 统一 stdout/stderr/exitCode 归一化，且 `stdout===raw` 时置空（避免回显污染），并有 `buildDryRunPreview()`。

`lifecycle-hook-bootstrap.js` 的工程纪律（逐条取证）：
- runner 路径校验 `runner.startsWith(resolvedRoot + path.sep)`——防路径越界；
- `resolveTimeout()` 钳制到 1..300000ms，默认 30000；
- stdin 有界读取（`readStdinRaw` + `resolveMaxStdin`）；
- `ECC_HOOK_DEADLINE_MS` 向下传递；
- 失败时 stderr 可见、exitCode=1，但顶层 `main().catch` 只写 stderr 并 `exitCode=0`——不让 hook 崩溃阻断主流程；
- `exitAfterFlush()` 等两个流都 drain 完再退出，避免诊断丢失。

### 2.2 profile 门控（hook-flags.js）

- 三层配置优先级：ECC 环境变量 → Claude plugin option → `ecc/setup.json` 托管配置；
- `VALID_PROFILES = minimal|standard|strict`，`isHookEnabled()` 依次判：总开关→禁用 ID 集→profile 白名单；
- 严格布尔/整数字段解析（`parseBoolean` 只认 1/true/yes/on 与 0/false/no/off，其余回落默认）；
- 诊断信息 `sanitizeDiagnostic()` 剥离 ANSI 与非 ASCII，防注入；
- `ECC_DRY_RUN=1` 全局 dry-run。

### 2.3 context-gate —— 单一真值源 + 默认惰性

`context-gate-state.js` 注释逐字点明设计动机："Single source of truth for the context-gate thresholds so the advisory hooks ... can defer to the gate instead of emitting contradictory guidance in the same context band."

- 三个模式 `advisory|enforce|off`，**默认 `advisory`（完全惰性、不抑制任何东西）**，强制检查点重启只在 `enforce` 开启；
- 阈值默认 gate 90% / emergency 96%，`resolvePct()` 要求纯整数——注释明确 `parseInt('90abc')=90` 这类静默解析会"silently shift or disable the gate"，故拒绝；
- 被拒绝的 env 覆盖发**一次性** stderr 提示（per-process `Set` 去重），既暴露误配置又不刷屏；"a typo'd mode can never silently flip enforcement on"。

### 2.4 memory-vault —— 分层 + 可信边界 + 脱敏

`memory-vault.js` / `memory-vault-format.js`：

- 三层 scope：`project` / `team` / `user`，默认 recall scopes 为 `['project','team']`；
- 有 `MEMORY_KINDS / MEMORY_SCOPES / MEMORY_STATUSES / MEMORY_TRUST_STATES` 枚举与 schema version；
- 可信边界：`assertWithinTrustedRoot()` + `realpathNearestExisting()`，显式拒绝 symlink root/directory（"Refusing to access memory through symlink"）；
- 资源上限：MAX_FILES 5000 / MAX_SCAN_BYTES 16MB / MAX_DIAGNOSTICS 100 / MAX_QUERY_CHARS 500 / MAX_RESULTS 100；
- `findPotentialSecrets()` + `hasUnsafeControlCharacters()`：写前扫密钥与不安全控制字符；
- project vault 的 `.gitignore = '*\n!.gitignore\n'`（默认不入库）。

### 2.5 instinct relevance —— 确定性排序，拒绝 knob 膨胀

`instinct-relevance.js` 注释逐字："These are intentionally NOT env-configurable: part (b) of the issue asks for relevance ranking, not more tunable knobs."

- SessionStart 无任务，故"相关性"=位置/栈相关性；project-scoped +0.25、stack-match +0.2 加性 boost，叠加在 confidence 上；
- 全 token 匹配（非子串）避免 `go`/`good` 误命中；`c#`→csharp、`next.js`→nextjs 等归一；Go 大小写别名特判；
- 无项目作用域且无栈检测时所有 boost=0，退化为纯 confidence 排序（行为不变）；
- 纯函数、确定性——可测。

### 2.6 session-activity-tracker —— 凭证脱敏的精细工程

`session-activity-tracker.js` 把 de-identified per-tool 活动写入 `tool-usage.jsonl`：

- `CREDENTIAL_WORD` 匹配 secret/token/password/api_key/...（负向前瞻排除 `max_tokens`/`tokenizer`/`author`）；
- `ASSIGNMENT` 正则定位 `NAME=` / `"name":`，扫到值即替换为 `<REDACTED>`（含引号 JSON 值、bare 值）；
- 逐条正则覆盖 AWS AKIA/ASIA key、JWT、PEM 私钥、`gh[pousr]_`、`github_pat_`、Authorization 头、`--token=`；
- `truncateSummary()` 默认 220 字符，`sanitizeParamValue()` 深度上限 4、数组截 8、对象截 20 键；`stripAnsi` 去控制码。

### 2.7 proximity-tick —— agent 间内部协调（非外部通道）

`proximity-tick.js` 是 live loop：从 control-pane 状态扫描 agent 空间距离，经 `ecc2 messages send` 发 session-to-session 消息（ecc2 `messages` 表）。支持 `--dry-run`（只显示不发送）、`--watch N`（周期重扫、按 cooldown 去重）。源码明确："Messages are internal ECC agent-to-agent coordination ... not any external channel."

## 3. 对照本仓（RD-1）

| ECC 机制 | 本仓对应 | 覆盖判定 |
|---|---|---|
| 心跳/活动追踪 | `heartbeat_liveness_lease_probe` / `heartbeat_observable_crosscheck` / `heartbeat_writeback_guard` | 本仓已有 liveness/crosscheck/writeback guard 三探针 |
| 统一 dispatcher + 注册表 + profile 门控 + sync/async 分层 + dry-run | 全仓 grep `hook.*dispatcher` / `profile.*matcher` / `hook.*registry` 零命中 | **真缺项**（工程模式层，非探针题材） |
| context-gate 单一真值源 + 默认 advisory + 严格整数解析 | `context_override_boundary` / `context_self_edit_integrity` 管上下文边界与自编辑完整性 | 部分相关，非"多 hook 矛盾建议收敛" |
| memory 分层 + 可信边界 + symlink 拒绝 + 写前脱敏 | `falsification_gated_memory` / `memory_lifecycle_probe` / append-only 账本 | 本仓有内存生命周期与可证伪门控，ECC 的 symlink/边界工程更细 |
| instinct 确定性相关度排序 | skill 检索与本仓 skill 体系 | 不同层，ECC 是注入排序 |
| 凭证脱敏正则体系 | 本仓 token 真值 0 纪律 | 目标一致、实现互补 |

## 4. 对本仓最有价值的三个借鉴（沉淀，不改判定）

1. **单一真值源消解"三龙治水"**：context-gate 的"advisory hooks defer to gate"与 dispatcher 收敛，正是本仓此前"三龙治水不管用"痛点的工程解法。要点：阈值/模式集中一处解析 + 默认惰性 + 拒绝无效配置显式告警。
2. **默认不激活（opt-in enforce）**：门控默认 `advisory` 完全 inert，只有显式 `enforce` 才生效——与本仓"不自封 L3/L5、不解锁 GATED"纪律同构。
3. **输入边界与失败可见**：有界 stdin、runner 路径必须在可信根内、超时钳制、失败写 stderr 但不阻断主流程、dry-run 预览——可直接映射到本仓"零出域、不删仓、可回源"纪律的工程实现。

## 5. 边界不变声明

本次为只读精研：未安装 ECC、未执行其任何脚本、未改本仓权威态/判定/账本既有证据、未解锁 GATED、未自封 L3/L5、未注册 `_LAZY`、未删仓、token 真值 0 未外泄。权威口径 0.6831 未变。终局裁定权在用户。

## 附：一手证据清单

`https://github.com/affaan-m/ECC`；`https://api.github.com/repos/affaan-m/ECC/git/trees/main?recursive=1`；raw 源码：hooks/hooks.json、scripts/hooks/{plugin-hook-bootstrap,posttooluse-dispatcher,lifecycle-hook-bootstrap,session-activity-tracker,proximity-tick}.js、scripts/lib/{hook-flags,context-gate-state,instinct-relevance,memory-vault}.js、README.zh-CN.md。
