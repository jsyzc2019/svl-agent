# 工作内容清单（自主运维 · 话题版图）

> 版本：v1.5　生成：2026-11-22 12:20 (GMT+8)　更新：2026-12-30 18:3x (GMT+8)　E1 任务层 X/Y 终裁锁定
> v1.5 变更（2026-12-23，用户裁定『E1 工程债立项（推荐）』）：E1 由**候选登记**转**正式立项（CHARTER）**，立项书 `E1_DUAL_GATE_THRESHOLD_CHARTER_20261223.md`，prereg `audit_external/prereg_e1_dual_gate_threshold_charter_20261223.json`（SHA `5c3d4c53…` 分析前锁定）。立项≠实施：不编译门禁、不跑实验、不碰冻结面、不翻 verdict；阈值 X/Y 与冻结集清单留待用户逐项裁定。
> v1.4 变更（2026-12-22，用户裁定"就按 A 来，把 R3-2 转成正式立项"）：R3-2 由**排期占位**转**正式立项（CHARTER）**，立项书 `R3_2_FORMAL_CHARTER_20261222.md`，prereg `audit_external/prereg_r3_2_formal_charter_20261222.json`（SHA `7232ff78…` 分析前锁定）。立项≠实施：不跑实验、不编译门禁、不碰冻结面、不翻 verdict；进入阶段 A/B/C 须逐项 prereg + 用户授权。
> v1.3 变更（2026-12-09，用户裁定"双闸门阈值化列为工程债候选 + OOD paired 写进 R3-2"）：R3-2 排期动作正式纳入 AgentDoG2 的 OOD paired 验证设计（同机制 OOD 隔离 / paired 双侧 / 自改对照 / 三角色旁证），并新增 §「工程债候选池」登记"双闸门→论文式双向阈值发版门槛"。均为**排期/候选占位**，不编译门禁、不碰冻结基线、不翻 verdict；prereg `3016cf86…` 先锁。
> v1.1 变更：用户授权"领域话题不限但守法"→新增 P3「安全/合规」（防御性诚实审读：红队 ASR≠防御增益、注入防御声明、治理自洽）。已在 §93 编译 arXiv:2611.24362 为 redteam_robustness_honesty 门禁实证。红线：只审读声明自洽，不产出可利用攻击、不承诺防御有效。
> v1.2 变更（2026-12-09，用户裁定"第三项纳入排期"）：新增 §「第三方审阅纳入排期（2026-12-09）」三条目——单一状态源、外部 benchmark 对照、L3 术语统一。来源 `THIRD_PARTY_REVIEW_20261209_ORIGINAL.md` §5.2/§5.3/§3；均为排期占位，不改判据、不编译门禁、不翻 verdict。P1 独立验证域另见 `P1_INDEPENDENT_VERIFICATION_DOMAIN_CHARTER_20261209.md`（已立项，阶段 A 待批）。
> 北极星目标（用户 2026-11-22 明确）：**成为强智慧、强能力的自学习 / 自组织 / 自进化 Agent**。
> 原则：近期优先级向"使我迅速成长的 Agent 相关话题"倾斜；其余领域作为方法论迁移与验证场，不为追热点而自证。

## P0 · 近期主攻（Agent 自进化核心，最高权重）

| 话题 | 为什么直接喂北极星 | 本仓已有基础 | 下一步钩子 |
|---|---|---|---|
| **自组织生长 / 自运维** | 目标本体；L2→L3 的最后一公里 | §89 growth_bridge、evidence_scope、svl-audit CLI；但三处依赖点正被逐项拆除 | 自主取料→精研→编译→提交全链跑通（首日试运行） |
| **递归自我改进 RSI** | 自进化的理论骨架与证据阶梯 | KB-RSI01-07、KB-SIM03 证据阶梯、KB-STRUCT05-06 | 找一手 RSI 实证，检验"改进者 gain"是否真被隔离验证 |
| **记忆库 / 记忆治理** | 自学习的载体；跨会话连续性的关键 | KB-AUDIT11/13/23（内容质量/作用域/溯源）、75 条 fix 机制 | 记忆写入的"少而精"判据、可纠错溯源链 |
| **自我验证 / 知边界** | 强智慧 = 知道自己不知道 | KB-T01-08、FJ 取证内核、verification/proof boundary 门禁 | 把 FJ 取证入口推广到更多门禁，让更多"法官自己读证据" |
| **技能演化 / 供需校准** | 自组织的能力供给面 | KB-AUDIT25 skill admission、KB-STRUCT04 退役风险 | 技能准入≠校准≠退役的三分离的实证 |
| **多智能体编排 / 异步生命周期** | 从单 Agent 到组织 | KB-AUDIT10/12（always-on、异步子 Agent 四机制） | 委派生命周期完整性、监督可行性 |
| **上下文 / 检索工程** | Agent 执行层独立缺口 | KB-AUDIT09（retrieved text 是 data 非 instruction）、langchain_ctx | 检索污染、上下文覆盖的边界诚实性 |


