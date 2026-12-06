# Lilian Weng 博客精研与借鉴（2026-12-06）

> 来源：Lil'Log（lilianweng.github.io），Lilian Weng 技术博客。一手取证：curl 直取三篇 HTML 原文落 artifact 目录，BeautifulSoup 转纯文本，逐段 Read 原文行号引用；不采信二手摘要。
> 边界：本轮只把博客中**本仓判据族尚未覆盖的可操作结构纪律**固化为只读探针+测试；不改权威态/门禁/判定，不实现在线 harness 搜索，不推送。终局裁定权在用户。

## 一、检索范围与取舍

| 项 | 取证结果 |
|---|---|
| 全清单 | 首页 10 篇 + page2 10 篇（2021–2023）+ page3 10 篇（2019–2021），共 30 篇 |
| 排除（通用教材） | page2/page3 的 Transformer/Diffusion/RL/SSL/NAS 等为通用深度学习教材，与本仓判据族无关 |
| 排除（仓内已覆盖） | Scaling Laws、Why We Think、Extrinsic Hallucinations、Adversarial Attacks、Prompt Engineering——幻觉/对抗/提示注入主题仓内已有机制族覆盖 |
| 排除（已精研近邻） | Reward Hacking 的 positional bias/self-bias/conflict rate（仓内 `gauge_ranking_validity_probe`/`stability_agreement_probe`/`judge_information_set_probe` 已覆盖） |
| **选定精研** | **Harness Engineering for Self-Improvement**（2026-07）为主，辅以 LLM Powered Autonomous Agents（2023-06）的 Reflexion 失败判据、Reward Hacking（2024-11）的 evaluator 观察 |

## 二、一手取证要点（锚定原文行号）

### 1. Harness Engineering for Self-Improvement（主精研）

- **定义**（原文）："A **harness** is the system surrounding a base model that orchestrates execution and decides how the model thinks and plans, calls tools and acts, perceives and manages context, stores artifacts, and evaluates results."
- **与早期 agent 框架的区别**："agent = LLM + memory + tools + planning + action"，harness 额外包含 "workflow design (e.g. loop engineering), evaluation, permission controls, and persistent state management"——更接近运行时与软件系统设计。
- **ACE（Agentic Context Engineering，§Context Engineering 行175/185）**："context as an evolving playbook rather than an increasingly lengthening prompt"，三组件 Generator/Reflector/Curator 维护 `(identifier, description)` 条目；关键设计 "the curator does not rewrite a full prompt blob. It instead outputs a collection of structured, itemized bullets ... merged into a structured context logbook with deterministic logic. The context items are refined and deduplicated periodically."——目的是 "prevent context collapse and brevity bias during iterative rewrites"。
- **Future Challenges 七条**（行531–556）：弱评估器、上下文/记忆生命周期、**负结果**、多样性坍缩、reward hacking、长期成功、人的角色。其中第 3 条（行540–541）："LLMs ... may be bad at deciding when to abandon a hypothesis, report a negative result, or acknowledge a failure ... A research harness should make failed attempts easy to preserve, as learning from failure is the best way to trim down the task search space."
- **evaluator 位置**（行550）："The evaluator and permission control should likely sit outside the loop that evolves harness, with held-out tests, trace audits, and human review at decision points"——与本仓"判定权在用户、不自封 L3/L5"同构。
- **harness vs 核心智能**（行 "Harness Layer vs Core Intelligence?"）：预测近期 RSI 路径是 harness 工程演进为 meta-methodology，且"目标/约束/上下文/评估的指定需求不会消失"——与本仓"判据是描述性工具、不自封判定权"呼应。

### 2. LLM Powered Autonomous Agents（辅助）

- Reflexion 的 heuristic 双失败判据（行96）："Inefficient planning refers to trajectories that take too long without success. Hallucination is defined as encountering a sequence of consecutive identical actions that lead to the same observation in the environment."——可机器化的 trajectory 判据，但仓内 `research_governance_integrity` 范畴已覆盖，本轮不重复造轮子。
- Challenges（行495–503）：有限上下文、长程规划与任务分解、自然语言接口可靠性——均已被本仓判据族或近期外部精研覆盖。

### 3. Reward Hacking in RL（辅助观察）

- Hacking the Evaluator（行342–383）：LLM-as-grader 的 positional bias（"conflict rate" 定义为交换候选位置后评判不一致的比例）、self-bias（模型偏好自己输出）、MEC/BPC/HITLC 校准——仓内已有 judge 族覆盖，本轮仅作旁观确认，不重复实现。

## 三、严格去重结论（真缺口）

