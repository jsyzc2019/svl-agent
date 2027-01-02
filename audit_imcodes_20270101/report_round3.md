# imcodes × 本仓 svl-agent 全面对比矩阵与消融（第三轮）

> prereg_round3 sha8 `4314a03a`（分析前锁）。对象：im4codes/imcodes（自托管 AI Agent IM 工作台，912 stars，100% 自举宣称）。本仓：svl-agent（svagent 503 文件 124k 行 + tools 66 文件 23k 行 + KB 650 条 + append-only 账本 5,264 行）。
> 判定标尺：每维度四值——**本仓更强** / **对侧更强** / **互有增量** / **双盲区**。全部断言一手来源双侧标注。

## 总览矩阵

| 维度 | 本仓机制 | imcodes 机制 | 判定 | 关键差距 |
|---|---|---|---|---|
| D1 评审与收敛链 | darwin 盲评 + L4 per-proposal（860 调用）+ gain_curve 两臂差分 | audit-convergence v1 八组条款 + Executor×Auditor pair + 收敛契约 | **互有增量** | 见 D1 |
| D2 记忆与知识 | KB 650 条 + 消费事件账本 + dormant 月度复活 50 条/蒸馏 | problem→solution 卡 + 可见召回四元元数据 + pgvector 跨机 | **互有增量** | 见 D2 |
| D3 身份与交接 | SESSION_HANDOFF append-only（5,264 行）+ LIVE_STATE_SNAPSHOT + 补记制度 | 4 层持久身份永不压缩 + /handoff 显式交接 | **本仓更强**（审计面），但对侧 /handoff 有增量 |
| D4 任务分解统筹 | ops_orchestrator plan/verify/supervise/dispatch（工单四态对拍一手台账） | global-task brain 状态机 + checklist 三态 + awaiting_brain_decision | **互有增量** | 见 D4 |
| D5 执行隔离与红线 | 冻结面五项字节锁 + 判定三值 + 锚网 lint + 原子再基线 | worktree 隔离 + test-session-guard + max-lines-ratchet | **本仓更强**（护栏深度），对侧左移 CI 化有佐证 |
| D6 远端执行语义 | 负面断言覆盖律（§1.6）+ 诚实闸 | machine-exec 三态 union 永不坍缩 + exit0 无工件=失败 | **互有增量**（对侧是本仓纪律的精确工程化） |
| D7 发布与回滚 | 推送双闸门 + manifest 全仓 SHA + freshness 四态门禁 | staged install 先验证后切换 + 磁盘不足整体不改 | **互有增量**（对侧回滚粒度更细） |
| D8 资源与配额 | 凭据仅内存 + needs_credentials 不伪造 + 充值依赖用户 | token-usage 事实表 + 7 天滚动均衡跨 18 SDK | **对侧更强**（机制化自助均衡 vs 人工充值断链） |
| D9 失败学 | shift_left 红→绿见证 + 账本补记不回改 | 14 轮审计 4 次部署失败 → 契约条款化 | **互有增量** | 见 D9 |
| D10 多代理拓扑 | 调度沙箱×本仓沙箱双写（IMA 桥梁）+ orchestrator 派发 | Brain→pair 生命周期全内置 + 跨机受控节点真机 | **对侧更强**（执行通路完整度），但本仓有判定主权隔离 |

总分：互有增量 5、对侧更强 2、本仓更强 2（+1 部分增量）、双盲区 0。

## 逐维详细对比

### D1 评审与收敛链——互有增量
- **本仓**：darwin 盲评（`svagent/darwin_skill_gate.py` + autonomous_ops 接线）；L4 per-proposal 同口径 860 调用差分；gain_curve 12 条冻结 held-out 任务两臂（协议 e5b9fea1 prereg 锁）。**强在**：判定面与 advisor 严格分离，评审结果不进判定链。
- **imcodes**：audit-convergence v1 八组条款（P0 不可丢弃归一化 / verdict 对称 / 反挑剔边界 / 证据完备性=P0 / 类级修复 / 切片合并审计 / 契约体注册+引用 / 非发现政策）；PASS 不得带 blocking、REWORK 须 ≥1 blocking，违反则「recorded but not applied」+ 内联精确再提交指令。**强在**：收敛契约把"评审通过"定义为可机械校验的状态，且带教学性修正回路。
- **消融方向**：本仓 darwin/l4 判定输出目前是"结论+计数"，未把"何为可接受的判定"契约化——IMC-01/03 的契约式裁决校验可平移为 darwin 裁决的 schema 门（advisor-only）。

### D2 记忆与知识——互有增量
- **本仓**：KB 650 条（external_finding/external_discipline 卡型 + SHA 深度闸门 ingest + 白名单守卫两次拦截验证）；消费事件 `evolution_consumption.jsonl`（"消费须真实发生于运维动作"）；dormant 月度复活。
- **imcodes**：可见召回卡四元元数据（why-recalled / relevance / recall count / last-used）；跨机 pgvector 投影。
- **消融方向**：本仓消费事件是 append-only 台账（机器可核），imcodes 是用户可见元数据——两者互补；可借鉴点是把 recall count / last-used 提为 KB 条目一等字段（当前 criteria_practice_probe v3 已算消费新鲜度，缺逐条召回计数）。

### D3 身份与交接——本仓更强 + 一处增量
- 本仓 append-only 账本 + 冻结前 2,400 行 + 补记制度，审计强度远超对侧；imcodes 的 /handoff 显式交接 vs 本仓 SESSION_HANDOFF 已同构。**增量**：imcodes「永不压缩的持久身份层」提醒本仓：账本可压缩摘要但身份层（宪法/权威态）已冻结——本仓已做到，无新卡。