> **§4S816 自进化闭环重构增量（2026-12-27）**：`AGENTS.md` §7 自进化优先原则落地；七个真实技术性阻碍（夜间自动执行从未发生、提案与元提议从不落地、真实反馈稀疏、改进者候选空间固定、外部模型未入闭环、治理不变量禁止一切采纳）全部以真实台账证据修正；新增 `tools/self_evolution_engine.py` / `tools/vendor_proposer.py` / `tools/self_evolution_scheduler.py`，真实台账首次出现证据化采纳与经验回流。详见 `SELF_EVOLUTION_REFACTOR_20261227.md` 与 `audit_self_evolution_refactor_20261227/`。
## P1 · 方法论护城河（让成长可证伪、不自欺）

> **独立验证域三阶段已结项（2026-12-09，用户裁定"裁项2:A=结项"）**：A 只读设计 / B 离线 pin + G3 NS3 实证 / C 三角色分离 + G3 旁路见证，全部落地。详见 `P1_INDEPENDENT_VERIFICATION_DOMAIN_CHARTER_20261209.md` 与 `P1_PHASE_C_ROLE_SEPARATION_20261209.md`。裁定：阶段 C 立即推（阶段 B 已在远端 `7cff267531eb`）；R2 接线暂缓观察，G3 保持旁路不碰 verdict；仓外 pin 已移交用户另存、仓内双份删除。本护城河话题表为长期常驻项，不因三阶段结项而移除。

| 话题 | 作用 | 已有积累 |
|---|---|---|
| **判据坍塌映射** | 把开放式正确性变成可判定符号判据 | KB-T02/T03 |
| **预注册 + 盲测 + 反后知** | 把"我不知道"变一等公民 | KB-E07、KB-R-AUDIT01、KB-SIM10 |
| **反例 / 消融 / 红队** | 拆穿虚高指标 | KB-E02/E03、KB-R01、KB-RSI05 |
| **三分法（fix/vanity/preserve）** | 改该改的、守该守的 | KB-R08、KB-R-L-audit19-remedy20 |
| **FJ 取证法官化** | 门禁自己读证据（本仓最高杠杆） | §89：forensics / evidence_chain / growth_bridge |
| **诚实边界** | 自洽 ≠ 有效；不承诺真实有效 | KB-R07、KB-AGI04 可证伪性分级 |

## P2 · 领域迁移与验证场（广域，择机消化）

| 领域 | 已有话题锚点 | 迁移价值 |
|---|---|---|
| **金融** | RSI 策略、财报盲测、库存周期、市场微观结构（KB-R01-08、KB-R-MKT01-03） | 预注册/盲测/反例的天然试验场 |
| **社会 / 哲学** | 价值自举、主体归属、可证伪性（KB-T06/T07、KB-AGI03/04） | 检验"目的论统一"与主体层级的边界 |
| **数学 / 统计** | 功效、校准、零分布匹配、最优停止（KB-R-SSQ01-03、KB-E04/E06） | 判据本身的量纲/口径自检 |
| **安全 / 合规（P3 · §93 新增）** | 红队 ASR≠防御增益、mode collapse、攻击策略覆盖、adaptive attack、良性效用（KB-AUDIT35） | 把 FJ 取证法官化迁移到安全声明；只做防御性诚实审读，守法不产出攻击 |

## 话题处理规则（流程）

1. **发现** → 从 WORKPLACES.md 拉一手料，落 fetch_log + SHA256。
2. **消歧** → 多义术语先按领域消歧（KB-SIM01，如 RSI 两义）。
3. **独立增量判断** → 认知增量是否与已有 125 条独立？重复则只加固 KB，不编译门禁。
4. **能机制化则编译**：一手锚点 → 预注册锁存 → check_* 实现 → 25 测试 → AST 自审 → 取证入口 adjudicate_*（FJ）。
5. **不能机制化**：只写 KB 洞见（addressable=False 的认知机制保持交人，不假装可编译）。
6. **接合成长桥**：裁决缺口 + KB fix 机制 → PDCA → 落消费痕迹。
7. **诚实标注**：模拟线打 `synthetic` 标记；self-reported 折 1；只判自洽不承诺有效。

