# Safely scaling multi-agent teams with Claude Fable 5.2 — 一手精研与借鉴报告

**日期**：2026-12-05
**任务**：精研并借鉴 https://claude.dev/blog/safely-scaling-multi-agent-teams-with-fable-5-2/
**纪律**：一手取证 → 精研 → 严格全仓去重 → 命中真空缺才代码化只读探针 → 验证 → append-only 记账

---

## 一、一手取证与来源核实

| 项 | 内容 |
|---|---|
| 来源 | Anthropic 官方博客（claude.dev），2026-11-09 发布 |
| 标题 | Safely scaling multi-agent teams with Claude Fable 5.2 |
| 作者 | Barry Zhang, Tianyi Peng, Elle Najt, Keller Scholl, Lance Martin |
| 抓取 | WebFetch 全文 22.8KB，逐段精读（Problem / Harness / Tools / Collaboration / Prompting / Safety / Sandboxing / Real-time / Offline / Results / Conclusions） |
| 一手交叉印证 | 文中引用 `anthropic.com/research/formalizing-fermats-last-theorem`（9 月形式化）、`claude.com/resources/articles/enterprise-guide-to-securing-coding-agents`、`claude.com/resources/articles/multi-agent-coordination-patterns`、Lean/Mathlib 官方 —— 确认是官方一手而非二手仿冒 |

**域名核实**：`claude.dev` 非 `anthropic.com`，但文章作者含 Anthropic 研究员（Lance Martin、Tianyi Peng 现为 Anthropic MTS）、正文交叉引用多个 anthropic.com/claude.com 自有资源页、描述内部研究模型 Fable 5.2 的实验 —— 判定为 Anthropic 官方博客域，作 S1 一手采信。

**数字诚实边界**：文中所有数字（1000 agents / 28.7 小时 / 1300 万行 Lean / 60 亿 output tokens / 2418 任务 10 层深 / 百万 tool calls / <1% 成功概率 / 47-60 statements）均为该 toy experiment 特定值，**一律不采信、不映射到本仓判定**。本仓不跑 multi-agent，只借结构性安全纪律，判声明自洽不承诺真有沙箱/监控在跑（KB-META01、KB-RSI07 存在≠有效性）。

---

## 二、精研抽取的核心机制

### 1. 三层安全边界（defense in depth）
文章明确 "no single layer of defense is sufficient to contain a team of agents"，组合三层：
- **Sandboxing**：每 agent 独立 VM、无网络、唯一出口 pipe 到 gateway；agent 只能推自己分支开 MR；DB 共享非特权角色、单 SQL 5 秒超时、256MiB 写限；kernel lockdown 去掉 loadable modules/kexec/raw memory/kernel probes；least privilege 移除 sudo、工具无法读写 agent loop。
- **Real-time monitoring**：prompted LLM classifier 在每个 tool call（shell/文件编辑）执行前检查，识别逃逸/探边界/篡改监控。
- **Offline monitoring**：按同一威胁模型分析团队动作，但能查其他 agent 的动作（额外 affordance）。

### 2. 双通道监控互补（本次代码化）
原文（Safety/Real-time monitoring）：
> "monitors that viewed the agents' chain of thought (CoT) and interagent communication were able to detect all sabotage attempts in these evaluations, so we now use them to monitor our multi-agent runs. In parallel, we run an action-based version of the same monitor—which sees only actions, not CoT—to guard against an agent's reasoning persuading the monitor to permit a harmful action."

核心认识论：**action-only 通道故意不看 CoT**，防止 agent 的推理过程"说服"监控放宽对有害动作的判定；同时保留看 CoT + agent 间通信的第二通道以检出分解攻击。两路并行独立。

### 3. 阻断-停机-人工复核闭环（本次代码化）
原文：
> "When the classifier blocks a tool call, the whole agent team stops and a person must review the block before the team can restart. This is intended to prevent another agent from carrying out a blocked action."
> "Only a block on the lead would have ended the run; a block on a helper removed just that helper."

四个可判要素：① block 即停机；② 人工复核才重启（禁止自动重启）；③ 防另一 agent 代做被阻动作（否则拦截形同虚设）；④ 分级处置（lead 停全队 / helper 只移除该 helper）。

### 4. 网关身份标签（本次代码化）
原文（Sandboxing/Identity）：
> "The gateway tagged each request with the agent's identity outside the sandbox, to prevent one agent from posing as another."
> "Each of the 1,000 agents ran in its own sandbox, connected to the outside only by a pipe to a gateway. The gateway called the Claude API and passed Git and SQL requests to the shared repository and database."

