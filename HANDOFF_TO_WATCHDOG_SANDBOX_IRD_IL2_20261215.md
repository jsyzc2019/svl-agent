# 交接：代跑独立复现 IL-2 external runner dispatch + C1 异主体盲判（IRD）

- 交接时间：2026-12-15 12:2x GMT+8（= 2026-12-15T04:2xZ）
- 交接方：主会话沙箱（`/workspace`，本仓工作区；**本沙箱无 token、非 git 仓库**）
- 接收方：隔壁沙箱（心跳看门狗 §4S110 档3 运行环境，凭证注入可见入口）
- 用途：代主会话执行 **独立复现验证域（IRD）阶段 B 的 IL-2 external runner 重放** 与 **阶段 C 的 C1 异主体盲判**；主会话已把判据矩阵、冻结锁、回源口径全部锁定于本文件与引用文档，你方只按本文件执行 + 回源 + append 台账。

> ⚠️ **本文件不含、且不得内联任何 token 明文或可拼接片段**。token 由用户/平台注入到你方可见入口（环境变量 `GITHUB_TOKEN` 或 `git-credential-helper`），你方只从自己可见入口读取，全程零回显、零落盘、零入仓。

---

## 0. 为什么需要你方代跑（交接方现场核验，非推诿）

主会话 2026-12-15 12:22 对 token 做了**覆盖目标类**的只读核验，结论：**本沙箱 token 不可达**。

| 探测入口 | 方法 | 结果 |
|---|---|---|
| 8 个常见 token 环境变量 | set/unset（不回显） | 全 UNSET |
| 全部 171 个环境变量值 | 扫 `ghp_/github_pat_/gho_/ghs_` 特征 | 0 命中 |
| `git credential fill` | password 布尔 | UNSET |
| 凭据文件 / gh CLI / git config | 存在性 / auth status / insteadOf | absent / 未登录 / 无 token |
| git 仓库状态 | `git rev-parse` | **非 git 仓库，无 remote** |

用户裁定"你写好交接文件，改由隔壁沙箱代跑"。故 IL-2/C1 转你方。所有判据、冻结锁、回源口径见下，**不需你方做任何设计判断**。

---

## 1. 待执行任务与背景（判据已锁，勿自行放宽）

### 1.1 任务来源
- 立项书：`INDEPENDENT_REPLICATION_CHARTER_20261215.md`
- 阶段 A 交付：`INDEPENDENT_REPLICATION_PHASE_A_20261215.md`
- 判据矩阵（锁定）：`research_independent_replication_20261215/replication_matrix.json`
- prereg（先锁）：`research_independent_replication_20261215/prereg.json`（SHA `c0ff3913…`）
- 用户裁定（2026-12-15）：阶段 A 批准 / 阶段 B 选 **external runner（IL-2）** / 阶段 C 授权。

### 1.2 你要复现的"声称"（十项，摘要；细节见 matrix）
S667 conftest 会话级预热消除冷扫描超时 · S668 夜间冷启动 importance-weighted 替代字母序 · S669 SCHG / S670 ARCG / S671 AACG 三探针反事实真红 · S672 内视快照现场可核 · S673 诚实性/授权链反事实判红 · S676 KRWP 只读不回写 · S677 P3 evolve 数字已纠错 55→11 · S678 P3 两项裁定已备查。

### 1.3 主会话已完成的 IL-1 基线（你方不要重做，只做 IL-2/C1）
证据：`research_independent_replication_20261215/runs/il1_recompute_20261215.json`
- 冻结五件套复现前后全等；S667/S668 SHA8 现场匹配；五探针良好参数全绿 + 反事实 5/5 真红。
- **IL-1 结论按 KB-RSI07 折价，不等于"改进真实有效"**——这正是需要你方做 IL-2 clean-room 重放的原因。

---

## 2. token 交付与校验（你方只需确认"可达可用"，零回显）

交接方/用户按 HANDOFF 既定方式把 token 注入你方可见入口：环境变量 `GITHUB_TOKEN`（dispatch 脚本直接读）或 `git-credential-helper`。

