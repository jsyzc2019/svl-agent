# Jason Liu《Getting the most out of Codex》机制深度研读与本仓借鉴实现

> **一手来源**：Jason Liu（@jxnlco，jason，vibes @openai，Instructor 作者）X 长文《Getting the most out of Codex》，2026-05-20 发布/修订，https://x.com/jxnlco/status/2057153744630890620 。抓取时点数据：replies 70 / retweets 314 / likes 2832 / views 561694（**作者平台自报展示数，KB-RSI07 折价，不代表独立验证**）。
> **取证方式**：X 直连被反爬拦截；经 fxtwitter 镜像 `api.fxtwitter.com` 取得一手 `article.content` 全文，109 块 / 12009 字节，本地落盘逐段精读。二手转述（besthub / orply / podwise）**仅用于交叉印证主题，不作为机制依据**。
> **研读日期**：2026-12-01。落点：§4S254。零出域、不解锁 GATED、不自封、判定三值未动。

---

## 0. 诚实边界（先说清不证明什么）

- 这是**机制借鉴**，不是独立验证。按 `lineage_guard` / KB-STRUCT02，本仓实现与原文机制**同构**，不给原文方法或本仓方法背书。
- 只证**四机制的判定语义自洽**与**真实 prereg 目录完成线分布的机械可复现性**；不证任何工作流真的有 verifier 在跑、真的被人类裁定、真的提升了效率（存在≠有效性，KB-RSI07）。
- 140 份 prereg 无显式 `accept` 字段是**发现项不是失败项**：只说明"完成声明未结构化"，不替用户判定哪个该补、不自动补写。
- 原文的 `views/likes` 是平台自报；DevDay 演讲的"30% sessions 来自 Appshot""APM 微管理"等数字为作者自述，本仓未复现，均按 KB-RSI07 折价。
- 承接层纯只读：不写盘、不联网、不读凭证、不 import runner、不进判定。verdict 恒 `GAP_INCONCLUSIVE`、`consumed=False`、`is_gate_verdict=False`、`Ambient=0`、无 `all_passed` 开关、不自封 L5。

---

## 1. 文章真正讲什么：从"编码助手"到"control model"

作者的论点不是"Codex 会写代码"，而是一个**控制权模型**的迁移：很多计算机工作本就由代码中介（执行命令、浏览网页、调 API、导出文档、响应事件、触发自动化），当这些界面向 agent 开放，它就是"完成计算机工作的系统"而非狭义编程助手。

原文把"用好 Codex"拆成五类能力组合，其中四类给本仓提供了**可判定机制**：

| 原文能力 | 可判定机制（本轮编译） | 本仓落点 |
|---|---|---|
| Goals（有 finish line） | **M1 goal+verifier**：无验证的雄心只是愿望 | `check_goal_finishline` |
| Steering / Queuing | **M2 双通道指令语义**：改现在 vs 改下一步 | `classify_instruction_channel` |
| Automations（draft-not-send） | **M3 人类保留最终裁定** | `check_draft_boundary` |
| Thread automations | **M4 心跳回到同一线程带 context** | `check_automation_mode` |
| Shared memory / side panel | 本轮不编译（已有 session_continuity / 单文件 index.html 先例） | — |

---

## 2. 实现级机制精读（不是概念映射）

### 2.1 Goals —— "无验证的雄心只是愿望"

原文给出**弱目标与强目标的分界**，这是全文最锋利的一句：

> A goal combines ongoing execution with a verifier. The user defines the outcome, the stopping condition, and the signal that says whether Codex is getting closer.
> **Ambition matters, but without verification it's just a wish.**

- **弱目标**（原文原例）：`Implement the plan in this Markdown file.` —— 没有完成线，agent 可以"一直做"却永远无法判定何时停。
- **强目标**（原文原例）：把内部工具从 Python 迁到 Rust，把完成线钉死为 `the new implementation isn't done until the unit tests pass`。
- **verifier 种类**（原文列举）：test suite / benchmark / bug reproduction / validation matrix / 必须持续通过的端到端工作流。
- 三要素：**outcome（要什么结果）+ stopping condition（何时停）+ progress signal（是否在接近）**。

**本仓缺口取证**：把 M1 判据跑在真实 `prereg_*.json` 的 `accept` 字段上——

