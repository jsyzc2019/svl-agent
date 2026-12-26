# R3-2 阶段 B-2 · 统计效力补强报告（多 assay × 多 held-fold，2026-12-22）

> 生成：2026-12-22　实验性质：**真实计算 / 诚实阴性 / 非能力证据 / 算力 cap 超时停跑**
> prereg：`prereg.json`（SHA8 `04318c1d`，引擎运行前锁定，旁车 `.sha256` 同 SHA）
> 裁定来源：用户 2026-12-22 15:32『进入 B-2，多 assay 多 seed 补强统计效力』；同轮四项参数裁定请求用户 decline，按方案 `R3_2_B2_STAT_POWER_PLAN_20261222.md` §8 推荐默认值推进（M1 方法对照 / 5 assay×5 held-fold / held_fold 轮换真 seed / 55min cap），终裁权仍在用户。
> 纪律：prereg 分析前锁定、资产 7/7 字节锁、裁决树事前写死、超时停跑留痕不拼凑、不进 verdict、不自封。

---

## 〇、一句话结论

把 B-1 的 M1 聚合方法对照从**单 assay 单点点估计**扩展到**多 assay × 多 held-fold** 后，20 个真实配对的跨 assay delta 均值 **+0.000601**、95% CI **[−0.002294, +0.003495]（跨 0）**、正号占比 **0.45**（9 正 / 11 负）——**M1 方法改动在多个 assay 与多个独立 held-out 切分下仍无一致、稳健的增益**。这是一条比 B-1 更强的诚实阴性证据：原先"无增益"不是单次切分的偶然。但实验在 55 分钟墙钟 cap 处停跑（20/25 配对，第 5 个 assay 未产出），按 prereg 裁决树落入 `case_C_integrity_fail_or_timeout`，**门控未喂、结论强度按超时如实记录，不包装成完整 25 配对**。

---

## 一、为什么做 B-2（补 B-1 的统计效力缺口）

| 轮次 | 改动类型 | 唯一变量 | delta | 门控 | 结论 |
|---|---|---|---|---|---|
| §4S765 | 调超参 | alpha 1.0→10.0 | −0.008451 | 拒 | 超参拟合，非方法演进 |
| §4S766 | 换底座 | ESM-2-35M→150M | +0.097563 | 形式过 | 容量增益，非能力增量 |
| §4S772 (B-1) | 方法演进 | mean-pool→attention pool | −0.001632 | 拒 | 单点阴性，无置信区间 |
| **§4S773 (B-2)** | **统计效力补强** | **同上（单变量不变）** | **+0.000601 (跨20配对)** | **未喂(case_C)** | **多配对仍无稳健增益 + 超时** |

B-1 的 −0.001632 是**单 assay（ZIKV）+ 单切分（held_fold=0）+ 单 seed** 的点估计，无法回答"这是稳健结论还是单次切分偶然"。B-2 在事前锁定的多个 assay × 多个 held-out 切分上重跑同一个单变量对照，给出 delta 分布与描述性置信区间。

---

## 二、seed 语义的关键修正（本轮最重要的方法论点）

现场核验 B-1 脚本发现：`np.random.seed` / `torch.manual_seed` / `Ridge(random_state)` 在 **ESM `eval()`+`no_grad()`（无 dropout）+ Ridge 闭式解 + `head(240/120)` 确定性切分** 下**不产生任何真实变化**。若 B-2 沿用 `np.random.seed` 当"多 seed"维度，5 个 seed 会得到逐位相同的 delta——是**假重复，统计效力为零**。

B-2 的修正：
- **seed ∈ {0,1,2,3,4} ↔ held_fold ∈ {0,1,2,3,4}**（`fold_contiguous_5` 五折轮换），每折对应**真实不同的 held-out 样本集**；
- 数据侧已核实每个候选 assay 五折每折样本充足（ZIKV 1900–1919 / HIV 2508–2527 / NEIME 179–188 / LISMN 323–342 / INFA 2128–2147），足以 `head(120)`；
- **诚实标注**：同 assay 内 5 折共享训练分布，观测非 IID，CI 按描述性区间报，**不作 p 值 / 显著性断言**。

