# WMA 企业托管接入就绪清单（§4S111 / 档3）

> 生成时间：2026-11-29 12:45 +08:00
> 触发：用户「授权你开通，推进1/2/3」；档3 = WMA 企业托管。
> 依据：`WMA_CLOUD_HOSTING_RESEARCH_20261129.md`（官方一手：腾讯云开发者文章 + WorkBuddy 官方文档；企业文档站 JS 渲染抓不到正文，第三方站 C1 降级未采信）。

## 0. 诚实封顶（先说做不到的）

**WMA（WorkBuddy Managed Agents）是企业公测能力，开通需企业管理员在腾讯云控制台 / WorkBuddy 管理端操作，并涉及部署形态与付费。本 Agent 没有企业控制台凭证、没有付费权限、没有开通界面，无法代为开通。**

所以档3 的交付**不是**「已开通 WMA」，而是：

1. 把开通所需的**前置条件**列清楚（用户侧提供）；
2. 把本仓**已就绪、可直接挂接**的函数与调用映射备好；
3. 明确「不臆造 SDK」：具体 SDK/ADK 调用签名待开通后回源官方文档再写，不凭搜索摘要编造 API。

按 A1-F 事实层由证据裁定 + A2-NOSEAL 不自封：**未开通就是未开通，不宣称「已托管 / 已常驻 / 已达 L5」。Ambient 仍 0。**

## 1. 开通前置条件（需用户侧提供）

| 项 | 说明 | 状态 |
|---|---|---|
| 企业版资格 | WorkBuddy SaaS 旗舰 / VPC 专享 / 私有化 三形态之一已购 | 未知 |
| 公测开通 | WMA 公测白名单/开通开关 | 未知 |
| 管理端凭证 | 腾讯云控制台或 WorkBuddy 管理端管理员账号 | 未提供 |
| 部署形态 | SaaS / VPC / 私有化（决定 Agent 运行时落点） | 未选 |
| 接入通道 | API / A2A / IM 三选，官方文档列出 | 未选 |
| 私有仓凭证 | 若 Agent 运行时需读 `jsyzc2019/svl-agent`，需 token 注入方式 | 现为 uploads 临时文件 |

以上任一项未就绪，则档3 停在「就绪清单」态，不进入实接。

## 2. 本仓已就绪的可挂接资产（无需改动，直接被 WMA 调用）

| 本仓函数 | 签名 | 挂接用途 | 现状 |
|---|---|---|---|
| `recovery_selfcheck` | `(woken_by=None, now=None, runner_meta=None, log_path=None, record=True)` | 每次唤醒做权威态七件套一致性自检、漂移告警 | §4S109 新增，9/9 全绿 |
| `base_beat` | `(woken_by, now=None, nonce=None, runner_meta=None, ...)` | 上行心跳，落带证据台账 | 既有（§4ba） |
| `execute_takeover` | `(now=None, woken_by=None, runner_meta=None, ...)` | 下行执行本机白名单指令并落回执 | 既有（v10.1） |
| `recovery_chain_probe` | `(recovery_signals=None)` | 只读就绪度自检 | §4S109 新增，9/9 全绿 |
| `cloud_recovery_probe` | `(cloud_signals=None)` | 云端恢复就绪度自检 | §4S107 新增，9/9 全绿 |

WMA 的「定时 / 事件唤醒」在概念上映射到：`woken_by` 外部注入 → `base_beat()`（上行）→ `recovery_selfcheck()`（自检）→ `execute_takeover()`（下行）。这与本仓 GitHub Actions 现有链路**同构**，因此挂接面已经存在。

## 3. 对接映射表（概念层，非 SDK 代码）

```
WMA 唤醒事件 ──woken_by(平台注入,内核不代填)──► base_beat()      → 心跳台账
                                            ├─► recovery_selfcheck() → 七件套自检台账(漂移告警)
                                            └─► execute_takeover()  → 白名单指令回执
WMA A2A/IM 接入 ──► 复用 inbound_inbox.jsonl(开窗被动收) / takeover_inbox.jsonl(本机写runner读)
```

诚实边界：这是**概念同构映射**，不是已实现的 WMA 适配器。WMA Agent 运行时的沙箱能否读本仓私有仓库、凭证如何注入、事件载荷字段名，均需开通后回源官方 SDK 文档确定。

## 4. 不臆造 SDK（纪律）

- 官方企业文档页 JS 渲染，WebFetch 抓不到正文；搜索摘要只给产品定位（四件套、三形态、三接入通道），**不含函数签名**。
- 因此本清单**不含**任何 WMA SDK 调用代码。待用户开通并提供管理端访问后，按 C1 一手回源官方文档，再写适配器与测试。
- 在此之前，任何「已接入 WMA / 已常驻 7×24 / 已达 autotelic」的说法都是过度宣称，按 A1-F 拒绝。

## 5. 结论

| 档 | 状态 | 交付 |
|---|---|---|
| 档1 | ✅ 完成 | workflow 接线自检 + `recovery_selfcheck`/`recovery_chain_probe`，9/9 全绿，G6 双绿 |
| 档2 | ✅ 完成 | WorkBuddy 云端定时任务 `16661215`（每6小时只读巡检，异常才报） |
| 档3 | ⚠️ 就绪清单 | 企业开通能力不在 Agent 侧；资产已备，等待用户提供开通前置条件 |

三档合计：机械可判部分全部落地；唯一卡点是 WMA 企业开通（价值层/凭证层归用户）。Ambient 恒 0，verdict 恒 `GAP_INCONCLUSIVE`，七件套未污染。