| 分类 | 判据 | 现场数量（143 份，含本轮新 prereg） |
|---|---|---|
| GOAL | accept 含机械 verifier 锚点（pytest/live_regression/SHA/零漂移/全绿/守恒…） | 3 |
| WISH | 纯自然语言完成声明，无机械锚点 | 0 |
| NO_ACCEPT | 无 `accept` 字段 | 140 |

现场 142 份（本轮前）：140 份无 accept、2 份有机械完成线（`prereg_evolvable_keyframe`、`prereg_proof_claim_comparator`）。这说明本仓绝大多数预注册把完成判据写在 `accept` 之外（如 `accept` 字段本身很早就停用，改用 prereg 正文/`verification`），**不是缺完成线，而是完成判据未结构化为单一可扫描字段**。本承接层只做机械可复现的扫描，不判定哪个对。

**编译**：`check_goal_finishline` 四维判定 `outcome_defined / stopping_condition / verifier_kind / verifier_runs`。`verifier_kind=none` 或 `verifier_runs=no` → `WISH_ONLY_NO_VERIFIER`（无验证即愿望）；三要素齐备且有可运行 verifier → `GOAL_DEFINED`。语义枚举 `yes/no/partial`，字面串一律 flag。

### 2.2 Steering vs Queuing —— 一条指令改的是"现在"还是"下一步"

原文给出**两个通道的精确定义**：

> **Steering**: Interrupting an in-flight Codex task with new direction before the current step finishes.
> **Queuing**: Adding work for Codex to do after the current step completes.
> **Steering changes what Codex is doing now. Queuing changes what should happen next.**

- Steering 用于"agent 走错方向、需要在完成前纠正"，原例：网站评审时边标注边打断——`make this smaller` / `the spacing between these two elements feels off` / `this copy is wrong`。
- Queuing 不打断当前任务，原例：`Once the work is done, send the preview link to the reviewer in Slack.`
- 两者共同点：都让用户在展开中的工作旁保持参与（keep the user close to the work）。

**为什么这是可判定机制而非文字游戏**：混淆两通道会造成真实危害——把"改下一步"误当"打断现在"会中断正在跑的正确工作；把"改现在"误当"排队"会让错误方向跑到完成。这与本仓 `async_delegation_lifecycle` 的"可引导可取消"是不同拦截面：那个判"后台任务生命周期声明"，本机制判"用户指令落在哪个时间通道"。

**编译**：`classify_instruction_channel` 二维 `interrupts_current / defers_to_next`。同时 yes → `AMBIGUOUS_BOTH_CHANNELS`（混淆，需澄清）；单 yes 分别 `STEER` / `QUEUE`；皆 no → `NO_OP`；partial → flag。

### 2.3 Draft-not-send —— 人类保留最终裁定权

原文的 Chief of Staff 心跳线程给了一条硬边界：

> Every 30 minutes, check Slack and Gmail for unanswered messages that need my attention... If someone asks me a question, research the answer as deeply as you can and **draft a reply for me, but do not send it**. When the user returns, the expensive part of gathering context is often done. **The human still decides what gets sent.**

- agent 做"昂贵的上下文收集"（research/draft），人做"最终外发决定"（send）。
- 反馈循环（PR comments / Google Docs comments / Slack replies）同理：agent 保持工作推进，但不可逆的外部动作留给人。

**与本仓哲学直接同构**：用户反复强调的"删仓否决权""最终裁定权在用户""verdict 不进判定""不自封 L5"——正是 "the human still decides what gets sent" 的本仓版本。原文是工作流建议，本仓把它编译成**会拦的动作**：自动化越过人类裁定即 flag。

**编译**：`check_draft_boundary` 三维 `draft_created / external_action_taken / human_final_decision`。`external=yes` 且 `human=no` → `AUTONOMY_OVERREACH`（越过裁定）；`external=yes` 且 `draft=no` → `ACT_WITHOUT_DRAFT`；`draft=yes + external=no + human=no` → `DRAFT_HELD`（正确待裁定）；`external=yes + human=yes` → `HUMAN_RATIFIED`（合法闭环）。

### 2.4 Thread automation —— 心跳回到同一线程带 context

原文区分两种自动化：

> **scheduled automation**：recurring job should **start fresh from a workspace**（日报、定期检查仓库）。
> **thread automation**：schedule should **return to an active conversation with its running context**。
> Thread automations: **Heartbeat-style recurring wake-up calls that return to the same Codex thread on a schedule.** 可以"continue until it meets a condition"，并"adjust the cadence over time"。

