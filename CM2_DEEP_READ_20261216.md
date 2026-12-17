# CM2 深读笔记（2026-12-16）

> **一手取证**：arXiv:2602.12268v2《CM2: Reinforcement Learning with Checklist Rewards for Multi-Turn and Multi-Step Agentic Tool Use》，Zhen Zhang / Kaiqiang Song / Xun Wang / Yebowen Hu 等（UCSB、Zoom、UCF、UCLA、UIC），v1 2026-02-12、v2 2026-02-20。
> 一手源：arXiv HTML v2 全文 428250B，SHA256 `65cbc764…`，落盘 `research_cm2_20261216/sources/CM2_html.html`；纯文本抽取 82674B，SHA256 `6ac3d4fd…`。代码仓仅记录链接 `github.com/namezhenzhang/CM2-RLCR-Tool-Agent`（未下权重/数据/key）。PDF 多次下载超时截断、不可解析，故仅以完整 HTML 全文为一手依据。
> prereg `c169dab9…`、gate_prereg `5aa8d9ff…`，均锁于一手研读后、探针编译前。逐字锚点 16/16（13 raw + 3 normalized）。所有 benchmark 数字按 KB-RSI07 折价，只作机制语义借鉴，不背书为真值。

## 一、这篇论文解决什么

多轮、多步工具调用的 Agent 强化学习有三难：①真实目标多开放式（澄清、语气、建议），**没有可验证奖励**（verifiable reward 不适用）；②多轮×多步 RL 欠探索；③构建可执行的工具环境成本高、难规模化。CM2 的答案：**用 checklist reward 替代 verifiable outcome reward**，并在 **LLM 模拟的 5000+ 工具环境**中训练。

## 二、核心机制

### 1. Checklist Reward 的构造
把每轮的目标行为拆成细粒度 **二元 pass/fail 判据**，每条带结构化元数据（论文 Table 1）：

| 字段 | 含义 |
|---|---|
| Component | 指向原始轨迹的具体片段（evidence pointer） |
| Focus | 判据针对的步骤类型（tool call / reasoning / final reply / tool response） |
| Question | 二元清单问题 |
| Pass/Fail | 通过/失败的明确标准 |
| Strictness | `required_for_next_turn`——是否为进入下一轮的必要条件 |
| Dependency | 该判据是否需先满足其他判据 |
| Weight w | 轮内相对权重，∑wᵢ=1 |

标注方式是**对已有轨迹做事后结构化**（post-hoc），而非从零写起；每条轨迹标注成本约 $0.1。

### 2. 两种粒度解耦——全文最关键的反直觉点
论文定义两个正交维度：**Assignment Granularity**（奖励沿轨迹分配在哪一层：trajectory / turn / step）与 **Criteria Granularity**（评估指标粗细：holistic / fine-grained）。

核心结论一句话：**"Sparse in assignment; Dense in criteria"**。
- 直觉上两个维度都变细会给更密信号，但实证发现：环境固有噪声下，**粗粒度 assignment 训练曲线更稳**，细粒度 criteria 提供任务特定指导。
- §5.1：细粒度 **早期提升更快**（step > turn > trajectory），但随训练继续，**细粒度更早且更严重崩溃**，trajectory-level 更稳且持续改善。
- 归因：checklist 把开放式打分变成二元证据化判断，降低了 judge 方差，**但并未消除随机性**（"reduce judge variance … but they do not eliminate stochasticity"）。细粒度下残余噪声更频繁进入优化，被 **group-relative normalization 放大**，产生高方差甚至误导梯度。

### 3. 为什么二元化优于连续打分
§3.3：把 LLM judging 从开放式打分（regression）变成二元、证据支撑的分类式判断，**大幅降低 judge 随机性**——否则连续分数的 **小随机差异会被 per-batch return 或 advantage normalization 放大，改变批内排序，导致不稳定甚至矛盾的梯度**。这正是"判据越细越好"直觉的反例：信号密度↑ 不等于稳定性↑。

### 4. 奖励回填与信用分配
`Dep_{t,c}` 为判据 c 的依赖集合。当判据从 unsatisfied→satisfied 且其依赖在前一状态已满足，才给该步二元奖励；并**回填（backfill）到所有依赖已满足的更早步骤**——但仅用于 step-level advantage。

