# R3-2 阶段 B-2 · 统计效力补强方案（多 assay × 多 seed，2026-12-22）

> 性质：**待用户裁定的工作清单**，非实施、非 prereg、非能力证据。承用户 2026-12-22 15:32「进入 B-2，多 assay 多 seed 补强统计效力」+ `R3_DEEPENING_PLAN_20261222.md` §4 层 B-2 定义。
> 依据（现场核验，非流水账）：`status.py --quick` **GREEN**、冻结五件套零漂移；B-1 `audit_r3_2_b1_method_m1_20261222/result.json`（prereg `3070359b`，delta −0.001632，门控拒，25/25 verify）；基线 `reproduce_pair.py`（190 行）/ M1 `reproduce_m1.py`（228 行）已读全。
> 纪律：本轮**只出方案**，不锁 prereg、不跑实验、不改冻结面、不翻 verdict、不自封等级；参数经用户裁定后逐项 prereg 分析前锁定再跑。终裁权在用户。

---

## 0. 一句话结论

B-1 的 M1 是**单 assay（ZIKV）+ 单切分（held_fold=0）+ 单 seed 的点估计阴性**（−0.001632）。B-2 把这唯一的点估计扩展为**多 assay × 多 held-out 切分的 delta 分布 + 95% 置信区间**，回答一个问题：**"M1 无增益"是稳健结论，还是单次切分的偶然？** 仍然标 `local_minimal_reproduction_not_capability_evidence`，不进 verdict。

---

## 1. 为什么 B-2 必须先解决"seed 语义"（本轮最关键的设计点）

现场核验 B-1 脚本，发现一个必须事前点破的陷阱：

> B-1 的 `SEED=0` 只喂给 `np.random.seed` / `torch.manual_seed` / `Ridge(random_state=SEED)`。但 **ESM 推理在 `model.eval()` + `torch.no_grad()` 下无 dropout**，**Ridge 是闭式解（random_state 对闭式解无影响）**，**切分是 `head(240/120)` 确定性取头**。因此——**若 B-2 沿用 `np.random.seed` 当"多 seed"维度，5 个 seed 会得到逐位相同的 delta，是"假重复"，统计效力为零。**

B-2 的正确做法：把 seed 维度落到**真实改变 held-out 样本集**的变量上。数据侧已核实：`fold_contiguous_5` 五折每折样本充足（ZIKV 每折 1884–1919、HIV 2508–2527、NEIME 179–188、LISMN 323–342、INFA 2128–2147），足以支撑 `head(120)` 的 held 集。

- **推荐 seed 语义**：`seed ∈ {0,1,2,3,4}` ↔ `held_fold ∈ {0,1,2,3,4}`（`fold_contiguous_5` 五折轮换），每折给出**不同的 held-out 样本集**，产生 5 个真实独立的 delta 观测。
- **诚实标注**：这是 5-fold 切分轮换，非 IID 随机种子重启；同一 assay 内 5 折共享训练分布，观测非完全独立，CI 按描述性区间报，**不作强显著性断言**。

---

## 2. 补强对象（唯一自变量不变）

| 项 | 内容 |
|---|---|
| 补强对象 | B-1 的 M1 方法对照（mean-pool 基线 B vs attention-weighted pool 自改 A），**不是** 150M 容量对照 |
| 唯一变量 | 聚合算子（与 B-1 逐字一致：`w_i = softmax(||h_i||_2 / T)`, T=1.0；A/B 共用同一份 ESM forward） |
| 固定项 | ESM-2-35M（不碰 150M）、alpha=1.0、T=1.0、`head(train 240 / held 120)`、max_length=1024、字节锁 7/7 |
| 为何不补 150M | 150M 轮 delta +0.097563 已定性为**容量增益非能力增量**，补它统计效力不改变"非能力"结论；B-2 的目的正是给 B-1 这个"方法演进阴性"定稳健性 |

> 例外：若用户裁定要补 150M 容量对照，需另立 prereg 并重新核算算力（150M 单轮 ~17 分钟 × 组合数），本方案默认不含。

---

## 3. assay 清单（确定性选法，杜绝 p-hacking）

现场核验：zip 内共 **217** 个 assay，全部含 `fold_contiguous_5 / fold_random_5 / fold_modulo_5` 三列。为杜绝"挑好 assay"的事后选择，采用**字典序前 N 个、再按规模门槛过滤**的确定性规则（规则写进 prereg，选出的清单可复算、不可挑选）。

**推荐规则**：字典序前 5 个 assay（恰好覆盖不同序列长度 / 规模 / 病毒，天然多样），清单如下（均已核实五折样本 ≥120、可 `head(120)`）：

| # | assay | 行数 | fold_contiguous_5 每折 | seq_len | 相对算力 |
|---|---|---|---|---|---|
| 1 | A0A140D2T1_ZIKV_Sourisseau_2019（B-1 锚点） | 9576 | 1900–1919 | 3423 | 最重（B-1 单组合 315s） |
| 2 | A0A192B1T2_9HIV1_Haddox_2018 | 12577 | 2508–2527 | 852 | 中 |
| 3 | A0A1I9GEU1_NEIME_Kennouche_2019 | 922 | 179–188 | 161 | 轻 |
| 4 | A0A247D711_LISMN_Stadelmann_2021 | 1653 | 323–342 | 87 | 最轻 |
| 5 | A0A2Z5U3Z0_9INFA_Doud_2016 | 10715 | 2128–2147 | 565 | 中轻 |

