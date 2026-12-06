# Trajectory 分析文章研读并借鉴（一手精读 + 严格去重 + 三只读探针）

> 日期：2026-12-06　任务：用户「请研读并借鉴: https://mp.weixin.qq.com/s/v-TmU51TCrnzBOIso9PLBw」
> 纪律：一手取证、严格去重、prereg 先锁后改、只读探针、四文档显式定稿、manifest 定稿、全量 pytest；推送留用户裁定。

---

## 一、一手取证（文章本体，个人经验非对照实验）

| 项 | 事实 |
|---|---|
| 标题 | 《别只盯着Reward：RL训练的真相藏在Trajectory里》 |
| 公众号/来源 | 机器学习算法与自然语言处理（MLNLP）转载，来源「青稞AI」 |
| 作者 | Jiaqi Wang（香港中文大学博士生） |
| 发布 | 2026-12-06 00:07 吉林 |
| 性质 | **个人 RL post-training 实习经验分享，非论文/非对照实验**，无自报性能数字；文中唯一技术线索是作者提到「on-policy distillation（TCoD）」研究，未给一手链接，不追不猜 |

**折扣口径**：全文是作者经验判断与机制假设（「100 次搜索 vs 10 次 reward 相同」「GRPO 组内全 loop 致 advantage≈0」「重复自我强化」等），按 **KB-RSI07 / KB-META01 不采信为普遍规律、不映射任何判定、不承诺真有 RL 训练在跑**。「会看数据的下一步是会指挥 agent 看数据」作者自述「可能也是一种 RSI」——仅作线索，不调用本仓 RSI 权威口径。

**核心命题（逐字锚点）**：
> "reward 曲线只能告诉我们结果发生了什么变化，却无法完整反映模型在训练过程中究竟做了什么。"「Reward 反映最终结果。Trajectory 反映模型实现这个结果的具体过程。」

---

## 二、逐字精读：八个机制

### 1. 两层审计体系
> "第一层是自动化的 metric 检查。它的主要作用不是直接诊断问题，而是持续监控训练状态，帮助我们判断什么时候需要进一步查看 trajectory。"「两层审计：指标负责『该不该看』，轨迹负责『看到了什么』。」
- 触发指标四类：**Length**（token length / step 数 / total length）、**Reward**（total / format reward）、**Error**（timeout / token budget exceeded / 运行错误）、**Thinking**（think token 占比 / 重复模式）。
- 指标只缩小排查范围，不直接给结论。

### 2. 稀疏 reward 下行为质量不可见
RLVR 中一条 coding trajectory 几百 step、几十次工具调用，最终 reward 只有 0/1。「一个 agent 用 100 次搜索找到关键文件，另一个只用 10 次……reward 完全相同」，但后者更高效。reward-only training 不约束中间行为质量。**这是本仓已完整覆盖的锚点（见 §三），不重建。**

### 3. 四阶段 bad pattern 框架
**Search/Localization → Planning → Execution → Verification**（非严格线性，可回退）：
- Search：无边界重复 grep，无搜索假设、不利用前面结果；
- Planning：过早锁定假设（认定 caching 却不查 cache invalidation/并发/状态同步）、方案不完整缺边界条件；
- Execution：反复改空格 `x=1` / `x = 1` / `x= 1`，「一直在行动但没推进任务」；
- Verification：**「模型完成了自己认为正确的验证，并不等于任务在真实环境中已经正确完成。」** happy-path test 过不代表边界 bug 修复。

### 4. Loop 两类 + 三类危害（本轮唯一完全零覆盖）
- **Token-level loop**：反复输出相同 token/短语；「文本重复并不直接等于 entropy collapse，要判断熵下降还需结合 token-level entropy 和生成分布」。
- **Tool-level loop**：单步看每次工具调用都合理，连起来看「一直在原地打转」。
- 三类危害：① 中间行为无约束（reward 相同无法区分高效/低效）；② **GRPO 组内所有 rollout 同 loop 且 reward 全同 → advantage≈0，无 policy-gradient 信号**；③ 重复模式自我强化（是否伴随 entropy collapse 需实测）。
- **关键克制**：「并不是所有 loop 都意味着严重问题……判断 loop 是否有害不能只看它是否存在，还需结合频率、持续时间、信息增益和变化趋势。」

