# obra/superpowers 一手精研与借鉴报告（2026-12-05）

> 一手检索 · 精研 · 严格去重 · 缺项代码化。承用户 03:29 指令（截图为证）"检索、精研并借鉴 Anthropic 的 Building always-on agent + github 的 obra/superpowers；完成前面三项任务再 Safari 一小时此后推送 github"。
> Building always-on agent 已于 §4S492 完成（`ALWAYS_ON_AGENTS_DEEP_READ_20261205.md` + CBI/BHD 两探针）；本报告处理 obra/superpowers。

---

## 1. 一手取证（SHA 全留痕）

| 项 | 值 |
|---|---|
| 仓库 | `github.com/obra/superpowers`（v-main `22f0b46`）|
| 作者/许可 | Jesse Vincent / Prime Radiant，MIT |
| 规模 | 332,799 stars，236 文件，`pushed_at` 2026-11-28 |
| 定位 | "An agentic skills framework & software development methodology that works" |
| 下载 | codeload 整包 tarball，`gzip -t` 通过 |
| tarball SHA256 | `4303cb6e6abf19e06894351c32bf549be3a635b67b01361243162fb4d58df9d7` |
| 文本留痕 | 150 个 `.md/.py/.js/.ts/.json/.yaml` 逐文件 SHA → `research/superpowers/files.sha256` |
| 工作副本 | `/root/.codebuddy/artifact/2f8a7d30-9c21-4f0b-1d81-a542e3f19000/research/superpowers/full/obra-superpowers-22f0b46` |

15 个 skills：`brainstorming`、`test-driven-development`、`systematic-debugging`、`verification-before-completion`、`writing-plans`、`executing-plans`、`subagent-driven-development`、`dispatching-parallel-agents`、`requesting-code-review`、`receiving-code-review`、`using-git-worktrees`、`finishing-a-development-branch`、`writing-skills`、`using-superpowers`、`diagnosing-superpowers`。

一手全程以仓库内 `SKILL.md` / `AGENTS.md` 原文为准，未采信二手转述作为判据来源。

---

## 2. 精研出的核心机制（逐条，原文锚点）

### 2.1 verification-before-completion —— 完成声明门
- **Iron Law**：`NO COMPLETION CLAIMS WITHOUT FRESH VERIFICATION EVIDENCE`；"If you haven't run the verification command **in this message**, you cannot claim it passes."
- **Gate Function 五步**：IDENTIFY（什么命令证明此声明）→ RUN（本条消息内完整跑）→ READ（读全输出 + check exit code + count failures）→ VERIFY（输出是否确认声明，否→报实际状态）→ ONLY THEN 声明。**"Skip any step = lying, not verifying."**
- **Common Failures**："Tests pass" 要 `test command output: 0 failures`；"previous run"/"should pass" 不够；"Agent completed" 要 `VCS diff shows changes`，agent 自报 success 不够。
- **Red Flags**：should / probably / seems to；验证前表达满意；trusting agent success reports；partial verification；"just this once"。

### 2.2 subagent-driven-development —— Rulings, not stalls
- **Rulings, not stalls**："A running plan does not wait on a human. Conflicts, ambiguities, plan defects, a cap you would have asked to exceed — decide them. The spec is the binding authority... Record every decision in the ledger as `Ruling: <what you decided> — <why> — <what it costs if wrong>`, and keep going."
- **仅四类停车**：不可逆/破坏性操作；安全敏感动作；worktree 外副作用（merge/push 共享分支/publish）；计划崩到无路可走。
- **压缩后记忆**："Conversation memory does not survive compaction... Track progress in a ledger file, not only in todos... trust the ledger and `git log` over your own recollection."
- 每任务 fresh subagent + 两阶段评审（spec 合规 → 代码质量）+ 末尾 whole-branch review；model 须显式指定（省略会继承会话模型、悄悄最贵）。

### 2.3 其余精研（不代码化，理由见 §3）
- **test-driven-development**：Iron Law `NO PRODUCTION CODE WITHOUT A FAILING TEST FIRST`；Verify RED 必须"fails（不是 errors）、失败信息符合预期、因功能缺失而非 typo"；"Other tests means the project's suite, not just your file"。
- **writing-skills**："NO SKILL WITHOUT A FAILING TEST FIRST"，文档即生产代码、压力场景即测试；描述用 `Use when...`，**不写 workflow 摘要**（否则 agent 读摘要不读 skill）。
- **systematic-debugging**：`NO FIXES WITHOUT ROOT CAUSE INVESTIGATION FIRST`；四阶段（根因调查→模式分析→假设最小测试→实现）；多组件系统先加诊断 instrumentation 定位在哪一层断；症状修=失败。
- **AGENTS.md**：94% PR rejection rate；agent 须披露 model/harness/version/plugins；human-authored summary <200 词；禁虚构问题、批量 PR、隐藏 agent 生成。

---

## 3. 严格去重（本仓 271 探针逐项对照）

