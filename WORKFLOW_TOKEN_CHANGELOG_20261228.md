# §4S837 Workflow 权限凭据最小解锁变更说明（2026-12-28）

> 仅记录元数据与机制改动，**不含任何明文 token**；凭据留在 `/root/uploads` 只读、不入 `/workspace`、不入配置、不打印、不入大模型上下文。

## 1. 新凭据登记（仓外）

| 项 | 值 |
|---|---|
| 文件名 | `1798458002651373901-svl-github-flow.txt` |
| 指纹 | SHA256[:12] = `7df3b449f117`（40B，`ghp_` 形态） |
| 文件权限 | `600`（由 644 收紧） |
| 只读 `/user` 核验 | HTTP 200，`login=jsyzc2019`，`X-OAuth-Scopes: repo, workflow, write:packages` |
| 用途 | **云端 workflow dispatch + `.github/workflows/*` 路径推送** + 只读回源；普通增量推送仍用 write PAT |
| 登记位置 | `/root/uploads/CREDENTIALS_MANIFEST.md` 凭据 5（append-only） |

## 2. 职责分离（三把凭据各归其位）

| 凭据 | SHA12 | 用途 |
|---|---|---|
| 凭据 1 全权限 | `d8c6f7b78594` | **仅本地内存校验，永不出域** |
| 凭据 5 workflow | `7df3b449f117` | 云端 workflow dispatch 专用、只读回源（指纹白名单 + 仅内存 header） |
| 凭据 4 write | `b37508a257f5` | Git Data API 增量推送（双闸门 + 推后独立回源） |
| 未登记候选 | `205e48fe414e` | 不猜、不试、不验证、不出域 |

## 3. 代码改动

| 文件 | 改动 |
|---|---|
| `tools/local_credential_check.py` | `REGISTERED` 由 2 项扩到 3 项（新增 `workflow_scope`），只输出元数据、泄露自咬不变 |
| `tools/heartbeat_self_heal.py` | 新增 `AUTHORIZED_DISPATCH_TOKEN_FILE/SHA12` 与 `find_dispatch_token()`；`self_heal_once` 的 dispatch 只用 workflow token，缺省拒绝、指纹不符拒绝、不回退写 PAT/全权限；nonce 核验改以远端 main 为权威 |
| `tools/cloud_posture.py` | 新增只读云端姿态回源（默认拒绝凭据与网络） |
| `tools/unified_scheduler.py` | `self_heal` 角色 purpose 同步新授权口径 |
| `.github/workflows/circadian_beat.yml` | 提交与 salvage 白名单 6→7 本，加入 `unified_scheduler_log.jsonl` |
| `tests/test_local_credential_check_20261228.py` | 断言同步为 3 项已登记角色 |
| `tests/test_constraint_weekly_audit_20261228.py` | 新增 7 例守卫 |

## 4. 保持不变的边界

- 默认拒绝：`self_heal_once()`、无 `--authorized-dispatch` 的 CLI、无 `--authorized-cloud` 的 `cloud_posture.collect()` 均零凭据读取、零远端请求、零 dispatch。
- 双闸门、禁 force、推后独立回源、冻结五件套、判定三值六字段、终裁权在用户，全部不变。
