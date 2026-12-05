# 他方 Agent 心跳机制深度检索与借鉴（§4S302）

> 日期：2026-12-03　｜　触发：用户 07:28「网络包括 github 上有关 Agent 心跳机制应有不少，请深度检索一番，看看他方是怎么做到的。如果研究无果，我意考虑实行主会话常驻机制，届时你来论证。」
> 性质：运维层研究借鉴，**不进判定**；承 §4S290 RD-1..RD-5 全套验收。

---

## 〇、结论先行（回答用户的"如果研究无果"分支）

**研究有果，且成果超出预期。** 检索到 8 类一手机制，覆盖"触发调度—活性判定—自愈恢复—自持续接—平台故障"全链路。本仓 §4S300–301 刚做完的修复（双错峰 cron + 幂等守卫 + GitHub 自持链），逐条都能在他方找到**同构的成熟做法**——这反过来验证了本仓方向正确，也暴露出两块真弱项（已代码化，见 §三）。

因此**不触发"主会话常驻"分支**。但用户要求"届时你来论证"，故本报告 §六仍给出**主会话常驻的对照论证**：结论是"研究有果时不必上常驻；且他方证据一致指向常驻会破坏本仓三条硬红线（token 真值 0、不自发联网、Ambient=0）"。终局裁定权在用户。

---

## 一、证据分级（RD-4）

| 级别 | 来源 | 取用方式 |
|---|---|---|
| **S1 一手·源码/架构文档** | OpenClaw 源码解析（temp.jaylab.io 直接 clone src/infra/heartbeat-* 逐文件读，核心 ~1500 行 TS/15 文件）；p3nchan/agent-self-healing `docs/architecture.md`；uameer/heartbeat `README.md`（KAIROS 复刻）；Argus `EAnge1o/argus-night README.en.md`；galdr `g-heartbeat SKILL.md`；华为云 BBS 523953/522769 工程实践（含 TS 源码） | 机制细节据此类，逐条对照 |
| **S1 一手·平台官方** | GitHub 官方社区讨论 #210012 / #211723（2026-10，含 GitHub 文档原文引用）；CronEngine/RunLater 指南（平台行为说明） | 调度不可靠的定性据此类 |
| **S2 二手·机制转述** | SwarmClaw / OpenCrabs 中文教程（gitcode）；aibotgo《让 Agent 跑 8 小时不死》；penchan.co 中文版三层自愈 | 只作机制线索，数字不采信 |
| **S3 情景外推** | KAIROS 泄露（512000 行 Claude Code 源码，2026-03-31）由 uameer README 转述 | 只作"常驻范式存在"的背景，不采信其细节 |

**证据纪律**：本轮无论文自报性能数字入结论；他方"评分 9.0/8.5"等自评不采信；所有机制以"能否映射到本仓对象"为唯一取用标准。

---

## 二、他方 8 类机制全景（RD-1 高价值机制清单）

