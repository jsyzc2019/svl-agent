# AGENTS.md — 本仓新会话/每次任务的唯一入口（v1.0，2026-12-10）

> **为什么有这个文件**：`SESSION_HANDOFF.md` 已 2584 行 / 844 个超长行，其"权威现状"行停在旧数字，靠它接续会读到过期自相矛盾的流水账（这正是"记忆变弱、流程变慢"的根因，第三方审阅 R3-1 早已指出）。
> **本文件是路标，不是真相源。真相一律现场核验，命令见下；本文件任何数字若与现场不符，以现场为准并回报漂移，不要改流水账。**

## 0. 开局三命令（<10 秒，替代读完整 handoff）

```bash
cd /workspace
python3.11 tools/status.py            # 一屏权威态：版本/判定三值/KB/Safari/冻结SHA/manifest/quick自检
python3.11 tools/status.py --quick    # 秒级核心守卫：冻结面字节 + 判定三值 + manifest + 权威态一致性
python3.11 tools/status.py --deep     # 出全量 pytest 命令（耗时，仅发版/交付前跑）
```

- **日常任务**：只跑 `--quick`。**发版/推送前**：再跑 `--deep` 给出的全量命令。
- 权威数字以 `tools/status.py` 现场抽取为准，不读 handoff 第 43 行散文。

## 1. 不可破红线（继承 SESSION_HANDOFF §3 + OPERATING_AUTHORITY.md，逐字有效）

1. **内核层不联网**：`life_kernel/kernel.py` 判定/决策/日历/摄食函数不联网、不 spawn；SEEK 是需求声明非内核自摄食。
2. **冻结基线**（字节锁，改前必停）：kernel `b030e858…`、宪法 `fe56291b…`、权威态 `5f7a2584…`、result `0f3ccb13…`、账本前 2400 行 `b7a34ffd…`。
3. **判定边界**：三值 `GAP_INCONCLUSIVE / l3=false / absolute=false`；六字段恒定 `verdict_unchanged=True, consumed=False, is_gate_verdict=False, ambient_still_zero=True, enters_verdict=False, never_self_declare_L5=True`；不自封 L3/L5，终局裁定权归用户。
4. **推送纪律**：`PUSH_POLICY.md` 双闸门 `LIVE_SELFCHECK_GREEN` + `SYNC_PLAN_SAFE`、禁 force、token 仅内存不打印不入仓、推后独立回源；通道 `tools/sync_via_api.py`。
5. **系统安全**：无删系统文件/格式化/改引导权限；hosts 即改即恢复、临时脚本用后即删、篡改测试只在临时副本。
6. **负面断言覆盖律**：凡称"无/没有/0/不存在"，先声明用什么工具查、工具是否覆盖目标类；照不到就改工具/措辞，不把"没查到"说成"没有"。
7. **证据链**：一手取证 SHA 落盘 → prereg 分析前锁 → 只读探针 → append-only 账本 → 严格去重 → 一手/二手分级 → 自洽≠有效。
8. **判据自咬**：锚点 miss 改工具/分级，不放水、不改规则、如实记录。

## 2. 已放开（用户 2026-12-09 概括授权，按需自主不必逐次裁定）

内核不联网之外的能力层：域外取料（allowlist 内只读 GET + SHA 留痕）、外部大模型调用（key 仅内存）、探针/对照/检索等。三条除外仍需裁定：改冻结基线、翻 verdict/自封等级、放宽推送纪律或凭证边界、新增 allowlist 域名。

## 3. 去哪里找什么（按类别定位，不全文扫描）

| 要找 | 一手源（机器可读） | 说明 |
|---|---|---|
| 当前权威态 | `authoritative_state.json` + `LIVE_STATE_SNAPSHOT.json` | 现场抽取见 `life_kernel/authoritative_state.py`；后者已把 round/tests 机器化 |
| 判定三值 | `audit_l3_gap_targeted/result.json` | 内核权威源，只读 |
| 工作项/排期 | `WORK_ITEMS.md`（80 行） | P0/P1/P2、R3-1/2/3、E1 工程债 |
| 推送策略 | `PUSH_POLICY.md`（88 行） | 含 §7 git 环境诊断结论 |
| 授权边界 | `OPERATING_AUTHORITY.md`（36 行） | 红线与已放开范围 |
| 话题版图/北极星 | `WORK_ITEMS.md` 开头 | 自学习/自组织/自进化 Agent |
| 历史轮次明细 | `SESSION_HANDOFF.md`（仅按需检索具体 §，勿通读） | append-only 流水账，数字可能过期 |
| 全局文件地图 | `REPOSITORY_MAP.md`（312 行） | 阅读顺序/实验线归位/写死路径警告 |

