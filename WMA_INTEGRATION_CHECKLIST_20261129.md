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

---

## 6. 「实现云端常驻在线」追加核查（§4S113 / 2026-11-29 17:50）

用户上传一份腾讯云 API 凭证并要求「实现云端常驻在线」。按 A1-F 先核查事实：

| 核查项 | 结论 | 依据 |
|---|---|---|
| 上传凭证类型 | **腾讯云 SecretId**（36 字符，`AKID` 前缀，纯字母数字） | 本地结构分类：len=36 / AKID 前缀 / alnum |
| 是否成对 | **缺 SecretKey**（无配对密钥文件；`CREDENTIALS_MANIFEST.md` 无此把记录；上传原文单行无分隔符） | 脱敏读取凭证清单 + 结构探测，未回显值 |
| 能否签名调用 | **不能**。腾讯云 TC3-HMAC-SHA256 签名必须 SecretId + SecretKey 成对 | 腾讯云 API 签名机制（公开事实） |
| 凭证有效性 | **未验证**（无 SecretKey 无法发探测请求，不臆造有效性） | C1 一手纪律 |
| WMA 常驻能力 | **官方确认存在**：7×24 云端运行、独享沙箱 1:1、存算分离、长任务中断续跑、休眠唤醒 P95≤300ms、闲置不计费 | 腾讯云产品文档 `product/454/132638`（2026-10-28 更新） |
| WMA 接入条件 | 腾讯云控制台开通公测 + 企业账号 + 云账号与 WorkBuddy 企业账号打通 + SecretId/SecretKey + ADK/OpenAPI/控制台 | 同上官方一手 + intl 产品页 |

**诚实结论**：当前凭证只有 SecretId、缺 SecretKey，且 WMA 控制台未开通，**无法用现有材料实现真正的 WMA 云端常驻**。这不是「Agent 不愿做」，是签名链缺一半 + 开通动作在用户侧控制台。按 A2-NOSEAL，不因为拿到一把凭证就宣称「已常驻 / 已达 autotelic」。

### 实现真正常驻的可执行路径（按依赖顺序）

1. **用户侧控制台**：用企业账号登录 `console.cloud.tencent.com/workbuddy-enterprise`，开通 WMA 公测，选择部署形态（SaaS 旗舰 / VPC 专享 / 私有化）。
2. **补齐凭证**：提供与当前 SecretId **配对的 SecretKey**（32 字符），与 SecretId 同入保险库（600，不入库）。二者成对后才能签名调用 OpenAPI。
3. **账号打通**：确认云账号与 WorkBuddy 企业账号已打通（WMA 下发到端侧的前提）。
4. **建 Agent**：通过控制台或 ADK/OpenAPI 创建 Agent，配置模型 / System Prompt / Skill / 连接器——把本仓 §2 的五个函数封装为 Skill。
5. **接入唤醒**：用 WMA 定时 / 事件唤醒替代现有 GitHub Actions 触发，走 `woken_by` 外部注入 → `base_beat` → `recovery_selfcheck` → `execute_takeover` 同构链。
6. **回源写适配器**：按官方 SDK/ADK 文档写真实调用代码（不臆造），补测试 + G6 对拍 + 七件套校验。

步骤 1–3 全部在用户侧（企业资格 / 付费 / 控制台 / 配对密钥），Agent 无此能力；4–6 待前置就绪后我可机械完成。**Ambient 语义不变**：WMA 的 7×24 是平台托管运行时常驻（外部环境保证），内核自身仍不自发放电、仍如实标注 Ambient 0——这与「自封 L5 / autotelic」是两件事，不混淆。


---

## 7. 云端常驻载体真实创建（§4S117 / 2026-11-29 18:06）

用户补齐配对凭证并声明已开通。按 A1-F 先用 TC3 只读接口核实事实（不盲信声明）：

| 探测项 | 证据 | 结论 |
|---|---|---|
| 凭证签名 | `DescribeBuiltinModelList` HTTP 200 + RequestId（签名错会返 `AuthFailure.*`） | **有效** |
| WMA 开通 | 同上 TotalCount=20（auto/hy4std/hy4flash…） | **已开通** |
| 初始资源 | `DescribeAgentList` / `DescribeScheduledTaskList` HTTP 200 TotalCount=0 | 账号空态 |

据此按 A2-DEFAULT（用户三次正向授权：实现常驻 / 推进1/2/3 / 已开通给配对）落地真实云端常驻载体，执行前锁定 `prereg_wma_alwayson_20261129.json`（SHA `90b9715a`）。

