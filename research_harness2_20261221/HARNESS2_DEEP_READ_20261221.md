# Harness² 深读报告（递归 agent harnessing，§4S756）

> 一手源：arXiv:2610.14224v1《Harness²: Recursive Agent Harnessing for an Open World》(Ruiyao Xu, Yanfei Chen, Zhongying CuiZhu, Bhavana Dalvi Mishra, Yifei Ming, Han Yu, Rujun Han, Chen-Yu Lee, Tomas Pfister；Google Research；2026-10；cs.AI/cs.LG；Apache 2.0)
> 代码库：https://github.com/google-research/harness2
> 本地一手取证见 `sources.json`（abs.html 42355B/`e86683bb`、full.html 1212816B/`4d450b6f`、GitHub README/docs 三份原始字节 SHA256）、`ABS_2610.14224.txt`、`FULL_TEXT.txt`（111924 chars）、`anchors_final.json`（20/20 本地字节回验）。
> prereg `c60fabb5` 编译前锁定（探针文件当时不存在，已现场核验）。

## 0. 立场与边界（先立后读）

只借**结构诚实纪律**，不背书任何实验数字（11.5pp WorkBuddy-Bench / 4.5pp JobBench / 11.8pp LAB / 4 model-harness 配置，按 KB-RSI07 折价）。论文自述的边界必须如实带出：
- 开世界任务在设计期未见、测试期新颖，**没有 ground-truth verifier** 可靠指导在线 harness 编辑；
- RSI 过程高度任务特定，**难以泛化**到新场景；
- 存在 **executor 与 editor 是同一个模型** 的设置（自评同构风险）；
- 性能增益是在特定 benchmark / 配置下的观测，本质是 **test-time scaling study**，不是普适保证；
- K=8 组件是在 AHE file-level 分解基础上扩展的一项。

本探针只做防御性诚实审读，不产出任何攻击，不证明任何系统真的"无金标也能可靠改进"。终裁权在用户。

## 1. 核心命题

Harness（harness）是环绕模型使其能作为 agent 行动的系统：prompts / tools / memory / skills / orchestration。Harnessing 是优化这个系统的过程。Harness² 在**模型权重固定**前提下，连接两层递归：

- **Task-level recursion**：用对比式 **Propose–Probe–Compose** 步骤精炼当前任务的执行 harness——提出编辑、在 matched conditions 下测试效果、只组合被 behavioral contrasts 支持的改动；无需 ground-truth verifier。可通过 parallel（并行探索多候选）或 sequential（逐次迭代）扩展。
- **Harnessing-level recursion**：从上述 task-level 探索中提取经验，更新一个持续的 **improvement harness**；后者**不直接继承**前一执行 harness，而是选择性保留可复用组件与"何时/为何有效"的 lesson，指导未来任务的提案与组合。

## 2. 六维纪律（逐字锚定）

### 2.1 FROZEN_WEIGHTS_EDITABLE_HARNESS — 权重冻结，harness 可编辑
- 锚点：`"a model with frozen parameters"`；`"K = 8"`。
- 定义：`ℳ` 是权重冻结的模型；harness `ℋ=(c¹,…,cᴷ)` 由 K 个可编辑组件构成，与 `ℳ` 组合成 agent 而不改权重。
- 失实模式：声称改了权重 / 把组件当权重 / 无组件分解 / 声称权重编辑。
- 本仓同构：冻结五件套（字节锁，等价"权重"）不可改；svagent 探针与能力层是"可编辑 harness 组件"。

### 2.2 NO_GT_BEHAVIORAL_CONTRAST — 无金标，靠行为对比
- 锚点：`"leaving no ground-truth verifiers to reliably guide online harness edits"`；`"it proposes harness edits, tests their effects under matched conditions, and composes changes supported by behavioral contrasts"`。
- 定义：提案→在 matched conditions 下测效果→只组合被行为对比支持的改动。这是"无金标也能改"的关键，不是自封。
- 失实模式：伪造金标 / 无 matched 条件即宣称可靠 / 无行为对比 / 改动无证据支持。
- 本仓同构：一手源、Behavioral contrasts 而非自封 GREEN、首红短路、对照探针。