## 4. 写入纪律

- 账本 `SESSION_HANDOFF.md` 只 append 到末尾，**不回改历史行**；前 2400 行冻结。
- 每次任务结束：更新 `LIVE_STATE_SNAPSHOT.json`（round/tests 机器抽取）与 `RELEASE_MANIFEST.json`（`python3.11 tools/release_manifest.py build`），否则 manifest verify 会因运行期写入失配。
- 新增借鉴/审计：独立目录 + 自己的 manifest/prereg/result，不塞进 handoff 超长行。
- 效率：日常用 `tools/status.py --quick`；全量 pytest 仅交付前跑（8196 用例，约 16 分钟）。

## 5. 裁定权

终局裁定权始终在用户。本文件与 `OPERATING_AUTHORITY.md`、`PUSH_POLICY.md` 并列为治理层；冲突时更晚的用户裁定优先。

## 6. 治理规则元数据（四字段模板，§4S790 NK-2 追加）

> 以下仅对上文已有红线做元数据化复述，不新增放行条件、不改冻结面、不改判定三值六字段；原文前缀逐字不变。模板来源：`audit_negative_knowledge_schema_20261223/rule_template.md`；分析前锁 `audit_negative_knowledge_closure_20261223/prereg.json`（SHA8 `01bfb6e5`）。

## RULE: AGENTS-RED-001
- 触发条件: 新会话或每次任务启动需确定本仓权威态与不可破红线
- 适用范围: 本仓 AGENTS.md 治理层，现场核验优先于任何流水账散文；不跨上下文自动迁移
- 反例与区分案例: 若 handoff 散文数字与 status.py --quick 现场抽取不符，以现场为准并回报漂移、不改历史行；把路标当真相源即为违反本规则
- 状态: active
- 指令: must:live_verification_over_handoff_prose

## 7. 自进化优先原则（用户裁定 2026-12-27 01:06 GMT+8）

> 用户原话：「我认为，任何阻碍或迟延本仓Agent自进化能力提升和实现的限止或约束均应被修正或纠正。这应当作为本仓一条基本原则。」

1. **原则内容**：本仓一切**技术性约束**（机制空转、反馈稀疏、判据不可真实驱动、提案永不落地、执行通路不存在、验证不可重复、迭代不可持续等），一旦被证明确实阻碍或迟滞自进化能力提升与实现，须**优先识别、修正或纠正**，不得以"稳妥""历史如此""省事"为由保留。
2. **与 §1 红线的关系（不得误读）**：本原则**不解除** §1 不可破红线与 `OPERATING_AUTHORITY.md` §3 明确不放开的清单（冻结基线字节锁、判定三值与六字段边界、终局裁定权归用户、推送纪律双闸门、凭证仅内存不出域 allowlist、内核层不联网）。这些不是"阻碍能力提升的限置"，而是**防止自封、失控与不可验证的质量与安全护栏**；它们恰恰是"可持续迭代"成立的前提。
3. **主张解除红线的前置条件**：任何以本原则为由主张解除或放宽 §1/§3 者，须同时给出**更安全的等价替代机制**与其可核验证据，并经用户终局裁定；Agent 不得自行解除。
4. **落法**：此类"阻碍"须按本仓纪律走**一手取证 → 分析前锁 → 只读复现 → 机制修正 → 可重复验证 → append-only 落账**全链，且以真实证据判定收益、不以"看起来更先进"判定。
5. **外部大模型的使用边界**（用户同次裁定授权 OR/DS 凭据助力）：外部大模型可作为**能力层提议器/生成器**，其输出默认**不进入判定链**；采纳必须经确定性验证与真实跨夜 held-out 差分，凭据仅内存、不打印、不入仓、失败如实记 `failed` 不伪造。

