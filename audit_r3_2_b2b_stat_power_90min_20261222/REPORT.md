# R3-2 阶段 B-2b · 统计效力补强续跑报告（90min cap / 补满 25 配对）

**日期**：2026-12-22
**实验目录**：`audit_r3_2_b2b_stat_power_90min_20261222/`
**证据边界**：`local_minimal_reproduction_not_capability_evidence`（CPU oracle baseline 聚合方法对照，非能力证据）

---

## 1. 裁定来源与与 B-2 的关系

用户 2026-12-22 18:51 裁定『**扩到 90 分钟，另立 prereg 补满 25 配对**』，针对 B-2（§4S773）在 55min cap 处超时停跑、仅完成 20/25 配对（第 5 个 INFA assay 无配对、`case_C`）的完整性缺口。

- **另立 prereg**：本轮 `prereg.json` SHA8 **`39c1a5e0`**，独立于 B-2 的 `04318c1d`；B-2 的 prereg/result 作为冻结输入哈希被锁定，不回改。
- **不拼接**：本轮从零重跑完整 25 配对，未将 B-2 的 20 配对旧数据拼接进来（verify 断言脚本不引用 B-2 result）。
- **唯一执行变化**：墙钟 cap `3300s → 5400s`（用户裁定）。实验变量（聚合算子 / 模型 / 数据 / fold / alpha / T）与 B-1/B-2 逐字一致，verify 以常量行 + 关键函数源码逐字比对佐证。

## 2. 补强对象与单变量

- **对象**：B-1 M1 方法对照 —— mean-pool(B) vs attention-weighted pool(A)。
- **唯一变量**：聚合算子。B = per-residue mean pool；A = `w_i = softmax(||h_i||_2 / T)`，序列表征 `= Σ w_i·h_i`，`T=1.0`。
- **硬约束**：A/B 共用同一份 ESM-2-35M 残基级 forward（序列级去重缓存跨 fold 复用）；零新增可学习参数、零外部标签信息、不更新底座权重。

## 3. 冻结设计（与 B-2 逐字一致）

| 项 | 值 |
|---|---|
| 模型 | esm2_t12_35M_UR50D（真实权重，不碰 150M） |
| ridge alpha / attention T | 1.0 / 1.0 |
| max_length / n_train / n_held | 1024 / 240 / 120 |
| 切分 | `fold_contiguous_5` 五折轮换，train=非 held、held=held 行，各 head(240/120) |
| assay 清单 | 字典序前 5（ZIKV / HIV / NEIME / LISMN / INFA） |
| seed 语义 | seed∈{0..4} ↔ held_fold∈{0..4}，真实不同 held-out 集（非 `np.random.seed` 假重复） |
| CI | 描述性、非 IID 标注、不报 p 值；t 临界 df4=2.776 / df24=2.064 |
| 字节锁 | sources.json 7/7 全等 |

## 4. 真实执行

- 墙钟 `3714.3s`（61.9min），在 5400s（90min）cap 内跑完，**未超时**。
- 已完成 **25 / 25 配对**（5 assay × 5 held-fold），逐 assay 各 5 配对齐备。
- 基线锚点 ZIKV held_fold=0 的 B(mean) = **0.191131**，与 ref 精确复现。
- 门控：`gained=10 / lost=15 / error_increase_pct` 喂入 → `ok=False`、`gaps=['G1_net_gain','G2_no_lost']`、`flag=PRG_SCORED`。

## 5. 结果（25 配对，完整）

| 指标 | 值 |
|---|---|
| 跨 assay delta 均值 | **−0.000561** |
| 95% CI（n=25, df=24） | **[−0.004136, +0.003014]**（跨 0） |
| 正号占比 | 0.40（10 正 / 15 负） |
| 标准差 | 0.00866 |

逐 assay delta 均值（±95% CI，df=4）：

| assay | n | mean delta | 95% CI |
|---|---|---|---|
| ZIKV | 5 | +0.002032 | [−0.001357, +0.005421] |
| HIV | 5 | −0.001821 | [−0.006720, +0.003079] |
| NEIME | 5 | +0.006128 | [−0.005491, +0.017746] |
| LISMN | 5 | −0.003937 | [−0.005852, −0.002021] |
| INFA | 5 | −0.005207 | [−0.024011, +0.013596] |

## 6. 与 B-2（20 配对）对比

| 项 | B-2（20 配对，55min cap） | B-2b（25 配对，90min cap） |
|---|---|---|
| 跨 assay delta | +0.000601 | −0.000561 |
| 95% CI | [−0.002294, +0.003495] | [−0.004136, +0.003014] |
| 正号占比 | 0.45（9/20） | 0.40（10/25） |
| 完整性 | 20/25 `case_C`（超时） | 25/25 `case_B`（完整） |
| 门控 | 未喂（INTEGRITY_FAIL） | `PRG_SCORED`，ok=False |

补上第 5 个 INFA assay（mean=−0.005207）后，跨 assay delta 由微正转微负，但 CI 仍跨 0、正号占比仍 <0.5。**结论不变：M1 聚合方法改动在完整 25 配对下仍无稳健增益——诚实阴性得到统计效力补强后的再次确认，非单次切分偶然。**

## 7. 裁决树与门控

因未超时、字节锁全过、基线锚点复现、配对齐全 25，机械落 **`case_B_robust_null`**（CI 跨 0 / delta≤0 / 门控未过）。门控 `ok=False` 仅表示配对数字未满足 G1–G6 形式条件，不进 verdict。

## 8. Verify（纪律 58/58 PASS + 完整性 25/25 COMPLETE）

- **纪律**：prereg 锁定与旁车、prereg 独立于 B-2、冻结输入哈希（B-2 prereg/result + B-1 参照）、资产 7/7、cap=5400、assay/fold/组合数、seed=held_fold 真语义、单变量逐字核对（实验常量行 + pool_mean/pool_attention/ridge_predict/load_assay_fold/spearman/mean_ci 函数源码与 B-2 全等）、非容量断言、CI 描述性无 p 值非 IID、数值自洽、基线锚点、裁决树、六字段、三值守恒。
- **完整性**：`25/25 pairs | timed_out=False | per_assay 全为 5 | COMPLETE`。
- **分层输出**：纪律通过 ≠ 完整性通过；本轮两者均通过（与 B-2 的纪律过/完整性缺口形成对照）。

## 9. 边界与纪律

- 三值 `GAP_INCONCLUSIVE / false / false` 守恒；六字段固定；不进 verdict、不翻三值、不 consumed、不自封 L3/L5。
- 冻结五件套零漂移；终裁权在用户。
- 同 assay 内 5 折共享训练分布、观测非 IID，CI 描述性、不作显著性/p 值断言。
- 结论强度：`local_minimal_reproduction_not_capability_evidence`。

## 10. 交付

新目录 `audit_r3_2_b2b_stat_power_90min_20261222/`：`prereg.json`（`39c1a5e0`）+ 旁车、`sources.json`、`reproduce_b2b.py`、`verify_b2b.py`、`result.json`、`run.log`、`REPORT.md`。B45 后本地增量攒批待推，未推送。