### 5. 归因是排查方向，非因果结论
> "这些映射更多是排查方向，而不是直接的因果结论。"
同一现象（大量 timeout）可能来自任务过难 / 重复探索 / KV cache / 并发配置 / inference engine；「模型能力不足和环境问题在 reward 曲线上看起来完全一样，但解法截然不同」。

### 6. Intervention 闭环
> **Metric Monitoring → Trajectory Inspection → Diagnosis → Intervention → Verification**
改完须在相同或可比较任务分布下重 rollout，检查 success rate / token consumption / error rate；且须防「减少重复搜索却让困难任务过早停止」的新问题。

### 7. 同题不同 checkpoint 对比
reward 0→1 不够，要看是否真学到新策略（更快找关键文件 / 减少无效搜索 / 更合理验证）；须控制任务分布与采样条件，避免把任务难度或 rollout 配置变化误认为能力提升。

### 8. hypothesis-driven vs open-ended + 人指挥 agent
> "如果 prompt 中已经包含了明确的先验假设，agent 可能只会寻找我们预期看到的问题，而忽略其他没有被提前指定的异常。因此……有必要保留 open-ended audit。"
> "人负责提出问题、判断证据和决定下一步行动，agent 则帮助扩大检查范围、整理信息和发现潜在异常。""最终的归因仍然需要回到具体证据，而不是直接接受 agent 给出的解释。"

---

## 三、严格去重划界（全仓 315 探针 + 352 测试 + 全部文档/账本）

| 锚点 | 判定 | 依据 |
|---|---|---|
| 2 稀疏 reward 行为质量不可见 | **已完整覆盖，不重建** | `shortcut_supervision_probe` / `trajectory_paired_discrimination_probe` / `goodhart_internalization_probe` / §4S507 `skill_shaping_fidelity` / §4S509 `efficiency_penalty_ordering` |
| 3 四阶段 bad pattern | **部分重叠，框架不单建** | `plan_step_conflation_probe`（计划不可靠 vs 执行错误）/ `evidence_acquisition_probe` / `diagnose_intervene_probe` / `loop_closure_probe`；四阶段维度并入 RLQ 不单建 |
| 5 归因非因果 | **部分重叠，文档沉淀** | `failure_causal_identifiability` / `safeguard_scope_misread` / `error_first_attribution` |
| 6 Intervention 闭环 | **部分重叠，文档沉淀** | `diagnose_intervene_probe`（placebo 阴性对照）/ `plan_step_conflation_probe` |
| 7 checkpoint 对比 | **部分重叠，文档沉淀** | `capability_release_gate` / §4S503 三探针 / `rsi_claim_audit_honesty` / `recursive_gain_probe` |
| 8 hypothesis-driven 一侧 | **部分重叠，取真空缺截断面** | `taxonomy_grounded_hypothesis` 恰是 hypothesis-driven 一侧；「open-ended 通道 + blindspot 披露 + 归因回证据」零命中 → 建 OEA |
| 1 两层审计触发 | **真空缺 → 建 TAT** | `metric_diversity_gate` / `monitorability_probe` / `dual_channel_monitor` / `confidence_stratified_audit_probe` 均无「metric 只判该不该看 → 触发轨迹审计」层间分工 |
| 4 Loop 两类三类危害 | **完全零覆盖 → 建 RLQ** | 全仓 `entropy` 仅 cross-entropy/no_entropy flag，`GRPO` 仅注释，`advantage` 非 RL loop；`loop_closure_probe` 是 agent 环闭合、`redteam_robustness_honesty` 是 mode collapse，对象不同 |