| # | 方案 | 核心机制（一手） | 与本仓对象是否同构 |
|---|---|---|---|
| 1 | **OpenClaw Heartbeat** | 两层：`HeartbeatWake`（何时醒：250ms 合并去重 + 优先级 RETRY<INTERVAL<DEFAULT<ACTION）+ `HeartbeatRunner`（做什么：Preflight 门控→调 LLM→回复处理→投递）。五种触发：定时 30min / cron 事件 / exec 完成 / 手动 wake / hook。HEARTBEAT.md 空则跳过 LLM 省 token；HEARTBEAT_OK 静默 + transcript 截断防上下文污染；24h 相同文本去重防唠叨；busy 时用户消息优先、心跳让路 1s 后重试；isolated session 空上下文检查 | 部分同构（触发/门控/去重同构；"调 LLM"本仓范畴错误） |
| 2 | **p3nchan 三层自愈** | L0 内置连接监控（持续/$0）→L1 Shell Watchdog（5min/$0：进程存活/HTTP health/**heartbeat 活动 20min 窗口容忍一次 miss**/restart storm 1h>4/promise detection）→L2 LLM Heartbeat（15min：session liveness，silent>15min nudge/>30min kill，prohibition-first 不读写文件不执行代码）→L3 Hourly Deep Analysis（60min：checkpoint 孤儿自动 resume，retry<2 且 age<1h）。频率 5→15→60 按 3x 递进，越便宜越频繁，**L1 监控 L2**；Quiet hours 只降 L2/L3，基础监控不停；最大重启 2 次；层间不重叠 | 高度同构（本仓 automation 看门狗=档2/L2；台账=checkpoint） |
| 3 | **uameer/heartbeat（KAIROS 复刻）** | `while True: observe→decide→act or wait→log→write_learning→sleep(interval)`；每 N 秒问"Anything worth doing right now?"；append-only daily logs（**不能擦除自身历史**）；thin harness ~300 行 read-only by default；autoDream 每日记忆巩固；关键论断"Every other open harness waits for you. heartbeat doesn't." | 部分同构（append-only 账本同构；常驻自主 loop 与 Ambient=0 冲突） |
| 4 | **Argus 守夜人** | 四防：Sentinel 输出分类（quota/API busy/session lost/config error）；quota-aware resume（解析 resets in 2h15m，睡到重置点续同一会话，**nap 不越 --until**）；指数退避 30s→30min + 50–100% jitter；**双通道心跳**（stdout 字节 + 工作树 fs 活动，两条都不动才 kill）；进程树 kill；恢复阶梯"同会话×2→新会话+recap×2→放弃"；journal JSONL 支持晨报重放；连续 6 次触顶熔断 | 高度同构（双通道/熔断/recap 都是本仓缺项） |
| 5 | **华为云分布式活性巡检** | 单调心跳租约（Monotonic Lease）：lastActiveTimestamp + leaseTtlMs，每步推理/工具/状态切换必须刷新；3000ms 轮询；租约窗口无心跳→STAGNANT；渐进干预三段（Ping Probe 请求栈帧→强制中断+状态快照→诊断报告）；状态机 IDLE/RUNNING/WAITING_IO/STAGNANT/DEADLOCKED/TERMINATED | 部分同构（租约/分级状态本仓无，值得补） |
| 6 | **g-heartbeat（galdr）** | 文件配置 HEARTBEAT.md（YAML frontmatter：timezone/enabled/max_concurrent/budget_limit/default_adapter）；daemon 60s 扫描；手动/wakeup 队列事件触发；`heartbeat_status_query.py` **不调 LLM** 暴露机器可读状态 + 退出码（0 健康/1 警告/2 严重/3 读错）给 CI；budget tracker | 部分同构（不调 LLM 的状态查询高度同构本仓只读探针） |
| 7 | **SwarmClaw / OpenCrabs**（S2） | 调度=Schedules（闹钟）、心跳=Heartbeat（呼吸）分工；常驻 daemon 每 60s 扫任务表；任务隔离会话、每次空上下文、记忆靠写文件；heartbeat-service.ts | 部分同构（调度/心跳分工同构；常驻 daemon 范畴冲突） |
| 8 | **GitHub 平台官方共识**（S1） | schedule 是 best-effort，高负载延迟/丢弃，**无 per-event disposition log**（"有 run 才有，丢的槽位静默"）；整点最忙；可靠模式=外部时钟 `workflow_dispatch` + schedule 兜底；`expected-vs-created timeline` 是唯一可查证据；cron 最短 5min；公开仓 60 天不活动自动禁用 | 高度同构（直接印证本仓 §4S300 根因 + §4S301 dispatch 主通道） |

---

## 三、RD-1 逐条对照：本仓缺项/弱项判定

