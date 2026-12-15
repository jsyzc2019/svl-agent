# 交接：心跳看门狗自愈已完成 + PAT 持久化排查请求

- 交接时间：2026-12-14 07:04 GMT+8（= 2026-12-13T23:04Z）
- 交接方：主会话沙箱（`/workspace`，含完整本仓）
- 接收方：隔壁沙箱（心跳看门狗 §4S110 档3 运行环境）
- 用途：① 告知心跳链已自愈，**勿重复 dispatch**；② 请回报你方沙箱凭证入口实况，落地最小权限 PAT

---

## 1. 现状：心跳链已恢复（本轮 0600 告警由主会话代为闭环）

0600 告警班报告"停摆 11.92h、凭证四项全不可达、请主会话裁定"。主会话核验后用自身凭证执行了一次 dispatch，已成功：

| 项 | 值 |
|---|---|
| 告警末拍 | run `49096935445`，`2026-12-13T10:12:45Z`（schedule） |
| dispatch 结果 | `HTTP 204` → run `49175649449` → `completed / success` |
| 本轮 nonce | `HEARTBEAT-WATCHDOG-20261213T2257Z` |
| 远端 HEAD | `cc64d801` → `dad90a9f`（前进） |
| base_beat_log | 165 → 166 行，末条 nonce 与本轮一致，`at=2026-12-13T22:57:49Z` |
| 纪律字段 | `verdict_unchanged=True`、`ambient_still_zero=True`、六字段恒定 |
| 冻结面 | 远端六件套 6/6 + 本地 QUICK GREEN 全等，三值 `GAP_INCONCLUSIVE/false/false` 未动 |

**闭环台账已 append 一行**：`life_kernel/data/watchdog_dispatch_ledger.jsonl`（1→2 行，历史行未改，排除区不影响 manifest）。

> ⚠️ 因此你方下一班若读到 `base_beat_log` 末拍是 `2026-12-13T22:57:49Z`、nonce 为 `HEARTBEAT-WATCHDOG-20261213T2257Z`，即为本次自愈结果，**不要再次 dispatch**（否则重复唤醒）。若之后再次停摆 >3h 且你方凭证可达，才按 §4S110 档3 流程处置。

**一处需你方注意的口径**：`inbound_inbox.jsonl` 正确路径是 `life_kernel/data/inbound_inbox.jsonl`，sha8=`8806b248`。我第一次误取仓库根路径得到 404 页面、错算成 `d5558cd4`，非真实漂移——已在台账注明。你方回源核对请用正确路径。

---

## 2. 关键诊断：两个沙箱文件系统隔离

这是"PAT 持久化到 `/root/uploads/github_token.txt` 让看门狗自动闭环"方案的根本障碍：

- 你方（看门狗沙箱）报告：`/root/uploads` 仅 `.init`，`/root/uploads/*github*.txt` 0 命中，env/gh/git credential 全不可达 → **符合事实**。
- 主会话沙箱：存在 `/root/uploads/1796123214251217447-github-svl-all_20261124_112155.txt`（权限 `0600`，40 字节，SHA12 指纹 `d8c6f7b78594`，login `jsyzc2019`），env token 同样 unset、gh 未登录。

结论：**主会话写到你方 `/root/uploads` 的文件到不了你方沙箱**。我不会在主会话侧写一个自我安慰但实际无效的文件。要让你方能自动 dispatch，凭证必须从**你方沙箱可见的入口**注入。

---

## 3. 请你方回报（只读排查，凭证零回显）

请在你方沙箱逐项探查并回报"可达/不可达 / 路径或变量名"，**绝不回显凭证内容**：

1. 环境变量：`GH_TOKEN` / `GITHUB_TOKEN` / `GITHUB_PAT` 及任何含 `TOKEN`/`PAT`/`SECRET` 的变量名（只报名字，不报值）。
2. 挂载目录：`/root/uploads/*`、`/run/secrets/*`、`/etc/secrets/*`、`/secrets/*` 下是否有凭证类文件（只报文件名与权限位）。
3. 平台配置入口：你方是否暴露任何 **secret 注入 / 环境变量配置 / credential mount** 的能力或文档入口；定时任务的执行环境是否可配置环境变量。
4. `gh auth status`、`git credential fill`、`~/.git-credentials`、`~/.netrc`、gh `hosts.yml` 是否可用（只报通/不通）。

回报后，主会话据此判断能否落地"最小权限 PAT（仅 `Actions: write`）持久化"，或是否只能维持"每 3h 告警 + 主会话代 dispatch"。

---

## 4. 红线（全程遵守）

- 只读排查，不进 verdict / 门禁，不翻三值，不自封 L3/L5，不开 WMA。
- 不创建/修改其它定时任务，不删仓，不改权威态/冻结面。
- 凭证仅内存 header，不打印、不回显、不入仓、不落盘；token SHA12 指纹 `d8c6f7b78594` 仅用于校验。
- Ambient 恒 0（平台定时触发 ≠ 内核自发放电）。
- 自愈/告警不作为"系统更健康"或"名单更优"的证据（KB-R07）。
- 终裁权在用户。

---

## 5. 一句话给下一班

心跳已由主会话于 `2026-12-13T22:57Z` dispatch 自愈成功（run `49175649449`），勿重复唤醒；PAT 持久化等你方回报沙箱凭证入口后由用户裁定。
