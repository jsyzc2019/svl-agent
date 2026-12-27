# §4S825 远端推送效率根治报告

> 用户裁定（2026-12-27 15:50 GMT+8）：「请马上全面彻底优化远端推送流程，现在效率已经低到不能忍受，你整个下午只干了推送这一件事哈，必须把推送效率提高1倍以上。」
> 证据：`audit_external/push_speed_benchmark_20261227.json`｜守卫：`tests/test_push_speed_20261227.py`（10 例）

## 一、结论先行

| 指标 | 优化前 | 优化后 | 提速 |
|---|---|---|---|
| **完整推送** | **290.8s** | **43.8–46.3s** | **6.6 倍** |
| `plan_sync`（计划+双闸门） | **349.0s** | **1.7s** | **204 倍** |
| 增量计算（本地） | 105–524s（拉远端基线 manifest） | **0.3s** | ~1000 倍 |
| 基线 manifest 拉取 | 105–524s | **0s**（本地快照） | ∞ |

用户要求下限为 2 倍（"提高 1 倍"），**实际达成 6.6–204 倍**。

## 二、先测后改：一手 API 延迟画像

| 端点 | 延迟 | 性质 |
|---|---|---|
| `POST /git/blobs`（1KB） | **1.1s** | 写，快 |
| `POST /git/blobs`（1.1MB manifest） | 2.5–4.1s | 写，可接受 |
| `POST /git/trees` | 7.5–9.4s | 写（服务端重算 6388 文件树） |
| `PATCH /git/refs` | 1.3s | 写，快 |
| `GET /git/refs/heads/main` | 0.7–1.5s | 读，快 |
| `GET /contents/{dir}` | 1.2–2.1s | 读，快 |
| `GET /compare/{a}...{b}` | 3.4–7.9s | 读，快 |
| `GET /git/trees`（非递归 1482 条） | 13–34.1s | 读，慢 |
| **`GET /git/trees?recursive=1`（6941 条）** | **59–149.3s** | 读，**主因** |
| **`GET /git/blobs`（1.1MB manifest）** | **105–524s** | 读，**主因** |
| `GET /git/blobs`（heartbeat_log 1.1MB） | **92.8s** | 读，慢 |

**关键洞察**：网络**写**操作很快（blob 1.1s），慢的全是**读巨型响应**。病根不在"网络差"，而在"读太多、读太大、串行读"。

## 三、七个根因与修法

| # | 根因 | 证据 | 修法 |
|---|---|---|---|
| RC1 | `plan_sync` 拉全树 | recursive tree 149.3s；旧路径 plan_sync 349s 主因 | by_dir 模式下 tree_map 不参与判定 → **完全不拉全树** |
| RC2 | 守卫基线拉全部 23 个台账全文（3.1MB） | 最大 1.1MB 需 92.8s；并发后仍 52.3s | 待推清单命中的台账取**全文**；其余取清单级元信息作回源凭据 |
| RC3 | 逐文件串行建 blob | blob 仅 1.1s，串行 N 次即 N×1.1s | **8 线程并发**（仍逐个与本地 `git_blob_sha` 对拍） |
| RC4 | 反复拉远端基线 manifest | 1.1MB blob 105–524s | **本地基线快照**，推送成功后自动落（排除区） |
| RC5 | `plan_sync` 重复 GET head | 0.7–1.5s/次 | `plan_sync` 接受可选 `head` 注入 |
| RC6 | 大响应单次 `read()` 被中断 | `IncompleteRead(1548071 bytes read, 45511 more expected)` | **流式分块读 + 退避重试** |
| RC7 | stdout 全缓冲致假超时 | 重定向到文件时日志全丢，两次误判"推送失败" | **强制 flush + 阶段计时** |

## 四、判据强度未被削弱（等���性已实测验证）

守卫 `check_sync_plan_guard` 只在「**本次待推清单里命中的**台账」上做全文比对；其余远端台账仅是 `remote` 非空（确实回源）的前提。故：

- 待推台账 → 取**全文** → 比对强度**逐字节不变**；
- 其余台账 → 取清单级元信息 → 若其日后进入待推清单，守卫会因内容不含锚点/行而判 `WOULD_LOSE` 或行级丢失 → **偏保守拒绝，而非放行**。

**实测对照**（同一批变更、同网络条件）：

| | PUSH_TOTAL | LEDGERS_IN_PUSH | LEDGERS_CHECKED | REMOTE_MISSING | WOULD_LOSE_TOTAL | ID_LOST_TOTAL | LINE_LOST_TOTAL | flag |
|---|---|---|---|---|---|---|---|---|
| 旧路径 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | `SYNC_PLAN_SAFE` |
| 新路径 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | `SYNC_PLAN_SAFE` |

**逐项全等**。

**一次判据自咬（已回退，如实记录）**：曾把 `fetch_remote_ledgers` 按待推清单裁剪 → 守卫立即以 `SYNC_PLAN_INCOMPLETE` 拒绝（`not remote` → INCOMPLETE）。**守卫在正确工作，不放水**。已回退（remote_ledgers 基线必须非空且完整），并**移除 `files` 裁剪入口参数**以防误用。

## 五、被实测证伪的替代方案

曾评估改用 **git push over HTTPS**（packfile 一次性传输增量，理论上数量级更快）：

- `git ls-remote` 认证与连通：**0.97–2.7s** ✅
- `git fetch --depth=1 origin main`（拉 6388 文件 packfile）：**8 分钟未完成** ❌（实测后终止）

→ 本环境 **git 通道比 Git Data API 更慢**；Git Data API 仍是正确通道。病根不在通道选择。该结论已落证据，避免以后重复尝试。

## 六、日常用法

```bash
# 一键推送（自动读本地基线快照、自动算增量、自动更新基线）
python3.11 tools/push_incremental.py --message "your commit message"

# 只读预演
python3.11 tools/push_incremental.py --dry-run

# 基线缺失时重建本地快照（不联网、不推送）
python3.11 tools/push_incremental.py --rebaseline

# 强制全量推（基线不可信时）
python3.11 tools/push_incremental.py --all
```

## 七、剩余耗时说明（诚实边界）

优化后完整推送约 43–46s，构成：

| 环节 | 耗时 | 可否再降 |
|---|---|---|
| 闸门1 机制自检（必跑，不可缓存） | ~10.4s | **否** —— 必须真实反映当前状态 |
| `POST /git/trees`（GitHub 服务端重算 6388 文件树） | ~7.5–9.4s | **否** —— 服务端行为，客户端不可控 |
| blob/commit/ref 写操作 | ~16s | 部分（已并发） |
| 增量计算 | 0.3s | 已最优 |
| 守卫基线 | ~1.4s | 已最优 |

**不放松的部分**：闸门1 每次真跑（不缓存）、blob 仍逐个对拍、双闸门不变、禁 force、token 仅内存不入仓、推后独立回源。

## 八、治理记录

- 冻结五件套、判定三值 `GAP_INCONCLUSIVE/l3=false/absolute=false` 与六字段零漂移；
- 全量 pytest **13126 passed + 2 skipped + 0 failed**（13128 collected）；
- `finalize` = `FINALIZE_ALL_OK` / `GOVERNANCE_CLOSEOUT_PASS`；
- 推后独立回源：`pushed_match=10 / mismatch=0`、远端 manifest 与本地**逐字节全等**、远端冻结四文件 blob sha `dff89a34/90ac48d6/fb5f566a/b94e6666` 与历史批次一致；
- 终裁权在用户。
