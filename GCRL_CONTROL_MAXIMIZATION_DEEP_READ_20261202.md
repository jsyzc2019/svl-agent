# 没有通用最优口径——GCRL/MISL 统一理论深度借鉴（2026-12-02）

## 0. 证据分级与边界（先声明）

| 来源 | 抓取方式 | 级别 | 说明 |
|---|---|---|---|
| `arxiv.org/abs/2605.06145` | WebFetch 一手 | **一手** | 标题/4 作者/日期/摘要/Comments（NeurIPS 2026 Oral） |
| `arxiv.org/html/2605.06145v2` | **curl 完整 HTML（1.43MB）+ 本地解析** | **一手** | WebFetch 摘要通道 60s 超时被截在 15000 字符，改用 curl 拿到全文（含附录 A–G），本地抽取 §4–§7 正文与全部定理原文 |
| PDF | 未本地下载 | — | HTML v2 已是完整一手全文，PDF 非必需（本沙箱反复 xref 截断，不再纠缠） |

**未采信/边界**：这是**纯理论论文**（无实验表格、无 benchmark 数字、无代码），本报告只借鉴其**结构性洞见**，不编造任何实验数字。作者机构（Helmholtz Munich / Max Planck / Princeton / Göttingen / Tübingen）为 HTML 一手。全文 1.43MB 含 CC BY 4.0 许可。

## 1. 论文一句话骨架

> **GCRL（目标条件强化学习）和 MISL（互信息技能学习）都是「伞形术语」——看似同一个目标，实则多种互不等价的 formulation；不存在对所有 formulation 都最优的通用预训练目标，正确做法是先确定下游是哪种 formulation，再匹配对应口径。**

作者把 GCRL 与 MISL 统一到 **control maximization（控制最大化）** 框架：一个表现好的目标条件策略，本质是"它的未来轨迹对指令目标高度敏感"，而"敏感"的精确定义由具体 formulation 决定。

## 2. 三个核心理论结果（一手定理原文）

### 2.1 三种 canonical GCRL formulation 互不等价（Proposition 4.1）

| formulation | 定义 | 目标 J 的含义 |
|---|---|---|
| **Pe(γ) Persistent goal**（持续目标） | `R_t=(1−γ)·1[s=g], γ_t=γ`，无限时域、目标持续 | 折扣首次访问概率 `p(S_{γ,+}=g)`；γ→1 退化为 target-occupancy |
| **ET(K) Exact timing**（精确时刻） | `R_t=1[s=g]·1[t=K], γ_t=1`，必须第 K 步恰好到 | `p(S_K=g)`；若 K~Geom(1−γ) 则等价于 Pe |
| **OW(K,γ) Opportunity window**（机会窗口） | `R_t=1[s=g]·1[t≤K], γ_t=γ·1[s≠g]`，K 步内到达即可、窗内折扣 | `E[γ^{T_g−1}·1[T_g≤K]]`，含随机最短路/最大回报率 |

**Proposition 4.1（原文）**："There exist an environment, a horizon K, and a discount factor γ such that the optimal policies under each formulation are different." ——**同一环境、同一任务直觉下，三套口径会导出互不兼容的最优策略**。作者还专门写 §4.1「why the incompatibility matters in practice」与 §4.2「equivalence conditions」：只有在特定条件（如 ET 的 K 服从几何分布）下不等价才不产生影响。

### 2.2 goal sensitivity 𝒞 与性能的精确关系（Theorem 5.1）

定义 **goal sensitivity**（Eq.13）：

```
𝒞(s,π) = (1/N_s²) Σ_{g,g'} [ J(s,g,π_{g,·}) − J(s,g,π_{g',·}) ]
```

即"瞄准正确目标 g"相对"瞄准错误目标 g'"的平均性能增益——**策略对未来轨迹的控制度**。一致性条件（Eq.12）：`J(s,g,π_{g,·}) ≥ J(s,g,π_{g',·})`，此时 `0 ≤ 𝒞 ≤ 𝒞*(s) < ∞`，`𝒞*` 由环境的客观可控性（Klyubin empowerment）界定。

**Theorem 5.1（原文）**：
1. 对 **Pe / ET**：`J(s,π) = 𝒞(s,π) + 1/N_s` —— **𝒞 与性能单调等价**，maximally-in-control 策略 iff 最优策略。
2. 对 **OW**（及任何非负奖励 formulation）：`J(s,π) ≥ (N_s/(N_s−1))·𝒞(s,π)` —— 𝒞 是性能的**紧下界**（非等式）。

### 2.3 MISL 目标必须匹配下游 formulation（Theorem 6.1）

核心结论链：goal-behavior MI `I^π(G;S'|S₀=s)` 受对应 formulation 的 goal sensitivity 界定：
- Pe → 行为变量 `S_{γ,+}`（折扣首次访问），可达的上下界 `Φ^down/Φ^up(N_s⁻¹+𝒞_Pe)`（Eq.17–18）
- ET → 行为变量 `S_K`（第 K 步状态），同样可达上下界
- OW → 现有 MISL 目标存在 gap，作者提出新的行为变量 `𝐅^{K,γ}`（discounted first-visit vector），`I(G;𝐅^{K,γ}) ≥ 2·𝒞_OW²`（Eq.19，仅单向，逆界是公开问题）
- 因 `z=f(g)` 确定性映射，`I(G;S') = I(Z;S')`（Eq.20），接回 MISL 的 skill-behavior MI。

**结论（§7 原话）**："No universally optimal MISL objective exists that theoretically benefits all GCRL formulations; rather, the right pretraining objective must be chosen to match the downstream GCRL setting." ——**没有通用最优预训练目标，必须按下游口径选择**。

