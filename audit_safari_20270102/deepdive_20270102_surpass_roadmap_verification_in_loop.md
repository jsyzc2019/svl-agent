# 深推报告：本仓 Agent 超越「tools-in-a-loop」路线图（从判断到可测判据）
- **日期**：2027-01-02（承接 §4S937 Willison 精研与 §4S936 Kanon 精研，用户指令「继续深推前述综述文献的超越」）
- **方法**：constraint-driven（Δ+0.7111）；语料=今日四轮一手取证（Willison 原文 884f49e6 / Kanon abf089d1 / Machine Studying c9d681c8 / Looped-RSI 3a7615aa / dockazor 9019ab6c / sandswap 61be8275+21ff36bb / 知乎 2f263db5）+ WORK_ITEMS.md v1.5 现场读取；无新增外部抓取（负面断言覆盖律：本报告不依赖任何未取证外部事件，Willison 文中 2026 事件保持 C 级隔离）。
- **判定边界**：三值/六字段/冻结面零接触；本报告为路线图提案（advisor-only），立项与否终局裁定权归用户。

## 0. 超越命题的精确化

§4S937 的判断是「verification-in-the-loop 优于 tools-in-a-loop」。深推一步：这句话要成立，必须回答三个追问——①缰绳怎么装（Goal-class 自派生目标 + 判定边界，二者如何共存）？②凭什么说更好（多轮循环里无基准，比较就没有分母）？③上下文怎么续（模型 ~40 万 token 后质量下降，子代理只是技巧，本仓会话压缩同样靠 handoff 续命）？三个追问对应三条轴，每条轴给：构件盘点 → 缺口 → 可测判据 → 第一步钩子（可红→绿）。

## 轴 A：判定权缰绳——目标自派生与判定边界的共存机制

**构件盘点（已有，全部一手）**：判定三值/六字段（verdict_unchanged 等恒定）、冻结面字节锁、双闸门推送、§10 事实核验型自主（autonomous_ops.py 三子命令 + 额度与诚实闸）、autonomous_ops_log 六字段 append-only、KB 写回白名单（AUTONOMY_ALLOWED kind/improvement_class，今天 SAF53/54 事务实测生效）。
**缺口**：自主动作的**目标谱系**不可回放——账本记了「做了什么、依据什么授权」，但没记「目标从哪来」（用户裁定 / KB 卡推导 / 外部触发 / 邻接推导）。Goal-class 风险的本质是目标溯源权上移（Willison 分级）；本仓若不能逐条回放每条自主动作的目标来源，「缰绳」就还停在授权格式层，未到证据层。Kanon 的假设账本四态（SAF52）与此互补：它管「假设验证状态」，不管「目标来源谱系」。
**可测判据（轴 A 判据 A1）**：autonomous_ops_log 每条新增 `goal_origin` 字段 ∈ {user_ruling, kb_derived, external_trigger, derived_by_agent}；回放器可对任意历史条目输出目标来源链并校验白名单一致性。**红→绿见证形式**：对现有日志条目跑回放器应报 missing_goal_origin（红），补字段后通过（绿）。KB-derived 与 derived_by_agent 占比上升时触发复核提示（不自封，只报数）。
**第一步钩子**：`tools/autonomous_ops.py` 增 goal_origin 字段写入 + `--replay` 只读回放子命令；不碰既有行（append-only），不碰判定六字段。

## 轴 B：证据在环基准——把「自用纪律」变成可对外评测的工件