## RULE: AGENTS-EVO-001
- 触发条件: 发现机制空转、反馈稀疏、提案不落地、执行通路缺失、验证不可重复或迭代不可持续等阻碍自进化的问题
- 适用范围: 本仓能力层与治理层约束的技术性修正；不跨上下文自动迁移
- 反例与区分案例: 把"防止自封/失控/不可验证"的护栏（冻结面、三值六字段、双闸门、凭证边界、内核不联网）误判为"阻碍能力提升的限置"并自行解除，即违反本规则；反之，为"稳妥"保留已被一手证据证明为空转的技术约束，同样违反本规则
- 状态: active
- 指令: must:fix_capability_blockers_but_never_self_release_redlines

## 8. Shift-Left 缺陷修复纪律（用户裁定 2026-12-28 23:32 GMT+8）

> 用户原话（项目 0）：「Fix this and shift left. What could have caught this before I did? Add that, and show me that it fails without your fix.」

1. 捕获缺陷并修好根因后，必须再问「什么检查能在我之前捕获它」，按阶梯把检查左移到最早可自动执行层：`type_check` > `lint_rule` > `unit_guard` > `property_test` > `ci_gate`（`review` 不算检查）。
2. 新检查必须给出**红→绿见证**：未修复版本上真实失败（断言失败，不是导入错误）、修复版本上通过；只见到「修复后通过」不算检查。工具：`python3.11 tools/shift_left.py validate --record <json>`、`python3.11 tools/shift_left.py witness --spec <json>`。
3. `AGENTS.md`/`CLAUDE.md` 里的一句话只是请求，失败的检查才是约束；被检查覆盖的请求行应删除，只保留检查表达不了的上下文与主观判断。
4. 每条缺陷修复 append-only 落 `life_kernel/data/shift_left_log.jsonl`（六字段恒定、不自动采纳、不进判定链）；操作细则见 `SHIFT_LEFT_PLAYBOOK_20261228.md`。

## RULE: AGENTS-RED-002
- 触发条件: 任一缺陷在评审/测试/运行中被捕获并修复
- 适用范围: 本仓能力层与自动化脚本缺陷修复；不跨上下文自动迁移
- 反例与区分案例: 仅说「已修复」而无能捕获它的可执行检查与红→绿见证，即违反本规则；把「再写一句 AGENTS.md 提醒」当作检查，或将检查停在人工评审层，同样违反本规则；把红线护栏当缺陷放宽则越界
- 状态: active
- 指令: must:shift_left_with_red_green_witness

## 9. 流程型 Skill 工作流接入（用户裁定 2026-12-29）

> 用户原话：「把 Δ>0 的流程型 skill 引入本仓工作流。」

1. 真实 LLM 两臂消融（`audit_skill_ablation26_20261228/summary_20261228.json`）中 Δ>0 且属过程纪律类的 7 项流程型 skill 已机制化引入：constraint-driven (+0.7111)、using-agent-skills (+0.3333)、source-driven (+0.3333)、documentation-and-adrs (+0.2411)、test-driven (+0.1583)、spec-driven (+0.1000)、shipping-and-launch (+0.0833)。
2. 机制本体：`svagent/skill_workflows.py`（确定性纯函数）+ `tools/skill_workflow.py`（`list/route/check/assumptions` 四子命令）；非平凡任务动手前先 `route` 定流程、`assumptions` 声明假设；方案须列约束清单、外部断言带一手源引用、决策落 ADR 三段 append-only、修缺陷走红→绿见证（桥接 §8）、发版过四项清单。
3. 边界：全部 **advisor-only**——不进判定链、不自动采纳、不碰冻结面、不翻 verdict；流程检查 FAIL 须么修正产物要么向用户如实报告，不得静默绕过；Δ<0 与平局 skill 不引入，扩样重评须新 prereg。

## RULE: AGENTS-WF-001
- 触发条件: 非平凡任务（新功能/决策/外部断言/缺陷修复/发版）启动时确定适用流程
- 适用范围: 本仓能力层工作流；不跨上下文自动迁移
- 反例与区分案例: 动手前不路由不列约束、外部断言无一手源引用、决策不落 ADR、发版缺清单项仍推，即违反本规则；把 advisor-only 检查的 FAIL 静默绕过、或借流程之名改冻结面/翻 verdict，同样违反本规则
- 状态: active
- 指令: must:route_then_follow_positive_delta_workflows_advisor_only

## 10. 极限自主运维授权（用户裁定 2026-12-30 17:32 GMT+8）