- 判据不是"多久跑一次"，而是**是否需要 running context**：需要 prior decisions/preferences 却按 scheduled 从零起 → 丢上下文；不需要 context 却硬回线程 → 空转。

**编译**：`check_automation_mode` 三维 `need_running_context / returns_to_thread / fresh_workspace`。`need=yes` 但 `return=no` → `CONTEXT_LOST`；`return=yes` 但 `need=no` → `EMPTY_THREAD`；带 context 回线程 → `THREAD_OK`；无需 context 从零起 → `SCHEDULED_OK`。

---

## 3. 本仓实现：Goal-Verifier Loop 承接层

**文件**：`svagent/goal_verifier_loop.py`（前缀 `gvl_`，纯只读）。
**入口**：`_LAZY` 注册 `goal_verifier_loop_live_regression`（__init__.py SHA `8a1c9868`→`b476d129`）。
**预注册**：`prereg_goal_verifier_loop_20261201.json`，`digest_of_pre_fields=6fd1a297…` 实现前锁定、回填前后全等。

编译纪律（四机制共用）：
1. 语义枚举 `yes/no/partial` + verifier 白名单；**字面串一律 flag**，不进内容判定（避 brittle 根因）。
2. R0–R5 按优先级**短路返回**，不事后加权（防 Goodhart）。
3. 只判"声明是否自洽可分类"，不承诺真的有效（存在≠有效性，KB-RSI07）。
4. 真实目录扫描用**动态守恒**（三分类之和==目录实际数；append-only 增长自动纳入），不 hardcode 快照。

### 3.1 可证伪与负向自咬（现场实测）

| 检查 | 结果 |
|---|---|
| `falsifiable_value_check` | `GVL_VALUE_CONFIRMED`（扫描守恒 / 分类正确 / 已知 GOAL 在列 / 总数>0 全绿） |
| `negative_injection` | `GVL_NEGATIVE_DETECTED__POSITIVE_OK`（越权 / 混淆通道 / 无验证愿望 / 上下文丢失 + 四机制 literal flag 全检出） |
| `positive_control` | `GVL_POSITIVE_OK`（goal/steer/queue/draft_held/ratified/thread/scheduled 七类正当样本不误报） |
| `live_regression` | `GVL_GREEN` 6/6 |

### 3.2 一处值得记的"发现而非 bug"

扫描总数从取证的 142 变成验收时的 143——因为本轮新增的 prereg 自身 `accept` 含机械锚点，被 M1 判据正确识别为第 3 个 GOAL。这**不是漂移**：动态守恒判据（`known_goals_detected` 用"存在即检查"、总数用目录实际数）使这种合法增长自动被吸收。若用硬编码快照（如"必须恰好 2 个 GOAL"），这里又会像 §4S253 的 EKF 那样 self-bite——本轮从设计上规避了。

---

## 4. 守恒与边界验收

| 项 | 值 |
|---|---|
| gvl 专项测试 | **37 passed** |
| 全量 pytest | 见 §4S254 落账（原 2845 + 37 专项，守恒同步未丢测试） |
| selfcheck | `LIVE_SELFCHECK_GREEN` total **89→90** / no_contract **33→34** / viol 0 |
| 盲区 | **87/87/87 → 88/88/88**，`unregistered=()` `ghost=()` |
| 冻结字节 | 8 件零漂移（kernel/baselines/constitution/mechanism_selfcheck/cav/pcc/ekf/evidence_quality_audit） |
| 判定态 | verdict `GAP_INCONCLUSIVE` / consumed False / is_gate False / Ambient 0 未动 |
| token 扫描 | 0 命中（负向注入假 PAT 可检出） |
| 出域 | 零出域，未推送 GitHub（出域授权仅限 §4S250 那轮） |

---

## 5. 价值递减的诚实评估

按原文精神与论文 null-result 警示，如果本承接层不改变任何具体决策，它的边际价值接近"无增量加层"。它实际改变的是：

1. **让"愿望 vs 目标"可分**：一个 prereg 的完成声明没有机械 verifier，现在有机器可判的标签，而不是靠人读。
2. **让"通道混淆"可拦**："改现在"和"改下一步"被混成一句时，有 flag 而非静默执行。
3. **让"越权外发"可拦**：无人类裁定即外发，有机器码 `AUTONOMY_OVERREACH`。

它**不自动修复**任何一项（补 prereg 完成线、真正加 verifier、改成人类裁定）都需另行授权。它让漂移与缺口**可见**，这是本仓一贯的价值定位。
