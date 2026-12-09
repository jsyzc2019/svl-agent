# E1 门槛统计前提 · Safari 打靶研读（2026-12-09）

> 用户授权『你自行Safari1小时吧』——自主选题域外打靶，约一小时。
> 一手取证：Conformal Risk Control（arXiv:2208.02814v4）+ ReCIRC（arXiv:2609.38112），abs + 全文 HTML 原始字节 + SHA256，逐字锚 11/11 命中，三注入自咬全抓。
> prereg：`audit_external/prereg_safari_e1_threshold_20261209.json`（SHA `a0b2910c…`，13:15:44Z 锁定，先于锚点分析）。
> 红线：只做统计方法学一手打靶，产出认知结论；**不编译门禁、不落地 E1 实施、不改 E1 候选状态、不碰冻结基线、不翻 verdict、不自封等级**。终局裁定权在用户。

---

## 1. 为什么打这个靶

工程债候选 **E1**（`ENGINEERING_DEBT_CANDIDATE_DUAL_GATE_THRESHOLD_20261209.md`）提议把布尔双闸门升级为「论文式双向阈值发版门槛」：冻结 paired 集产安全/效用两个连续量 → 双向阈值（安全改善≥X pp 且效用回退≤Y pp）→ prereg 先锁事后不可调 → 冻结版本化制品 → 拒绝留痕。该轮廓来自 AgentDoG2 的 release criteria（ASR−10pp 且 Utility≥−10pp）。

本轮不自问「E1 该不该做」（那是用户裁定），而打它**隐含的统计学前提**：**这样的阈值能不能给可靠的保证？「prereg 先锁、事后不可调」的方法学依据是什么？保证在什么条件下成立？** 用 A 级统计方法一手检验，而非拍脑袋。

## 2. 三问裁决

### F1 · 阈值保证是否有一手支撑 → 命中（但边际）

Conformal Risk Control（Angelopoulos/Bates/Fisch/Lei/Schuster，UC Berkeley/MIT/Stanford/Google Research）一手逐字：

> "We extend conformal prediction to control the expected value of any monotone loss function."
> "the conformal risk control procedure is tight up to an O(1/n) factor."
> "model-agnostic, distribution-free, finite-sample guarantees"

给出：对任意单调有界损失 ℓ，构造阈值 λ̂ 使 **E[ℓ(C(X_{n+1}),Y_{n+1})] ≤ α**，分布无关、有限样本、紧到 O(1/n)。**方向层面**：预先设定 α（阈值）并获统计保证，有一手方法支撑——支持 E1「prereg 先锁阈值」这一环不是空想。

**但**：保证是 **marginal**（对校准分布可交换的新样本），不是 conditional、不是任意漂移。

### F2 · paired 双侧是否有方法学依据 → 命中

同一手明确列出：

> "multiple and adversarial risk control, and expectations of U-statistics"
> "Suppose the researcher wants to control the risk under a distribution shift."

多指标/双侧风险可在同一框架下同时控制，且专门处理分布漂移下的重定义。**方法学层面**：支持「安全侧与效用侧 paired 双侧同时度量、避免只报单一 ASR」，与 AgentDoG2 release criteria 同向。E1 的双向阈值轮廓方向不算拍脑袋。

### F3 · 对我不利：保证在 OOD/难样本上退化 → 强命中

两篇一手合证：

- CRC 自己承认："a total variation bound describing the way standard (unweighted) conformal risk control **degrades**"，并引 "Conformal prediction beyond exchangeability"——可交换性破了保证会退化。
- ReCIRC（2026-09）逐字："this marginal guarantee often **overprotects easy cases and underprotects hard ones**"、"a raw threshold is not a risk scale"、"the same threshold that yields nearly zero conditional risk on easy inputs can leave hard inputs far above the target level"。

**后果**：E1 若只锁**单一全局**双向阈值，该阈值在 OOD/难样本/条件子群上会 underprotect——**恰恰是发版门槛最该兜住的失败面**。ReCIRC 的解法（按输入估计条件风险重参数化阈值）反向印证：单一固定阈值不足以覆盖条件异质性。

## 3. 裁决：REFINE

| 问 | 命中 | 结论 |
|---|---|---|
| F1 阈值可靠性 | ✅ | 保证存在但 marginal |
| F2 paired 双侧 | ✅ | 多风险控制有一手支撑 |
| F3 对我不利 | ✅ 强 | 边际≠条件、漂移退化、hard inputs underprotected |

F1/F2 命中→方向成立、不 OVERTHROW；F3 强命中→适用范围必须收窄、不能 DEFENDED。按 prereg 决策树落 **REFINE**。

## 4. REFINE 后的 E1 轮廓（仅认知，不落地）

1. **保留**「度量→双向阈值→prereg 先锁→冻结版本化制品→拒绝留痕」主轮廓（方向有一手支撑）。
2. **补限制①**：阈值保证是 marginal、以校准分布可交换为前提；OOD/漂移下退化，须标注 evidence_scope 并另设重校准/覆盖率监测。
3. **补限制②**：单一全局阈值 overprotect easy/underprotect hard；paired 双侧须按条件风险/子群分层报告，不能只报总体两个聚合量。
4. **补限制③**：「prereg 事后不可调」是提交前治理锁定（防 p-hacking），非数学上绝对不可调；阈值调整须作为**新候选**重新 prereg + 留痕。

> 与 R3-2 的对接：F3 恰是 R3-2「OOD paired 验证」设计必要性的统计学依据——OOD held-out 与 paired 双侧不只是「谨慎起见」，而是一手证明的边际保证盲区。可作为 R3-2 排期设计的方法学背书（排期占位，不实施）。

## 5. 关键数字（一手，理论/ publisher，不作本仓能力证据）

| 项 | 值 | 口径 |
|---|---|---|
| CRC 保证 | E[ℓ]≤α，tight O(1/n) | 分布无关有限样本边际保证 |
| 适用损失 | 任意单调有界损失 | FNR / graph distance / token-F1 等 |
| 漂移处理 | total variation bound（退化界） | 标准 CRC 在漂移下退化 |
| ReCIRC | 保留边际保证 + 近似/渐近条件保证 | 按条件风险重参数化阈值 |

## 6. 本轮处置

- **定性**：Safari 打靶完成，裁决 REFINE；无机制缺口需编译。
- **不做的**：不编译门禁、不新增探针/测试、不碰冻结基线、不改 E1 候选状态、不翻 verdict、不自封等级、不把理论数字当本仓能力证据（`evidence_scope: external`）。
- **落档**：`audit_external/safari_e1_threshold_20261209/`（prereg + SHA、4 一手原文 + SHA、engine.py、engine_result.json、result.json）+ 本笔记。
- **推送**：按 `PUSH_POLICY.md`，本轮为一般性借鉴/认知增量，**攒 2∽3 批再推**，不即时推（B10 之后本轮为第 2 批待推增量）。

## 七·六字段（恒定）

```
{"verdict_unchanged": true, "consumed": false, "is_gate_verdict": false,
 "ambient_still_zero": true, "enters_verdict": false, "never_self_declare_L5": true}
```