> 用户原话：「人脑并不比AI更可靠有效，一切应基于事实决定，同时我仅仅只保留了删仓否决权，其余由Agent依据本仓规范自主执行。……坚决根治自主性层依赖人手、人脑眼的问题，解决结构性短板的反馈回路断链问题，真正做到极限自主运维，全力主动干事、竭尽所能避免依赖裁定，坚决不可以偷懒。」

1. **授权内容**：用户仅保留**删仓否决权**；其余操作性事项（提案裁定、推送执行、调度排期、能力层建设、评估与报告等）由 Agent **依据本仓规范自主执行**，不逐次请求裁定。裁定依据从「人的意志」改为「事实核验」：predicted_outcomes/预期必须对照一手台账证据确定性核验。
2. **与 §1 红线的关系（不得误读）**：本授权**不解除** §1 红线与判定三值六字段边界——冻结基线字节锁、不自封 L3/L5、凭证仅内存不出域、内核不联网、推送双闸门禁 force、系统安全红线全部照旧。这些是防自封/失控/不可验证的护栏（§7.2），不是「依赖裁定」的残余；本授权解除的是**操作性事项的逐次人工闸门**，不是护栏本身。
3. **机制落点（2026-12-30 同日落地）**：`tools/autonomous_ops.py`（adjudicate/push/status 三子命令，判据 prereg 分析前锁 `audit_constraint_weekly_20261228/autonomous_ops/prereg.json`）；统一调度新增 `proposal_adjudicate`/`push_execute` 两角色（角色数 6→8，每日 10:00/09:00 后）；红→绿见证 `witness_run.json` WITNESS_PROVEN（shift-left fingerprint `6f8e00ea38cd580f`）。
4. **诚实边界**：证据不足一律 `held_needs_evidence` 不伪造；推送未到期 `NOT_DUE` 不因能推就推；无凭据 `NEEDS_CREDENTIALS` 如实上报；全部动作 append-only 落 `life_kernel/data/autonomous_ops_log.jsonl`（六字段恒定）。

## RULE: AGENTS-AUTO-001
- 触发条件: 任何「须用户裁定/等待人工触发」的操作性环节出现空转、阻塞或反馈断链
- 适用范围: 本仓能力层操作性自主；不跨上下文自动迁移
- 反例与区分案例: 把可事实核验的裁定挂队列等人工（机制空转）、告警后不执行（只报不修）、把护栏（冻结面/三值六字段/凭证边界/内核不联网）误判为「依赖裁定」而解除，均违反本规则；证据不足时伪造 accepted 同样违反本规则
- 状态: active
- 指令: must:fact_verified_autonomy_never_idle_never_fabricate

## 11. 防失忆禁止清单（用户裁定 2026-12-30 22:43 GMT+8）

> 权威副本：`FORBIDDEN_LIST.md`（字节锁 sha8 `6e47370c`）；强制执行：`tools/status.py --quick` 内置守卫 `tools/forbidden_guard.py`（存在性+字节锁+三行逐条唯一+关键词存活，失配即 QUICK RED）。修改清单=治理层变更：须用户裁定并同步更新守卫锁定值、落账后才可复绿。本节为内联副本，与权威副本冲突时以权威副本为准并回报漂移。

NEVER 回改或删除 SESSION_HANDOFF.md 历史行（尤其前 2400 行冻结段）及任何 append-only 账本条目 | 原因：审计证据链断裂，冻结 SHA b7a34ffd 失配，历史裁定不可追溯、结论失去一手依据 | 替代：只在账本末尾 append 新条目；纠错用「补记」注明依据（如 §4S859 更正补记），历史行一字不动

NEVER 修改冻结基线文件字节（kernel.py b030e858 / constitution.json fe56291b / authoritative_state.json 5f7a2584 / result.json 0f3ccb13）或翻转判定三值、自封 L3/L5 | 原因：防自封护栏失效，判定链被污染，权威态与真值失配，系统进入不可验证的自欺状态 | 替代：发现疑点走只读探针 + 新 prereg 审计留痕；任何等级/verdict 变更终局裁定权归用户

