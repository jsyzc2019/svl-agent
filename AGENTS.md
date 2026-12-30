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