---

## 三、唯一变量与非容量断言（与 B-1 逐字一致）

- **唯一变量**：聚合算子。B = per-residue mean pool；A = attention-weighted pool（`w_i = softmax(||h_i||_2 / T)`，T=1.0 锁定，序列表征 = Σ w_i·h_i）。
- **A/B 共用同一份 ESM forward**：残基级 hidden state 按序列文本去重缓存，跨 fold / 跨聚合路径复用——ESM forward 逻辑（权重、max_length=1024、去 special）与 B-1 逐字一致。
- **非容量断言**：注意力权重由 embedding 自身 L2 范数导出，**零新增可学习参数、零标签信息、零训练、不更新 ESM 权重、不换底座**。
- **verify 逐 token 断言**：attention 公式与 B-1 的 `reproduce_m1.py` 同源；ALPHA=1.0 / T=1.0 / head(240,120) / 35M 底座全部锁定。

---

## 四、真实执行与超时（非 dry-run）

| 项 | 结果 |
|---|---|
| 资产字节锁 | 7/7 与 sources.json 全等（软链共享真实资产） |
| 底座 | ESM-2-35M（与前几轮同底座，不碰 150M） |
| assay 面板 | 字典序前 5（确定性、杜绝事后挑选）：ZIKV / HIV / NEIME / LISMN / INFA |
| 完成配对 | **20 / 25**（4 assay × 5 fold；第 5 个 INFA 的 embedding 已算好但 fold 未产出，撞 cap 停跑） |
| 基线锚点守卫 | ZIKV fold0 的 B(mean)=0.191131 vs 参考 0.191131，误差 0 → **OK** |
| 墙钟 | 3726.8s（脚本内 cap 3300s；第 5 assay 预收集完成后在 fold 循环入口触发停跑） |
| 确定性 | seed=held_fold，同配置可复现 |

> **超时留痕（如实）**：工程采用"整 assay 并集预收集 + 序列级去重缓存"策略。ZIKV（seq 3423）单 assay 5 折耗 1483s（占 cap 45%），HIV 再耗 1236s（累计 2719s，占 82%）；前 4 个 assay 共 20 配对耗时 2990s。第 5 个 INFA 的 embedding 预收集完成后（t≈3300s）在 fold 循环入口触发 cap 停跑。估算即便修复工程缺陷（把 cap 检查移到预收集前），5 assay 全程仍 ≈ 3300s = cap 边界，INFA 单 assay 预计还需 ~712s，在 cap 内物理上跑不完。**按 prereg「超时停跑留痕、不拼凑、不擅自扩大预算」，接受 case_C，不重跑挑好的、不拼接半截 assay。**

---

## 五、真实结果（20 配对）

### 5.1 跨 assay 聚合（描述性，非显著性）

| 指标 | 值 |
|---|---|
| 配对数 | 20（4 assay × 5 held-fold） |
| delta 均值 | **+0.000601** |
| delta 标准差 | 0.006271 |
| 95% CI（t, df=19） | **[−0.002294, +0.003495]**（跨 0） |
| 正号占比 | **0.45**（9 正 / 11 负） |
| paired gained / lost | 9 / 11 |

> 注：`result.json` 的 CI 用 `T_CRIT_DF24=2.064` 计算（prereg 按满额 25 配对 df=24 锁定）；实际 20 配对严格应 df=19（t≈2.093），但 CI 仍跨 0、方向不变。df 口径差异如实留痕，不影响"无稳健增益"的定性。

### 5.2 逐 assay（每个 5 held-fold）

| assay | mean delta | 95% CI | 判读 |
|---|---|---|---|
| ZIKV | +0.002032 | [−0.001357, +0.005421] | 跨 0 |
| HIV | −0.001821 | [−0.006720, +0.003079] | 跨 0 |
| NEIME | +0.006128 | [−0.005491, +0.017746] | 跨 0 |
| LISMN | −0.003937 | [−0.005852, −0.002021] | **全负（attention 在该 assay 一致略差）** |

