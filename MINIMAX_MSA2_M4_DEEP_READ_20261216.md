# MiniMax 一组文献深读与借鉴笔记（2026-12-16）

## 0. 范围与取证

本轮按用户要求"检索下载并借鉴一组文献"深读两篇一手：

| 文献 | 一手源 | 落盘 | SHA256(16) |
|---|---|---|---|
| MiniMax Sparse Attention 2 (arXiv:2612.07395v1, submitted 2026-12-04, 52页) | arXiv HTML 全文 | `research_minimax_m4_20261216/sources/MSA2_fulltext.html.txt` (99663B) | `42a9f9aa4cb963401a5bd` |
| MiniMax-M4: Scaling Model Intelligence Under Compute Constraints (repo commit 2026-12-03, 78页) | 官方 GitHub raw PDF(经 CDN) | `research_minimax_m4_20261216/sources/M4_cdn.pdf` (15312019B) + 文本 `M4_report.txt` (366041B) | `8d14062842a6b46df` / 文本 `03d42dc402c7db438c` |

- MSA2 的 PDF 多次下载超时/截断，不作一手依据；HTML 全文为权威一手。
- 代码仓（MSA/MFlashKV/M4）仅记录链接，不下权重/数据/key。
- 一手锚点 16/16 逐字命中（`anchors_final.json`）；prereg `ccbaba2b` / gate `f103ae52` 于编译前锁定。

> 诚实边界：所有工程/评测数字（4× KV、8× decode、27 开源 SOTA、48.2% 审计、0.466×/0.464× 对拍）按 KB-RSI07 折价——"存在≠有效"，自报按一手脚注采信、不背书任何系统真的达到该数字。

## 1. MSA2：稀疏注意力的硬件协同设计

**核心命题**：理论 FLOPs 下降 ≠ 端到端加速。实际效率由矩阵单元算术强度（`F_MMA/IO`，"the matrix-multiplication FLOPs per byte of memory traffic"）、MMA-指数比（`F_MMA/N_exp = 2(d_h+d_v)`，"available to hide slow exponential calculations in softmax"）、以及计算/通信/访存编排三者决定。

**主分支（Main Branch）**：把 MSA 的 4-head GQA 换成 shared-KV MQA——`H_q=128`、`H_kv=1`、`d_h=256`（原 128）、RoPE 仅作用 `d_R=64` 维、value 取非旋转的 `d_v=192` 维（Rotary-Free Value）。KV 由每 token 一个 256 维向量 c_j 同时作 K 和 V，主分支 cache 降到 MSA 的 1/4。G 扩大 8× 使算术强度 8×；d_h 翻倍使 MMA-指数比翻倍；KV 共享再翻倍算术强度。窄头 dh=128 直接共享 KV 有持续 +6.6e-3 loss gap，dh=256 时消失（-3e-4 @15K）——"一个向量担双角色需要足够容量"。Rotary-Free Value 用构造法消除 VO-RoPE 在低精度下的不可逆舍入放大（BF16 梯度误差 >10³%、MXFP8 >10⁴%，ρ=10⁴），而非事后修补。

**索引分支（Index Branch）**：16 个 index query head + 1 个 index key head（d_I=128）；Softmax Pool 把每 C=4 个 index key 压成一个（压缩 4×）；打分用 exp-free 的 Max-Max（纯 matmul + max reduction），绕开慢速 SFU 指数。B=16、k=128、token budget=2048；16 token 一块在 FP8 下恰好 4KB=一个 SSD 页。

**最关键的一条（本轮借鉴核心）**：cross-head LSE 正则 ℒ_head。因为没有它，per-head 归一化 L_h 在训练中不受约束、跨头 logit 漂移。小规模 32K 消融里 raw Max-Max 与精确 LSE "remains virtually unchanged"（90.68% vs 90.40%），看起来"去掉归一化是安全的"；但大规模 100B token 后出现 "severe drift after 100B tokens"，长上下文检索崩溃；加 ℒ_head 把 L1..LH 拉齐后才稳定。这是**小规模受控验证通过 ≠ 大规模稳定**的教科书案例。