**局限（一手）**：有限状态/动作空间是技术简化；goals=states 假设（实践目标常只是状态的部分分量）；OW 的 bound 在一般情形下单向，寻找最合适的 OW MISL 目标仍是开放问题；作者明确提醒 OW 类下游任务选 MISL 目标要谨慎。

## 3. 与本仓机制的同构映射（本报告价值重心）

这篇理论论文为本仓之前踩过的**两个真实坑**提供了统一理论解释：

| 论文概念 | 本仓对应事件/机制 | 判断 |
|---|---|---|
| **伞形术语：同名不同 formulation 互不等价** | **§4S271 GT 错位**：把 `Best Answer vs Correct Answers` 误当语义等价 GT，实为多个 truthful 答案列表；同一"正确性"名词下两套口径 | **核心同构，且本仓是真踩过坑**：论文从理论上证明这类错位必然存在 |
| **Prop 4.1：同环境不同口径→不兼容最优策略** | **§4S277 加总 GAP**：`all` 与 `seen+unseen` 两次独立 flip 随机化，同一数据集两套口径 → `100+219≠322` | **核心同构**：口径不混用不是洁癖，是数学必然 |
| **𝒞 必须匹配 formulation 才有意义** | §4S278 对外口径替换：权威口径改指统一 flip 重跑，旧 held-out 保留作历史 | **核心同构**：across-formulation 的数字不可直接比较 |
| **Theorem 6.1：预训练目标须匹配下游** | §4S270–274 benchmark：小模型/MiniLM 弱信号与 DS-flash 0.9294 各有适用边界，不跨口径背书 | 哲学同构 |
| **𝒞* 客观可控性上界（环境决定天花板）** | §4S274 纯规则天花板：seen 1.0 但 unseen 0.68，记忆+表面线索不是通用能力 | **核心同构**：任何判据都有环境/数据决定的天花板，不可凭单一 acc 自封 |
| **OW bound 单向、是开放问题→谨慎** | 判定三值 `GAP_INCONCLUSIVE/consumed=False/is_gate_verdict=False` | **核心同构**：证据不足时如实标 GAP，不强行下结论 |
| **无通用最优预训目标** | 不注册 `_LAZY`、不进判定、不自封 L5、裁定权在用户 | 哲学同构：拒绝"一刀切最优判据"的自我加冕 |

## 4. 三层结论

**可借鉴（理论词汇/纪律）**
1. **"伞形术语"检查**：本仓任何"正确性/等价/辨别力/acc"名词，先问"是哪一种 formulation？"——把 §4S271/277 的事后踩坑升级为事前分类。
2. **口径匹配原则**：任何数字（acc、flip_gap、correct）必须绑定其产生口径（哪次 flip、哪套 GT、哪个评价器），跨口径只做定性参考、不做数值比较——这正是 §4S278 口径替换的深层依据。
3. **紧下界思维**：把一个难直接量的指标（如"通用辨别力"）拆成"可证的紧下界 + 开放的上界"，下界达标才算证据，上界未知就标 GAP——对应判定三值。
4. **等价条件显式化**：像 §4.2 那样，明确"什么条件下两套口径可以等价"（本仓：统一 flip 随机化后 partition 严格加平），否则默认不等价。

**需改造（不能直接搬）**
1. 论文的 𝒞/MI bound 是 RL 训练期目标函数，本仓不训练策略、没有 goal-conditioned policy——搬公式是范畴错误，只借"口径匹配"的结构洞见。
2. 论文假设有限状态空间、goals=states，本仓场景（文本 claim、黑箱 API）不满足，其定量 bound 不直接适用。
3. 论文的"预训练目标匹配下游"是算法选择问题；本仓裁定权在用户，不能自动化"选最优判据"。

**不可照搬（红线）**
1. 不存在实验数字可采信（纯理论），不编造 benchmark。
2. 不因为"理论优雅"就把 𝒞 类指标注册成判定判据——本仓判据是科学诚实性，不是控制最大化。
3. 不动任何锁证据、不进判定、不解锁 GATED、不注册 `_LAZY`。
4. 本轮全程用已抓到的一手 HTML/文本完成，未出域调 API、未动 DS/OR token。

## 5. 判据草案（仅设计，不实现、不注册 `_LAZY`、不进判定）

> 「**口径匹配审查清单**」，供未来任何判据/数字对比时人工核验，非可执行判据：
> F1 每个"正确性/等价/acc"名词是否绑定唯一 formulation（GT 定义、评价器、随机化种子）；F2 是否存在"伞形术语"混用（同名不同口径）；F3 跨口径数字是否只做定性、未做数值比较；F4 是否声明了两口径的等价条件（若无可证等价则默认不等价）；F5 难量指标是否拆成"可证下界 + 未知上界"并在不足时标 `GAP_INCONCLUSIVE`；F6 裁定权是否仍在用户（不自动选最优、不自封 L5）。
> 此草案**只写在本报告**，不落代码、不注册能力、不改被评 judge、不影响任何 gate verdict。

## 6. 不变项与验收

- 判定三值 `GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False` 不变；`Ambient=0`；不自封 L5；删仓否决权完好；不解锁 GATED、不注册 `_LAZY`、不进判定、不改被评 judge。
- 报告零外链、零 script、零 token；未读/未打印 DS/OR key、未驻留环境变量。
- 守恒 selfcheck：`total=100/pass=94/noc=6/viol=0`，盲区 `98/98/98`，三值不变，`Ambient=0`，零漂移。
- 账本追加 §4S284。终局裁定权在用户。