### 5. 严格门控
每步用 judge 对轨迹前缀+本轮 checklist 逐条打布尔标签；智能体给出本轮最终回复后，**所有 strictness 项满足才发出下一轮用户问题，否则提前终止 rollout**。

### 6. 训练管线与数字
- 数据：Nemotron 310k → 规则过滤 280k → GPT-5 语义过滤 30k → 8k cold-start SFT + 8k 复杂多轮 RL（500 held out）。
- 环境：5000+ 工具，hybrid 模拟（能精确命中则回放记录 I/O，否则 LLM few-shot 模拟）。
- judge/simulator：30B-A3B；轻量 judge 也够用。GRPO，group size G=48（G=48 > G=24，后轮样本更多→advantage 方差更低）。
- 结果：8B Base + 8k RL，比 SFT 高 +8 τ²-Bench、+10 BFCL-V4、+12 ToolSandbox；追平/超越同规模开源基线（含 judge 模型本身）。

### 7. 局限与放大方向（§6）
多 checklist 聚合（平均/多数投票）、对同一 checklist 多次判断做 majority vote、更强 judge、更强 base、更大 group。**当奖励噪声足够低，细粒度 assignment 才可能重新可行**——保留早期快学习而避免早崩。

## 三、可借鉴点 → 编译决策（BIA）

全仓 441 探针，`amplif/normalization/within-batch/finer.granular/sparse in assignment/dense in criteria/噪声放大/信号密度` 关键词 Grep 命中逐个精读，加只读 Explore 独立调查 + 6 个最贴近探针逐行核验（负面断言覆盖律已声明工具与覆盖类）：

| 已覆盖探针 | 判什么 | 为什么不构成本次同构 |
|---|---|---|
| `rl_loop_quality_gate.check_advantage_collapse` | 全 rollout 同 loop→advantage≈0 | 头部明言 GRPO/advantage 零同构命中 |
| `noisy_supervision_probe` | 训练标签泄漏/监控信号隔离 | 非"密度↑经归一化放大→崩溃" |
| `reasoning_stability_noise_probe` | 推理分数 Global/Run Noise 分解 | 非归一化放大与粒度声明 |
| `joint_rubric_interference_probe` | 判据共现集合变化致 verdict 漂移 | 非信号密度-稳定性权衡 |
| `criterion_schema_gate` | 判据对外四类 schema | 非 checklist 元数据/密度声明 |
| `honest_disclosure_gate` | 披露失败+自报折扣 | 非信号密度声明 |

**真空（genuine_gap）**：没有任何探针判"声称提高信号密度/判据粒度→更优训练"时，是否诚实披露**残差噪声经归一化放大、细粒度早崩、二元化降噪、后期稳定性证据**这一结构。与 RVST（规模跃迁）、RVDF（漂移归因）、RVEX（对抗自检门）均不同维。

**编译**：`svagent/reward_signal_integrity_gate.py`（RSIG），四维受控枚举：
- `residual_noise_disclosure` ∈ {residual_acknowledged, claimed_noiseless, noise_undisclosed}
- `granularity_claim` ∈ {finer_is_better_claimed, decoupled_sparse_dense, coarse_only_claimed}
- `judge_scoring_mode` ∈ {binary_evidence_grounded, continuous_score, mode_undisclosed}
- `stability_evidence` ∈ {late_stability_measured, early_gain_only, no_stability_evidence}

R0 类型伪装→flag，R1–R4 逐条短路、不事后加权；六字段固定；`RSIG_SIGNAL_SCORED` 不自封 GREEN；`live_checks` 不注册 `_LAZY`；无网络/spawn/文件 IO。守卫 `tests/test_reward_signal_integrity_gate_20261216.py` 16/16 全绿。

## 四、边界与纪律
只判"信号密度/判据粒度提升声明"的结构诚实，不证明任何 RL/系统真稳定或真有护栏，不背书任何 benchmark 分数（+8/+10/+12、5,000 工具、30B judge 均折价）。不判本仓、不进 verdict/门禁、不碰冻结五件套、不翻三值六字段、不自封 L3/L5；终裁权在用户。
