# Safari 轮55 · AxiomOne 架构透镜 × AI 文本检测鲁棒性攻击（原则07 验证者抗颠覆）

> 时间：2026-12-06（夜间 Safari 2h 轮55）。透镜：原则 07（可验证执行 / 验证者抗颠覆）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源与自纠

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| AD | Sadasivan/Kumar/Balasubramanian/Wang/Feizi《Can AI-Generated Text be Reliably Detected?》(arXiv:2303.11156 v4, TMLR) | 2023-03-17 / 2025-01-17 | 压力测试 AI 文本检测器鲁棒性；递归释义攻击；水印欺骗；检测 AUROC 理论界 |

> **自纠留痕**：本欲查 SelfCheckGPT，2303.11156 实为文本检测鲁棒性论文（SelfCheckGPT 正确编号 2303.11175）。延续事实自纠纪律。该文与原则07 验证者抗颠覆强相关，就地作 R55 收录。

## 1. 论文核心命题（逐条）

- **问题**：AI 文本检测器在特定设置有效，但在**攻击者存在时**鲁棒性如何？
- **攻击方法**：*"recursive paraphrasing attack"* 压力测试多类检测方案——水印、神经网络检测器、零样本分类器、检索式检测器。
- **发现**：约 300 token 段落上，递归释义**显著降低检测率**但"only slightly degrades text quality"——攻击低成本高收益，暴露当前检测系统漏洞。
- **水印欺骗**：*"an attacker can infer hidden AI text signatures without white-box access to the detection method"*——无需白箱即可推断隐藏签名，可将人类文本误判为 AI（声誉风险）。
- **理论框架**：*"connecting the AUROC of the best possible detector to the Total Variation distance between human and AI text distributions"*——最优检测器 AUROC 受两分布 TV 距离约束，随模型进步可靠检测存在根本挑战。
- **边界**：TMLR；特定攻击/检测器；理论界是分布层面的根本限制。

## 2. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 07 可验证执行 | 检测器（验证者）在对抗下可被绕过/欺骗——"验证者抗颠覆"的反面警示 | 强命中 |

## 3. 本仓对照与 RD 判定

- **"验证者在对抗下可被绕过"≡ 本仓"验证者抗颠覆/攻防共同演化"（R23 + MASTER§5 第8类）**：递归释义攻击绕过检测器 ≡ 本仓"Attacker/Defender 军备竞赛"——**任何检测/验证机制在 adaptive adversary 前都需持续加固，不能一次性信任**。直接支撑本仓"验证独立于生成 + 不可被篡改 + 跨条件可复现"的六层 anti-gaming 证据链。
- **"水印可被无白箱推断欺骗"≡ 本仓"不自我声明、不改判定字节"**：攻击者推断签名伪造 ≡ 本仓"flag 不自封 GREEN、探针不进判定、六字段固定"——**验证信号不能被被验证者伪造或利用**。呼应 §4S501 `identity_tag_integrity`（身份标签不可伪造）。
- **"最优检测器 AUROC 受分布 TV 距离约束"≡ 本仓"存在≠有效性、能力有界"**：理论基础限制 ≡ 本仓 KB-META01/KB-RSI07——**某些验证在原理上就不可靠，须承认边界而非夸大检测能力**。
- **"低成本高收益攻击"≡ 本仓"反向注入证明判据非空转"**：释义攻击低成本绕过 ≡ 本仓每轮反向注入——**主动寻找绕过路径是检验判据强度的必须环节**。
- **诚实边界（不可外推）**：检测攻击是特定 2023-2025 设置；本仓不做文本检测、不改权威态（token 真值 0）→ **范畴外，不代码化**。
- **新记录缺口**：「验证者抗颠覆/对抗鲁棒性」由 R23 + §4S501 identity_tag_integrity + 本轮 R54 CRITIC 覆盖，检测攻击属对抗先例，**非真缺项、不新增探针**。
- 范畴外（不代码化）：AUROC/TV 距离公式、300 token 设置、水印方案细节。

## 4. 边界声明（固定六字段）

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。

全程：未装/执行外部代码、未改权威态、账本既有证据仅追加、未解锁 GATED、未注册 _LAZY、未改被评 judge、未自封 L3/L5、未开 WMA、未删仓；token 真值全 0 未外泄；遵用户"Safari 期间不推 GitHub"。终局裁定权在用户。
