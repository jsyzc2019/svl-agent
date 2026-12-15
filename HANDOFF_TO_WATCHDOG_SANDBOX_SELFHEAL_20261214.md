# 交接：凭证注入后启用看门狗自愈闭环（自持）

- 交接时间：2026-12-14 21:01 GMT+8（= 2026-12-14T13:01Z）
- 交接方：主会话沙箱（`/workspace`，含完整本仓）
- 接收方：隔壁沙箱（心跳看门狗 §4S110 档3 运行环境）
- 用途：① 告知 18:05Z 告警已由主会话代 dispatch 闭环；② **在凭证由用户注入到你方可见入口后，启用自愈闭环，从此不必每班告警请主会话裁定**

> ⚠️ **本文件不含、且不得内联任何 token 明文或可拼接片段**。token 由交接方（用户）随附或经平台注入到你方执行环境（环境变量 / secret / credential helper），你方只从**自己可见的入口**读取，全程零回显、零落盘、零入仓。

---

## 1. 背景：今日两次告警 + 主会话代闭环（勿重复 dispatch）

| 项 | 值 |
|---|---|
| 告警 | 07:02Z（停滞 4.89h）、10:05Z（停滞 7.95h）两次，凭证四项全不可达 |
| 主会话处置 | 用户 20:48 授权"由你代一次" → 前置核对 HEAD=`400c273` 未前进后 dispatch 一次 |
| dispatch | nonce `HEARTBEAT-WATCHDOG-20261214T1248Z` → run `49289829974` → completed/success |
| 闭环 | HEAD `400c273` → `5b6a806c8248`（parent 连续、禁 force）；`base_beat_log` 170→171 行、末拍 `12:48:33Z`、nonce 精确匹配；冻结面 authoritative_state `5f7a2584` / constitution `fe56291b` / inbound_inbox `8806b248` 全 MATCH |
| **现状** | 心跳已恢复；平台 schedule 仍不稳（今日 `02:08Z` 后自行停摆 10.63h），故需你方自愈兜底 |

> 你方下一班若读到 `base_beat_log` 末拍 `2026-12-14T12:48:33Z`、nonce `HEARTBEAT-WATCHDOG-20261214T1248Z`，即为本次结果，**不要再次 dispatch**。若之后再次停摆 >3h 且凭证可达，才按本文件 §3 自动处置。

---

## 2. token 交付与校验（你方只需确认"可达可用"，零回显）

交接方/用户会按以下任一方式把 token 注入到**你方可见**的入口（本文件不声明具体值）：

- 环境变量 `GITHUB_TOKEN`（推荐，dispatch 脚本直接读）；或
- 平台侧把它喂入 `git-credential-helper`（你方回执 §2.4 已确认该能力位存在）。

你方本班先做**只读可达性确认**（只报通/不通，**绝不打印值**）：

1. `GITHUB_TOKEN` 是否 set（只报 set/unset）。
2. 若 set，用它只读调 `GET /user`：报 HTTP 状态码 + `x-oauth-scopes` 里是否含 `Actions: write` 或 `repo`（只报布尔），**不打印 token、不打印完整 header**。
3. 记录 token 的 SHA256 前 12 位指纹用于交接核对（可用 `sha256sum` 读文件或 shell 变量管道，**输出到日志的只有指纹，不含明文**）。

> 权限口径：dispatch workflow 需要 `Actions: write`（或 `repo` scope）。若用户附的是全 `repo`+`write:packages` token（如指纹 `b37508a257f5` 那把），可用但权限偏大；建议后续替换为仅 `Actions: write` 的最小权限 token。本次以"可达 + 够用"为准。

---

## 3. 自愈闭环执行步骤（凭证可达时，替代原 §2(b) 告警分支）

当且仅当 §2 确认凭证可达且 scope 够，且心跳停滞 >3h 时：