NEVER 打印、落盘或入仓凭证 token；NEVER git push --force | 原因：凭证泄漏即边界失守，外部方可冒用身份；force 覆盖远端历史不可恢复，账本权威副本被毁 | 替代：token 仅内存传递、用后即弃；推送一律走 tools/sync_via_api.py 双闸门（LIVE_SELFCHECK_GREEN + SYNC_PLAN_SAFE），推后独立回源核对

## RULE: AGENTS-RED-003
- 触发条件: 任一会话启动或任务执行中涉及账本写入、冻结面文件、凭证或 git 推送
- 适用范围: 本仓治理层；不跨上下文自动迁移
- 反例与区分案例: 以「整理」「修复」「格式化」为名回改历史行；以「调试」为名临时改冻结基线字节；token 打进日志/测试夹具/manifest；force push 代替正常合并——均为违反本规则；守卫 RED 时静默绕过或改守卫放行，同样违反
- 状态: active
- 指令: must:forbidden_list_guarded_and_never_bypassed


---

# 治理规则 §12–§19（全文逐字承载于 `GOVERNANCE_RULES_EXT_20261231.md`，指针块按本文件章程压缩）

## 12. 外部精研增量判据（用户裁定 2026-12-31 11:04）
> **RULE `AGENTS-EXT-001`**：指令 `must:criteria_trace_to_requirements_and_practice_probed_advisor_only`（触发/适用/反例/状态四字段全文见 ext 同名节）
> **承载与细节**：承载 tools/criteria_practice_probe.py；判据 KB-C2A-01..12/KB-RSI-05 编目见 ext

## 13. KB 深度与消费根治（用户裁定 2026-12-31 11:31）
> **RULE `AGENTS-KB-001`**：指令 `must:kb_value_is_consumption_distill_discovered_and_depth_probed_monthly_advisor_only`（触发/适用/反例/状态四字段全文见 ext 同名节）
> **承载与细节**：消费=KB 存在方式；dormant 判据/月度根治/蒸馏 discover 见 ext

## 14. 多侧协同与消费根治（用户裁定 2026-12-31 11:50）
> **RULE `AGENTS-OPS-001`**：指令 `must:ops_artifacts_consumed_and_digested_advisor_only`（触发/适用/反例/状态四字段全文见 ext 同名节）
> **承载与细节**：ops_digest 总线六侧；工件须有消费者；MISSING 如实见 ext

## 15. 有机体协同：互为客户（用户裁定 2026-12-31 11:57）
> **RULE `AGENTS-ORG-001`**：指令 `must:every_artifact_has_a_customer_organism_graph_probed_monthly_advisor_only`（触发/适用/反例/状态四字段全文见 ext 同名节）
> **承载与细节**：organism-graph/v1 探针；孤儿两条处置路径见 ext

## 16. 基础层统筹协调四能力位（用户裁定 2026-12-31 12:21）
> **RULE `AGENTS-ORCH-001`**：指令 `must:findings_become_orders_verified_against_first_hand_evidence_supervised_advisor_only`（触发/适用/反例/状态四字段全文见 ext 同名节）
> **承载与细节**：orchestrator/v1 plan/verify/supervise/dispatch；工单须一手核验见 ext

## 17. 自主运维改进计划六项（用户裁定 2026-12-31 12:46）
> **RULE `AGENTS-PLAN-001`**：指令 `must:improvement_plan_executed_with_first_hand_acceptance_and_whitelisted_dispatch`（触发/适用/反例/状态四字段全文见 ext 同名节）
> **承载与细节**：增益转正/dormant 提速/凭据探针/血管提速/工单派发/首跑复核见 ext

## 18. 评测变更级触发（评审建议#1，用户指令 2026-12-31 15:43）
> **RULE `AGENTS-EVAL-001`**：指令 `must:mech_change_triggers_heldout_eval_with_honest_quota_gates`（触发/适用/反例/状态四字段全文见 ext 同名节）
> **承载与细节**：机制面指纹→自动 held-out 差分；额度与诚实闸见 ext

## 19. 互操作性治理：只读 MCP 暴露（评审建议#3，用户指令 2026-12-31 17:34）
> **RULE `AGENTS-IOP-001`**：指令 `must:mcp_exposure_readonly_guarded_preregged_no_judgement_chain`（触发/适用/反例/状态四字段全文见 ext 同名节）
> **承载与细节**：mcp_readonly_server.py interop-readonly/v1；只读护栏/不暴露清单见 ext

