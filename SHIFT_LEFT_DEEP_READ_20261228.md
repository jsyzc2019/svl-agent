# Addy Osmani「Agentic Code Quality」与 agent-skills 深研 + Shift-Left 机制化（§4S839）

- 日期：2026-12-28
- 分析前锁：`audit_shift_left_20261228/prereg.json`（SHA256 `b89abf123d2f…`）
- 一手材料：`audit_shift_left_20261228/`（含 `.sha256` 旁车）
- 逐字锚点：`audit_shift_left_20261228/verbatim_anchors.json`（51 条，全部 count=1，SHA256 `33fb7225974d…`）
- 严格去重：`audit_shift_left_20261228/dedup_matrix.json`（11 行）
- 机制实现：`svagent/shift_left_gate.py`、`tools/shift_left.py`、`tools/shift_left_ablation.py`
- 工作流接线：`AGENTS.md` §8 / `RULE: AGENTS-RED-002`、`SHIFT_LEFT_PLAYBOOK_20261228.md`、`life_kernel/data/shift_left_log.jsonl`、周检 `shift_left` 摘要
- 红→绿见证：`audit_shift_left_20261228/witness_proof.json`（without_fix exit 1 / with_fix exit 0）

---

## 一、一手取证与覆盖范围

| 来源 | 一手文件 | 指纹/规模 |
|---|---|---|
| 项目 0 | 用户原话（写入 prereg 与 AGENTS §8） | 39 词英文原句，逐字保留 |
| 推文 | `tweet_fxtwitter.json` / `tweet_text.txt` | 5577B / 1469 字符；id `2137071457217786299`；2026-12-27T06:21:54Z；likes 2863 / RT 207 / viewed 281977；引用 @poteto `2134680206749352047` |
| 博客 | `blog_agentic_code_quality.html` / `blog_text.txt` | 191788B / 10289 字符；标题 Agentic Code Quality；2026-08-08；文末称 100% human written by Pangram 4 |
| 仓库 | 14 份关键文件 + `repo_tree.json` | `addyosmani/agent-skills` @ main；fetch 时 stars 127133；455 tree 条目（300 blob）；26 skills、26 eval cases、22 scripts、9 hooks、5 agents |

下载的 14 份仓库文件：README、AGENTS、CLAUDE、`constraint-driven-development` 的 SKILL/floor-guard/quality-gate.mjs、`quality-gate-test.js`、`code-review-and-quality`、`test-driven-development`、`debugging-and-error-recovery`、`using-agent-skills`、`docs/adoption-guide`、`references/definition-of-done`、`context-engineering`。

> 用户同条消息挂载了两个 skill：`arxiv-reader` 在本机存在，但本组资料不是 arXiv 论文，未强行套用；`self-improving-agent` 未在本环境安装（全盘 skill 目录检索无此 name），不假装调用。任务按本仓一手取证 + prereg + 机制化纪律完成。

## 二、推文精读（对项目 0 的逐句拆解）

推文正文的核心论证：

1. **触发**：当你发现自己在纠正 agent 的同一个错误时，要求它 shift left。
2. **定义**：把检查尽量左移到「这个 bug 本来最早可以被抓住」的时刻。**先修错误，再修让错误漏过的流程。**
3. **例子**：agent 加 endpoint 忘加 permission check，你评审时抓到并让它补上；但下周另一个 endpoint 可能再犯。要求它写一个「任何没有 permission check 的 endpoint 都会失败」的测试并跑在 CI，下次 agent 会在你评审前看到红并自己修。
4. **层级偏好**：能写类型或 lint 规则比测试更好，因为 agent 运行类型检查/linter 时立刻知道错。**「A line in CLAUDE.md is a request. A failing build is a check.」**
5. **更左**：棘手的并发可以左移到写代码前用 TLA+ 检查设计。
6. **指令瘦身**：CLAUDE.md 只寫检查做不到的（项目上下文、主观决策）；一旦某行被检查覆盖，就删掉。
7. **模板**：`Fix this and shift left. What could have caught this before I did? Add that, and show me that it fails without your fix.`
8. **最后一句最关键**：「A check is only a check when you've seen it fail.」——没有亲眼看到它失败，就不算检查。

## 三、博客精读（《Agentic Code Quality》）