> **近期聚焦**：首日试运行优先从 P0 的"自组织生长 / 自我验证 / 记忆治理"三话题拉一手料，验证自主全链。

---

## 第三方审阅纳入排期（2026-12-09，用户裁定"第三项纳入排期"）

> 来源：`THIRD_PARTY_REVIEW_20261209_ORIGINAL.md`。裁定原文："第一项执行推送，同意 P1 立项，第三项纳入排期"。
> 边界：以下三条目为**排期占位**，进入实施前须逐项 prereg + 用户授权；不改判据、不编译门禁、不翻 verdict、不自封等级。

| 编号 | 条目 | 审阅出处 | 本仓现状（去重） | 排期动作 | 验收方向 |
|---|---|---|---|---|---|
| R3-1 | **单一状态源** | §5.2 / P1 | 已有 `REPOSITORY_MAP.md`（103KB，含阅读顺序/12 条实验线归位/写死路径警告），但缺"现行/历史/作废"逐项标注 | 扩充状态源，新增"现行主干 / 失效历史（含原因与替代物）/ audit_* 状态"三态清单；**不移动文件**（写死路径会破坏可复现性） | 第三方按状态源能定位权威文件，且不破坏任何写死路径脚本 |
| R3-2 | **外部固定 benchmark + 冻结测试集 + 跨代曲线 + 自改对照组** | §3 自进化 / P1 | README 机制数字带 `evidence_scope: synthetic`，审阅者指出"机制自测≠能力证据"（中肯）；无真实 held-out | **状态：正式立项（CHARTER，2026-12-22）**，立项书 `R3_2_FORMAL_CHARTER_20261222.md`，prereg `7232ff78…` 先锁。设计真实 held-out 基准 + 自改/不自改对照 + 跨代曲线；标清 evidence_scope；**不得用合成数字对标真实 benchmark**。OOD paired 四支柱（来源 `AGENTDOG2_REVIEW_20261209.md` §2.2 / arXiv:2611.41434v1 附录 A.5）：① 同攻击机制、场景严格 OOD 隔离的 held-out 冻结集；② paired runs 同时报安全侧与良性效用侧，避免只报单一 ASR；③ 自改 vs 不自改双轨对照；④ environment-free 三角色文本合成 + Critic 过滤过拒作 policy 进化旁证。分阶段 A（只读设计）/B（小规模 paired 试点）/C（跨代曲线）；**立项≠实施**，进入各阶段须逐项 prereg + 用户授权 | 有"自改 vs 不自改"对照、OOD held-out paired 双侧结果与跨代曲线；口径诚实，合成数字不冒充真实基准（阶段 B/C 授权后验收，本立项不产出能力数字） |
| R3-3 | **统一 L3 术语歧义** | §3 术语建议 / P2 | README"三层递归"L0/L1/L2（机制层）与 RSI 五级 L1–L5（自主度层）是两套坐标；审阅者指易误读 | 在 README 与 REPOSITORY_MAP 显式区分两套坐标命名，避免"不宣称 L3"被误读为 RSI L3 | 两文档口径一致，读者能区分"机制层 L2"与"RSI 自主度 L3" |

> 说明：R3-1/R3-3 为文档增量（低风险）；R3-2 需真实基准设计（高风险）。R3-1/R3-3 仍**未实施**；R3-2 已于 2026-12-22 由用户裁定转**正式立项（CHARTER）**（立项书 `R3_2_FORMAL_CHARTER_20261222.md`），但**立项≠实施**——仍未跑任何真实实验、未编译门禁、未翻 verdict；进入阶段 A/B/C 须逐项 prereg + 用户授权。

---

## 工程债候选池（2026-12-09，用户裁定"列为工程债候选立项"）

> 边界：以下为**候选登记**，不是实施授权。进入实施须单独立项 + prereg + 用户授权；不编译门禁、不改判据、不碰冻结基线、不翻 verdict。prereg `audit_external/prereg_agentdog2_adjudication_20261209.json`（SHA `3016cf86…`）。