**构件盘点**：held-out 差分机制（§18 评测变更级触发）、shift_left 红绿见证（shift_left.py validate/witness，fingerprint 已有 WITNESS_PROVEN 实例）、QUICK 守卫（forbidden_guard 等 5 检查）、prereg 分析前锁、KanonBench 四维评分（pass ladder/GeoMean+Cap/WHM+Robust/跨芯）与防作弊逐层（备忘录陷阱/SHA-256 只读/隔离 worker）。
**缺口**：Willison 点名「多轮循环基准缺位」（鹈鹕基准饱和自曝只测单次提示）。本仓自己的循环（提案→裁定→执行→验证→落账）**没有以基准形态存在的可复现评测**——每次自检是特设的，外人无法拿同一把尺子量本仓与任何其他 Agent。这同时堵住 §14/§15「工件须有消费者」的输出位。
**可测判据（轴 B 判据 B1，拟名 loop-bench v0）**：构造 N 个标准任务（起步：现有 shift_left 红绿记录 5 条 + 今日写回事务 4 笔），每个任务全链重放并按四维评分：①证据完整性（每步有 SHA/provenance 锚）②红绿真实性（检查在未修复版真实失败，非导入错误——SAF48 因果专一性）③账本回放一致性（账本声明与现场重放逐位一致）④复现成功率（独立新会话/新进程重放）。聚合口径沿四维并列防单点（WHM+Robust 同款）。**红→绿见证形式**：对一条被篡改声明（临时副本）跑评分应 FAIL 证据完整性（红），原件 PASS（绿）。
**第一步钩子**：`tools/loop_bench.py` 原型（advisor-only，只读重放，不新增门禁、不碰冻结面）；任务集先收 9 个（5 红绿+4 写回），扩样须新 prereg。

## 轴 C：上下文外部化——KB 卡+工单作为上下文单元

**构件盘点**：KB 724 卡（addressable 唯一锚+11 键）、蒸馏台账、AGENTS.md 路标化（开局三命令替代通读 handoff）、organism-graph/ops_digest 消费总线（MISSING 如实）、orchestrator 四能力位（§16 工单一手核验）、LIVE_STATE_SNAPSHOT 机器化。
**缺口**：①会话深压缩后仍靠 handoff 流水账续命（2584 行教训的残余结构风险）；②子任务派发的 prompt 无强制 KB 引用段——派发出去的上下文不带 addressable 锚，回收结论也无法定位消费了哪些卡；③KB 消费收益无分档测量（SAF51 的冷启动/收敛两档归因在本仓无落地管道）。
**可测判据（轴 C 判据 C1）**：子任务派发模板强制附「KB 引用段」（每引用含 addressable+卡 id）；任务回收时统计卡消费率（引用卡中被实际使用的比例）进 ops_digest；KB 增益分档报告（冷启动档=新话题首任务 vs 收敛档=成熟话题迭代）随月度 KB 根治产出。**红→绿见证形式**：对无引用段的派发记录跑模板校验应 FAIL（红），带引用段 PASS（绿）。
**第一步钩子：子任务 prompt 模板 + 消费率统计器（纯 advisor，不动判定链）**；Machine Studying 的 74% 迁移发现（外部练习≠学会域内容）提示：消费率统计须区分「引用了」与「用上了」，前者是代理指标（Kanon 对照实验同教训，SAF49/50）。

## 超越的三档总判据（防止口号化）

| 档 | 判据 | 证据形式 |
|---|---|---|
| 内证档 | A1+B1+C1 三判据全绿（红→绿见证齐备） | 见证 JSON + 账本 |
| 对照档 | 同一任务集：裸 tools-in-a-loop（无证据链约束）vs 本仓全链，held-out 差分看**返工率与回放一致性**（不以速度/胜率为首要指标——Willison 语料证明烧 token 换效果是红海） | 差分报告 + prereg 先锁 |
| 外证档 | loop-bench 工件有仓外消费者（下载/引用/复跑） | §14/§15 消费总线，MISSING 如实 |

## 与 WORK_ITEMS 对齐（独立增量判断）

- 轴 A 增量归 P0「自组织生长/自运维」：现有 autonomous_ops 只管操作白名单，goal_origin 是新维度（对照 KB-AUDIT10/12 异步子 Agent 四机制，未见目标谱系条目）。
- 轴 B 增量归 P1「独立验证域/判据坍塌」：P1 三阶段已结项的是验证域与角色分离；loop-bench 是其**对外评测形态**，非重复。
- 轴 C 增量归 P0「记忆治理/上下文工程」：KB-AUDIT09（检索文本是 data 非 instruction）与 KB 引用段兼容；分档消费测量对照 KB-RSI01-07 无重复。
- 三轴均不新增 allowlist 域、不编译判定门禁、不碰冻结面；立项格式建议沿 E1/R3-2 先例（CHARTER + prereg 分析前锁 + 用户逐项授权）。

## SHA 留痕
本报告落盘后生成 .sha256 侧文件；候选卡 kb_writeback_candidates_surpass_roadmap.json（SAF55/56，草案即带一手 SHA）。