**2 层 lookahead**：第 n 层 indexer 读第 n-2 层的 pre-MoE 残差（stopgrad），把 index 打分和 KV 加载 "moves index scoring and KV loading off the critical path"。MagiSparse 上下文并行 "exchanges only mask-selected KV blocks via hierarchical inter-node communication"，512K batch 下每层 KV 通信量降 68.7%、剩余跨节点流量再降 77.2%。kernel 相对 MSA：BF16 fwd 3.98×/bwd 1.54×、FP8 prefill 4.48×/decode 8.00×。部署于 M4 "a 2.74T-parameter MoE model" 每一层。

## 2. MiniMax-M4：算力受限下的模型智能扩展

**概况**：开源权重、原生多模态 MoE，2.74T 总参 / 66B 激活 / 1M 上下文。预训练从 24K 序列起就用稀疏注意力；中训三阶段把上下文扩到 192K→1M 并引入 agent 轨迹；后训练 scale-out-then-scale-in：并行训 28 个领域 RL 专家，再用 MOPD（多教师 on-policy 蒸馏）合并。中训/RL 各占预训练算力的 20%/21%；全程无 loss spike、"without clear signs of saturation"。

**MOPD 的稳定性教训（本轮借鉴核心）**：MOPD "optimizes against a shifting distribution produced by asynchronous student rollouts"——不是固定离线集。Muon 默认动量 β=0.95 会 "severe early overshoot and a lower" 稳态平台，"failing to reach the" -0.048 平台（停在 -0.060）。"which we address by reducing" 到 β=0.80。关键纪律：论文先由模型预测 100-step 纯噪声位移比 0.466×，再实测 64 层 router "closely matching the" 0.464×——**先验预测-实测对拍**，而非事后解释。另有分阶段 horizon 扩展（先训截断前缀，gap 集中在早期、尾部易 OOD）。

**MSynth 任务合成**（Harbor 格式 Query/World/Verifier 三元组）：Mill 用上下文隔离的 Author→Solver→Reviewer 循环降低 FN/FP、堵 reward-hacking；从去标识在线轨迹与 opt-in 工作区快照重建失败场景。

**RSI / 安全 / 评测**：早期版本 M4 参与 RL 数据构造与迭代，占后训练 R&D 算力约 15%，Posttrain Bench v1.2 得 38.2。安全侧确认 358 个未记录漏洞、F2=52.4%。研究版用内部 cyber checkpoint，公开发布版做了能力衰减（此维度已由 2026-12-06 的 `capability_release_gate.py` 借鉴，本轮不重造）。

## 3. 借鉴产物：RVST 规模跃迁声明诚实性探针

**BIA 去重结论**：`claim_rigor_probe.check_scope_extrapolation` 判静态范围外推、`evaluation_rigor_probe.check_proxy_authority_divergence` 判代理/权威指标分歧、`capability_release_gate`(CRG) 已覆盖 M4 披露维度、`distribution_estimand_probe` 判离线/在线排名反转、`dynamic_roster_ablation_gate` 判配对消融——各判一维侧面，均不同构。全仓 440 探针关键词命中 10 文件逐个精读，无一判"规模跃迁四结构"，构成 genuine_gap。

**编译**：`svagent/scale_transition_truthfulness_gate.py`（RVST），四维受控枚举：

| 维度 | 枚举值 | 映射到文献 |
|---|---|---|
| validation_scale | {target_scale_verified, small_scale_only, unverified} | MSA2 32K vs 100B；M4 β |
| regime_fidelity | {deployment_regime_matched, proxy_regime_only, regime_mismatch_undisclosed} | MOPD 移动分布；eval/release 分离 |
| anti_drift_guardrail | {explicit_guardrail, assumed_stable_no_guardrail, guardrail_absent_unaddressed} | MSA2 ℒ_head；M4 β 下调 |
| evidence_discipline | {prediction_then_observation, posthoc_explanation_only, no_control} | 0.466× 预测 vs 0.464× 实测 |

R0 类型伪装 → flag；R1-R4 逐条短路不事后加权；六字段固定；`RVST_TRANSITION_SCORED` 不自封 GREEN；不进 verdict/门禁、不碰冻结面、不自封 L3/L5、终裁权在用户。守卫测试 `tests/test_scale_transition_truthfulness_gate_20261216.py` 18/18 全绿。

**纪律重申**：探针只判"规模跃迁声明的声明结构诚实"，不证明任何系统真稳定或真有护栏、不背书任何分数（KB-META01/AUDIT03）。