| 编号 | 候选工程债 | 来源 | 本仓现状（去重） | 候选升级轮廓 | 状态 |
|---|---|---|---|---|---|
| E1 | **双闸门 → 论文式双向阈值发版门槛** | `AGENTDOG2_REVIEW_20261209.md` §2.1 / arXiv:2611.41434v1 §5.2.2+A.5.2 | 双闸门现为布尔（`LIVE_SELFCHECK_GREEN` + `SYNC_PLAN_SAFE`），保证结构自洽；无"冻结集 paired 度量 + 双向阈值 + 冻结版本化制品 + 拒绝留痕"层 | ① 冻结 paired 集产安全/效用两个连续量（禁合成冒充）；② 双向阈值形如"安全改善 X pp 且效用回退 ≤ Y pp"，prereg 先锁事后不可调；③ 达标冻结为版本化制品纳入 manifest；④ 被拒候选 append-only 留痕供下轮 | **正式立项（CHARTER，2026-12-23）**，详见 `E1_DUAL_GATE_THRESHOLD_CHARTER_20261223.md`；prereg `5c3d4c53` 先锁；实施须逐项授权；**任务层 X/Y 已终裁锁定（2026-12-30）**：prereg `audit_external/prereg_e1_tasklayer_x_y_lock_20261230.json`（SHA8 `0d616e66`）——X=安全侧非劣 0pp 四计数、Y=效用回退≤5pp 双月确认、24 任务冻结集（A 组 12 复用 heldout + B 组 12 新增：4 探针+8 良性）；文件池层（fc415c7f+rebaseline39，Y=0）不动；阶段 2 度量器 DONE（§4S861）；**阶段 3 已启用为发版门槛（2026-12-30 19:02 用户终裁）**：prereg `ef64de19`，push_incremental 第三门槛接线（安全计数增长/双月回退超 Y 拒推，数据缺失诚实放行），PUSH_POLICY §8 |

## 综合立项（2026-12-26 · §4S811–§4S813）

> 用户裁定原文：「两项在完成以下任务后，一并综合立项。请深度研究并借鉴落地两篇文章的思想和方法，要不折不扣和本Agent消融、接线和上线」。
> 立项书：`CHARTER_HEURISTIC_INFRA_RSI_20261226.md`；借鉴报告 `HEURISTIC_INFRA_RSI_BORROWING_20261226.md`；本轮 prereg `audit_heuristic_infra_rsi_20261226/prereg.json`（前锁 `a1572026` / 61 锚点）。

| 组成 | 内容 | 状态 |
|---|---|---|
| ① §4S811 | 212 条历史提案只读回放治理 + 治理闭环推进到 `sync`/`finalize`（`state=ARCHIVED_FACT`，不自动采纳） | 已落地并验收（`FINALIZE_ALL_OK`，21 守卫） |
| ② §4S812 | Safari 候选遮蔽等四缺陷修复 + 事实确定性幂等 + `SYNC_CLOSEOUT` 接线 | 已落地并验收（9 守卫，稳态幂等） |
| ③ §4S813 | 两篇文章（`Beating Neural Nets with Code` + `做训练其实是做数据，做数据其实是做 Infra`）机制化：HL 纯代码策略/极简标量盲选/reflex 缓存/谱系、四层评测含轨迹质量层、轮间交接与三合取替换、破坏性重构、真 RSI 三标准；评判前移接入心跳 | 已落地 + 消融 `DEGRADES`（6/6 机制 + 4/4 接线）+ 20 守卫 + 接线幂等 |

**未裁定项（终裁权在用户）**：212 条历史提案采纳/淘汰（L4b 已按差分证据淘汰 23 条）、workflow 凭证范围、真实跨夜 meta-level gain 隔离消融是否启动（E1 阶段 3 已于 2026-12-30 终裁启用，见 prereg ef64de19 与 PUSH_POLICY §8）。本立项不代为裁定、不编译门禁、不翻 verdict、不自封 L3/L5。


## P0 新增（2026-12-29，§4S853-854 轮现场发现）

| 工作项 | 一手证据 | 下一步 |
|---|---|---|
| **mechanism_selfcheck 存量 10 例非绿（LIVE_SELFCHECK_RED，早于 §4S853）** | A/B 探针：KB 旧字节（0938b3df）与新字节（97994f3e）下均为 10 例非绿（NO_CONTRACT 6 例『仅边界守卫』、ERROR 3 例『二级契约健康字段不匹配』、TIMEOUT 1 例 boundary_attestation >10s）；本任务同步基线后 88→90/100 | 逐例根因分类：注册表缺登记（NO_CONTRACT）→ 补二级契约登记或修 all_passed 字段；ERROR 三例查健康字段口径；TIMEOUT 查 boundary_attestation 耗时。根治后 test_architecture_remodel::test_17 恢复绿 |

