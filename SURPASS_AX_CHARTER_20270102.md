# SURPASS-AX 三轴正式立项：超越「tools-in-a-loop」路线图（2027-01-02）

> 性质：**正式立项（CHARTER）**，仅治理层设计锁定与待授权清单；**不编译判定门禁、不改判据、不跑评测实验、不碰冻结面、不翻 verdict、不自封等级、不推送**。承用户 2027-01-02 19:36 裁定「可以，三轴立项，按路线图写回草案」，终裁权仍在用户；各轴进入实施阶段须**逐项 prereg + 用户授权**。
> 依据（现场核验）：`audit_safari_20270102/deepdive_20270102_surpass_roadmap_verification_in_loop.md`（SHA8 `efa433f2`，路线图本体）、`audit_safari_20270102/deepdive_20270102_willison_2026_tools_in_loop.md`（SHA8 `884f49e6`）、`audit_safari_20270102/deepdive_20270102_kanon_rsi_kernels_ablation.md`（SHA8 `abf089d1`）、KB-EXT-SAF51~56（今日写回）、`WORK_ITEMS.md` v1.5（现场读取）、立项先例 `E1_DUAL_GATE_THRESHOLD_CHARTER_20261223.md` 与 `R3_2_FORMAL_CHARTER_20261222.md`。
> prereg 分析前锁定：`audit_external/prereg_surpass_axes_charter_20270102.json` + 旁车 `.sha256`（SHA8 见落账）。

---

## 0. 一句话结论

§4S937 判定「verification-in-the-loop 优于 tools-in-a-loop」后，本立项把超越命题从判断推进到**三轴三判据三档总判据**的治理锁定：每轴登记构件盘点、缺口、可测判据与红→绿见证形式；本轮只锁口径与待授权清单，**不实现任何钩子代码**（loop_bench.py / goal_origin / 派发模板均留待实施 prereg）。

## 1. 轴 A · 判定权缰绳（goal-origin 溯源）

- **目标**：自主动作目标谱系可回放——「扩自主必扩溯源」机制化。
- **现状→差距**：`autonomous_ops.py` 三子命令 + `autonomous_ops_log.jsonl` 六字段记操作与授权，但目标来源（user_ruling / kb_derived / external_trigger / derived_by_agent）不可区分、不可回放。
- **本轮口径锁定**：判据 A1=账本**新增条目**带 `goal_origin` 四值字段（append-only，不回改既有行，不碰判定六字段——后者是判定链字段，前者是操作台账字段，二者不同层）；`--replay` 只读回放器输出目标来源链并校验白名单一致性；kb_derived / derived_by_agent 占比**只报数不阻断**（不自封）。
- **红→绿见证形式（实施期产出）**：回放器对现有无字段条目报 `missing_goal_origin`（红），对新增字段条目通过（绿）；见证 JSON 按 §8 shift_left 纪律落 `life_kernel/data/shift_left_log.jsonl`。
- **待用户逐项裁定**：实施 prereg 锁定字段 schema 与回放器输出格式；四值枚举是否有第五值（如 external_kb_trigger）。

## 2. 轴 B · 证据在环基准（loop-bench）

- **目标**：把本仓循环（提案→prereg→执行→红绿见证→账本）做成可复现、可对外评测的基准工件。
- **现状→差距**：行业多轮循环基准缺位（Willison 鹈鹕基准饱和自曝，SAF56）；本仓自检均为特设，无基准形态。
- **本轮口径锁定**：判据 B1=四维评分——①证据完整性（每步 SHA/provenance 锚）②红绿真实性（未修复版真实失败非导入错误）③账本回放一致性（账本声明与现场重放逐位一致）④复现成功率（独立新进程重放）；聚合四维并列 + Robust 剔除（KanonBench PROTOCOL §5 同款防病态离群，s>50× 剔除口径照搬其一手文档）；起步任务集 = 现有 shift_left 红绿记录 + 今日写回事务（扩样须新 prereg）；`tools/loop_bench.py` 仅只读重放，advisor-only，不新增判定门禁。
- **三档总判据**：内证档（A1+B1+C1 全绿带见证）→ 对照档（裸循环 vs 全链 held-out 差分，看返工率与回放一致性，不以速度/胜率为首要指标）→ 外证档（工件有仓外消费者，§14/§15 消费总线 MISSING 如实）。
- **待用户逐项裁定**：任务集清单与冻结；四维权重与聚合口径参数；对照档裸循环基线的具体构造（须新 prereg 分析前锁）。

## 3. 轴 C · 上下文外部化（KB 卡+工单为上下文单元）

- **目标**：子任务派发的上下文带 addressable 锚，KB 消费可测、可分档归因。
- **现状→差距**：派发 prompt 无强制 KB 引用段；卡消费率不可测；KB 增益无冷启动/收敛分档（SAF51）。
- **本轮口径锁定**：判据 C1=派发模板强制「KB 引用段」（每引用含 addressable+卡 id）+ 消费率进 ops_digest（MISSING 如实）；消费率须区分「引用了」与「用上了」（Machine Studying 74% 迁移教训：引用是代理指标，SAF49/50 互证）；KB 增益分档（冷启动档=新话题首任务 / 收敛档=成熟话题迭代）随月度 KB 根治产出。
- **红→绿见证形式（实施期产出）**：对无引用段派发记录跑模板校验 FAIL（红）、带引用段 PASS（绿）。
- **待用户逐项裁定**：派发模板 schema；消费率统计口径（引用/采纳/复引三档）；分档报告进入月度根治的接线点。

## 4. 共同红线（三轴同守）

不碰冻结面五件字节锁；不翻三值、不自封 L3/L5；新增工具全部 advisor-only 不进判定链；外部断言带一手 SHA 引用（Willison 语料 C 级事件不进任何判据）；凭证仅内存不出域；推送走双闸门禁 force；立项≠实施，阶段进入须逐项 prereg+用户授权。

## 5. 本轮交付清单

1. 本 CHARTER（含三轴口径锁定与待授权清单）；
2. `audit_external/prereg_surpass_axes_charter_20270102.json` 分析前锁定 + `.sha256` 旁车；
3. `WORK_ITEMS.md` 末尾追加「SURPASS-AX 三轴正式立项」节（不回改历史行）；
4. SESSION_HANDOFF §4S940 + LIVE_STATE_SNAPSHOT + RELEASE_MANIFEST 重建。
