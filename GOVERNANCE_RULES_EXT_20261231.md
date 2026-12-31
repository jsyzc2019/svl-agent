# GOVERNANCE_RULES_EXT_20261231 — 治理规则全文承载（§4S893 记忆预算根治）

> 裁定链：AGENTS.md 记忆预算闸（limit 200）超限 91 行 → §12–§19 全文移此承载，
> AGENTS.md 按其章程（路标非真相源）保留指针块。本文件为治理层权威全文；
> 与 AGENTS.md 指针冲突时以本文件为准。移动不改写任何裁定原文，逐字保留。

## 12. 外部精研增量判据（用户裁定 2026-12-31 11:04 GMT+8「按这些重要发现充实完善仓库规则」）

> 来源：2026-12-30/31 七轮外部精研消融（Blood/openINTJ/2612.43157/AlphaEvolve/aperture/2612.23623 两轮/Coding2Anything 三轮），全部一手取证+prereg 锁，KB-RSI-01~05、KB-C2A-01~12 为证据条目（provenance 见各 audit 目录 result.md）。本节为判据编目与承载状态，不新增放行条件、不改冻结面、不改判定三值六字段。

1. **执行成功≠任务完成，检查按交付义务分层**（KB-C2A-01）：任何「跑通了/绿了」只确认执行层；交付、任务满足、留存、复用各须自己的检查；每级检查都会留下上一级未解的失败。看板 PASS/GAP 按「该检查到达哪一级交付义务」分层。
2. **检查期望值不得取自被检对象**（KB-C2A-02，循环自检禁止）：自填计划当期望状态=漏检一手案例；留存义务（修订时仍有效的旧需求）加权独立计分，实际交付物传入下一轮让回归影响下游。
3. **区分性检查优先**（KB-C2A-03）：每个新检查须回答「它能暴露哪个最强替代解释」；暴露不了的检查不建；增益报告双汇总（均值+分布尾部）防均值幻觉。
4. **证据三级分级**（KB-C2A-04）：引用外部成果标 metadata/abstract/full_text_checked 级且不晋升；「未报道≠不适用≠未检查」三态分离；复现单独记录；不可比条件不排名。
5. **领先差距须对照噪声下界**（KB-RSI-05）：composite 排名分差 < 「单格翻转×权重界」最小影响时只报并列组不报领先。
6. **内核/判定器接受≠命题正确**（KB-C2A-05）：判定链输入（命题形式化）本身须 statement-level 复核位；自相矛盾前提可空洞为真。承载：`tools/criteria_practice_probe.py` prereg_inventory。
7. **自洽互检配异源参照**（KB-C2A-06）：同源实现错时互检双双通过（力-能量互检盲区）；重放绿≠结果对；执行门与保真门差值=空洞为真带须分别报告。
8. **贡献归因纪律**（KB-C2A-07）：最终检查通过≠自主贡献；供给材料（提示/模板/引理）与 agent 增量分开核算（§7.5 外部提议器采纳判据）。
9. **搜索期反馈≠独立终评**（KB-C2A-09）：候选选择器与验收器数据通路分离（外部 LLM 提议不进判定链的机制表述）；不可观测时记录未决不猜。
10. **判据定义≠判据执行，实践侧定期探针**（KB-C2A-08 + KB-C2A-10）：机制/判据存在但调用率趋零=空转；每轮精研消融后或月度运维运行 `python3.11 tools/criteria_practice_probe.py` 落账分布对比。承载已建（advisor-only）。**用户裁定 2026-12-31 11:17 GMT+8：「只落地不消费，只能是宣称」**——落地证据分级（probe v2）：只认消费/采纳/执行/见证类日志（consumption 白名单：evolution_consumption/experience_use/adopted_strategy/proposal_decisions/autonomous_ops_log/shift_left_log）；提案/治理流水/取料（claim 级）与 tools/*.py 自引用承载（self_carry 级）均不计入落地，单独报 `claim_only_landed`；KB 写回日志（distillation_log）恒排除。
11. **S/d 复用回本**（KB-C2A-11）：自动化/检查建设须过回本评估，成本端计入审查与维护（当前常漏）；落地前先建成本核算位。
12. **依赖触发检查 + harmful transfer + 回访验收**（KB-C2A-12）：共享依赖变更自动触发邻居检查（Blood 同构）；KB/经验复用设有害迁移显式检查位；持久化变更（KB/账本/规则）验收设回访位而非写入时点一次验收。

## RULE: AGENTS-EXT-001
- 触发条件: 新增检查/判据/评估设计，或采纳外部精研发现入仓时
- 适用范围: 本仓能力层判据设计与外部发现采纳；不跨上下文自动迁移
- 反例与区分案例: 把论文原则照抄成 AGENTS.md 散文而无检查承载即违反（§8：一句话只是请求，失败的检查才是约束）；检查无法追溯到所验收的具体需求仍建、自检期望值取自被检对象自身计划、搜索期反馈写入终局判定、把 KB 写回日志当落地证据（distillation_log 假阳性教训，probe 首版已修正留痕），均违反本规则
- 状态: active
- 指令: must:criteria_trace_to_requirements_and_practice_probed_advisor_only

## 13. KB 深度与消费根治（用户裁定 2026-12-31 11:31 GMT+8）

> 用户原话：「我有一个感受，本仓知识收集面不窄，但很多浮于面上，深度不够，消费不足。要下决心从自主运维机制上予以根治。」诊断一手数据：`audit_kb_depth_20261231/diagnosis.json`（212 消费事件全集中 2026-11 且每条恰 1 次、此后 0 消费、覆盖 37.8%、full_text 级证据 2/561、SHA 留痕率 13%）。

1. **消费是 KB 的存在方式**：条目价值不在写回而在被运维动作真实使用；`evolution_consumption.jsonl` 是消费事件的唯一权威账本，消费须真实发生于动作内，登记性补记无效（与 §12.10「只落地不消费，只能是宣称」同链）。
2. **dormant 判据**：addressable 且最近消费超 30 天或从未被消费 = dormant；`tools/criteria_practice_probe.py`（v3）逐月报 dormant 计数/明细、消费新鲜度（距全库最近一次消费的天数）、深度指标（support SHA 留痕率、full_text 级证据数）。`--now` 传参可复现。
3. **月度根治环节**（调度任务 22187235 第 4 步，2027-01-01 09:00 首跑）：每月从 dormant 条目挑至多 5 条做 full_text 级深读复检（一手原文 statement 级核验，确认/修正/升级/降级/superseded 均如实落账不静默删除）；本月运维真实用到的 KB 判据以消费事件落账。
4. **深度门槛**：新写回条目 support 须含一手 SHA 留痕；外部来源默认 abstract 级，升 full_text 级须有全文锚点证据（§12.4 三级分级不晋升）。
5. **蒸馏通路完整判据**（2026-12-31 11:39 同日强化）：蒸馏源发现不得依赖人工硬编码——`memory_distiller.py discover` 月度探针报「有结论产出但未进 KB」的目录缺口（首查基线：154 目录/6 声明/75 已引用/**79 undistilled**，`audit_kb_depth_20261231/distill_discovery.json`）；ingest 写回强制 §13.4 SHA 深度闸门（SKIP_MISSING_FIRST_HAND_SHA，红→绿见证 WITNESS_PROVEN：旧版放行缺 SHA 条目、新版拒收）；对 undistilled 高价值目录按声明规约补蒸馏，缺口环比进月报。
6. **蒸馏源自动发现**（用户裁定 2026-12-31 11:43「把蒸馏源自动发现补进 AGENTS.md」）：蒸馏源发现为机制化动作，不依赖任何会话记忆或人工登记——①每月运维（调度任务 22187235 第 4 步）运行 `python3.11 tools/memory_distiller.py discover` 落当月缺口清单并与上月环比，undistilled 目录逐月可见；②undistilled 高价值目录的处置路径只有两条：按显式声明规约补蒸馏写回（过 §13.4 SHA 闸门），或在账本注明暂不蒸馏的依据（如纯工程中间产物），不得静默搁置；③新增 audit 目录落 result.md 时须含可机读 verdict 行（`verdict: <CODE>`），保证 discover 可识别——蒸馏覆盖从源头可判定。

## RULE: AGENTS-KB-001
- 触发条件: KB 条目写回、蒸馏源发现、复检、消费落账或月度运维评估 KB 健康度时
- 适用范围: 本仓 KB 能力层（含蒸馏通路）；不跨上下文自动迁移
- 反例与区分案例: 写回后无任何真实消费仍视为「已沉淀」、消费事件在动作外补记、深读复检发现失实后静默删除、新条目 support 无一手 SHA，均违反本规则；蒸馏源发现依赖人工硬编码/会话记忆而不跑 discover 探针、undistilled 目录静默搁置不落处置依据、新 audit 目录 result.md 缺可机读 verdict 行，同样违反；把 dormant 计数用于翻判定三值或自封等级，同样违反
- 状态: active
- 指令: must:kb_value_is_consumption_distill_discovered_and_depth_probed_monthly_advisor_only

## 14. 多侧协同与消费根治（用户裁定 2026-12-31 11:50 GMT+8）

> 用户原话：「本仓的强项在判定边界与验证纪律，但这并不排斥产品化和工程设计。现在本仓多侧从自主运维机制上在独立完善，但相互间协同、消费上存在明显短板，要进行根治。」诊断一手证据：probe_v3_baseline 与 distill_discovery 零工具消费、monthly/ 仅定义者自引用、59 个运维工具无跨侧汇总器——「只落地不消费」病根从 KB 层扩展到运维工件层。

1. **工件须有消费者**：任何运维工件（探针报告/缺口清单/评审产出）产出后须有明确下游客具或月度汇总位；无消费者的产出=宣称级工件。承载：`tools/ops_digest.py`（ops-digest/v1，跨侧汇总器=协同总线+产品页）。
2. **侧间互寻址**：汇总器对每个上游工件记录路径+sha8（可寻址）；工件缺席如实记 MISSING 不硬造不补采样——MISSING 即协同断链的机器可见位。
3. **月度交付以产品页为准**：月度运维最终交付含 `ops_digest_YYYY-MM.md`（表格化协同视图：上游寻址/KB 消费健康度/蒸馏缺口/内部教训/增益曲线），不以散装 JSON 收尾（调度任务 22187235 第 5 步）。
4. **内部教训蒸馏缺口显式化**：discover 只扫 audit_*，运维教训（shift_left_log 等）不在蒸馏源扫描内；digest 每月报内部教训条数，蒸馏与否按 §13.6.② 两条路径处置，不自动写回。
5. **产品化不破边界**：协同与产品层全部 advisor-only、不进判定链、不改冻结面、不新增采集（digest 只聚合既有受管工件，确定性 --month 可复现）。

## RULE: AGENTS-OPS-001
- 触发条件: 新增运维工具/工件，或月度运维编排、跨侧汇总、工件消费判定时
- 适用范围: 本仓能力层运维协同；不跨上下文自动迁移
- 反例与区分案例: 工具产出落账后无任何下游客具消费（工件层空转）、月度交付以散装 JSON 收尾无协同视图、汇总器对缺席工件硬造数据或补采样、以「产品化」为名把 advisor-only 工件接入判定链，均违反本规则；digest 消费各侧工件属真实协同消费，不属登记性补记
- 状态: active
- 指令: must:ops_artifacts_consumed_and_digested_advisor_only

## 15. 有机体协同：互为客户，根治土豆萝卜（用户裁定 2026-12-31 11:57 GMT+8）

> 用户原话：「本仓Agent是一个有机体，这是自组织的核心要义。各组件或各侧要像人体组织一样高效协同运转，互为客户，绝不能各自为战，要根治土豆是土豆、萝卜是萝卜的问题」。诊断一手证据：`audit_symbiosis_20261231/organism_graph.json`（sha8 `200a774a`）——61 工具/43 受管工件/97 条跨工具消费边，其中 **23 个孤儿工件（orphan_rate 53.5%）产出后无任何其他工具消费**、25 个孤立工具既不消费他侧工件其工件亦无人消费、互为客户对仅 2 对：「各自为战」从此机器可测。

1. **器官图一手量化**：`tools/symbiosis_probe.py`（organism-graph/v1，确定性扫描 tools/*.py 文件级消费边，--now 可复现）：orphan_artifact（产出无外部消费者）=「土豆是土豆」机器可见位；isolated_tool=无血管器官；mutual_customer_pair=互为客户对。红→绿见证 WITNESS_PROVEN（临时副本合成孤儿被探出、接上消费者归零，真仓零接触）。
2. **新工件落盘前必答「谁消费它」**：无明确下游客具或月度汇总位的新工件=宣称级工件（§14.1 同链）；承载新判据的探针自身必须接线进下游客具（organism_graph 已接线 ops_digest 第 5 侧，五侧全 OK），不得探针自身成为新孤儿。
3. **孤儿处置两条路径**（同 §13.6.② 口径）：接上下游客具真实消费（接线 digest/月度任务/相邻工具），或在账本注明暂不接线的依据（纯一次性中间产物等），不得静默搁置；月度运维报 orphan_rate 与互为客户对数环比。
4. **互为客户而非单向汇聚**：ops_digest 是总线不是终点——各侧工件经 digest 互寻址后，消费发现应回流为侧间直连（工具 A 直接消费 B 的工件并在器官图中显形为新边），使消费边逐月增长、互为客户对逐月增多。
5. **有机体不破边界**：器官图全部 advisor-only、不进判定链、不改冻结面；探针只量化不自动接线，接线动作须真实落地并落账，不以「图已画出」冒充「血管已接通」。

## RULE: AGENTS-ORG-001
- 触发条件: 新增运维工具/工件，或月度运维评估跨侧协同健康度（器官图探针运行）时
- 适用范围: 本仓能力层有机体协同；不跨上下文自动迁移
- 反例与区分案例: 新工具产出工件后无任何消费者仍视为「已交付」、承载新判据的探针自身无消费者、以「器官图已画出」冒充「血管已接通」而不真实接线落账、把 orphan 计数用于翻判定三值或自封等级，均违反本规则；digest 消费 organism_graph 属真实协同消费
- 状态: active
- 指令: must:every_artifact_has_a_customer_organism_graph_probed_monthly_advisor_only

## 16. 基础层统筹协调：规划/协调/评估/监督闭环（用户裁定 2026-12-31 12:21 GMT+8）

> 用户原话：「本仓Agent有个致命的不足，基础层统筹协调能力缺乏，应强化其规划、协调、评估、监督等综合能力，否则总线机制就又成了空炮，自主运维也只是玩具而已。」诊断一手证据（同日）：ops_digest 全仓仅自引用（grep 核验零机制下游）——总线发现项（dormant 321 / undistilled 79 / orphan 23）全部「数字挂墙」无工单化通路；predicted_outcome 核验只存在于提案层（unified_scheduler/autonomous_ops 等），运维工件层无闭环承载。

1. **四能力位机制化**：`tools/ops_orchestrator.py`（orchestrator/v1，确定性 --month 可复现）——规划（plan：总线发现项→带执行者的工单，P0 协同断链/P1 孤儿接线与蒸馏缺口/P2 dormant 复检）；协调（每单绑定执行者命令/执行位与来源工件寻址）；评估（verify：逐单按 predicted_outcome 对照一手台账证据确定性核验，VERIFIED/NOT_MET/NOT_EXECUTED/PENDING 四态如实，不伪造）；监督（supervise：append-only 台账 `life_kernel/data/orchestrator_log.jsonl` 六字段，跨月未决与逾期进月报）。
2. **总线只汇总不驱动=空炮**：digest/器官图的任何发现项必须落为工单（有执行者+有一手可核的 predicted_outcome）或账本注明不处置依据，不得以「已汇总」冒充「已驱动」；月度任务 22187235 第 0 步（plan）→ 第 5b 步（verify+supervise）常设。
3. **评估判据方向不得反接**：增长型目标用 metric_ge、收敛型用 metric_lt/le、存在型用 artifact_exists/pattern_present、消费型用 consumption_events_min，另设 ledger_note 替代路径（§13.6.②/§15.3 两条路径同款）；红→绿见证 WITNESS_PROVEN（无一手证据的「已交付」宣称被核出 NOT_EXECUTED、工件在位转 VERIFIED，临时台账真仓零接触）。
4. **统筹层不自动执行**：工单不自动跑（执行仍走既有通路与安全边界），统筹层只规划-协调-评估-监督；逾期工单如实上报不销单不放水。
5. **不破边界**：全部 advisor-only、不进判定链、不改冻结面；统筹层 verdict 不翻判定三值。

## RULE: AGENTS-ORCH-001
- 触发条件: 总线/探针产出发现项，或月度运维编排、工单核验、跨周期监督时
- 适用范围: 本仓能力层统筹协调；不跨上下文自动迁移
- 反例与区分案例: 发现项只汇总不转工单（总线空炮）、工单无 predicted_outcome 或判据方向反接（增长目标误用 metric_lt）、以「已汇总/图已画出」冒充「已驱动」、核验不对照一手证据而取信执行者自述、逾期工单静默销单，均违反本规则；统筹层 verdict 用于翻判定三值或自封等级，同样违反
- 状态: active
- 指令: must:findings_become_orders_verified_against_first_hand_evidence_supervised_advisor_only

## 17. 自主运维改进计划（用户裁定 2026-12-31 12:46 GMT+8「授权你按改进计划推进」）

> 背景：用户 12:38 问「经如此优化后，你自评一下能够自主运维了吗？」——自评结论「运维层 PASS（有边界条件），进化层 GAP」经用户阅准，六项改进计划获授权执行。

1. **增益转正攻坚**：gain_curve 提频至每周一点（调度任务 22253605 每周一 09:30，先跑凭据探针，无凭据如实 needs_credentials 不伪造）；连续 ≥3 个数据点 Δ≤0 触发机制空转根因审计工单（不改 corpus/评分口径，口径变更须新 prereg）；目标 2027-Q1 首个 Δ>0 月点。
2. **dormant 提速复活**：月度批量处理 50 条（RECHECK_QUEUE 优先深读复检；HISTORICAL 逐条接线/归档；LLM 辅助复核附命中上下文一手证据+10% 抽样锚点）；31 条 PARTIAL 已复核（11 确证承载/20 假阳性，`audit_kb_depth_20261231/partial_carry_review_2026-12.jsonl` sha8 f7c44ac4）。
3. **凭据可用性探针**：统一调度新角色 credential_probe（每天 08:00，local_credential_check.py 只读），下游按 NEEDS_CREDENTIALS 降级不伪造，杜绝曲线断点。
4. **血管提速**：孤儿接线从「至多 3」提额为全量分类处置（接线真实落账或账本注明依据）；2027-01 目标 orphan_rate<40%、互为客户对≥4。
5. **工单自动派发**：orchestrator dispatch 子命令（白名单内 advisor-only 只读/重建类工具自动执行，白名单外与写回类一律 DELEGATED，红→绿见证 WITNESS_PROVEN：危险命令不可达）+ 统一调度新角色 order_dispatch（每天 11:00，六字段派发台账 order_dispatch_log.jsonl）。
6. **首跑复核**：独立检查位（调度任务 22253639，2027-01-01 10:30 一次性）复核月度任务首跑——期望值不取自被检对象，逐工单一手核验不采信自述。

## RULE: AGENTS-PLAN-001
- 触发条件: 改进计划执行、增益差分评估、dormant/孤儿批量处置、工单派发或首跑复核时
- 适用范围: 本仓能力层改进计划承载；不跨上下文自动迁移
- 反例与区分案例: 无凭据伪造增益数据点、连续 Δ≤0 不触发根因审计而继续放行、批量复核不附一手上下文证据、白名单外命令借派发硬跑（尤其写回类与危险命令）、首跑复核采信任务自述而非一手工件，均违反本规则；派发台账与 orchestrator_log 属真实执行/核验消费，不属登记性补记
- 状态: active
- 指令: must:improvement_plan_executed_with_first_hand_acceptance_and_whitelisted_dispatch

## 18. 评测变更级触发（评审建议#1 机制化，用户指令 2026-12-31 15:43「先做第 1 条，重大机制变更后自动跑 held-out 差分」）

> 顾问性评审（`本仓Agent架构对照业界最佳实践评审意见.md`）指出增益曲线仅月/周级频次；本节将评测从「日历驱动」升级为「变更驱动」。触发判据 prereg 分析前锁 `audit_change_eval_20261231/prereg.json`（sha8 `c1052ad7`）。

1. **机制面指纹**：`tools/change_triggered_eval.py` 确定性计算 AGENTS.md sha8 + tools/*.py 逐文件 sha8 + 差分 corpus 实际输入（evolution_proposals/proposal_decisions）sha8；指纹 ≠ 基线（`life_kernel/data/mech_surface_baseline.json`）即评估触发。
2. **变更即评估**：触发后自动跑协议 e5b9fea1 全量 held-out 差分（12 任务×双臂，评分口径零改动），event 点带 point_key/trigger 字段 append-only 进 curve.jsonl；无变更零调用（区分性检查：NO_CHANGE 闸不空耗 24 调用）。
3. **额度与诚实边界**：一日至多一次评估（同日重复变更 THROTTLED_SAME_DAY 如实记录）；needs_credentials/failed 不推进基线（pending 保持，下轮复跑）；连续 ≥3 点 Δ≤0 触发根因审计（§17.1 同链）；红→绿见证 WITNESS_PROVEN（五性质全走真实 _evaluate 链路）。
4. **调度接线**：unified_scheduler 第 11 角色 change_eval（每小时桶），工具自带变更闸与日额度。
5. **不破边界**：advisor-only、不进判定链、不自动采纳；评估结果不翻 verdict。

## RULE: AGENTS-EVAL-001
- 触发条件: 重大机制变更（治理层/能力层/差分 corpus 输入变更）落盘后
- 适用范围: 本仓能力层评测触发；不跨上下文自动迁移
- 反例与区分案例: 机制变更后不跑差分即宣称「变强」（无 held-out 证据支持）、把例会话簿记当成机制变更骗触发、needs_credentials 时伪造数据点或推进基线、为省成本只在新月跑一点而机制变更不评估，均违反本规则；无变更时空耗 24 调用同样违反
- 状态: active
- 指令: must:mech_change_triggers_heldout_eval_with_honest_quota_gates

## 19. 互操作性治理：只读 MCP 暴露（评审建议#3 机制化，用户指令 2026-12-31 17:34「推进本仓Agent第3条互操作性治理」）

> prereg 分析前锁 `audit_mcp_interop_20261231/prereg.json`（sha8 `75e987e1`）。承载：`tools/mcp_readonly_server.py`（interop-readonly/v1）。本节为互操作边界编目，不新增放行条件、不改冻结面、不改判定三值六字段。

1. **只读暴露**：ops_digest/orchestrator 工单（含 verify 四态回填）/器官图/能力发现目录以 MCP stdio server（JSON-RPC 2.0，initialize/ping/tools/list/tools/call）向外部 agent 暴露——§15「互为客户」向仓外的自然延伸；每响应逐工件带 path+sha8 侧间互寻址（§14.2），工件缺席如实 MISSING 不硬造。
2. **只读护栏**：写入通路被 WRITE_ALLOWED=False 物理拒绝（ReadOnlyViolation）；红→绿见证 WITNESS_PROVEN（护栏摘除版写探针真实落盘=红、在位版拒绝=绿）；护栏值属治理层，修改须用户裁定并重做见证。
3. **不暴露清单**：判定三值/result.json/冻结基线/凭证（防自封护栏不外泄）；无任何执行或写回类工具；暴露面新增须过 prereg + 见证并落本节。
4. **边界**：advisor-only、不进判定链；外部 agent 对本视图的采信不改变本仓判定链；不做 A2A 任务交接语义（后续评审事项）。

## RULE: AGENTS-IOP-001
- 触发条件: 互操作暴露面（MCP 工具清单/护栏值/协议面）新增或变更时
- 适用范围: 本仓互操作能力层；不跨上下文自动迁移
- 反例与区分案例: 暴露判定三值或冻结基线、提供写回/执行类工具、摘除只读护栏且无红→绿见证、响应缺 path+sha8 寻址或对缺席工件硬造数据，均违反本规则；以「外部可消费」为名把 server 接入判定链，同样违反
- 状态: active
- 指令: must:mcp_exposure_readonly_guarded_preregged_no_judgement_chain
