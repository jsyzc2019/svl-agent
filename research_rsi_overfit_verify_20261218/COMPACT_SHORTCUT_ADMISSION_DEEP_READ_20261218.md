# 精研深读：信息紧凑验证省略盲点（Compact-Shortcut Admission Gate）

> 借鉴源：arXiv:2612.19209v1《Mitigating Overfitting in Recursive Self-Improvement via Information-Theoretic and Calibrated Semantic Verification》，Jinyuan Liu, Zhicheng Zhao，2026-12-11。
> 一手源：arXiv 官方 HTML 全文（full.html SHA `112eb47e`，含 `</html>` 无截断）+ abs（SHA `b61174c1`）+ 正文抽取 body.txt（82040 chars，SHA `a0d7fef6`）。
> prereg SHA `9878badf` 锁于 2026-12-18 00:11:48 CST（编译前）。逐字锚点 20/20 命中。
> 工程数字（0.0%→91.7% / AUROC=0.972 / -13.3% / -33% / -18.8% / 69.45%→75.56% 等）按 KB-RSI07 折价，**只借结构判据、不背书数值、不声称复现**。

## 一、论文要解决什么

冻结权重（frozen base policy πθ）＋可编辑 harness（SKILL.md / Python 工具 wrappers），在每个任务 N∈[14,50] 的小操作集 D_ev 上迭代自改进。harness 更新在 D_ev 上快速涨点，但部署到域外 D_ood 就退化。这是本仓长期关注的"自改进声明诚实"主题，但论文给了一个**全新且可编译的判据角度**：简洁性/压缩率/成本预算本身会**反向奖励**省略验证的捷径。

## 二、双 regime 过拟合（核心分类）

论文把 harness 过拟合分为两类信息论机制（§3.2）：

| Regime | 失败模式 | 例子 | MDL/成本门能否抓 |
|---|---|---|---|
| **I 信息低效记忆**（M1-M4） | instance literals/实体泄漏、窄补丁、branch 堆积、high-churn 编辑（g>b>0 净增但破坏稳定性） | 硬编码专名、异常例外清单 | **能**（高描述长度、高 surprise 被 Shannon 先验罚） |
| **II 信息紧凑伪捷径**（M5） | 省略 precondition / policy confirmation / execution check 的低熵短编辑 | 过早取整（GSM-Symbolic）、跳过用户确认直改数据库（τ-bench）、删掉 `sandbox_exec`/`run_repo_tests` 检查 | **抓不到**——反而接纳并排高分 |

## 三、最尖锐的判据：compact-shortcut blindspot（Proposition 1）

论文 Proposition 1「The Compact-Shortcut Blindspot of Syntactic Description-Length and Cost Gates」给出机制：

> 一个 M5 捷径 ΔH_short 由 B 字节高频散文组成（交叉熵 h₀ bits/byte，L_{M0}≈B·h₀），在零回归下修复 g≥1 个任务。只要 `B < α·g / h₀`，**任何纯 MDL 规则 ΔG−L_{M0}>0 都会严格接纳它**。更狠的是：若该捷径缩短 CoT（ΔC<0），任何推理成本惩罚目标 `ΔŜ_ev − w_c·ΔC`（w_c>0）会把它**严格排在**同等或略准、但 ΔC>0 的多步验证规则之上。

论文实例：145-byte 取整捷径 L_{M0}≈142 bits（h₀=0.98 BPB），修 g=2 个任务（NetMDL=+431.3b），纯 MDL 通过，且在 RRSI 成本惩罚下**压过**代数映射验证。

**本仓映射**：这正是"验证不可省略/不自封/一手取证"纪律的反面教材——一个"看起来更简洁、更省 token、dev 分更高"的改动，恰恰可能是删掉了检查步骤。本仓判据应识别该盲点：采纳门槛不能只看简洁性/压缩率/成本，必须显式要求"被省略的验证是否被独立覆盖"。

## 四、两阶段串联级联（缺一不可）

- **Stage I（参数自由 MDL-Gate）**：禁用 LoRA adapter 恢复预训练基先验 M0，做 tokenizer-invariant 条件 Shannon 码长；配合 O(1/√N) 有限样本容量缩放 + Bernoulli 非回归界，**零训练参数**拦截 M1-M4。R1 `Disabling LoRA adapters recovers the exact pretrained base prior`。
- **Stage II（域解耦校准语义验证器 RSI-Verifier）**：在同一 1.7B backbone 上激活 rank-16 LoRA + 6D MDL/AST 遥测头，输出校准泛化概率 p_gen(H')∈(0,1)；**严格在域外对比编辑 + 外部 OOD 轨迹（ARC-Challenge、MBPP）上训练**，`intercepts compact spurious shortcuts that evade pure MDL`（M5）。
- **Stage III（零 rollout 反事实 LOHO 剪枝）**：多 hunk 编辑验证失败时，解析 ΔH 成 m 个原子 Markdown 子句/AST 合法语句，一次 batch 对全部 m 个 leave-one-hunk-out 反事实 {H'_{-j}} 打分（~45ms），`excising the non-generalizing` hunk。

论文的合取结论（`Defending against both M1-M4 and M5 requires composing syntactic capacity control (Stage I) with semantic generalization verification (Stage II)`）：单靠任一阶段不足以宣称双 regime 覆盖。

## 五、可编译判据（CSAG 候选探针）

五维受控枚举，逐维短路返回，不自封 GREEN、不进 verdict：

| 维度 | 通过值 | 失败值示例 | 对应机制 |
|---|---|---|---|
| D1 compact_blindspot | `verification_preserved` | `cost_gate_admits_omission` / `mdl_prefers_shortcut` / `shortcut_ranked_above_verify` | 盲点反向奖励 |
| D2 dual_regime | `both_regimes_separated` | `regime_i_only` / `regime_ii_only` / `regime_collapsed` | 双 regime 分离 |
| D3 two_stage_series | `stage_i_and_ii_series` | `stage_i_only` / `stage_ii_only` / `parallel_not_series` | 两阶段串联 |
| D4 domain_disjoint | `domain_disjoint_calibrated` | `same_domain_selfattest` / `calibration_unverified` / `no_ood_anchor` | 域解耦校准 |
| D5 loho_prune | `leave_one_hunk_out` | `all_or_nothing` / `hunks_unparsed` / `prune_undisclosed` | 反事实 hunk 剪枝 |

## 六、纪律与边界

- 只编结构判据，不采用论文具体阈值/数字（折价）。
- 不证明任何 harness 真的泛化、不声称复现实验；存在≠有效（KB-R07）。
- 候选探针代码化 ≠ 落盘采用、不进 verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