- **质量评价从人读转向约束**：人读不完 agent 产出的海量代码，质量检查必须发生在 harness/环境/OS 层；作者仍读代码，但刻意选择哪些地方用约束当检查。
- **Quality gates 的形态**：单元/属性/验收测试、变异测试、圈复杂度/行长、以及变更提案的准入约束；从 interpreter → controller → production 每层都可设门。
- **「约束决定提案能否 ship」**：agent 可以提议任何东西，约束决定提案是否 safe、correct、scoped、useful。
- **环境与信任**：agent 需要可信反馈、低伤害失败模式、可逐步累积的成功；「We start with trust, but it has to be hard-earned.」
- **back-pressure 要贯穿整个 loop**，不是最后 CI 才拒绝；「compilers rejecting invalid code, tests failing, security policies blocking bad practices, CI declining to deploy」。
- **人的注意力稀缺**：把人工检查塞进机器速度的系统里会拖慢；人只应在自动护栏失效或需要主观判断（taste/intent/architecture）时进入。
- **质量不是单一指标**：correctness、maintainability、performance、security、efficiency、comprehensibility 各自分解成信号；约束数量不如约束是否够严。
- **吞吐与约束的取舍**：验证队列爆满时可扩验证容量、降生成速率、或降标准；也可以在某些方向放松、在在意处收紧。
- **结论**：「Quality is in the constraints that we place around our agents.」

## 四、agent-skills 仓库精读（不是看标签）

仓库不是提示词合集，而是带生命周期、验证脚本与自测的工程体系：

- **六阶段生命周期**：DEFINE → PLAN → BUILD → VERIFY → REVIEW → SHIP；26 个 skill 分布在各阶段，10 个 slash command 做事前/事后编排。
- **`constraint-driven-development`**：产出项目自己的 `CONSTRAINTS.md`（floor + 带数字的门 + measured-not-enforced + exceptions），每个数字必须绑定「Checked by」可执行命令；要求「Run its actual CI command against a known violation and a clean control. Confirm that the violation fails, the control passes, and scanner errors fail too.」——与项目 0 的「show me that it fails without your fix」同构。
- **`floor-guard.md`**：diff 级检测五类降标动作（阈值下调、测试变松/删除/断言被删、silencer 新增、未完成 stub、未讨论例外）；即「Tightening is silent, loosening is loud」。退出码 0/1/2，明确规定「Never let a 2 read as a 0」；报告只给规则和位置、绝不给被匹配的秘密值。依赖 `git merge-base`，本仓无 `.git` 不移植。
- **`quality-gate.mjs` + `quality-gate-test.js`**：把 semgrep/axe 报告转成 0/1/2 退出码（0 低于阈值、1 阻断发现、2 报告不可用）；测试覆盖空/坏/不完整/未知严重级/无扫描路径等，全部要求 fail-closed。可直接借鉴的是「不可用≠通过」，而不是它的 Node 实现。
- **`debugging-and-error-recovery`**：Stop-the-line 六步（STOP→PRESERVE→DIAGNOSE→FIX→**GUARD recurrence**→RESUME）；Step 5 明说回归测试「should fail without the fix and pass with it」，并配 Prove-It 模式——但**没有**检查阶梯、没有「show me red」的强制门、也没有「覆盖后删 CLAUDE.md 行」。
- **`test-driven-development` / `definition-of-done` / `code-review-and-quality`**：都重复了「fail without change, pass with it」「bug fix PR 必须有 regression test」，但都停留在文字规范，没有可执行门去拒绝「修复前就通过」的假检查，也没有要求「最早捕获层级」。

**缺口判定（genuine_gap）**：仓库有约束哲学、有回归测试要求、有 fail-closed 的报告闸门；但没有把「缺陷捕获 → 最早检查 → 红绿见证 → 指令删除」做成一个可校验、可落账、可拒绝的机制。这正是本仓本轮补的空白。

## 五、严格去重（与本仓既有机制）

| 既有机制 | 它管什么 | 本轮新增管什么 | 关系 |
|---|---|---|---|
| `instruction_placement_honesty_gate.py` | 指令载体/范围/稀释/压缩生命周期 | 缺陷捕获阶段 + 可执行检查 + 红绿见证 | 不重复 |
| `agent_handover_gates.correction_to_rule` | 重复纠正 ≥ 阈值→加规则/写技能 | 每条缺陷必须补检查并证明修复前失败 | 不重复 |
| `finish_gate` / `adversarial_verify` | 收尾证据完整性/对抗自审 | 检查左移层级与见证 | 不重复 |
| `agent_handover_board` M7 | 纠正计数 + AGENTS 行数预算 | 被检查覆盖后的指令删行 | 互补 |
| `recoverable_compaction_gates.py` | 上下文压缩/指针/缺口门 | 质量检查左移 | 正交 |
| `constraint_weekly_audit.py` | 每周制约分类普查 | 只读消费 shift_left 计数 | 接线不重判 |
| `status.py --quick` | 冻结面/三值/manifest 不变量 | 不并入 QUICK all_ok | 不扩边界 |
| 仓外 `floor-guard` / `quality-gate` | git diff 守门 / 报告阈值 | 本仓无 .git，不移植；只借 exit code 纪律与红绿对照 | 借鉴不照搬 |