| 资源 | 名称 | 云端 ID | 状态 |
|---|---|---|---|
| Managed Agent | `svl-kernel-sentinel` | `01M8KC9XCTGW305AJMW4B3CG77` | 创建成功（HTTP 200） |
| Scheduled Task | `svl-sentinel-heartbeat` | TaskId `2126981044670009344` / TaskKey `be5b7e43-9cc8-4623-a7b1-df22940b3d07` | ACTIVE，首次 2026-11-30T00:00:34+08:00，每6小时（cron 整点） |

回读核验：`DescribeAgentList` TotalCount=1（svl-kernel-sentinel）、`DescribeScheduledTaskList` TotalCount=1，均 HTTP 200 + RequestId——云端真实存在，非仅创建回执。

**执行的边界（不可突破）**：
- Manifest system_prompt 承载本仓纪律：Ambient 恒 0、不自封 L5/autotelic、不改权威态、不自建云资源、**prompt 内不含也不使用任何凭证**。
- 凭证仅本地 vault（目录 700 / 文件 600）、仅经 TC3 Authorization header 传递；workspace + artifact 全串扫描 `LEAK_HITS=0`，凭证不入 git/账本/报告。
- 资源 ID 非凭证，入账仅用于管理/回滚。
- **可逆**：`DeleteScheduledTask(TaskId)` + `DeleteAgent(AgentId)` 可完整回滚。
- **成本如实告知**：WMA 闲置不计费；定时任务约 4 次/天，每次会话消耗积分（量小但非零）。按 A2-VETO，用户可主动否决并要求删除。

**诚实结论**：这是平台托管运行时常驻（外部环境保证）+ 被动值守哨兵，Ambient 仍 0、内核自身仍不自发放电、不宣称已达 L5/autotelic、不宣称完整内核已在云端运行。创建过程中一次失败（AgentName 23 字符超 20 限制，`InvalidParameter.AgentNameLength`）为参数校验，缩短为 19 字符后成功，未产生错误资源。


---

## 8. 云端治理原则机制化（§4S119 / 2026-11-29 18:18）

用户新授两条原则：①云端自主选模 = 腾讯混元优先 + 成本便宜优先；②若云端心跳能读沙箱文件，则云端为主、GitHub 为辅。按 A1-F 先实测再机制化，不凭口号。

### 8.1 选模原则 —— 已执行

只读 `DescribeBuiltinModelList`（TotalCount=20）实测筛出：腾讯混元系对话模型 = `hy4std`/`hy4flash`/`hy4flash-free`（`hunyuan-image-*` 为图像模型、不支持 tool call，排除；其余 glm/kimi/deepseek/step/minimax/mimo 均非腾讯）。`hy4flash-free` 带 free 后缀 = 成本最低档，与"混元优先+便宜优先"交集吻合。

已通过 `ModifyAgentVersion` 把 default 版本（VersionId `2126981039484813313`）模型 `auto → hy4flash-free`，回读 `VERIFY_MODEL hy4flash-free TYPE DEFAULT` 确认。**原则机制化**：后续云端选模一律按此优先级——混元系 > 其他；同级 free/flash 低成本 > std/pro 高成本；排除不支持 tool call 的图像模型。

### 8.2 心跳主辅 —— 实测裁定为"条件部分成立，暂不切换主辅"

用 `TriggerScheduledTask` 手动触发一次心跳（LogId `2126983295216091136`，Status SUCCESS，DurationMs 63002），OverridePrompt 让云端 Agent 自报沙箱能力。实测结果（Agent 用工具实际观察）：

| 探测项 | 实测 | 裁定 |
|---|---|---|
| 工作目录 | `/workspace/<sessionId>`，空目录（ls exit 0，total 0） | 沙箱文件系统**可读写、可 shell** |
| 本仓文件 | `life_kernel/kernel.py` ABSENT、`authoritative_state.json` ABSENT | **本仓权威态不在云端沙箱** |
| 外网 git | `git ls-remote github.com/git/git.git` RC=0 | 云端**可访问外网仓库** |
| 持久性 | `/` overlay upperdir 落在具名 user-data 目录、非 volatile；未做跨会话写-回读 | **推断倾向持久，非实证**（C4 封顶，见下） |

**精确裁定**：用户条件"能读取沙箱文件"——技术能力**具备**（可 shell、可读写、可拉 git、推断持久），但本仓权威态文件**当前不在沙箱**（工作目录空）。所以严格说，云端心跳此刻**读不到本仓权威态**，除非在沙箱里显式 `git clone/pull` 本仓。

**因此暂不把 GitHub 降为辅**：GitHub Actions 机制是已实证能读到权威态并做七件套自检的现有主链；云端心跳若立即改主，会丢掉权威态自检职责。诚实结论——