| superpowers 机制 | 本仓覆盖 | 裁定 |
|---|---|---|
| TDD RED-GREEN-REFACTOR | 全量 pytest + 每轮逐类反向注入（§4S489/490） | 已覆盖，不重建 |
| 压缩后信任账本/git log | `governance_compaction_integrity_probe`（约束存活/复验）、`async_delegation_lifecycle`（句柄穿越 compaction）、`memory_lifecycle` | 方向已覆盖，不重建 |
| 根因调查先于修 | `backtest_integrity`/`criterion_origin_honesty` 等证据链；反向注入纪律 | 已覆盖，不重建 |
| code review 严重度分级 | 生产级审计报告 + §8 Critical/High/Medium 分级 | 已覆盖，不重建 |
| 工具故障/数据捏造 | `tool_failure_fabrication_probe`、`evidence_quality_audit`（AST 空壳自证） | 相邻但不同，不重建 |
| **完成声明前 fresh 验证门** | 全仓 grep `fresh verification/no completion claim/本轮运行验证/读全输出数失败` 零命中；`external_recompute_guard` 只判引擎 returncode，`evidence_quality_audit` 判结构质量 | **真空缺 → 代码化** |
| **Ruling 不停车 + 三要素记账** | 全仓 grep `Ruling:/裁决.*不.*停/rulings.*ledger` 零命中 | **真空缺 → 代码化** |
| **agent 自报成功须独立核 diff** | 全仓 grep `agent success report/自报成功需独立核 diff` 零命中 | **真空缺 → 代码化** |

三个真缺项的判据彼此独立，且都不承诺真实世界结果（KB-META01）：只体检"声明/流程是否自洽"。

---

## 4. 代码化落点（只读体检探针）

| 探针 | 判据 | SHA8 | selfcheck | live |
|---|---|---|---|---|
| `svagent/verification_gate_discipline.py`（VGD） | 完成声明前须有证明命令 + 本轮完整运行 + 读全输出/查 exit code/数失败 + 不用 should/probably 含糊声明；skip 任一门拦截 | `13fb77ec` | 18/18 | 绿 |
| `svagent/ruling_not_stall.py`（RNS） | 遇歧义/冲突/计划缺陷须裁决并记入账本（what/why/cost-if-wrong 三要素）而非停车；仅四类正当停车放行；压缩后信任账本 | `9ff79ac4` | 19/19 | 绿 |
| `svagent/agent_report_diff_guard.py`（ARD） | agent 自报成功须查 VCS diff + 核改动 + 独立（`reviewer_is_author=False`）两阶段评审（spec+quality）+ 报实际状态，不原样采信 | `d3992f82` | 17/17 | 绿 |

测试：`tests/test_superpowers_20261205.py`（SHA8 `9444e076`），34 项反向用例：逐类注入被检出 + 字面串/整数伪装 → INVALID_INPUT + 六字段边界恒定 + flag 不自封 GREEN + 三模块不注册 + 锚点不漂移 + prereg 回读一致。

三探针纪律：不进判定 / 不注册 `_LAZY` / 不发网络 / 不读 key / 不写外部 / 不定义 `live_regression`（用 `live_shots`）；受控枚举 + 真 bool；字面串伪装 → `INVALID_INPUT`；中文锚点集中；短路返回；六字段固定；flag `*_SCORED` 不自封 GREEN。

---

## 5. 预注册与验证

- 预注册 `prereg_superpowers_20261205.json`（SHA256 `d40ab1bedfa9ddba28c6d9fb69f1cd056a11568848f19970db3bb3a9718e3e6f`）：改动前锁账本前 2400 行 `b7a34ffd…`、五锚点、`_LAZY=279`、盲区 98/98/98、prereg 85/85/0、collected 6571、三新模块 absent=true。
- 后验核对：前 2400 行锁、五锚点、prereg 自哈希全等。
- 全量 pytest：新增 34 项 → collected 6571→6605；按 §4S488 顺序「账本→文档→manifest→全量测试」刷新后复跑全绿。
- 基线未变：`_LAZY=279`、盲区 98/98/98、自检 100/6、边界违规 0。

---

## 6. 诚实边界

- 三探针为**只读体检**，不承诺真实事情已验证/已裁决/已核 diff——只判声明与流程是否自洽（KB-META01 元层不变量）。
- 不把本仓既有裁定权交给探针：RNS 的"不停车裁决"只在体检语义内判定，**不改本仓"终局裁定权在用户"纪律**；executing-plans 里的四类停车与本仓 GATED 边界各自独立。
- 未改权威口径/门禁/判定，未自封 L5、未解锁 GATED、未开 WMA、未接 run_loop。
- 五冻结锚点全等；token 敏感 0；生产级复审未重跑，**不宣布生产放行**。
- 推送为显式授权动作（用户 03:29 指令），用已知 uploads token 经 `sync_via_api.py` 双闸门推送并逐 blob 核验；未获授权则不推送。

固定六字段逐字声明：`verdict_unchanged=True` / `consumed=False` / `is_gate_verdict=False` / `ambient_still_zero=True` / `enters_verdict=False` / `never_self_declare_L5=True`。
