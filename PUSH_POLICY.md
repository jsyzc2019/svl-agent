# GitHub 推送策略（用户裁定 2026-12-09）

> 来源：用户 2026-12-09 12:20 原话——"关于推送github，我的意见是，除重大变化即时自动推送外，一般性借鉴或零散变化，可以2∽3批自动推送一次。"
> 性质：治理规则，跨会话遵守。以本文件为准；与旧惯例冲突时以本文件为新裁定。

## 1. 两条触发规则

| 类型 | 触发 | 判定口径 |
|---|---|---|
| **重大变化** | **即时自动推送**（不等批次） | 改宪法/三锁/权威态/kernel/门禁/判据/冻结基准；新增核心机制模块；修复 P0 级可运行缺陷；用户明确点名"推送"的事项 |
| **一般性借鉴 / 零散变化** | **攒 2∽3 批再推一次** | 学习借鉴报告、探针/测试增量、文档澄清、排期更新、非紧急小修复等不触碰冻结面的增量 |

## 2. 批次计数与边界

- "批"= 一次完整的工作增量（一轮借鉴/一次修复/一次立项），不是单个文件。
- 攒够 **2 批或 3 批**即推一次，由维护 Agent 自主决定落在第 2 还是第 3 批，**不无限拖延**。
- 若某批内部已含重大变化，则该批整体按"重大"即时推，不等待。
- 连续多批无重大变化时，最长不超过 3 批必须推一次，避免远端长期落后。

## 3. 不变的推送纪律（总纲，任何时候都适用）

1. **推送前双闸门**：`LIVE_SELFCHECK_GREEN` + `SYNC_PLAN_SAFE`，缺一不可（`tools/sync_via_api.py --require-selfcheck`）。
2. **禁 force**：Git Data API 增量提交，CAS 防漂移，non-fast-forward 如实重试不强推。
3. **token 自管**：仅内存 header，按凭据清单的 SHA12 指纹校验（指纹值见 `/root/uploads/CREDENTIALS_MANIFEST.md`，不入仓），不打印、不入仓、不入配置；askpass 即用即删。
4. **推后独立回源**：不轻信工具自报，按路径单取 blob SHA 对拍 + 冻结基线复核。
5. **manifest 自洽**：推送前 `release_manifest.py build + verify` 全绿；manifest 自身随批次推送。
6. **台账排除**：`life_kernel/data/*.jsonl` 等 append-only 台账不随发布清单固定，由 CI/心跳真实提交。
7. **冻结基线不动**：kernel `b030e858`、宪法 `fe56291b`、权威态 `5f7a2584`、账本前 2400 行 `b7a34ffd`。
8. **六字段边界固定 / 不越权裁定**：不翻 verdict、不自封 L3/L5、最终裁定权归用户。

## 4. 当前批次记账（供下批判断）

| 批次 | 日期 | 内容 | 推送状态 |
|---|---|---|---|
| B1 | 2026-12-09 | P0 跨平台字节锁修复 + 第三方审阅研读/落地 | 已推 `ebf3baf22453` |
| B2 | 2026-12-09 | P1 独立验证域立项 + 第三项排期 + 本策略 + 文档数字同步 | 已推 `a4e9ac9a40af` |
| B3 | 2026-12-09 | 操作授权边界 `OPERATING_AUTHORITY.md`（内核不联网红线 + 能力层概括授权，用户点名背书） | 已推 `a05ec6537f17` |
| B4 | 2026-12-09 | P1 阶段 A 只读骨架与 G3 判据设计 + prereg（零外部写入/零凭证/零机制改动） | 已推 `11e16aaf9e45` |
| B5 | 2026-12-09 | P1 阶段 B 离线 pin / G3 NS3 实证 + prereg + pointer + 审计计数更新；pin 保管委托 | 已推 `7cff267531eb` |
| B6 | 2026-12-09 | P1 阶段 C 三角色分离 + G3 旁路见证（C1+C2）+ 四项裁定落地 + WORK_ITEMS 结项同步 + manifest digest `9283f8d5…` | 已推 `856b4f84b045`（用户裁定"裁项1:A和阶段B"→阶段 B 已在远端无需重推，阶段 C 按重大即时推；推前双闸门 LIVE_SELFCHECK_GREEN+SYNC_PLAN_SAFE，推后 8/8 blob 对拍全 MATCH + 冻结基线零漂移） |