## 六、机制化实现

`svagent/shift_left_gate.py`（stdlib-only 纯函数、不联网、不写盘、不 spawn、六字段恒定）：

1. `select_earliest_check(candidates)`——按 `type_check < lint_rule < unit_guard < property_test < ci_gate < review` 选最早能捕获者；同层优先已存在；畸形候选 fail-closed。
2. `validate_witness(witness)`——只接受 `without_fix == "failed"`（退出码非 0）且 `with_fix == "passed"`（退出码 0）；`passed`-without-fix / `error` / `failed` 但 rc=0 / `with_fix` rc≠0 全拒。
3. `validate_record(record)`——必需 `defect/caught_at/check_kind/check_ref`；`review` 不算检查；chosen rung 晚于 `earliest_possible_kind` 拒；witness 未 proven 拒。
4. `prompt_contract(error)`——输出项目 0 逐字原话与四步动作。
5. `prune_instructions(instructions, checks)`——请求型且被检查覆盖→`DELETE_COVERED_BY_CHECK`；上下文/主观→保留；未覆盖请求→提示转检查。

`tools/shift_left.py` 提供 `prompt/select/validate/witness/record` 五个子命令；`witness` 在临时目录把 `with_fix_source` 按 `revert_patch` 反转成 `without_fix` 源，分别跑同一 pytest 节点，要求 without=exit 1、with=exit 0 才算 proven；`record` 校验通过才 append-only 写入 `life_kernel/data/shift_left_log.jsonl`，并做路径白名单。

**实跑见证**（`witness_proof.json`）：把 `validate_witness` 中「修复前就通过必须拒绝」一段用 `if False and` 反转后，同一守卫用例 `test_requires_red_witness` 在 without_fix 副本上 **exit 1 失败**，恢复后 **exit 0 通过**。这就是「show me that it fails without your fix」在本仓的可执行形态。

## 七、工作流接入

- `AGENTS.md` §8 写入四条纪律（阶梯、红绿见证、指令即请求/失败构建才是检查、落账与手册）；新增 `RULE: AGENTS-RED-002`（`must:shift_left_with_red_green_witness`）。行数 83→99，仍远低于 200 行预算（M7 实测 99/200 within_budget）。
- `SHIFT_LEFT_PLAYBOOK_20261228.md` 给操作步骤、阶梯表、JSON 结构与反模式。
- 周检 `tools/constraint_weekly_audit.py` 新增只读 `shift_left` 摘要（present/records/accepted/rejected），首期 `weekly_2026-W53.json` 已重生成为 `records=1, accepted=1`。
- 守卫 `tests/test_shift_left_gate_20261228.py` 9 例：锚点/旁车、阶梯、witness 五类拒绝、record 校验、prompt 逐字、指令瘦身、真实见证复现、台账路径守卫、治理与周检接线。

## 八、确定性回放对照（诚实边界：非大模型实测）

`tools/shift_left_ablation.py` → `audit_shift_left_20261228/ablation_shift_left.json`。用 9 条本仓真实记录缺陷（每条守卫引用逐一核验存在，I8 外部抓取超时如实不可左移）：

| 指标 | 无 shift-left | 有 shift-left | 差值 |
|---|---|---|---|
| 平均捕获阶段指数（static 0 → human 4） | 2.3333 | 1.2222 | -1.1111 |
| 在 CI/集成及之前捕获比例 | 0.5556 | 0.8889 | +0.3333 |
| 逃逸到人工评审次数 | 1 | 0 | -1 |
| 守卫存在 / 已左移 | — | 8 / 6（共 9 条） | — |

门对抗测试（7 条 witness 记录，其中 1 条真红绿）：只检查 `with_fix=passed` 的 legacy 会接受 **6/7**；要求红绿双证的 gate 只接受 **1/7**（仅真红绿），其余 6 条全拒。

**代价与不宣称**：`shift_left_witness` 需要额外子进程与修复前副本，运行成本高于单测；回放是确定性规则映射，不等于真实团队/模型行为收益；守卫存在只证明有该测试文件，不证明覆盖每种变体。

## 九、未做与如实保留

- 未把 `agent-skills` 的 26 个 skill 复制进本仓；本仓治理与事件链不同，照搬会稀释 AGENTS 预算并绕开既有门。
- 未移植 `floor-guard.mjs`（依赖 `.git`；本仓 `PUSH_POLICY.md` §7 明确不建 `.git`）。
- 未安装/运行 Node eval runner；未引入任何第三方依赖。
- 未宣称真实 LLM 行为提升、未进入 verdict、未自动采纳、未改冻结五件套/三值六字段/allowlist/推送纪律。
- 周检只统计 shift_left 记录，不把它并入 QUICK `all_ok`，避免把只在审计目录的台账变成权威态依赖。
