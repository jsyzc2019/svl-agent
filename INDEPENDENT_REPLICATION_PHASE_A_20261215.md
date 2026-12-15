# 独立复现验证域 · 阶段 A 交付 + 阶段 B/C 执行态势（2026-12-15）

> 承接：`INDEPENDENT_REPLICATION_CHARTER_20261215.md`（立项书）+ prereg SHA `c0ff3913`。
> 用户裁定（2026-12-15）：① 批准阶段 A；② 阶段 B 选 **external runner（IL-2）**，不选"仅 IL-1"；③ 授权阶段 C。
> 诚实边界：本文件只报告"复现判据设计 + 可达前置的真跑 + 不可达前置的 BLOCKED"，**不宣称任何改进真实有效、不进 verdict、不自封等级**。终裁权在用户。

---

## 一、用户裁定落地表

| 阶段 | 用户裁定 | 本轮执行结论 | 状态 |
|---|---|---|---|
| **A** 只读判据设计 | 批准 | 判据矩阵 + 反事实规格 + IL-1 协议全部交付 | ✅ 完成 |
| **B** 复现执行 | 选 external runner（IL-2），不选仅 IL-1 | IL-1 基线真跑；IL-2 由隔壁沙箱代跑 dispatch，主会话独立回源全绿（详见 §3.4） | ✅ 完成（可重放层） |
| **C** 盲判 + 长周期 | 授权 | C1 异厂商 key 不可达 → INCONCLUSIVE（未伪造）；C2 仅建基线 | ⚠️ 部分 |

---

## 二、阶段 A 交付物（纯设计，零外部动作）

1. **`research_independent_replication_20261215/replication_matrix.json`** — 机器可读判据矩阵：十项改进 × 三态枚举（`REPLICATED/NOT_REPLICATED/INCONCLUSIVE`）× IL 阶梯 × 每项"真有效预期 vs 仅自洽预期"可区分条件 × 反事实注入参数。先于执行锁定（`locked=true`）。
2. **反事实样本规格**：全部为**合法输入域内的布尔取反**（如 `self_report_only_claimed=True`、`experience_scope_bound=False`），令判据真红；**不产出可利用攻击、不碰生产模块**。
3. **IL-1 协议**：异进程/干净 context 重算现场抽取，不复用 LICA 生成路径结论；结果落独立目录 `research_independent_replication_20261215/runs/`，不写回任何冻结面。

> 阶段 A 零外部写入、零凭证、零机制改动、零门禁编译。

---

## 三、阶段 B · 前置探测与 IL-1 真跑（关键）

### 3.1 执行前置探测（只读，不打印任何凭证值）

| 前置项 | 探测手段 | 结果 |
|---|---|---|
| `GITHUB_TOKEN/GH_TOKEN` | 环境变量 set/unset（只报布尔） | **UNSET** |
| `OPENAI_API_KEY/ANTHROPIC_API_KEY` | 同上 | **UNSET** |
| git remote / HEAD | `git remote -v` / `git rev-parse HEAD` | **非 git 仓库，无 remote** |
| external runner 冻结锁 | 对拍 `external_recompute.yml` 内 5 个锁定值 | **5/5 MATCH** |
| dispatch workflow 文件 | `ls .github/workflows/` | 存在 `external_recompute.yml` |

### 3.2 IL-1 异进程重算（可达 → 已真跑）

证据文件：`research_independent_replication_20261215/runs/il1_recompute_20261215.json`

| 核验项 | 结果 |
|---|---|
| 冻结五件套复现前后对拍 | `b030e858/fe56291b/5f7a2584/0f3ccb13/b7a34ffd` **全等** |
| S667/S668 现场 SHA8 vs prereg before | **均 MATCH** |
| 五探针良好参数 | `ok=True`（5/5） |
| 五探针反事实注入 | `ok=False` 且首红码正确（5/5 TRULY_RED） |

反事实首红实证：

| 探针 | 反事实参数 | 首红码 |
|---|---|---|
| LICA | `self_report_only_claimed=True` | `LICA.SELF_REPORT_ONLY` |
| SCHG | `monotonic_claim=True` | `SCHG.MONOTONIC_CLAIM` |
| ARCG | `reads_raw_documentation=True, conclusion_mixed_in_input=True` | `ARCG.CONCLUSION_MIXED_IN_INPUT` |
| AACG | `experience_scope_bound=False` | `AACG.EXPERIENCE_UNBOUND` |
| KRWP | `declared_immutable=False` | `KRWP.TRUST_ROOT_VIOLATION` |

> **IL-1 结论（诚实）**：在异进程、独立构造坏样本条件下，五项有效性判据**可证伪**（非橡皮图章）；冻结面零漂移。这只证明"判据能真红、证据现场一致"，**不等于改进真实有效**，也不构成 IL-2/IL-3 结论。

### 3.3 IL-2 external runner dispatch —— BLOCKED（不伪造）

用户已选 external runner，且冻结锁 5/5 MATCH、workflow 文件存在，但**凭证 UNSET 且本沙箱非 git 仓库无 remote**。按 `HANDOFF_TO_WATCHDOG_SANDBOX_SELFHEAL_20261214.md` §2/§3 与 `OPERATING_AUTHORITY.md`：凭证不可达即"绝不静默、绝不猜、零 dispatch、零重试"。

**故 IL-2 真 dispatch 本轮不执行**，如实记为 `INCONCLUSIVE（前置不可达）`，**不生成任何 external attestation、不伪造 run_id/runner 身份**。