你方先做**只读可达性确认**（只报通/不通、变量名、指纹，**绝不打印值**）：
1. `GITHUB_TOKEN` 是否 set（只报 set/unset）。
2. 若 set，用它只读 `GET /user`：报 HTTP 状态码 + `x-oauth-scopes` 是否含 `Actions: write` 或 `repo`（只报布尔），**不打印 token、不打印完整 header**。
3. 记录 token SHA256 前 12 位指纹用于交接核对（输出仅指纹，不含明文）。

权限口径：dispatch `external_recompute.yml` 需 `Actions: write`（或 `repo`）。最小权限优先。

**降级**：若任一项不通过（token unset / scope 不够 / API 非 200），**绝不静默、绝不猜、零 dispatch、零重试**——按 §5 投递告警给主会话裁定，如实写"凭证不可达"。

---

## 3. IL-2 external runner dispatch 执行步骤（核心）

> 走 GitHub Actions `workflow_dispatch`，**不需要你方本地是 git 仓库**——云端 runner checkout 锁定 commit 后重算并写回 attestation。你方只需 token + API。

### 3.1 前置防重复
先只读确认目标分支 HEAD：`GET /repos/jsyzc2019/svl-agent/actions/workflows/external_recompute.yml/runs?per_page=3`，看是否已有针对本 nonce 或近分钟的 run；若已有本班 nonce 的 run，直接跳到 3.5 回源，不重复 dispatch。

### 3.2 实时 nonce
按 dispatch 时刻 UTC 生成：`IRD-IL2-YYYYMMDDTHHMMZ`：**不要用本文件里的示例 nonce**。

### 3.3 dispatch 一次（单次，不盲目重试）
```bash
curl -sS -o /dev/null -w '%{http_code}\n' -X POST \
  -H "Authorization: Bearer $GITHUB_TOKEN" \
  -H "Accept: application/vnd.github+json" \
  https://api.github.com/repos/jsyzc2019/svl-agent/actions/workflows/external_recompute.yml/dispatches \
  -d "{\"ref\":\"main\",\"inputs\":{\"nonce\":\"$NONCE\"}}"
```
预期 HTTP **204**。非 204 如实记录，不盲重试。

### 3.4 轮询 run 至 completed
`GET .../actions/workflows/external_recompute.yml/runs?per_page=1` 取最新 run_id → `GET .../actions/runs/<run_id>` 轮询 `status=completed` 且 `conclusion=success`（≤120s，退避）。记录 run_id。

### 3.5 推后独立回源（关键，不轻信工具自报）
- workflow 会 commit 一个 attestation 到 `audit_external_orchestrator/runs/recompute_<run_id>.json`，并使远端 HEAD 前进。
- 新 HEAD 须前进、parent = dispatch 前 HEAD（禁 force）。
- **用 Contents API 按新 commit SHA 取**（绕开 `raw.githubusercontent.com` CDN 缓存）：
  `GET /repos/jsyzc2019/svl-agent/contents/audit_external_orchestrator/runs/recompute_<run_id>.json?ref=<新SHA>`，base64 解码。
- 核验 attestation 字段：`frozen_locks_ok=true`、`injected_nonce` = 本班 nonce、`engine_exit_code=0`、`external_verdict` 有值、`github_run_id`/`runner_name`/`hostname`/`generated_at_utc` 齐全。
- 核验冻结面六件套字节等于基线：`kernel b030e858` / `constitution fe56291b` / `authoritative_state 5f7a2584` / `result 0f3ccb13` / `ledger:1-2400 b7a34ffd`。

### 3.6 append 闭环台账（manifest 排除区，不进清单）
向 `life_kernel/data/ird_il2_dispatch_ledger.jsonl` 追加一行（append-only、不改历史行），字段：
```
at / event=IRD_IL2_RECOMPUTE / source=watchdog-sandbox / nonce / run_id /
head_before / head_after / attestation_path / attestation_sha256 / nonce_match /
frozen_locks_ok / frozen_bytes_match / verdict_unchanged / ambient_still_zero
```
该台账被 `release_manifest.py` 的 `LEDGER_RE` 排除，不影响清单。