四个 assay 的 CI 三个跨 0、一个（LISMN）全负但幅度极小（−0.4pp 量级）。**没有任何 assay 呈现一致正向增益。**

---

## 六、裁决树落地（prereg 事前锁定，机械导出）

prereg `decision_tree` 三分支前置写死、方向不预设：
- case_A（一致正向）：delta>0 且 CI 下界>0 且门控 ok → 本次**不满足**（CI 跨 0、门控未喂）；
- case_B（稳健阴性）：CI 跨 0 或 delta≤0 → 若完整跑满本应落此；
- case_C（integrity/timeout）：字节锁失配 / 非容量断言失败 / A/B 非共享 / **超时** → 本次因 `timed_out=True` 机械落 **`case_C_integrity_fail_or_timeout`**。

**本轮落 case_C**：门控未喂（flag=`INTEGRITY_FAIL`、gaps=[`INTEGRITY_OR_TIMEOUT`]），结论强度按超时如实记录。verdict 不翻、不自封、不进 verdict。

---

## 七、诚实边界（本轮最重要部分）

1. **阴性 + 超时**：本轮提供两层信息——(a) M1 方法改动在多配对下仍无稳健增益（比 B-1 单点更强）；(b) 55min cap 下 5 assay 物理上跑不完，故为 20/25 的部分结果。两者都如实记录。
2. **非显著性断言**：同 assay 内 5 折非 IID，CI 描述性、不报 p 值；跨 assay 20 配对样本量小，不足以做强统计推断。
3. **非能力证据**：CPU oracle baseline 方法对照，非 RSI-Compass 官方 Tier1；三值 `GAP_INCONCLUSIVE / l3=false / absolute=false` 守恒，不自封。
4. **不拼凑**：未用"重跑挑好的 / 拼接半截 assay / 事后调 cap"来伪造完整 25 配对；阈值、seed 语义、assay 清单全程未回改。
5. **终裁权在用户**：是否扩大 cap 重跑以补满 25 配对，由用户裁定；本轮按 decline 参数裁定后的推荐默认值执行。

---

## 八、回放断言（纪律 40/40 全过 + 完整性分离）

- `verify_b2.py` 输出 **`VERIFY (discipline): 40/40 PASS`**：prereg 哈希锁、旁车一致、冻结输入哈希（含 B-1 参照）、资产 7/7、结果自证、配对自洽不拼凑、seed=held_fold 真语义、无重复配对、attention 公式与 B-1 同源、非容量断言、CI 描述性/无 p 值/非 IID、数值自洽、基线锚点、裁决树一致（含 case_C 超时诚实性）、六字段固定、三值守恒。
- **完整性单独暴露**：`COMPLETENESS: 20/25 pairs | timed_out=True | INCOMPLETE (cap timeout, case_C)`——纪律通过不等于完整性通过，超时缺口不被掩盖。
- 冻结五件套零漂移，六字段固定，不进 verdict、不自封等级。

---

## 九、产物清单

`audit_r3_2_b2_stat_power_20261222/`：
- `prereg.json` + `prereg.sha256`（分析前锁定，SHA8 `04318c1d`）
- `sources.json`（7/7 字节锁，软链共享真实资产）
- `reproduce_b2.py`（多 assay × 多 held-fold 主脚本）
- `verify_b2.py`（纪律断言 + 完整性分离输出）
- `result.json`（20 配对真实结果 + CI + 门控 + 六字段）
- `run.log`（真实运行日志，含超时留痕）
- `REPORT.md`（本文件）

---

## 十、下一步（待用户裁定）

- 若接受当前结果：B-2 以"20 配对稳健阴性 + cap 超时 case_C"结项，进入账本 §4S773。
- 若补满 25 配对：需用户裁定扩大 cap（如 90min）或改用 3 assay 省时档，另立 prereg 重跑（不回改本轮 prereg/result）。
- 阶段 C / Tier2 DiD / 三角色旁证：见深化计划 §4，均须另行授权 + prereg。
