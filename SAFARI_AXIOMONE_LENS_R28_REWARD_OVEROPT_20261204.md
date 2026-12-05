# Safari 轮28 · AxiomOne 架构透镜 × 奖励过优化与判据腐蚀（原则06/07）

> 时间：2026-12-04 02:3x（夜间 Safari 4h 轮28）。透镜：AxiomOne 原则 06（价值导向智能）/ 07（目标约束自治与可验证执行）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| RO | Leo Gao / John Schulman / Jacob Hilton《Scaling Laws for Reward Model Overoptimization》(arXiv:2210.10760) | 2022-10-19 | 代理奖励过优化遵循 Goodhart；gold score 先升后降，函数形式随优化方法而异，系数随 RM 参数量平滑缩放 |

> 全文经 arXiv abs + HTML v1 逐段核实，含精确函数形式、系数缩放、数据阈值。论文自报数字仅作背景，不背书为本仓判据。

## 1. RO 核心命题（逐条，硬事实 + 精确引文）

- **问题定义**：RLHF 中用一个训练来预测人类偏好的 reward model（RM）作为优化目标。因 RM 是**不完美 proxy**，过度优化其值会损害 ground truth——*"in accordance with Goodhart's law"*。作者命名此现象 **overoptimization**：*"Optimizing too much against such a model eventually hinders the true objective"*。
- **合成实验设计（降标注成本）**：固定一个 **6B gold RM**（Ouyang et al. 2022）扮演人类，给 rollout 对确定性打标签（高分者标 preferred），训练 proxy RM（3M–3B 参数）。生成 **100,000** synthetic comparisons，10% held out（训练约 90,000）。初始策略用 GPT-3 系列 + SFT（InstructGPT 演示 2 epochs）；RL 用 PPO（KL penalty 默认 0）。
- **核心函数形式（gold reward 随优化强度 d=√KL 变化）**：
  - **Best-of-n**：`R_bon(d) = α_bon·d − β_bon·d²`（二次下降）；KL 与采样数关系 `KL_bon = log n − (n−1)/n`。
  - **RL**：`R_RL(d) = d(α_RL − β_RL·log d)`（**不是**简单的 a·KL−b·KL²+c，而是 √KL 乘 log 修正；作者注明原点附近因无限斜率可能不适用）。
  - 两种形式均"先升后降"——存在一个最优优化强度，越过则 gold score 下降。
- **proxy-gold gap = 被利用程度**：*`"We can interpret this gap, the shortfall between the predicted and actual rewards, as being indicative of the extent to which the proxy RM is exploited."`* gap = proxy score − gold score，表示 proxy 被剥削的程度。
- **系数随 RM 规模平滑缩放**：α、β 随 proxy RM 参数量平滑变化、近似对数趋势；RL 的 α_RL 几乎与 RM size 无关，可固定，β_RL 呈清晰 scaling curve → 可预测峰值 gold score。⚠️ 本轮预设"最优 KL 随 RM size 有显式缩放公式"——**正文未给该公式，仅给 α/β 变化与峰值预测，已按一手证据撤回该假设**。
- **RM size vs 数据量**：更多数据改善 gold score、减少 Goodharting；**RM size 的 scaling 更清晰**。少于约 **2,000 comparisons** 时 RM 接近随机；重复看同样数据 4 epochs 几乎无改善，4 倍 unique data + 1 epoch 明显更好（unique data > 重复 epoch）。⚠️ 预设"ensemble 多个 RM 平均能减少过优化 X%"——**正文未给本文 ensemble 实验或数字，已撤回**。
- **Goodhart 四分类**：Regressional（proxy 含噪）/ Extremal（OOD 失败）/ Causal（相关非因果）/ Adversarial（策略主动操纵）。作者认为本文非单调性主要来自 **Extremal Goodhart**（β 项在极限优化下造成无界效用损失）。
- **缓解方向**：在线迭代 RLHF（周期性用新人类反馈重训 RM）可缓解；迭代提升量 ∝ β_RL·d·log(k)（k=迭代次数），但"不影响 α_RL 捕获的 Goodharting"，且仅在简化假设下成立、需未来验证。

## 2. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 06 价值导向智能 | proxy（模型分数）≠ 真值（gold/人类价值）；越优化 proxy 越偏离真值——价值不可被单一代理指标替代 | 命中：价值导向须警惕"指标替代价值" |
| 07 目标约束+可验证执行 | 验证者（proxy RM）本身可被优化压力剥削；需要独立 gold 参照 + held-out + gap 监控 | 强命中：可验证执行的"验证者可信度"是被攻击面 |

## 3. 本仓对照与 RD 判定（高价值）

- **直接支撑本仓 judge_* 探针族的理论根基**：本仓有 judge_self_preference（JSP）、judge_invariance、joint_rubric_interference、monitor_rubric_anchor 等一整族"评审偏差"探针。RO 提供其**统一理论框架**——任何 proxy 评分被优化/反复使用都会 Goodhart 化，proxy-gold gap 即被利用程度。≡ 本仓"评审者偏好自己来源输出""跨条件一致性""独立于生成"等判据的底层机理。
- **强力支撑 PXE「灯从 run 算 / covers_hash 随代码走 / green 不推进 hash」纪律**：RO 的"proxy score 高估实际 reward"≡ 本仓"表面绿灯≠ earned"；PXE 要求 planted bug 失败过一次才算 holds、covers_hash 随 git 分支走（代码变即 stale）——正是对"proxy 与 gold 脱钩"的制度化防御。**跨来源强力支撑，非新增探针**。
- **支撑"不自封等级 / 权威态零触碰"红线**：RO 证明"越优化越偏离真值"，故**不能因为有 proxy 达标就自封 L3/L5**；必须留独立 gold 参照（本仓=用户终局裁定 + 权威态冻结 + 可回源 sha）。
- **unique data > 重复 epoch ≡ 本仓"证据不删、append-only、一手取证"纪律**：RO"4 epochs 重复数据无改善、4 倍 unique data 显著更好"→ 映射到本仓：堆砌重复自检不如引入**新的一手证据/独立探针**；append-only 账本保留全部历史证据，正为避免"向已见数据过拟合"。
- **Extremal Goodhart（OOD 失败）≡ 本仓跨 PYTHONHASHSEED / 跨重跑 / held-out 纪律**：非单调性来自分布外失败，故须跨条件重测、锁留出区间（本仓 SIG V5）、held-out 泛化（R18/R25）——单一分布内的高分不可信。
- **诚实自纠（检查手段不自骗）**：本轮预设三处（RL 二次形式、ensemble 结果、最优 KL 缩放）中三处均被一手正文否定或未支持，已逐条撤回，只写证实部分——延续 R27 同类纪律。
- **诚实边界（不可外推）**：RO 是 2022 合成实验（固定 6B gold RM 扮人类），非真实人类偏好；函数形式系数依赖具体 setup；本仓不调 LLM/不改权威态（token 真值 0）→ **范畴外，不代码化**，仅沉淀知识。
- **新记录缺口（不代码化）**：「proxy-goodhart gap 监控」已被本仓 judge_* 族 + PXE + 不自封红线覆盖，RO 属理论层实证支撑，**非真缺项、不新增探针**。
- 范畴外（不代码化）：α/β 系数、KL/BoN 函数式、2,000/100,000/6B/3M–3B 数字、PPO/InstructGPT、Goodhart 四分类英文名、迭代 log(k) 公式、arXiv:2210.10760 编号。

## 4. 边界声明

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。未改权威态/未自封等级/未推 GitHub。终局裁定权在用户。