- 维持现状：GitHub Actions = 权威态自检主链；WMA 云端心跳 = 平台常驻存在性哨兵；WorkBuddy automation(16661215) = 对账告警层。三层职责分离，各自实证。
- 升级条件（写死，待满足才切主辅）：让云端心跳在沙箱内 `git clone/pull` 私有仓 `jsyzc2019/svl-agent` → 读权威态 → 跑自检。**前置 = 向云端注入私有仓读凭证**，这是价值层（凭证出域），需用户主动授权，我不擅自注入。一旦授权，按 A2-DEFAULT 落地并 G6 对拍。
- 跨会话持久性未实证：尝试写-回读两阶段测试时，一次 import 误触发的日志（`2126983502540529664`）长时间 RUNNING 占据任务，写阶段触发未落日志；按 C4 封顶不反复轮询，持久性如实标注为"挂载结构推断，非跨会话实证"。

### 8.3 诚实边界

选模已按原则执行并回读；主辅关系因"本仓权威态不在云端沙箱"这一硬事实暂不切换，升级路径与前置条件写死待授权。Ambient 仍 0、不自封 L5、verdict 恒 `GAP_INCONCLUSIVE`、七件套未污染。误触发日志无副作用（只读 prompt、无资源创建），如实记录。

---

## 9. 凭证零出域密封 + 主辅关系更新（§4S121 / 2026-11-29 18:34）

> 触发：用户「我愿意，但你要妥善保管，至少做到无法显示查阅」——授权云端为主链，附加硬约束「凭证不可查阅」。本节结论**更新** §8.2 的「暂不切换主辅」。

### 9.1 决定性事实（推翻 §8 的前置假设）

§8.2 写死的升级前置是「向云端注入私有仓读凭证」。实测推翻了这个前置：

| 探测 | 证据 | 结论 |
|---|---|---|
| 仓库可见性 | 匿名、禁用 credential helper 的 `git ls-remote https://github.com/jsyzc2019/svl-agent.git` 读到 HEAD `24e5e82b` | **仓库公开可读**，云端 clone 无需任何 token |
| 连接器 | `DescribeConnectorList` TotalCount=0 | 无连接器 |
| 凭证 API | 访问凭证仅只读 `DescribeUserAccessToken`（换发 OneID 短期 token，非自定义凭证注入）；凭证新建/绑定仅控制台人工 | 无 API 盲注入通道；明文塞 prompt/配置会被 `DescribeAgent` 回读 |

**推论**：既然仓库公开可读，「凭证出域」既无必要又违反「无法显示查阅」。最优解 = 凭证零出域 + 删除所有明文 + 云端直接 clone 公开仓。用户经三选项裁定，选「零出域 + 删明文」。

### 9.2 已执行

- **凭证密封**：GitHub / DeepSeek / OpenRouter / 腾讯云共 7 份凭证明文副本从上传区删除，收拢进 vault（目录 `700` / 文件 `600`），`INDEX.json` 加 `credential_seal` 段并收紧 `600`。全盘（workspace + uploads + artifact，排除 vault）敏感前缀命中 **0**。上传区仅剩脱敏清单与会话文档。
- **云端心跳升级**：`ModifyScheduledTask` 把 prompt 改为「权威态感知模式」——clone 公开仓（depth=1、只读）→ `sha256sum` 权威态文件 → 报告哈希；明文写死「禁止 push/commit / 禁止访问任何凭证 / 不自封 L5 / 确定性回写仍归 GitHub Actions」。HTTP 200，回读 `prompt==NEW`，5 项纪律守卫全 True。原文已留档，可一键回滚。

### 9.3 诚实边界（不因升级而弱化）

- **判定链**：云端心跳 = 读权威态**感知链**（LLM Agent，能拉仓、能报哈希、能发现异常）；GitHub Actions = 确定性**自检回写主链**。二者性质不同（推理器 ≠ 确定性执行器），不宣称云端自检等价 GitHub 的确定性自检。
- 「云端为主」按用户意图落实为「云端具备读权威态能力并常驻感知」，而非「把确定性回写职责交给 LLM」——后者会降低可靠性，与意图相反。
- clone + hash 实测触发（LogId `2126987250440572928`）两次轮询仍 RUNNING，按 C4 封顶如实记录，不反复轮询；不影响「仓库公开可读」与「prompt 升级回读确认」两项核心事实。
- Ambient 仍 0、不自封 L5、`verdict` 恒 `GAP_INCONCLUSIVE`、七件套未污染（kernel `c6fc8c7d` / authoritative_state `5f7a2584` / constitution `fe56291b` / veto `4c3ab311`）。
- 本轮无 kernel/测试改动（纯凭证保管 + 云端配置 + 文档）；远端 HEAD `117c85d4`（父 `24e5e82b`）。