## 5. 心跳看门狗 dispatch 闭环（2026-12-09 · 非 git push 批次）

> 来源：巡检简报 `巡检简报_20261209_4S110档3_1803.md`（看门狗告警：心跳停滞 9.793h > 3h 阈值，看门狗沙箱凭证不可达、无 API 写通道，按预案(b)投递告警请主会话裁定）。用户裁定"A=立即 dispatch"。

| 项 | 值 |
|---|---|
| 探测复核 | 主会话一手核实：末拍仍 `00:15:47Z`（136 行）、最近 run `48194382788`、schedule 未自恢复 → 告警成立 |
| Dispatch | POST `/actions/workflows/429714564/dispatches`（`circadian_beat.yml`），`ref=main`，HTTP **204** |
| nonce | `HEARTBEAT-WATCHDOG-20261209T1022Z`（基于 dispatch 时实时 UTC） |
| Run | `48280505738` → **completed / success**（~12s） |
| HEAD | `fb58c4b65bce` → `44aaebe01fc8`（心跳 commit，仅 3 本台账：base_beat_log / circadian_log / recovery_selfcheck_log） |
| 新拍 | base_beat_log 136→137 行，末条 nonce 精确匹配，`verdict_unchanged=true` / `constitution_ok=true` / `ambient_still_zero=true` |
| 冻结面 | 冻结六件套 **6/6** 命中基线，零漂移；权威态/verdict/内核/契约未触碰 |
| 闭环台账 | `life_kernel/data/watchdog_dispatch_ledger.jsonl`（append-only，被 manifest 台账排除规则覆盖） |
| 红线 | token SHA12 `d8c6f7b78594` 仅内存 header，不打印不入仓；内核不联网（dispatch 是平台外部 runner，非内核自发放电，Ambient 恒 0） |

> 说明：本条为**运维事件留痕**，非 git push 批次，不计入 §4 的 2∽3 批推送计数。dispatch 由 CI 外部 runner 完成落账，主会话仅持 token 触发 + 独立回源验证 + 台账记录。

## 6. 待推批次记账

| 批次 | 内容 | 推送状态 |
|---|---|---|
| B8 | AgentDoG2（arXiv:2611.41434v1）借鉴研读 + 两项裁定落地：笔记 `AGENTDOG2_REVIEW_20261209.md` + 研读 prereg `9d078dfb…` + 裁定 prereg `3016cf86…` + 工程债候选 `ENGINEERING_DEBT_CANDIDATE_DUAL_GATE_THRESHOLD_20261209.md` + `WORK_ITEMS.md` v1.3（R3-2 纳入 OOD paired 设计 + 工程债候选池 E1） + manifest | 已推 `c45a70c63c57`（用户点名"推1&2"→按重大即时推；推前双闸门 LIVE_SELFCHECK_GREEN+SYNC_PLAN_SAFE，dry-run DRY_RUN_SAFE，推后 10/10 blob 对拍全 MATCH + 冻结基线零漂移） |
| B9（待推） | ① 微软《AI Safety Can't Wait》(PDF SHA `83a3fcc4…`) + 《Humanist AI Code of Conduct》借鉴研读：笔记 `MICROSOFT_AI_SAFETY_REVIEW_20261209.md` + prereg `feff0291…` + SHA；② openJiuwen Agentic Hub 插件生态借鉴研读（页面 + 只读 API 756 条）：笔记 `OPENJIUWEN_SWARMSKILLS_REVIEW_20261209.md` + prereg `66f168f0…` + SHA；③ Decagon 两篇博客借鉴研读（Arcus 生产 RL 12-03 `8cafa009…` + AudioDecisionBench/Decibel 11-24 `a3b65946…`）：笔记 `DECAGON_ARCUS_AUDIODECISION_REVIEW_20261209.md` + prereg `9b8de6f7…` + SHA；④ EverydayBench（arXiv:2611.25146v2）借鉴研读：笔记 `EVERYDAYBENCH_REVIEW_20261209.md` + prereg `8158e2ca…` + 3 来源 SHA（PDF `803f863a…`）（均为一般性借鉴/文档增量，按 §1 攒 2∽3 批再推，不即时推） | 待推（四批合并为 1 批节点，已攒够 2∽3 批，等用户点名或重大变化触发） |