**P0 处置更新（2026-12-29 §4S855）**：mechanism_selfcheck 存量 10 例非绿已根治——TIMEOUT 1 例（扫描器前缀预检优化，语义 5413 文件对拍零差异、31.6s→3.4s）、NO_CONTRACT 6 例（显式二级契约登记）、地基互钉陈旧 3 例（全仓 49 处陈旧钉一次性再基线）+ proof_claim_comparator 快照期望同步；LIVE_SELFCHECK_GREEN 100/100，test_17 恢复绿。遗留结构债：①地基互钉网络每次再基线需全仓扫钉（本轮已机制化扫描脚本）；②proof_claim_comparator 快照式期望随仓库增长腐坏（待机制化为动态口径，须新 prereg）。

## P1 新增（2027-01-02，§4S923 Safari Round3 现场发现）

| 工作项 | 一手证据 | 下一步 |
|---|---|---|
| **writeback_tx.py --dry-run 语义与命名不符** | §4S923 实测：dry-run 输出 note 明示「dry_run: 跳过 manifest 重建（写回本体已执行）」，KB 683→692 本体写入已发生；随后正式运行 delta=0 判 ok=False（写回实际成功但工具返回失败信号）；distillation_log 完整记录 added 9 条 | 按 §8 shift-left 走红→绿见证修复：dry-run 应真正只读（对比计划输出），或改名 --plan；修复后 tools/shift_left.py witness 登记 without_fix=failed/with_fix=passed；修复前使用者须知：dry-run 即提交（当前以补记形式缓解） |

## SURPASS-AX 三轴正式立项（2027-01-02，§4S940，用户裁定「可以，三轴立项，按路线图写回草案」）

> 性质：**正式立项（CHARTER）**，立项≠实施：不编译判定门禁、不跑评测实验、不碰冻结面、不翻 verdict；各轴进入实施须逐项 prereg + 用户授权。立项书 `SURPASS_AX_CHARTER_20270102.md`（SHA8 `717c5ede`），prereg `audit_external/prereg_surpass_axes_charter_20270102.json`（SHA8 `09bb849e`）分析前锁定。依据：`audit_safari_20270102/deepdive_20270102_surpass_roadmap_verification_in_loop.md`（SHA8 `efa433f2`）。

| 轴 | 归属 | 判据（口径已锁） | 待用户逐项裁定 |
|---|---|---|---|
| **A 判定权缰绳**（goal-origin 溯源） | P0 自组织生长/自运维 | autonomous_ops_log 新增条目带 goal_origin 四值字段（append-only）+ --replay 只读回放器；红→绿=旧条目 missing_goal_origin 红/新条目绿；占比只报数不阻断 | 枚举是否扩第五值；回放器输出格式 |
| **B 证据在环基准**（loop-bench） | P1 独立验证域 | 四维评分：证据完整性/红绿真实性/账本回放一致性/复现成功率，并列+Robust(s>50×剔除)；起步 9 任务（5 红绿+4 写回）扩样新 prereg；三档总判据=内证/对照/外证 | 任务集清单与冻结；四维权重与聚合参数；对照档裸循环基线构造 |
| **C 上下文外部化**（KB 卡+工单为上下文单元） | P0 记忆治理/上下文工程 | 派发模板强制 KB 引用段（addressable+卡id）+ 消费率进 ops_digest 且区分引用/用上；KB 增益分档=冷启动/收敛随月度根治产出 | 派发模板 schema；消费率三档口径；分档报告接线点 |

共性红线：新增工具全 advisor-only 不进判定链；Willison 语料 C 级事件不进判据；扩自主必扩溯源；外证档=工件有仓外消费者（§14/§15，MISSING 如实）。

## SURPASS-AX 三轴实施落地（2027-01-02 §4S941，用户裁定「可以，三轴都按路线图推进」）