| 他方机制 | 本仓现状 | 判定 |
|---|---|---|
| 单调租约/分级状态（#5） | 看门狗"停摆>3h"固定阈值硬报，无时间戳 contract，无法区分回拨 vs 真停 | **真弱项 → RD-2 代码化**（M1） |
| 阈值容忍一次 miss（#2） | 3h 阈值 vs 1h 心跳周期，恰是"阈值>周期"但未显式建模 | 弱项 → RD-2（M2） |
| 双通道活性（#4） | §4S259 真实发生"runner 活着但台账写回断"；旧 `heartbeat_observable_crosscheck` 是事后对拍非运行时 | **真弱项 → RD-2**（M3） |
| 循环检测（aibotgo）/restart storm（#2） | 无 | 弱项 → RD-2（M4/M5） |
| expected-vs-created（#8） | §4S300 靠历史简报推断"6h→24h→停"，无逐槽对拍 | **真弱项 → RD-2**（S7） |
| append-only 不可擦历史（#3） | 账本 append-only 已内建（§4S290 sha256 基线） | 已覆盖 → RD-3 外部印证（S1） |
| 基础监控不停（#2）/dispatch+schedule 冗余（#8） | §4S301 relay 自持 + 双错峰 cron | 已覆盖 → RD-3 外部印证（S2/S6） |
| 最大重启 2 次（#2）/nap 不越界（#4）/熔断（#4） | relay 递归无重试上限、无 nap 边界、无熔断 | 弱项 → RD-2（S3/S4/S5） |
| 60 天不活动禁用（#8） | 本仓持续活跃但无显式 keepalive 守卫 | 弱项 → RD-2（S8） |
| HEARTBEAT.md 门控/transcript 截断/isolated（#1） | 本仓心跳不调 LLM（token 真值 0） | 范畴错误 → RD-3 |
| quiet hours（#1/#2）/graduated model（#2）/budget（#6） | 本仓 7×24 节奏、不调 LLM、不付费心跳 | 范畴错误 → RD-3 |
| autoDream 记忆巩固（#3）/worktree 并行（#4） | 账本/知识库另司其职，非心跳职责 | 范畴错误 → RD-3 |
| 常驻自主 loop（#3/#7） | 与 Ambient=0、不自发联网冲突 | 越界 → RD-3（§六详论） |

---

## 四、RD-2 落地：两个只读探针

### 4.1 `svagent/heartbeat_liveness_lease_probe.py`（运行时活性租约，5 维）

- **M1** `check_monotonic_lease`：时间戳单调 + 不超租约 TTL → 检出回拨/超租约
- **M2** `check_alert_threshold`：告警阈值须严格大于心跳周期（容忍一次 miss）
- **M3** `check_dual_channel_liveness`：独立活性通道数 ≥ 2（防"runner 活/台账断"误判）
- **M4** `check_loop_detection`：连续相同工具调用超阈值须已启用中断
- **M5** `check_restart_storm`：1h 重启超上限须已有 storm 检测

### 4.2 `svagent/self_sustain_chain_probe.py`（自持链韧性，8 维）

- **S1** append-only 账本不缩行；**S2** 安静时段基础监控不停；**S3** 重启次数上限；
- **S4** 配额 nap 不越截止点；**S5** 连续触顶熔断；**S6** dispatch 主 + schedule 兜底；
- **S7** expected-vs-created 逐槽对拍；**S8** 60 天不活动 keepalive 守卫。

### 4.3 共同纪律与验收

纯只读（不发网络/不读 key/不写外部/不注册 _LAZY/不进判定）；字面串 `hlp_.INVALID_INPUT` / `ssc_.INVALID_INPUT`，真 bool 拒绝整数伪装；flag `*_SCORED` 不自封 GREEN；四值边界固定（verdict_unchanged=True/consumed=False/is_gate_verdict=False/ambient_still_zero=True）；selfcheck **验"能否检出反例"而非数据干净**。

- selfcheck：liveness 10/10、self-sustain 13/13，跨 PYTHONHASHSEED=0/1/2/42/random 全稳定。
- 测试：`tests/test_heartbeat_liveness_lease_probe_20261203.py`（17）+ `tests/test_self_sustain_chain_probe_20261203.py`（12）+ 既有 `heartbeat_observable_crosscheck`/`heartbeat_writeback_guard` → **80 passed 零回归**。
- token 真值 0 命中（grep 无 ghp_/DS_TOKEN/OR_TOKEN）。

---

