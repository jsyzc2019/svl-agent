# §4S835 授权最小解锁变更说明（2026-12-28）

> 本文只记录「授权最小解锁」这一轮的实际改动与一手证据。所有凭据仅以 SHA12 指纹和文件名元数据呈现，**不含任何明文 token**；终局裁定权始终在用户。

## 1. 背景与授权链

| 步骤 | 用户裁定 | 落地口径 |
|---|---|---|
| 裁定 A | 两份 GitHub PAT 留在本仓范围内、内存中合成，但不发远端 GitHub、不进大模型 | 仅元数据核查（`CREDENTIALS_MANIFEST.md`），全程不读明文、不联网 |
| 裁定 B | 远端边界「仅禁明文入仓/内容」；存放「维持 `/root/uploads` 只读」；两把 key「仅本地内存校验」 | 新增本地内存校验工具；两把 PAT 均不用于远端认证、不驱动推送 |
| 制约识别 | 裁定 B 与允许的认证 header 叠加，导致无授权推送凭据 → 无 `PUSHED` 回执 → M9 交接包就绪度永不触发 | 属 §7 第 1 条「执行通路不存在 / 反馈稀疏」类技术性约束，不涉及 §1 红线 |
| **授权最小解锁** | 只放**小权限 write PAT** 用于认证 header，其余不动 | 按指纹核验、仅内存 header、双闸门与推后独立回源全部不变 |

## 2. 凭据边界最终口径

| 凭据 | SHA12 | 模式 | 用途 |
|---|---|---|---|
| 全权限 PAT `1796123214251217447-github-svl-all_20261124_112155.txt` | `d8c6f7b78594` | 600 | **仅本地内存校验，永不出域**；禁止用于推送认证 |
| 小权限 write PAT `1797239083756135096-svl-pat-write.txt` | `b37508a257f5` | 600 | 唯一被授权用于 `api.github.com` 认证 header；仅内存读取、按指纹守卫、不打印、不入仓、不入日志 |
| 未登记候选 `1798261156776172844-svl-github-all.txt` | `205e48fe414e` | 644 | 不在 `CREDENTIALS_MANIFEST.md`；**不猜、不试、不验证、不用于推送** |

核验结果：小权限 PAT 经 `/user` 只读 API 返回 **HTTP 200**，`login=jsyzc2019`，scope `repo, write:packages`；token 仅作内存 header，未落盘、未入模型上下文。

## 3. 变更清单

| 文件 | 类型 | 改动内容 |
|---|---|---|
| `tools/local_credential_check.py` | 新增 | 两份已登记 PAT 的**本地内存校验**工具：只扫上传区、拒绝 `/workspace`、不联网/不写盘/不 spawn、输出前自咬扫描 token 形态字面量；未登记候选如实列 `UNREGISTERED_NOT_TESTED`；六字段恒定、`auto_adopt_allowed=False`。与 `svagent/credential_boundary_integrity.py`（判声明自洽）严格去重 |
| `tests/test_local_credential_check_20261228.py` | 新增 | 5 例：现场元数据、CLI 仅元数据、合成指纹/权限/缺失负向、拒绝 workspace 与明文泄露、源码只读离线守卫 |
| `tools/push_incremental.py` | 修改 | `TOKEN_FILE` 由未登记第三份改为已登记小权限 PAT；新增 `AUTHORIZED_TOKEN_SHA12` 与 `_assert_authorized_token`，在 `S.read_token` **之前**按 SHA12 硬守卫，指纹不符抛 `SyncRefused`；`PUSHED` 回执后调用 `AHB.emit_handoff_packet_event`，异常记 `M9_EVENT_REFUSED` 不影响推送结果，`--dry-run` 不触发 |
| `tests/test_push_token_boundary_20261228.py` | 新增 | 3 例：默认凭据为已登记小权限、拒绝本地全权限/未登记/伪造凭据、指纹守卫先于读取且源码无明文打印 |
| `tools/agent_handover_board.py` | 修改 | 新增 `emit_handoff_packet_event`：字段全部来自 `execute_sync` 回执与 `release_manifest.verify`，缺 `commit` 拒写；manifest 不洁如实填 `committed=False` 与 `uncommitted_files` 使门判 `BLOCKED`；按 commit SHA 严格去重；`_eval_m9` 收紧 `git_metadata` 提示条件，与 API 回执实跑口径对齐 |
| `tests/test_agent_handover_board_20261228.py` | 修改 | 新增 `test_12`（M9 双门 fail-closed）与 `test_13`（交接包派生、脏树 BLOCKED、推送接线顺序与 `parent` 类型守卫）；顺带修复 `test_03` 未隔离真实事件台账的既有缺陷 |
| `AGENT_HANDOVER_INPUT_20261228.md` | 修改 | 第 44 行与 §五诚实边界更新为 M9 交接包就绪度自动化接线口径 |
| `AGENT_HANDOVER_CAPABILITY_TABLE_20261228.html` | 修改 | M9 自动化接线列更新为「真推后派生 `M9_HANDOFF_PACKET`；并行门缺输入 → `NO_LIVE_INPUT`」 |