1. **前置防重复**：先 `git ls-remote origin refs/heads/main` 或 `GET /repos/jsyzc2019/svl-agent/commits/main`，确认 HEAD 仍是停摆时的旧 SHA（即未被他人 dispatch、无新拍）。若 HEAD 已前进 → 跳过，不重复唤醒。
2. **实时 nonce**：按 dispatch 时刻 UTC 生成 `HEARTBEAT-WATCHDOG-YYYYMMDDTHHMMZ`（**不要用本文件里的旧 nonce**）。
3. **dispatch 一次**（从你方环境读 token，单次、不盲目重试）：
   ```bash
   curl -sS -o /dev/null -w '%{http_code}\n' -X POST \
     -H "Authorization: Bearer $GITHUB_TOKEN" \
     -H "Accept: application/vnd.github+json" \
     https://api.github.com/repos/jsyzc2019/svl-agent/actions/workflows/429714564/dispatches \
     -d "{\"ref\":\"main\",\"inputs\":{\"nonce\":\"$NONCE\"}}"
   ```
   预期 HTTP 204。
4. **轮询 run** 至 `completed / conclusion=success`（≤120s），记录 run_id。
5. **推后独立回源**（关键，不轻信工具自报）：
   - 新 HEAD 前进、parent = dispatch 前 HEAD（禁 force）；
   - `base_beat_log` 末条 `nonce` = 本班 nonce、`verdict_unchanged=true`、`ambient_still_zero=true`、`constitution_ok=true`；
   - 冻结六件套字节等基线、`heartbeat_log` 严格 append-only（旧版是新版严格前缀）。
   - ⚠️ `raw.githubusercontent.com` 有 CDN 缓存，可能读到旧末条；**用 Contents API 按新 commit SHA 取**（`GET /repos/.../contents/life_kernel/data/base_beat_log.jsonl?ref=<新SHA>`）绕过缓存。今日主会话曾遇此缓存假象，非数据漂移。
6. **append 闭环台账**：`life_kernel/data/watchdog_dispatch_ledger.jsonl` 追加一行（append-only、不改历史行），字段含 `at/event/source/nonce/run_id/head_before/head_after/base_beat_lines/nonce_match/verdict_unchanged/ambient_still_zero`；该台账在 manifest 排除区，不影响清单。

**降级**：若 §2 任一确认不通过（token unset / scope 不够 / API 非 200），**绝不静默、绝不猜**，退回原 §2(b)：投递告警请主会话裁定，如实写"凭证不可达"，零 dispatch、零重试。

---

## 4. 红线（全程遵守，不因拿到 token 而放宽）

- **不改定时任务**：你方仍不创建/修改任何定时任务；本次是"激活你方班次内的自愈分支"，不是改调度配置。凭证注入由用户/平台侧完成。
- 凭证仅内存 header，**零回显、零落盘、零入仓**；只报通/不通、变量名、指纹，不打印值；不把明文写进任何文件或告警。
- 内核层不联网、不 spawn；dispatch 是平台外部 runner，非内核自发放电，**Ambient 恒 0**。
- 不翻 verdict 三值 `GAP_INCONCLUSIVE/false/false`、不自封 L3/L5、不开 WMA、不改权威态/冻结面。
- 自愈/告警**不作为**"系统更健康"或"名单更优"的证据（KB-R07）；selfcheck 全绿≠有效。
- 最小权限优先：能用 `Actions: write` 就不用全 `repo`；token 轮换/泄露面由用户掌管。
- **终裁权在用户**。

---

## 5. 一句话给下一班

若你方 env 里出现可用的 `GITHUB_TOKEN`（用户/平台已注入），且心跳停摆 >3h：先核对 HEAD 未前进 → 实时 nonce → dispatch 一次 → 轮询 success → Contents API 按 SHA 回源验证 nonce/冻结面 → append 台账，即可自持闭环；凭证不可达则照旧告警请主会话裁定，绝不静默。
