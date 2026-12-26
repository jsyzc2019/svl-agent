# R3-2 阶段 B-2 · M2 PCA 白化单点报告（2026-12-22）

> 性质：**单 assay 单点局部复现，非能力证据**。用户 2026-12-22 20:42 裁定『M2 走单点 ~315s，直接跑』，承 20:11『备 M2 方法』。prereg `b5cbe1b0` 分析前锁定 + 旁车。
> 依据：`R3_2_M2_METHOD_CANDIDATE_20261222.md` 候选 M2 + B-1 主脚本 `reproduce_m1.py`（严格复用，唯一变量=特征空间）。

---

## 1. 一句话结论

M2（mean-pool 后插入 PCA 白化、保留 90% 方差）在 ZIKV fold0 单点的 held-out Spearman 为 **0.165025**，低于原始 mean-pool 基线 **0.191131**，delta = **−0.026106**，门控拒（G1 净增 / G2 零丢失均未满足）。**M2 亦为诚实阴性**——且与 M1（−0.001632）相比损失更大。

---

## 2. 唯一变量与口径（prereg 锁定）

| 维度 | 值 |
|---|---|
| 唯一变量 | 特征空间：B=原始 mean-pool 480 维；A=mean-pool + PCA 白化（train fit，保留 90% 方差 → k=19） |
| 底座 / 聚合 / 预测头 | ESM-2-35M（冻结）/ mean-pool（A/B 同）/ Ridge(alpha=1.0) |
| 数据 | ZIKV（字典序第一）、held_fold=0、train 240 / held 120 |
| 共享 | A/B 共用同一份 ESM forward embedding（序列级去重缓存），仅特征空间处理不同 |
| 非容量 | PCA 投影 train 闭式拟合、维度 480→19 下降、无新增可学习参数、ESM 权重冻结 |
| 墙钟 | 434s（7m14s），在 900s cap 内、未超时 |

---

## 3. 真实结果

| 指标 | 值 |
|---|---|
| B 基线（原始 mean-pool） | **0.191131**（与基线锚点 ref=0.191131 精确复现，ok=true） |
| A（PCA 白化 90%，k=19） | **0.165025** |
| delta = A − B | **−0.026106** |
| paired 数字 | gained=0 / lost=1 / newly_broken=0 / error_increase_pct=2.7585% |
| 门控 | ok=False，gaps=[G1_net_gain, G2_no_lost]，flag=PRG_SCORED |
| 裁决树（机械导出） | `case_B_honest_negative`（delta≤0 且门控未过） |
| verify | **39/39 PASS** |

---

## 4. 与 M1 的对比与诚实边界

| 方法改动 | 机理 | delta | 结论 |
|---|---|---|---|
| M1 注意力加权 pool | 聚合算子 | −0.001632 | 诚实阴性 |
| M2 PCA 白化（90%） | 特征空间去冗余 | −0.026106 | 诚实阴性，损失更大 |

- **不可比声明**：M2 的 A 臂与 M1 的 A_attention_pool 无可比性（不同方法/特征空间），两份 A 值不得混用；但两份 delta 都相对**同一 B 基线 0.191131**，可比较"是否带来增益"。
- **判读**：PCA 白化去尾部主成分后性能明显下降，可能因为 held-out 分布下被丢弃的低方差成分仍含功能信号；这是方法学先验的解释，不是能力结论。
- **单点局限**：单 assay、单次切分、无置信区间；delta 是点估计，不作显著性断言（要谈稳健需另立 prereg 做统计补强）。
- **能力增量证据仍空白**：M1、M2 两条不同机理的方法改动均为阴性 → 层 C（跨代曲线）前置仍不满足（无有效方法可迭代）。结项报告 `R3_CLOSURE_REPORT_20261222.md` 的"能力增量证据空白"结论再次被印证。

---

## 5. 纪律守恒

- 三值 `GAP_INCONCLUSIVE / false / false` 守恒；六字段固定（verdict_unchanged=true、consumed=false、is_gate_verdict=false、ambient_still_zero=true、enters_verdict=false、never_self_declare_L5=true）；不进 verdict、不自封 L3/L5。
- 门控 ok=False 仅表示 paired 数字未满足 G1-G6 形式条件，非能力裁定。
- verify 39/39 PASS：prereg 锁/旁车、冻结输入（含 B-1 参照、M2 候选、门控脚本）、资产 7/7、唯一变量=特征空间（A 臂用 pca_whiten 不调用 pool_attention）、PCA 口径（train fit / 0.90 / k<480 / 不 whiten）、非容量、基线锚点、不可比声明、单 assay 口径、裁决树机械导出、六字段、三值守恒。
- 诚实说明：脚本不产出 decision_branch 字段（与 B-1 同源），由 prereg 裁决树按实测数字在报告层定性，verify 断言"脚本未自报结论"以防 p-hacking；verify 的 4 次修正均为修 verify 自身的路径/字段断言，实验脚本与 result 一字未改。

---

## 6. 交付与待办

- 本目录：`prereg.json`（`b5cbe1b0`）+ 旁车、`sources.json`、`baseline_result.json`、`reproduce_m2.py`、`verify_m2.py`、`result.json`、`run.log`、`REPORT.md`。
- **层 C**：M1/M2 均阴性，前置仍不满足；若要跨代曲线需先找到有效方法（C-0 路径已两次尝试未果）或改做 C-1 阴性稳定性曲线（须重新定性）。
- **层 D-1**：Tier2 DiD 资产路径仍待裁定（a/b/c）。
- B45 后本地增量攒批待推，未推送。