## 4. 执行与一手证据

两批真实增量推送均走双闸门 `LIVE_SELFCHECK_GREEN` + `SYNC_PLAN_SAFE`，未 force，推后独立回源逐 blob 对拍：

| 批次 | commit | parent | 文件 | 回源对拍 | 说明 |
|---|---|---|---|---|---|
| 1 | `644e979a97aa` | `0be46ea3c01c` | 11 | 11/11 MATCH | 基于期间最新远端 HEAD 续推；首条 `M9_HANDOFF_PACKET` 自动落账 |
| 2 | `9466f345e89c` | `644e979a97aa` | 2 | 2/2 MATCH | M9 `missing_input` 文案与实跑口径对齐 |

事件台账 `life_kernel/data/agent_handover_events.jsonl`（命中 `LEDGER_RE`，不进 manifest/推送）现有 **9 条事件**，其中两条 `M9_HANDOFF_PACKET`（dedup_key `§4S835:M9_HANDOFF_PACKET:644e979a97aa` 与 `...:9466f345e89c`）经 `handoff_packet` 门判 **`READY`（`blockers=[]`）**，payload 含真实 commit/parent、文件数、manifest digest、`worktree_clean=true`、`pushed=true`、`committed=true`。

## 5. 验收结果

- `tools/status.py --quick`：**QUICK GREEN**。推送完成时 manifest `b93a71b9bdbb`（6704 文件全等）；本说明落盘并重建后为 6705 文件全等（digest 以现场 `status --quick` 输出为准，不在此固化以免自指漂移）。`tests_collected=13310`，看板 `PASS=5 / GAP=0 / NO_LIVE_INPUT=7`（sha `d3cecc916903`）。
- 冻结五件套逐字节一致：`b030e858 / fe56291b / 5f7a2584 / 0f3ccb13 / b7a34ffd`；判定三值 `GAP_INCONCLUSIVE / l3=false / absolute=false` 与六字段零漂移。
- 相关守卫（凭据边界、看板、推送）31 例全绿；无 `live_regression`，未注册 `_LAZY`，事件不进判定链、不自动采纳。

## 6. 保持不变的边界与后续

- **并行会话门 `M9_PARALLEL_SESSIONS` 仍未自动发事件**：本仓无真实并行云会话可观测，发空 `sessions` 属伪造零冲突证据，故 M9 整行在双门未齐时仍如实 `NO_LIVE_INPUT`；一旦有真实并行会话经 collector 写入即自动进入双门判定。
- 未建 `.git`（`PUSH_POLICY.md` §7 用户裁定），推送仍只走 Git Data API 通道；全权限 PAT 与未登记第三份均不用于远端认证。
- 本文为变更说明交付文档，本地新增后已重建 `RELEASE_MANIFEST.json` 以保持 `status --quick` 绿；**未擅自发起新的远端推送**，如需上云可由下一次增量推送统一带走。
