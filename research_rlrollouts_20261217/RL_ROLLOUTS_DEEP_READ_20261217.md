# RL Rollouts 深读：证据的顺序即信息

- 文献：arXiv:2611.33102v1《Reinforcement Learning Can Be Recovered From Its Own Rollouts》(Sheng/Gu/Zeng et al., Tufa Labs + CMU + Harvard, 2026-11-24, cs.LG)
- 项目主页：https://zanette-labs.github.io/rl-rollouts/
- 一手源：abs 42597B/SHA `70df3a23`；HTML 全文 452870B/SHA `f3d75b95`（含 `</html>` 无截断）；项目主页 61024B/SHA `7bba74c6`；正文 82719 chars/SHA `36410f8a`
- prereg：SHA `619e649f`，锁于 2026-12-17 22:13:32 CST（编译前）
- 纪律：实验数字（MATH-500/ pass@1/ 折价）均为 self-reported，按 KB-RSI07 折价，**只借结构诚实语义，不背书产品断言、不声称复现**

## 一、这篇文献讲什么

RL 后训练把算力转成模型能力：模型反复从当前分布采样、用 reward 改进分布，然后**丢弃 rollouts**，知识存在权重里。本文问：rollouts 本身保留了多少知识？结论出人意料——把存档 rollouts 按生成顺序做最大似然（SFT），**不区分对错响应**，就能恢复在线 RL 的性能；单批一次 SFT 更新就近似跟踪整条在线学习曲线；只用末段几步的 rollouts 往往就够恢复到最终模型。推论：RL 算力大多花在"发现更好的采样分布"，而非"从样本里学习它"。

## 二、可借鉴的核心机制（只借结构，不背书数字）

### M1 顺序即信息 / 不可洗牌（genuine gap）

> "in the order in which they were generated"、"the order of the SFT data also matters"
> "Only chronological replay ends near the final policy"

三种回放顺序终点完全不同：

| 顺序 | 数据次序 | 学生终点 |
|---|---|---|
| chronological | D0, D1, …, D_{T-1} | π̂_T ≈ π_{T-1}（恢复到最终策略） |
| reverse | D_{T-1}, …, D0 | π̂_T ≈ π_0（回到初始） |
| shuffled | 随机置换 σ | π̂_T ≈ π_{σ(T-1)}（停在随机批） |

即**数据顺序本身携带信息**；洗牌/倒序不是"等价重排"，而是改变了终点。映射到证据纪律：证据链的顺序（取证→prereg→分析→落账）不是可任意重排的容器，打乱顺序会改变结论落点。

### M2 无标签最大似然恢复（genuine gap）

> "maximum likelihood on the archived rollouts"、"without any distinction between correct and incorrect responses"、"this loss uses no rewards"

SFT 负对数似然**不用 reward**，每次更新是把 student 朝当前策略做 KL 投影（π̂_{t+1} = argmin_q E[KL(π_t‖q)]），逐步跟随在线 checkpoint。对比：离线 RL 回放会因 student 偏离生成策略 π_t 而崩塌——baseline 项把 student 推离生成分布，IS 重加权"only delays the collapse and does not prevent it"。

映射：无外部判定标签时，**保留原始证据 + 保持顺序**的最大似然本身可恢复目标；不需要给每条证据贴"对/错"标签才可用。

### M3 漂移自校正 vs 漂移放大（genuine gap，词面命中但语义真空）

> "If π̂_t drifts from π_t, the next update still pulls it back toward the online run. In offline RL replay, the same drift instead makes the next update more biased."

同样的漂移：SFT 中下一步把它拉回（self-corrected），离线 RL 中放大成有偏更新（amplified → collapse）。映射：观测到与预期偏离时，正确机制是"拉回证据锚点"而非"让偏离在后续环节放大"。本仓 `intrinsic_self_correction_probe` 判的是 LLM 推理自纠错、`drift_attribution_gate` 判的是漂移后 done 声明的归因诚实，均非此动力学。

### M4 末段充分（genuine gap）

> "maximum likelihood on the rollouts of the last few RL steps often suffices to recover the final model's performance"、"discovering an improved sampling distribution rather than learning it from samples"

只用末尾 m 步 rollouts 即可恢复最终策略——大部分中间算力用于"发现采样分布"。映射：并非所有历史证据都需全量回放；末段（最接近当前的证据）常已充分，但需显式声明充分性而非默认。

## 三、一手逐字锚点（18 条，均从 body.txt 命中）

`maximum likelihood on the archived rollouts` / `in the order in which they were generated` / `without any distinction between correct and incorrect responses` / `catastrophic collapse` / `this loss uses no rewards` / `Each SFT update therefore moves` / `the order of the SFT data also matters` / `Only chronological replay ends near the final policy` / `Chronological replay uses the order of the online run` / `Reverse replay uses` / `Shuffled replay draws a random permutation` / `IS only delays the collapse and does not prevent it` / `maximum likelihood on the rollouts of the last few RL steps often suffices` / `discovering an improved sampling distribution rather than learning it from samples` / `how much of this knowledge is retained in the rollouts themselves` / `one SFT update on each` / `the final model is close to the last policy presented` / `the next update still pulls it back toward the online run`

> 锚点 miss 处理：`the student follows the online checkpoints` / `pushes` 为跨行或措辞差异，改用上列可逐字命中的等价短子串（如 `the next update still pulls it back toward the online run`），不放松判据。

## 四、BIA 去重结论

全仓 453 探针 + Grep 7 类正则 + Explore 逐字核验近亲（负面断言覆盖律：Glob 全量枚举 + Grep 覆盖 453 个 .py + Read 近亲；不作绝对"不存在"断言）。

- `chronological` 0、`permutation` 1（统计 p 值）、`shuffle` 均为标签打乱对照/数据随机化、`self-correct` 仅推理自纠错、`offline replay`/`maximum likelihood`/`no rewards`/`last-step` 均 0；
- 近亲 `terminal_rsi_gate`(阶段顺序)、`intrinsic_self_correction_probe`(推理自纠错)、`reward_signal_integrity_gate`(信号密度声明)、`drift_attribution_gate`(漂移归因)、`selector_signal_probe`(shuffle-label 对照)、`semantic_collapse_gate`/`verifier_collapse_probe`(语义/验证器坍缩) 均语义不同构；
- **四机制 genuine gap，表面词面命中 ≠ 机制同构** → 编译新探针 ROEP。

## 五、可编译判据（ROEP）

五维受控枚举，R0–R4 短路：

| 维度 | 枚举 | 放行条件 |
|---|---|---|
| replay_order（顺序即信息） | chronological / reverse / shuffled / order_agnostic | chronological（保持生成顺序） |
| endpoint_consistent（终点一致） | ends_at_final_policy / ends_at_initial_policy / ends_at_random_batch / endpoint_unverified | ends_at_final_policy |
| recovery_signal（无标签恢复） | unlabeled_mle / reward_labeled / filtered_correct_only / importance_weighted_only | unlabeled_mle |
| drift_response（漂移处置） | self_corrected / amplified_collapse / drift_ignored / drift_undisclosed | self_corrected |
| tail_use（末段充分） | tail_m_sufficient / full_path_required / tail_unverified | tail_m_sufficient |

判据只判"证据顺序/无标签恢复/漂移处置/末段充分"的结构诚实，不证明任何 RL/恢复真的有效、实验数字折价不背书。六字段恒定，不自封 GREEN，不进 verdict/门禁，不碰冻结面，终裁权在用户。