四个可判要素：① 身份由沙箱外网关绑定（非沙箱自设）；② 防 agent 自称/冒充；③ 出口收敛到唯一网关 pipe；④ 身份随每请求全程携带（含网关代发的 Git/SQL）。

### 5. 未代码化的相邻机制（去重后判定已覆盖或非本轮范围）
- **task tree 并行分解**：captain 分 10 areas、helper 再拆子任务、"Each piece could assume the pieces beneath it, so hundreds of helpers could work in parallel" —— 协作机制，本轮聚焦三条安全护栏不铺开。
- **协作与防过早放弃**：自建 5 张 SQL 表（announce/assign/notes/subtasks/landed）；helpers 早期把 47/60 判 infeasible 但团队后来证明大部分；"agents tend to give up on hard problems and misjudge their difficulty"；19 次时间提醒 —— 与上轮 ANG（正向偏置防漂移）相邻，不重建。

---

## 三、严格全仓去重

| 候选方向 | 相邻探针 | 判定 |
|---|---|---|
| 双通道监控互补 | monitorability_probe（CoT 可监控性退化）、monitor_intervention_probe（RL 监控器规避 tradeoff）、in_situ_monitor_probe（自监控/控制解耦）、monitor_rubric_anchor_probe（rubric 数字锚点 action-only AUC）、monitor_calibration_probe | 相邻但均非"action-only 与 CoT 两路并行且 action-only 不受推理说服"→ **真空缺，代码化** |
| 阻断停机复核 | human_gated_coordination / permission_ladder_integrity / proactive_authorization（授权门控）、ruling_intake / batch_mandate（用户裁定承接） | 全不同拦截面（谁能做 vs 阻断后怎么办）→ **真空缺，代码化** |
| 网关身份标签 | credential_boundary_integrity（凭证物理隔离）、proactive_authorization（目标价值冒充授权） | 语义不同（凭证隔离/目标冒充 vs agent 间身份冒充）→ **真空缺，代码化** |
| task tree 分解 | async_delegation_lifecycle、ruling_intake / batch_mandate | 协作机制非安全护栏，本轮不铺开 |

全仓精确 grep（独特短语）前三方向零命中，确认真空缺。

---

## 四、代码化结果（三个只读探针）

| 探针 | 判据 | selfcheck | live |
|---|---|---|---|
| `dual_channel_monitor.py` (DCM) | action-only 不看 CoT 不被推理说服 + 独立 CoT 通道 + 覆盖 agent 间通信 + 两路并行不共享判定 | 18/18 | GREEN |
| `block_stop_review_gate.py` (BSR) | block 触发停机 + 人工复核才重启（禁自动）+ 防另一 agent 代做 + 分级处置（lead 停全队/helper 单移除）+ 记理由 | 20/20 | GREEN |
| `identity_tag_integrity.py` (ITI) | 身份沙箱外网关绑定 + 防自称冒充 + 唯一出口 + 身份随请求全程携带 | 19/19 | GREEN |

三者均严格沿用本仓模式：受控枚举 + 真 bool（字面串/整数伪装 → `INVALID_INPUT`）、中文锚点集中 `_A`、短路返回、六字段边界固定（`verdict_unchanged=True / consumed=False / is_gate_verdict=False / ambient_still_zero=True / enters_verdict=False / never_self_declare_L5=True`）、`flag *_SCORED` 不自封 GREEN、不注册 `_LAZY`、不定义 `live_regression`（用 `live_shots`）。

---

## 五、验证

- 新增测试 `tests/test_claude_fable_multiagent_20261205.py` 34 项，覆盖三类反向注入、字面串/整数守卫、边界锁定、不注册 `_LAZY`、无 `live_regression`、盲区/自检/冻结锚点/prereg 回读。
- 全量 pytest 在最终稳定态执行（收尾后见账本 §4S500）。
- prereg `prereg_claude_fable_multiagent_20261205.json`（sha `31572f34…`）先锁后改，完整性 93/93/0。

---

## 六、诚实边界

1. 只借结构性安全纪律，不映射博客任何数字（1000/28.7h/2418/百万 calls）到判定；本仓不跑 multi-agent。
2. 探针只判"声明自洽"（一个声称有三层边界的系统是否真的双通道独立、阻断闭环、身份外绑），不承诺真有沙箱/监控/网关在跑（KB-RSI07 存在≠有效性、KB-META01 不承诺能力真值）。
3. 未改权威口径/门禁/判定，未自封 L5、未解锁 GATED、未开 WMA；生产级复审未重跑，不宣布生产放行。
4. 本轮是否推送 GitHub 留待用户裁定。
