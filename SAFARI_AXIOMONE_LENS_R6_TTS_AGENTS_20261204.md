# Safari 轮6 · AxiomOne 架构透镜 × Agent 测试时计算扩展（一手论文）

> 时间：2026-12-04 01:1x（夜间 Safari 4h 轮6）。透镜：AxiomOne 原则 01（探索性智能）/ 08（复杂问题求解）/ 05（资源调度）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 标识 | 要点 |
|---|---|---|---|
| J | Zhu et al.《Scaling Test-time Compute for LLM Agents》 | arXiv:2506.12928（2025-06-15） | 首次系统探索 TTS 用于 agent，四策略消融，GAIA 基准 |
| K | Alomrani et al.《Reasoning on a Budget: A Survey of Adaptive and Controllable TTC》 | arXiv:2507.02076（华为诺亚/McGill/Mila） | L1 可控性 / L2 自适应两层分类法 |

## 1. J 核心命题（逐条，硬实验证据）

- **定位**：首次系统把 test-time scaling（TTS）用于 language agents，探索四类策略并消融：① parallel sampling ② sequential revision ③ verifiers & merging ④ diversifying rollouts。基准 **GAIA**（165 样本，level 1/2/3，测 web 搜索与多模态文件），基础模型 GPT-4.1。
- **四条 finding（原文）**：
  1. Scaling test-time compute 能提升 agent 性能。
  2. **Knowing when to reflect** 对 agent 重要。
  3. verification/result merging 中 **list-wise 方法最佳**。
  4. 增加 diversified rollouts 对任务表现有正向作用。
- **Parallel sampling**：BoN / BoN-wise / Beam-Search / Tree-Search（DVTS）对比；**BoN 达最优**，DVTS 与 baseline 相近。并行采样普遍有效但算法有差异。
- **Sequential revision（关键，直击本仓 ISC 维度）**：
  - Step-based reflection（每步反思）总体 **55.15 vs baseline 55.76——反而略降**；Level 1 有助（71.7），Level 2 因过度内省受扰而下降，Level 3 中度改善（34.62）。**反思会打断推理流**。
  - Score-based reflection：用 verify model 给每步打分，**仅当分数低于阈值才反思**。阈值 <8（频繁）总体最低 53.66；<5（中度）52.12；**<2（选择性）最佳 56.36，超过所有策略**。
  - 结论：**低频、上下文感知的反思最有益**；「何时反思」比「是否反思」更重要。
- **Verifiers & merging**：结果合并三法（voting/scoring/list-wise）——list-wise 全面胜出（BoN: voting 56.8 / scoring 59.39 / **list-wise 63.03**；Beam-Search 类似）。原因：① list-wise 有可比参照标准，比直接 scoring 更准；② 不只取多数，还能从多样候选中选出潜在正确答案。verifier 对比：list-wise 平均比 scoring 高 3 分（BoN-wise 58.79 vs 56.36 等）。**list-wise = 把候选一起给模型直接选最优轨迹**。
- **Diversifying rollouts**：采样宽度增加显著提升性能（同 LLM 域 TTS 现象）；pass@1 GPT-4.1 最高，但 pass@2/pass@4 时**混合不同模型比单用 GPT-4.1 更高**，四模型混合 pass@4 达 74.55，超开源 SOTA。
- **作者结论复述**四点 finding，强调 agent 域 TTS 仍需探索。

## 2. K 核心命题（分类法，透镜原则02/05）

- **问题**：LLM 推理低效——**固定推理算力不看任务复杂度**，简单题 overthinking、难题 underthinking。
- **两层分类法**：L1 **controllability**（固定预算下运作的方法）/ L2 **adaptiveness**（按输入难度或模型置信度动态扩展推理）。
- benchmark 主流专有 LLM 跨数据集，强调 performance vs token 的权衡；hybrid thinking models 为趋势；目标：计算高效、鲁棒、响应用户约束。
- 与 J 呼应：反思「何时触发」本质就是 L2 adaptiveness 在 agent 内的实例。

## 3. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 01 探索性智能 | J 的 diversifying rollouts（多模型异构采样扩大探索空间）、pass@4 提升 | 同向：探索空间多样化直接增益，印证「智能边界不由既有知识定」 |
| 08 复杂问题求解 | J 四策略全部是为多步复杂任务（GAIA）提效；list-wise 从候选中选最优轨迹 | 强命中：复杂问题少有预设路径，靠采样+验证+合并 |
| 05 资源调度 | K 的 L1/L2 按难度/置信动态分配算力；J 的 score-based reflection 阈值触发 | 强命中：J/K 共同给出「按步骤质量/任务难度动态投入」的实证机制 |

## 4. 本仓对照与 RD 判定（高价值——硬证据佐证既有探针）

J 的实证与本仓多个探针维度形成**独立交叉印证**：
- J「score-based reflection 优于 step-based，**何时反思 > 是否反思**」≡ 本仓 ISC「自评非结论」+ SRI「反馈回写披露」+ SIG「自评非结论」——**低频条件触发反思**是本仓纪律的硬证据支撑。
- J「list-wise 裁决最优（把候选一起给、有参照标准、能选多样中的潜在正确）」≡ 本仓 RGI「invalid 无竞争奖励」+ SRI「选择/裁决分离、聚合总分排除」——list-wise 正是「选择独立于生成」的实证。
- J「多样化 rollout、多模型混合 pass@4 更优」≡ 本仓「两轮换座位/跨 seed 验证」思想同源。
- K「L1 可控 / L2 自适应」≡ 本仓「受控枚举 + 边界固定」与「按风险动态自治」的二分。

**新记录缺口（不代码化）**：J 的「反思阈值触发」是一个可证伪参数（<2 优于 <8），本仓 ISC/SIG 探针尚未把「反思触发频率/时机」作为可评分维度；若后续授权借鉴可补入。范畴外（不代码化）：具体分数（55.76/56.36/63.03/74.55）、GAIA 数据集规模、GPT-4.1、阈值数字本身。

## 5. 边界声明

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。未改权威态/未自封等级/未推 GitHub。终局裁定权在用户。