---

## 四、三只读探针（真空缺落地）

| 探针 | 核心判据（逐类反向注入） | selfcheck | live_shots |
|---|---|---|---|
| `rl_loop_quality_gate.py`（sha8 `9c29316d`） | token/tool-level loop 分类（禁文本重复=entropy collapse）/ 熵坍缩须 token-level entropy+生成分布证据 / GRPO 组内同 loop 同 reward 须识别 advantage≈0 / 自我强化须查趋势 / 禁「存在 loop 即有害」一刀切 | 28/28 | RLQ_LIVE_GREEN |
| `trajectory_audit_trigger_gate.py`（sha8 `238e2d83`） | metric 只判「该不该看」禁直接诊断 / 触发指标声明（length/step/reward/error/think）/ 异常须触发轨迹审计并留痕 / reward 上涨也查 shortcut / 异常→可能原因非因果 | 27/27 | TAT_LIVE_GREEN |
| `open_ended_audit_gate.py`（sha8 `c4467adc`） | 先验假设 blindspot 披露 / 保留 open-ended 通道 / 归因回到证据不接受 agent 解释 / 人决策 agent 只扩范围 / 不自封门禁 | 29/29 | OEA_LIVE_GREEN |

三探针共同纪律：受控枚举 mode + 真 bool；字面串/整数伪装 → `INVALID_INPUT`；中文锚点集中 `_A`；`blocked_at` 短路不事后加权；六字段固定（`verdict_unchanged=True` / `consumed=False` / `is_gate_verdict=False` / `ambient_still_zero=True` / `enters_verdict=False` / `never_self_declare_L5=True`）；flag 仅 `*_PROBE_SCORED` 不自封 GREEN；**不注册 `_LAZY`**、不定义 `live_regression`（用 `live_shots()`）。测试 `tests/test_trajectory_audit_20261206.py`（sha8 `809629fe`）33 项逐类反向注入 + 守卫 + 六字段 + 不注册 + 锚点 + prereg 回读全过。

---

## 五、可迁移借鉴（结构纪律，不采信经验为规律）

1. **层间职责分离** → metric 触发、trajectory 解释：对应本仓「自动化门禁只判该不该放行，终局裁定权在用户」，指标/GREEN 不等于诊断结论。
2. **"并非所有 loop 有害"的克制** → 一刀切判据要配频率/持续/信息增益/趋势四维，正好对应本仓「存在≠有效性 KB-META01/KB-RSI07」与 flag 不自封 GREEN。
3. **GRPO advantage≈0 的机制** → 当组内信号全同时，聚合指标看似稳定但学习信号为零；对应「盲区自检」——registered==defined 不代表真覆盖。
4. **归因仅排查方向** → 同一 reward 曲线形态可来自能力/数据/环境/Infra，须回到证据；对应本仓「证据锁 + 一手取证 + SHA 留痕」。
5. **hypothesis + open-ended 双通道** → 先验审计有确认偏误盲面，须保留开放审计并让人据证据决策；对应「反向注入测试 + 严格去重 + 用户最终裁定」。

---

## 六、诚实边界

- 文章为**个人实习经验分享，非对照实验**；全部机制描述与数字假设不采信为普遍规律、不承诺真有 RL 训练在跑（KB-META01 / KB-RSI07）。
- 作者自述「也是一种 RSI」仅作线索，不调用本仓 RSI 权威口径、不自封 L3/L5。
- 未改权威口径 / 门禁 / 判定；工程经验类比不证成 AI 设计（KB-STRUCT05）。
- 四冻结锚点全等（`2cd9fdbe` / `46a99d2c` / `fadd8e7b` / `38de9b64`）；冻结哈希前 2400 行 `b7a34ffd95bb` 不变；盲区 98/98/98、自检 100/6/0、`_LAZY` 279 均未变；生产级复审未重跑，不宣布生产放行。
- 终局裁定权在用户；推送与否留用户裁定。