## 五、RD-3 举证沉淀（做不到/不该代码化的逐条说明）

1. **HEARTBEAT.md 空文件门控 / transcript 截断 / isolated session（#1）**：本仓心跳函数是 Python 确定性内核调用，不调 LLM、token 真值 0（§4S301）；"省 LLM token"机制在本仓无对应对象——**范畴错误**，不代码化。
2. **quiet hours / graduated model / budget_limit（#1/#2/#6）**：本仓 7×24 自持节奏、心跳不调 LLM 故无模型分级、无付费预算——**范畴错误**，不代码化。
3. **autoDream 记忆巩固 / worktree 并行（#3/#4）**：记忆由账本+知识库另司其职，task 隔离非心跳职责——**范畴错误**。
4. **常驻自主 loop（#3/#7）**：需 agent 自发 wake 并联网，触 Ambient=0 / 不自发联网 / token 真值 0 三条硬红线——**越界**，见 §六。
5. **他方评分与自报数字**（9.0/8.5、29.77x 等）：无可复现口径——**不采信为背景**。

---

## 六、主会话常驻机制：对照论证（用户要求"届时你来论证"）

用户设想：**若研究无果，改行"主会话常驻"**——即让本 Agent 主会话本身不退出、自维持运行，取代 GitHub 定时心跳。研究有果，本分支**不启动**；但按要求给出完整论证。

### 6.1 他方常驻范式的真实代价（一手证据）

- uameer/heartbeat 明示常驻 loop 需"每 N 秒调一次 LLM API"——**每次 tick 都消耗 token**，且需 provider key 常驻内存；这与本仓 token 真值 0、key 仅在任务直接相关时才读（§4S275）**直接冲突**。
- SwarmClaw/OpenCrabs 常驻 daemon 虽省 token，但"任务从空上下文开始、记忆靠写文件"——本质是把"心跳"变成"常驻进程跑定时脚本"，并无自发意识（同 §4S301 已注明"平台定时触发≠内核自发放电"）。
- KAIROS（泄露源）虽有 push notification/file delivery/PR subscription 三工具，但仍是**收到 periodic prompt 后决定行动**——即仍由外部授时，不是真正自发。

### 6.2 三条硬红线冲突（不可越）

| 红线 | 常驻机制的要求 | 冲突 |
|---|---|---|
| token 真值 0（§4S301） | 常驻 tick 持续调 LLM | **破坏** |
| 不自发联网（§4S109） | 常驻需网络保活/投递 | **破坏** |
| Ambient=0（§4S301） | 常驻伪装为"自主放电" | **破坏**（诚实边界不许） |

### 6.3 结论

1. **研究有果**：8 类机制已足够借鉴，且本仓 §4S300–301 方向被 GitHub 官方共识逐条印证（dispatch 主通道 + schedule 兜底 + expected-vs-created + 双错峰错峰避开整点）。
2. **主会话常驻不是解药，是另一套代价**：它用"持续在线"换"定时可靠"，代价是 token/key/联网三条硬红线同时失守，且并不比 GitHub 自持链更"自发"（KAIROS 也靠 periodic prompt）。
3. **真正该补的是两块弱项**：运行时活性租约 + 自持链韧性——已按 RD-2 代码化为两个只读探针，零判定污染。
4. **建议**：维持 GitHub 自持链为主，把两个新探针接入巡检看门狗的"检测"环节（只读、不 dispatch、不改 workflow）；**不建议**改主会话常驻。若用户仍裁定要常驻，需先明确豁免上述三条红线中的哪条——终局裁定权在用户。

---

## 七、不变项（RD-5）

未改任何 sha 锁证据 / 未解锁 GATED / 未注册 _LAZY / 未进判定 / 未改被评 judge / 不自封 L3/L5 / 未开 WMA / 未删仓；判定三值 `GAP_INCONCLUSIVE`/`consumed=False`/`is_gate_verdict=False` 不变、Ambient=0；权威口径 0.6831 未变；token 真值 0 命中未驻留环境变量。**本报告零外链、零 script、零 token。终局裁定权在用户。**