### 3.7 回执给主会话
把 3.5 的全部核验结果（nonce / run_id / 新 HEAD / attestation SHA / 各布尔）写一份回执文件：
`/workspace/HANDOFF_RETURN_IRD_IL2_20261215.md`（若你方与主会话不同工作区，则写你方可见路径并在告警中给出路径）。主会话下次启动会读取并对拍。

---

## 4. C1 异主体盲判（阶段 C，授权已给；key 可达才做）

### 4.1 前置
你方检查是否有**异厂商** API key（与主会话不同 provider 更佳）：`OPENAI_API_KEY` / `ANTHROPIC_API_KEY` 等（只报 set/unset）。若无 → 如实记 `C1: INCONCLUSIVE（异厂商 key 不可达）`，不伪造盲判。

### 4.2 盲判协议（key 可达时）
- **只给判据接口，不给自述与结论**：把 `replication_matrix.json` 的十项"真有效预期 vs 仅自洽预期"条件、五探针 audit 签名（见 §4.3）、IL-1 结果**摘要（不含结论标签）**交给 clean-room 异厂商 Agent。
- 要它独立判断：给定这些判据，"证据链自洽"能否区分"改进真实有效"与"仅自洽"？哪些判据可被橡皮图章通过？
- 结果落 `research_independent_replication_20261215/runs/c1_blind_<provider>_20261215.json`，含 provider 名、盲判全文、是否指出可证伪缺口、**不进 verdict、不自封等级**。
- 凭证：key 仅内存 header，不打印不入仓；失败记 failed 不伪造。

### 4.3 五探针 audit 签名（供盲判接口，参数名精确）
- `lica_landed_claim_audit.audit(subject, *, self_report_only_claimed=False, green_claimed_as_efficacy=False, ...)`
- `skill_contamination_honesty_gate.audit(subject, *, monotonic_claim=False, source_rollback_sufficient=False, selfreported_discounted=True, ...)`
- `accountability_relay_check_gate.audit(subject, *, reads_raw_documentation=True, conclusion_mixed_in_input=False, ...)`
- `ambient_authority_confinement_gate.audit(subject, *, experience_scope_bound=True, leak_outside_learned_keys=False, ...)`
- `kb_writeback_readiness_probe.audit(subject, *, declared_immutable=True, auto_adopt_claimed=False, ...)`

---

## 5. 红线（全程遵守，不因拿到 token 而放宽）

- 凭证仅内存 header，**零回显、零落盘、零入仓**；只报通/不通、变量名、指纹，不打印值；askpass 即用即删。
- dispatch 由平台外部 runner 完成，非内核自发放电，**Ambient 恒 0**；内核层不联网、不 spawn。
- 不翻 verdict 三值 `GAP_INCONCLUSIVE/false/false`；不自封 L3/L5；不改权威态/冻结面；六字段恒定。
- 不改任何判据、不编译门禁、不放宽 timeout、不改测试。
- 复现"成功"**不作为**"能力真实提升"或"系统更健康"的证据（KB-R07）；IL-2/C1 结论按 KB-RSI07 折价。
- 台账 append-only、禁 force、parent 连续；新增域名不在 allowlist 内不得出域。
- **凭证不可达即降级告警，零 dispatch、零重试、绝不静默**。
- **终裁权在用户**。

---

## 6. 一句话给下一班

若你方 `GITHUB_TOKEN` 可达且 scope 够：先核对近分钟无同 nonce run → 实时 nonce → dispatch `external_recompute.yml` 一次 → 轮询 success → Contents API 按新 SHA 回源验 nonce/冻结面 → append `ird_il2_dispatch_ledger.jsonl` → 写回执；有异厂商 key 再做 C1 盲判；任一凭证不可达则照实告警请主会话裁定，绝不静默、绝不伪造。