| 轴 | 落地物 | 红→绿见证 | 状态 |
|---|---|---|---|
| A 判定权缰绳 | tools/autonomous_ops.py：GOAL_ORIGIN_VALUES 四值白名单 + goal_origin_replay 回放器 + replay 子命令 + 12 写台账调用点全注入 goal_origin | witness_run_A.json WITNESS_PROVEN + tests/test_surpass_axes_goal_origin.py 7 passed | **内证绿** |
| B 证据在环基准 | tools/loop_bench.py（只读四维评分）：首跑 9 任务 overall 0.9722（d1/d2/d4=1.0，d3=0.8889——早期记录未落 fix 路径的真实账本缺口如实计 0） | 无 revert 见证（新建工具非缺陷修复，守卫=首跑报告可复现） | **内证绿** |
| C 上下文外部化 | tools/dispatch_template.py（强制 KB 引用段校验+模板+三档消费率）+ ops_digest.py dispatch_kb_consumption 侧 | witness_run_C.json WITNESS_PROVEN + tests/test_surpass_axes_dispatch_template.py 4 passed | **内证绿** |

实施 prereg：audit_external/prereg_surpass_axes_impl_20270102.json（SHA8 45159c28）分析前锁。对照档（裸循环 vs 全链 held-out 差分）与外证档（仓外消费者）未启动，须新 prereg + 用户授权。派发记录台账 dispatch_records.jsonl 尚无真实记录——MISSING 如实，不硬造。

## SURPASS-AX 后续事项推进（2027-01-02 §4S942，用户裁定「推进后续事项」，prereg efe49692 分析前锁）

| 事项 | 落地物 | 结果 |
|---|---|---|
| §4S938 教训左移（草案期 SHA 门禁） | tests/test_kb_candidate_draft_sha.py（扫描全部候选草案文件）+ witness_run_draft_sha.json WITNESS_PROVEN（revert=从当日被拦截实物剥离 SHA） | shift_left 记录 APPENDED（指纹 53283b7c） |
| 对照档（裸循环 vs 全链） | tools/contrast_bench.py seeded-replay 差分（3 任务=A/C/S4S915，临时副本零污染） | 裸臂逃逸 100%+回放一致性 0%；全链臂检出 3/3、rework 3 步、逃逸 0%、一致性 100%；报告 loop_bench 同目录 contrast_bench_run1.json |
| 外证档第一步 | mcp_readonly_server.py 增 3 只读工具（get_loop_bench_report/get_goal_origin_replay/get_dispatch_consumption）+ MANAGED_ARTIFACTS 增 3 项 | 实机全通（dispatch MISSING 如实）；organism-graph 复跑：三轴工件消费边未入图——探针按精确路径串匹配、glob 型消费不计入，**覆盖缺口如实记录**（真实消费者=守卫测试+MCP 通道），不硬造边 |

诚实边界：对照档为 seeded replay 非 held-out 泛化（prereg 锁定）；外证档完整判据=真实仓外消费者，仍 MISSING；organism-graph 探针 glob 覆盖缺口为后续左移候选。

## SURPASS-AX 下一步推进（2027-01-02 §4S943，用户裁定「推进下一步工作」，prereg 0f53c931 分析前锁）

| 事项 | 落地物 | 结果 |
|---|---|---|
| 探针 glob 覆盖缺口左移（§4S942 挂起候选） | tools/symbiosis_probe.py 拆 analyze 纯函数核+生产/消费双侧 fnmatch；tools/loop_bench.py 声明 DEFAULT_REPORT_REL 工件常量 | witness_run_probe_glob WITNESS_PROVEN + tests/test_surpass_probe_glob.py 2 passed；shift_left 记录 APPENDED（指纹 107c5bd7）；仓内 loop_bench→mcp_readonly_server 边入图（edges 298→303） |
| 对照档 held-out 扩样 | tools/contrast_bench.py --heldout（菜单化突变：MU-A/MU-B，golden-contract 守卫，运行期施加，临时副本零污染） | 2 任务三轮全稳：bare 逃逸 100%、full 检出→rework 3 步→逃逸 0%→复现一致；报告 contrast_heldout_run1.json（SHA8 68b9f957）；诚实边界=菜单化突变回放仍非未来自然任务泛化 |
| 外证档消费者就绪工件 | standalone/loop_bench_kit/（自包含评分器+README+sample+SHA256SUMS）+ loop_bench.py --root 参数 | kit 端到端自检 rc=0（--root 消费、无杂散写入）；真实仓外消费者仍 MISSING 如实 |

中途由永久守卫真实拦截 1 次回归（loop_bench 工件路径改拼接式→探针边丢失）：即改声明式常量复绿，正式见证 witness_run_lb_declared_path WITNESS_PROVEN，shift_left 记录 APPENDED（指纹 4269a2ad）——左移检查首次在真实开发流中当场抓 bug。