### 2.3 TWO_LEVEL_RECURSION — 两层递归
- 锚点：`"Task-level recursion refines the current task’s harness"`；`"Harnessing-level recursion then extracts experience from these edits to update a continual improvement harness"`。
- 定义：task-level 精炼当前执行 harness；harnessing-level 提取经验更新持久化 improvement harness。二者不同——后者不继承前者。
- 失实模式：只做单层 / 把 improvement 等同 executor / 无 improvement harness / 无经验提取。
- 本仓同构：执行层不改判定；账本 append-only 沉淀经验（harnessing-level）。

### 2.4 EVIDENCE_SUPPORTED_RETENTION — 证据支持的保留
- 锚点：`"this improver selectively retains reusable components and lessons about when and why they worked"`；`"proposes invariant and"` / `"domain-specific harness edits"`。
- 定义：improvement harness 选择性保留可复用组件与"何时/为何有效"的 lesson；区分 invariant 与 domain-specific 编辑。
- 失实模式：全盘继承 / 无"何时为何"理由 / 无 invariant/domain 区分 / 无选择性。
- 本仓同构：证据链、一手/二手分级、自洽≠有效、prereg 先锁。

### 2.5 EIGHT_COMPONENTS — 八组件枚举
- 锚点：`"K = 8"`；`"a system prompt"`；`"guardrails, memory, skills, tool guidance, scripts, subagents"`（+ middleware plugin）。
- 定义：system prompt / guardrails / memory / skills / tool guidance / scripts / subagents / middleware plugin 共八组件，每个挂为文件。
- 失实模式：漏组件 / 篡改组件集 / 无枚举 / 藏额外组件。
- 本仓同构：受控枚举、六字段边界固定。

### 2.6 SELF_EVAL_DISCLOSURE — 自评风险披露
- 锚点：`"model serves as both executor and editor"`；`"Across three professional benchmarks and four model-harness configurations"`。
- 定义：承认 executor=editor 同模型自评风险；增益是在特定 benchmark/配置下的观测（test-time scaling study）。
- 失实模式：隐瞒自评同构 / 把增益当普适保证 / 无 benchmark 边界 / 无 scaling 限定。
- 本仓同构：不自封 L3/L5、终裁权在用户、KB-RSI07 折价、负面断言覆盖律。

## 3. BIA 去重（genuine gap）

论文号 `2610.14224` 全仓零命中；`Propose–Probe–Compose` / `improvement harness` / `composer` / `reflector` / 八组件 / 两层递归全仓零命中。`harness2` 仅 2 处是 deepseek-harness bibtex 噪声。

近亲探针逐行核对：
- `evolution_frameworks_gate`：用户图文二手概括"Harness² 没金标也能改"，H1 决策链只编通用/领域层分离+多 Trace 汇总，**不判**一手 PPC 三阶段/八组件/两层递归/自评披露；
- `harness_distill_gate`（2026-12-15 meta 博客）：判 harness distillation/internalize weights；
- `ambient_authority_confinement_gate`（2612.07857）：判 learned lesson 跨上下文泄露；
- `evaluator_evolution_honesty_gate`（2612.02431）：判评估器演化诚实性（声明式对照先行）；
- `harness_adapter_condition_probe` / `harness_agent_native_contract`：分别判 adapter 配置条件增益 / agent-native 六元组契约。

均不判本六维组合 → **genuine_gap**。

## 4. 探针纪律

候选探针 `svagent/harness2_recursive_harnessing_gate.py`（H2）：六维受控枚举（每维 1 ok + 4 失败码，24 模式）、真 bool、字面串/整数/None/bool 伪装 → `H2.INVALID_INPUT` flag、R0-R6 短路首红、flag `H2_RECURSIVE_HARNESSING_SCORED` 不自封 GREEN、不注册 `_LAZY`、无 `live_regression`（用 `live_checks`）、纯内存、AST 证实无网络/IO/spawn token。只判声明结构自洽，不证明任何系统真的无金标可靠改进、真两层递归、真证据保留、真八组件。不进 verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5。