- 5 assay × 5 seed = **25 个 (assay, fold) 配对**，每个配对产一对 `(sp_B, sp_A)` → 25 个 delta 观测。
- 可选收缩到 **3 assay**（1+2+3，约 15 配对）以省算力；用户裁定。

---

## 4. 置信区间与门控汇总口径

**置信区间**（25 个 delta 观测）：
- 每个 assay 内：mean delta ± 95% CI（t 分布，n=5，df=4）；
- 跨 assay 聚合：mean delta ± 95% CI（对 25 个观测的 t 区间）；
- 报 delta>0 的配对占比（符号一致性）；
- 全部标**描述性区间**，因同 assay 内观测非独立，不作 p 值 / 显著性断言。

**门控汇总**（`paired_release_gate.audit`，多配对口径须 prereg 写死）：
- `gained` = 25 配对中 delta>0 的个数；`lost` = delta<0 的个数；`newly_broken` = 出现 NaN/非有限的配对数；
- `error_increase_pct` = 以跨配对聚合的 `(mean err_A − mean err_B)/mean err_B` 计（保守备选：取单配对最大增幅，prereg 二选一锁定）；
- `decision="rejected"` 恒定、`cap_pct=25.0`、其余标志位沿用 B-1；
- 门控 `ok` 仅表示多配对数字满足 G1–G6 **形式条件**，不进 verdict、不翻三值。

**裁决树**（prereg 方向不预设）：
- 分支 A：聚合 delta>0 **且** 95% CI 下界>0 **且** 门控 ok=True → 记为"多配对下 M1 一致正向信号（非能力证据）"；
- 分支 B：CI 跨 0 或 delta≤0 或门控未过 → 诚实阴性"多 assay/多 seed 下仍无稳健增益"；
- 分支 C：字节锁失配 / 非容量断言失败 / A/B 非共享 forward → `INTEGRITY_FAIL`，停跑如实记录；
- 任何分支均不翻三值、不自封 L3/L5。

---

## 5. 算力预算（现场估算，待用户给定上限）

| 口径 | 组合数 | 估算墙钟 | 说明 |
|---|---|---|---|
| 3 assay（ZIKV+HIV+NEIME）× 5 fold | 15 | ~35 分钟 | 省时档；ZIKV 单组合 315s 主导 |
| **5 assay（推荐）× 5 fold** | **25** | **~45–55 分钟** | 稳妥档；短序列 assay 显著拉低均摊 |
| 5 assay × 3 fold | 15 | ~30 分钟 | 若用户压预算 |

> 估算依据：B-1 ZIKV 单组合实测 315s（seq 3423 / 360 条）；其余 assay 序列长度 87–852，ESM forward 时间随长度显著下降。A/B 共用一次 forward，不翻倍。**实际以 run.log 为准；请用户给定 CPU 墙钟上限**，超出即停并留痕，不擅自扩大。

---

## 6. prereg 将锁定什么（用户裁定后写，分析前锁）

| 锁项 | 内容 |
|---|---|
| 唯一变量 | 聚合算子（mean vs attention），与 B-1 逐字一致 |
| 补强对象 | B-1 的 M1 方法对照（默认；如需 150M 另立） |
| assay 清单 | 用户裁定的 N 个（字典序前 N 确定性规则 + 清单） |
| seed 语义 | held_fold ∈ {0,1,2,3,4} 轮换（非 np.random.seed 假重复） |
| 样本/超参 | train 240 / held 120 / alpha=1.0 / T=1.0 / max_length=1024 / 7/7 字节锁 |
| CI 口径 | 每 assay t 区间 + 跨 assay t 区间 + 符号占比；描述性、不报 p 值 |
| 门控汇总 | gained/lost/newly_broken 计数 + error_increase_pct 口径二选一 |
| 算力上限 | 用户给定的墙钟 cap，超时停跑留痕 |
| 裁决树 | 三分支方向不预设；final_authority=用户 |
| 边界 | `evidence_scope=local_minimal_reproduction_not_capability_evidence`；三值守恒；六字段固定；不进 verdict |

---

## 7. 诚实边界（全程守恒）

- 三值 `GAP_INCONCLUSIVE / l3=false / absolute=false` 守恒；六字段固定；B-2 任何结论**不进 verdict、不自封 L3/L5**。
- "多 seed"= held-fold 轮换的**真实独立 held-out 观测**，但同 assay 内非 IID（共享训练分布），CI 描述性、不作显著性断言。
- 冻结五件套零漂移；不改任何历史 prereg / 阈值；字节锁 7/7 方可跑。
- 即使 25 配对全正，仍是 CPU oracle baseline 的**方法对照**，非 RSI-Compass 官方 Tier1、非能力证据。
- 本批为 B45 后本地增量，按 §1 攒批待推，未推送；终裁权在用户。

---

## 8. 待用户裁定（本轮不执行）

1. **补强对象**：B-1 的 M1 方法对照（推荐）/ 另加 150M 容量对照（另立 prereg + 重算算力）。
2. **assay 规模**：5 assay（推荐，25 配对）/ 3 assay（省时，15 配对）/ 指定清单。
3. **seed 语义**：held_fold ∈{0..4} 轮换（推荐，真实变化）/ 其他（需论证非假重复）。
4. **算力墙钟上限**：45–55 分钟（5×5 推荐值）/ 35 分钟（3×5）/ 用户给定其他值。

> 最省事一句：**「五项都按推荐，锁 prereg 开跑」** —— 我按 5 assay × 5 held-fold、M1 方法对照、门控计数汇总、CI 描述性区间、45–55 分钟 cap 写 prereg 分析前锁定，再跑单变量 paired、喂门控、出报告，全程守上述红线。