逐概念 Grep 全仓 `svagent/*.py`（341 探针）+ 159 份 `*_DEEP_READ_*.md`：

| 候选概念 | 去重结果 | 处理 |
|---|---|---|
| positional bias / self-bias / conflict rate | `gauge_ranking_validity_probe`、`stability_agreement_probe`、`judge_information_set_probe` 已覆盖 | 不重复 |
| Reflexion 连续相同动作判据 | 仅 `RESEARCH_GOVERNANCE_INTEGRITY` 报告提及，无独立探针但属其范畴 | 不重复 |
| context collapse / brevity bias / 整块重写 | **全仓零命中** | → 探针 CCG |
| `(identifier, description)` 增量条目 + 确定性合并 | **全仓零命中** | → 探针 ICMG |
| negative results / failed attempts 结构性保存 | 仅 `improvement_memory`（predicted↔observed）、`memory_consolidation_governance_honesty`、`task_retrospective` 近邻，对象不同 | → 探针 NRP |

## 四、固化的三个只读探针

| 探针 | 对应博客纪律 | 三个 check | selfcheck |
|---|---|---|---|
| `context_collapse_guard.py` (CCG) | ACE：防 context collapse/brevity bias、不整块重写 | `check_no_full_blob_rewrite` / `check_brevity_bias_guarded` / `check_context_bounded` | 16/16 |
| `incremental_context_merge_gate.py` (ICMG) | ACE：`(identifier, description)` 条目、确定性合并、周期去重 | `check_item_identity_stable` / `check_deterministic_merge` / `check_periodic_dedup` | 16/16 |
| `negative_result_preservation.py` (NRP) | Future Challenges §3：失败尝试易保存、放弃决策记账、负结果不抹除 | `check_failed_attempt_preserved` / `check_abandon_decision_recorded` / `check_negative_not_discarded` | 15/15 |

**统一骨架**：受控枚举 `mode` + 真 bool；字面串/整数伪装 → `*.INVALID_INPUT`（`blocked_at="mode/bool"`）；违规命中专属码 + `blocked_at` 短路；六字段固定边界；flag 仅 `*_PROBE_SCORED` 不自封 GREEN；不注册 `_LAZY`、不定义 `live_regression`（用 `live_shots`）；中文锚点集中 `_A`。

**互补性**：CCG（不整块重写）与 ICMG（条目级确定性合并）是 ACE 的两个不同侧面；NRP（失败假设留存供剪枝）与 `improvement_memory`（预测证伪）对象不同。三者与仓内近邻均不构成重复造轮子。

## 五、诚实边界

1. **存在≠有效性**：只固化结构纪律为可检查判据，不承诺真有 ACE context 引擎、MCE 双层优化、Meta-Harness 代码搜索或失败保留流程在跑（KB-META01/KB-RSI07）。
2. **不实现在线搜索**：MCE/Meta-Harness/AFlow 的实际 harness 优化依赖真实执行环境与在线 rollout，本仓无此运行时，不假装实现。
3. **不代码化"人"的意愿**：NRP 不代码化"何时放弃假设"的心理判断，只判结构纪律。
4. **既有基线问题如实记录**：锁前基线既有失败（Safari 三轮 append 未同步权威态等）非本轮引入；按"不碰权威态/判定/门禁"授权不动冻结字节 `5f7a2584` 与历史锚点。本轮验收口径 = 新增测试全绿 + 冻结基线字节未变 + 既有失败数不增加，不谎称全量零失败。
5. **冻结基线全部守住**：`b7a34ffd95bb` / `5f7a2584` / 自检 `LIVE_SELFCHECK_GREEN 100/0` / 盲区 `98/98/98` / `_LAZY=279` 全程未变。prereg `1a86fbba…` 先于任何代码落锁，锁前五文件全 ABSENT，prereg_integrity 113→114（+1，drift=0）。
6. **推送**：未推，留用户裁定。远端 HEAD 已被心跳看门狗自动任务推进到 `d746b94b2688`（上轮 §4S523 推送后），本轮只记录不追平。

## 六、参考

- Weng, Lilian. "Harness Engineering for Self-Improvement". Lil'Log (Jul 2026). https://lilianweng.github.io/posts/2026-07-04-harness/
- Weng, Lilian. "LLM Powered Autonomous Agents". Lil'Log (Jun 2023). https://lilianweng.github.io/posts/2023-06-23-agent/
- Weng, Lilian. "Reward Hacking in Reinforcement Learning". Lil'Log (Nov 2024). https://lilianweng.github.io/posts/2024-11-28-reward-hacking/
