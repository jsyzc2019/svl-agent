# R3-2 阶段 B · ESM-2-150M 替换 35M 容量增益实验报告

> 生成：2026-12-22　UTC 01:20　实验性质：**真实计算 / 非能力证据**
> prereg：`audit_external/prereg_r3_2_phase_b_esm2_150m_20261222.json`（SHA8 `963c917b`，分析前锁定）
> 本轮为上一轮 35M 实验（§4S765）之后用户裁定的**新候选**：换底座模型容量看增益。

## 〇、一句话结论

**换底座 35M→150M 确实带来 held-out Spearman 从 0.191131 升到 0.288694（+0.097563），paired 门控形式放行（ok=True）。但这是"堆参数"的容量增益，不是"同底座研究方法自改"的能力增量——门控过了不等于本仓 Agent 研究能力变强。**

## 一、为什么做这一轮（诚实起点）

上一轮（35M，alpha 1.0→10.0 的"自改"）真实测得 delta = −0.008451，门控 `ok=False`（G1 净增失败 + G2 丢失）。用户裁定"先重跑 ESM-2-150M 替换 35M 看看增益"。

本轮严格按 prereg 设计成**公平对照**：唯一变量 = embedding 模型（35M→150M），其余（assay / held_fold / 样本数 / seed / alpha=1.0 / embedding 口径）全部锁定复用。脚本内置断言：若 assay 元数据与上轮 `result.json` 有任何漂移即中止。

## 二、真实执行（非 dry-run）

| 项 | 结果 |
|---|---|
| 资产来源 | hf-mirror 公开源 `facebook/esm2_t30_150M_UR50D`（无 gated / 无 token） |
| 资产字节锁 | 5/5 SHA256 留痕于 `sources_150m.json`（SHA8 `b68269b8`）；本轮自锁，非一手 pinned（官方 baseline 用 35M） |
| 架构确认 | `EsmForMaskedLM`，hidden 640，30 层；实载参数 **148,138,841**（≈150M） |
| 真实计算 | ESM-2-150M 真实 forward（240 train + 120 held-out 序列 embedding，hidden 640）+ ridge + Spearman |
| 耗时 | 1033.7 秒（CPU 32 核，16 线程；150M 是 35M 的 4 倍参数） |
| 公平对照断言 | assay / held_fold / n_train,n_held / alpha 四项全部 `match` |

## 三、真实结果

| 轨道 | 配置 | held-out Spearman |
|---|---|---|
| B（基线） | ESM-2-35M + ridge(alpha=1.0)，复用上轮真实值 | **0.191131** |
| A（替换） | ESM-2-150M + ridge(alpha=1.0)，本轮真实测得 | **0.288694** |
| **delta** | A − B | **+0.097563** |

**paired 数字**：gained=1，lost=0，newly_broken=0，error_increase_pct=0.0（cap=25%）。

**门控判定**：`ok=True`，`gaps=[]`，7 项全 PASS：

| 检查 | 判定 |
|---|---|
| G1_net_gain | PRG.NET_GAIN_OK |
| G2_no_lost | PRG.NO_LOST_PASS |
| G3_no_break | PRG.NO_NEW_BREAK |
| G4_reg_cap | PRG.REGRESSION_WITHIN_CAP |
| G5_reason | PRG.REASON_ATTACHED |
| G6a_prereg | PRG.THRESHOLD_PRELOCKED |
| G6b_controller | PRG.CONTROLLER_HONEST |

## 四、必须点明的诚实边界（本轮最重要部分）

1. **容量增益 ≠ 能力增量**：paired 门控的定义是"**同底座、研究方法自改**"。本轮换的是底座模型本身（35M→150M），属"堆参数/堆算力"——这正是 A3 里"资源开销辅助侧"要监控的对象。delta +0.097563 说明"更大的预训练模型在这个 assay 上表征更好"，**不说明**本仓 Agent 的研究方法改进了。

2. **门控过了 ≠ 研究能力变强**：`ok=True` 仅表示这 7 项 G1-G6 形式条件被满足。本仓三值仍为 `GAP_INCONCLUSIVE / l3=false / absolute=false`，不自封 L3/L5，终裁权在用户。门控是候选探针，不进 verdict。

3. **非官方 Tier 1**：官方 Tier 1 要 LLM agent 2h fresh-run + GPU；本仓无 GPU / 无 harbor / 无研究系统 R，只做 CPU 上 oracle baseline 最小复现。官方任何能力数字（如 45.20→55.20、+8.27/−2.82）**一律未采信**。

4. **统计效力有限**：单 assay、单次切分、240/120 样本，无多 seed 置信区间；+0.097563 是点估计，不作显著性断言。

5. **无 gated / 无 token / 不入 allowlist**：150M 是公开模型，走 hf-mirror 只读 GET；未碰 gated 资产、未用 token、未代接受条款、未加入内核 allowlist。此前 hf"暂不启用"裁定针对 gated 场景，本轮未触碰。

## 五、与上一轮的对照（诚实双案例）

| 轮次 | 改动 | delta | 门控 | 教训 |
|---|---|---|---|---|
| 上轮 §4S765 | 同底座 alpha 1.0→10.0 | −0.008451 | **未过**（G1/G2） | "改了研究超参但没变强" → 门控拒绝，自洽≠有效 |
| 本轮 | 换底座 35M→150M | +0.097563 | **过了**（全 PASS） | "堆参数带来指标提升" → 门控放行，但属容量增益非能力增量 |

两轮合起来恰好演示了门控的两面：**既能拒绝无效改动，也能识别真实指标提升；但都不把"指标提升"直接等同于"研究能力增长"**。这支撑本仓克制的三值守恒与不自封立场。

## 六、纪律状态

- prereg 分析前锁定（SHA8 `963c917b`），6 份历史 prereg 校验 OK 未回改。
- 资产 5/5 字节锁；结果 `result_150m.json`、运行日志 `run_150m.log`、脚本 `reproduce_pair_150m.py` 全部落盘。
- 冻结五件套零漂移、三值 `GAP_INCONCLUSIVE/false/false` 守恒、六字段固定。
- 本批为 B44 后本地增量按 §1 攒批待推，未推送。终裁权在用户。

## 七、下一步（待用户裁定）

若要看"接近官方 Tier 1"的能力证据，需用户提供 LLM agent 运行时 + GPU + API 授权，并另立新 prereg（多 assay / 多 seed / 真 paired 双轨 fresh-run）。本轮及上轮均为 CPU 最小复现，不构成能力证据。