### D4 任务分解统筹——互有增量
- **本仓**：ops_orchestrator 四子命令，工单绑定 predicted_outcome 并对拍一手台账四态核验（plan/verify/supervise/dispatch）。**强在**：验证闭环对拍证据。
- **imcodes**：brain 状态机把目标分解为 Brief + 编号 checklist，checklist 三态（total/implemented/audited）实时可见，awaiting_brain_decision 歧义上抛。**强在**：分解产物结构化到"每项可独立审计"。
- **消融方向**：本仓工单 predicted_outcome 是自由文本；checklist 三态化（总数/已执行/已核验）可平移为工单字段的确定性核验。

### D5 执行隔离与红线——本仓更强
- 冻结面五项字节锁 + 判定三值六字段 + 锚字面量 lint（STALE_ANCHORS 即红）+ 原子再基线守卫（冻结五项不动/账本不动/禁弱化断言）——本仓护栏链深度在对比中无对侧对应物。imcodes 的 max-lines-ratchet / test-session-guard 是同构佐证（已按谱系纪律标注在先）。

### D6 远端执行语义——互有增量
- 本仓负面断言覆盖律是纪律条文；imcodes 把同一纪律做成**类型级不可违反**：machine-exec 结局三态 union，歧义一律 INDETERMINATE 绝不映射 not_dispatched（命令可能已跑），编译器强制处理全部分支。「exit 0 无工件=失败」把成功判定绑定产物在场。
- **消融方向**：本仓自主运维日志六字段可增设 `outcome` 三态枚举（executed/indeterminate/not_dispatched），把"如实记录"升格为 schema 强制。

### D7 发布与回滚——互有增量
- 本仓推送双闸门 + freshness 四态回源核验已在 §4S908-910 实测闭环；imcodes staged install（先验证后切换、失败自动回滚重启、磁盘不足整体不改）粒度更细。**消融方向**：本仓推送失败目前如实记录，缺"自动回滚到上个绿点"的机械件——可作工单。

### D8 资源与配额——对侧更强（本轮最实差距）
- 本仓凭据治理（仅内存/白名单/needs_credentials 不伪造）纪律更严，但**补给通路是人工的**：DeepSeek 402 余额不足 → 等用户充值 → 增益点断档（2027-01-01 实证一次断链）。imcodes 对 18 个 SDK 做 token-usage 事实表 + 7 天滚动窗口自动均衡。
- **消融方向（诚实边界）**：本仓不改凭据边界（§1 红线）；可在**多凭据通道**内做配额感知路由（DeepSeek 402 时自动降级到在位其他通道），这是 allowlist 内的机制增量，非越界。

### D9 失败学——互有增量
- 本仓 shift_left：捕获缺陷 → 左移检查 → 红→绿见证 → 落账（WITNESS_PROVEN 机制化）。imcodes：把失败史直接编译为契约条款（14 轮审计 4 次部署失败 → 八组条款逐条对应失败字段）。
- **消融方向**：两者同构但产物不同——本仓产物是"检查"（拦下次），对侧产物是"契约"（定义何为完成）。检查 + 契约合并才是完整闭环：本仓 shift_left 记录可增设 `contract_clause` 字段，把教训同时沉淀为验收契约。

### D10 多代理拓扑——对侧更强（执行通路）+ 本仓更强（主权隔离）
- 本仓双沙箱已双写闭环（IMA 桥梁 + 推送通道），但调度沙箱与本仓沙箱的关系是"对等副本+账期合并"；imcodes 的 Brain→pair 是"决策者-执行者-审计者"星型拓扑，全内置零人工。
- **诚实边界**：本仓拓扑设计是有意为之——判定主权不进执行沙箱（防自封），imcodes 无此约束因它不做自我裁定。不可全盘照搬，但 pair 内的**跨供应商审计默认开**值得本仓调度工单借用（派发时指定审计侧与执行侧分离）。

## 消融结论（BIA 三分）

- **fully_covered（不新造卡）**：D3 身份冻结、D5 护栏链、D9 shift_left 本体、AGENTS.md 治理同构（§4S911/913 已打卡）。
- **partial（并入既有卡补记）**：D2 召回计数（并入 KB-KB-001 消费观）、D4 checklist 三态（并入 orchestrator 工单）、D7 回滚机械件。
- **structural_gap（新卡候选 2 条）**：
  1. **KB-EXT-IMC-05**：契约式裁决收敛（PASS/REWORK 状态机化 + 教学性再提交回路）可平移至本仓 darwin/L4 裁决面与工单 verify——「检查拦错误，契约定义完成」。
  2. **KB-EXT-IMC-06**：配额感知多通道路由 + 失败史契约化双增量——本仓诚实闸记录 needs_credentials 后应触发通道内自动降级尝试（allowlist 内）而非停在等待；shift_left 记录增设 contract_clause 使教训同时成为验收契约。
- 判定边界：三值/六字段/冻结面零接触；advisor-only 不进判定链；采纳须真实跨夜差分或确定性验证。

## 与前两轮的关系

- 第一轮（§4S913）：机制画像 + IMC-01/02（审计收敛契约卡、记忆消费可见化卡）。
- 第二轮（§4S914）：自举五环节核验 + IMC-03/04（契约全景卡、远端三态语义卡）。
- 本轮（§4S915）：十维双向对比 → 消融落点从"借鉴了什么"推进为"**本仓哪些具体机制文件应改**"（darwin 裁决 schema 门、ops 日志 outcome 三态、shift_left contract_clause、通道内配额降级）——消融进入机制改造提案层，全部 advisor-only 待验证。