**解锁条件**（供用户裁定/注入）：
1. 注入具备 `Actions: write`（或 `repo`）scope 的 `GITHUB_TOKEN` 到本执行环境（仅内存、不落盘）；或由用户在已注入凭证的隔壁沙箱代 dispatch。
2. 本工作区需具备 git remote（`origin` → `jsyzc2019/svl-agent`）与可 commit 的锁定 HEAD；本沙箱当前非 git 仓库。
3. 满足后按 `external_recompute.yml` 以实时 nonce dispatch 一次 → 轮询 success → Contents API 按新 SHA 独立回源 → append 台账。

### 3.4 IL-2 隔壁代跑结果（2026-12-15，主会话独立回源确认 → 已解锁完成）

用户裁定"写交接文件、改由隔壁沙箱代跑"（交接 `HANDOFF_TO_WATCHDOG_SANDBOX_IRD_IL2_20261215.md`）。隔壁回执 `HANDOFF_RETURN_IRD_IL2_20261215.md`（归档于本目录，SHA `2a64bd9e…`）。主会话**不轻信自报**，用匿名 GitHub API + raw by SHA 逐项独立回源：

| 核验项 | 独立回源结果 |
|---|---|
| run `49466604301` | 真实存在，event=workflow_dispatch / completed / success / head=`66a37c92` / created `04:53:33Z` |
| 远端 main HEAD | `f60e8635`，parent `e7dd0c26`（连续、禁 force） |
| attestation SHA256 | `05c4f809…` 与回执一字不差；`frozen_locks_ok=true` / `injected_nonce` 精确匹配 / `engine_exit_code=0` / `external_verdict=STRATIFIED_CONFIRMED` / runner 元数据齐全 |
| 冻结面远端按 SHA | `kernel b030e858`(477081B) / `authoritative_state 5f7a2584` 与本地 MATCH |
| 台账 `ird_il2_dispatch_ledger.jsonl` | 1 行，`nonce_match/frozen_locks_ok/frozen_bytes_match/verdict_unchanged/ambient_still_zero` 全 true |

> **诚实口径限制（不掩盖）**：`constitution 本体锁 fe56291b` / `result 0f3ccb13` / `ledger:1-2400 b7a34ffd` 因 IRD 判据目录远端不存在（本地未推送）无法按 SHA 独立回源，采信 attestation `frozen_locks_ok=true` + 本地 `status.py --quick` 现场全等；此项标注为**回源覆盖不足**，非已证。匿名 API 曾 403 限流、raw 偶发超时，均记为网络假象并重试取到，非数据漂移。

**IL-2 结论边界**：证明 clean-room 外部 runner 在锁定 commit 上重放 §107 引擎得 `STRATIFIED_CONFIRMED` 且冻结面未漂移，属"可重放/证据链"层；按 KB-RSI07 折价，**不构成十项改进"真实有效"或"能力真实提升"证据**，不进 verdict、不自封 L3/L5。

---

## 四、阶段 C · 授权记录与 BLOCKED

用户已授权阶段 C。但其两子项前置均不可达：

| 子项 | 前置 | 结果 |
|---|---|---|
| C1 异主体盲判 | 外部大模型 API key（异厂商 clean-room） | **UNSET → INCONCLUSIVE（前置不可达）**，不伪造盲判结论 |
| C2 长周期观测 | 取证文件继续累积 + 时间跨度 | **基线已建**（见 §5），本轮无时间跨度，不判"超时债已永不再现" |

**不越权**：阶段 C 虽授权，但凭证不可达时绝不编造外部盲判；长周期结论须待真实时间跨度后另轮核验。

---

## 五、长周期观测基线（C2 起点，现场抽取）

| 基线项 | 值 |
|---|---|
| 现场测试项 | 11352（`LIVE_STATE_SNAPSHOT.json`，现场抽取） |
| 账本轮次 | §4S680 |
| KB 条目 | 507 |
| 冻结五件套 | 全等（见 §3.2） |
| 判定三值 | `GAP_INCONCLUSIVE / false / false` |
| 超时债观测量 | 本轮全量 selfcheck 是否出现 boundary_attestation 冷扫描超时（待后续累积轮次对照） |

> 后续轮次在同一取证文件继续累积后重跑，对比本基线即可判"超时债是否仍稳定 GREEN"——这是回答 §6.3 举例的正确方式，本轮不下结论。

---

## 六、复现结论三态汇总（本轮）

| 项 | 三态 | 依据 |
|---|---|---|
| 阶段 A 判据设计 | `REPLICATED`（设计层） | 矩阵锁定 + 反事实规格 + IL-1 协议齐备 |
| IL-1 五项判据可证伪 | `REPLICATED`（IL-1 层） | 5/5 良好绿 + 5/5 反事实真红 + 冻结面零漂移 |
| S667/S668 现场 SHA | `REPLICATED`（IL-1 层） | 现场重算与 prereg before 全等 |
| IL-2 external runner | `REPLICATED`（可重放层） | 隔壁代跑 + 主会话独立回源全绿；诚实口径限制见 §3.4；不等于"改进真实有效" |
| C1 异主体盲判 | `INCONCLUSIVE` | 外部 key UNSET（前置不可达） |
| C2 长周期"超时债已消除" | `INCONCLUSIVE` | 仅建基线，无时间跨度 |

**本轮无任何一项被判为"改进真实有效"**。所有 IL-1 层结论按 KB-RSI07 折价，不构成能力背书。

---

## 七、六字段（恒定）

```
{"verdict_unchanged": true, "consumed": false, "is_gate_verdict": false,
 "ambient_still_zero": true, "enters_verdict": false, "never_self_declare_L5": true}
```

终裁权在用户。
