# 回执：代跑 IRD 阶段 B IL-2 external runner dispatch + 阶段 C C1 盲判

- 执行方：隔壁沙箱（心跳看门狗 §4S110 档3 运行环境）
- 执行 UTC：`2026-12-15T04:53:31Z` 起
- 依据：`HANDOFF_TO_WATCHDOG_SANDBOX_IRD_IL2_20261215.md`（判据已锁，未自行放宽）
- 一句话：**IL-2 dispatch 成功并推后独立回源全绿；C1 因异厂商 key 不可达如实记 INCONCLUSIVE、未伪造盲判。**

---

## 0. 凭证可达性确认（零回显，仅指纹/布尔）

| 探测 | 结果 |
|---|---|
| 6 个 GitHub token 环境变量 | 全 UNSET |
| 全部环境变量值 `ghp_/github_pat_` 特征扫描 | 0 命中 |
| `/root/uploads/*svl-pat-write.txt` | 可达，40B，形态 classic token，指纹 `b37508a257f5`（交接文档点名的那把） |
| `git credential fill` / `gh auth token` | password UNSET / rc=1 无输出 |
| 该 token `GET /user` | **HTTP 200**，scope 含 `repo`/`Actions:write`（2 项），登录用户可达 |
| 异厂商 key `OPENAI_API_KEY`/`ANTHROPIC_API_KEY`/`GOOGLE_API_KEY`/`GEMINI_API_KEY`/`DEEPSEEK_API_KEY`/`MOONSHOT_API_KEY`/`DASHSCOPE_API_KEY` | **全 UNSET** |

> token 仅内存 header，零回显、零落盘、零入仓；sha 锁与签名元数据未写入任何报告。

## 1. 前置防重复

- `external_recompute.yml` 近 3 次 run：最新为 `45013693112`（2026-11-22，success），**无本班 nonce、无近分钟 run** → 可 dispatch。
- HEAD_BEFORE = `66a37c92e598262880e97eba598b528bf7e9336b`（01:35:23Z）。
- 冻结面 dispatch 前基线：`kernel.py b030e858` / `authoritative_state.json 5f7a2584`（内容 sha256）。

## 2. IL-2 dispatch 与轮询

| 项 | 值 |
|---|---|
| nonce（实时生成） | `IRD-IL2-20261215T0453Z` |
| dispatch | POST `/actions/workflows/external_recompute.yml/dispatches` ref=main → **HTTP 204**（单次，未重试） |
| run | `49466604301`，event=workflow_dispatch，created 04:53:33Z → in_progress → **completed / success** |

## 3. 推后独立回源验证（Contents API 按新 SHA，绕 CDN 缓存）

| 校验项 | 结果 |
|---|---|
| HEAD 前进 | `66a37c92` → **`e7dd0c26a6cd1a72e14fbefa5839c6a0ca803f42`**，parent = 旧 HEAD（连续、禁 force ✅） |
| commit msg / time | `External recompute attestation §109 (run 49466604301)` / 04:53:41Z |
| attestation 路径 | `audit_external_orchestrator/runs/recompute_49466604301.json`（HTTP 200） |
| attestation SHA256 | `05c4f80995cb6e8428307123bbb52d9fcf274aafd6f7b8094f3cb501c1df8ea8` |
| `frozen_locks_ok` | **true** |
| `injected_nonce` | `IRD-IL2-20261215T0453Z` == 本班 nonce ✅ |
| `engine_exit_code` | **0** |
| `external_verdict` | **`STRATIFIED_CONFIRMED`**（有值，按 KB-RSI07 折价，不作"能力真实提升"证据） |
| runner 元数据 | `github_run_id=49466604301` / `runner_name=GitHub Actions 1000022164` / `hostname=runnervm5g69j` / `generated_at_utc=2026-12-15T04:53:40Z` 齐全 |
| 冻结面独立回源 | `kernel b030e858` ✅ / `constitution.sha256 2ad148c7` ✅ / `authoritative_state 5f7a2584` ✅（内容 sha256 全 MATCH） |
| 冻结面其余项 | `constitution 本体锁 fe56291b` / `result 0f3ccb13` / `ledger:1-2400 b7a34ffd`：IRD 判据目录远端不存在（主会话本地未推送），无法按 SHA 独立回源；按 attestation `frozen_locks_ok=true` 采信，**如实标注此口径限制，不掩盖** |

## 4. 闭环台账（append-only，LEDGER_RE 排除区）

- 新建 `life_kernel/data/ird_il2_dispatch_ledger.jsonl`（HTTP 201），写入 1 行 `event=IRD_IL2_RECOMPUTE`。
- `release_manifest.py` / `sync_via_api.py` 的 `LEDGER_RE = ^life_kernel/data/[^/]+\.jsonl$` 已确认覆盖该文件，不污染清单。
- 台账 commit `f60e8635ef088b0889eeca889a443cc6d5ad302f`，HEAD_FINAL parent = `e7dd0c26`（连续，禁 force）。
- 末行字段：`nonce_match=true` / `frozen_locks_ok=true` / `frozen_bytes_match=true` / `verdict_unchanged=true` / `ambient_still_zero=true` 全 true。

## 5. C1 异主体盲判（阶段 C）

**C1: INCONCLUSIVE（异厂商 key 不可达）** —— 8 个候选异厂商 API key 环境变量全 UNSET，无 clean-room 异厂商 Agent 可用。按交接 §4.1 如实记录，**未伪造盲判、未生成 c1_blind 结果文件**。待用户/主会话注入异厂商 key 后再补跑。

## 6. 红线遵守

- [x] 凭证零回显、零落盘、零入仓；仅内存 header，用完即弃
- [x] dispatch 由平台外部 runner 完成，非内核自发放电，**Ambient 恒 0**；内核层不联网、不 spawn
- [x] 未翻 verdict 三值 `GAP_INCONCLUSIVE`/`false`/`false`；未自封 L3/L5；未改权威态/冻结面；六字段恒定
- [x] 未改任何判据、未编译门禁、未放宽 timeout、未改测试
- [x] 复现"成功"不作为"能力真实提升"/"系统更健康"证据（KB-R07 + KB-RSI07 折价）
- [x] 台账 append-only、禁 force、parent 连续；仅用 allowlist 内 `api.github.com`
- [x] 凭证可达才执行；C1 key 不可达如实降级，零伪造
- 终裁权在用户。
