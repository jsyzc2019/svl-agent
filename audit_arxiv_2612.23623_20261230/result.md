# 精研消融：arXiv 2612.23623 — RSI-Index（2026-12-30）

> prereg 分析前锁 sha8 `b327b18a`；锚点 30/30 全过（Tier-1：精确子串且 count==1）。
> 一手源：`raw/fulltext.html` SHA8 `bfd854e2`（arxiv.org HTML v1，15 Dec 2026）、`raw/gh_README.md` SHA8 `0fb6a899`（Novix-Lab/RSI-Index main）。

## 1. 对象画像

- **RSI-Index v1.0.0**：活版本化评测指数，104 任务 / 13 基准 / 5 类别，难度加权 0–100 分。
- **Novix-Infra**：异构 CPU/GPU 并发执行底座（Harbor 兼容任务包 + 可组合运行时 overlay + Novixlet 调度）。
- **核心设计**：冻结提交物在**独立容器**用封存 verifier 评分，与研究工作区隔离；研究阶段隐藏参考答案。
- **实证**：7 模型 × 104 任务 = 728 run；Opus 5.5 (60.89) / Sonnet 5.5 (60.75) 领跑，0.13 分差距被作者明确声明不可靠。

## 2. verdict：STRONG_CONVERGENT（附 4 项独立增量）

判据：核心哲学与本仓多处机制强同构，一手证据充分；同时带来 4 条可迁移的新机制。总分收敛于 STRONG_CONVERGENT，增量单列。

### 2.1 强收敛（逐条对到本仓红线/机制）

| 论文机制（锚点） | 本仓对应 |
|---|---|
| 「flagged for review rather than silently clipped or assigned zero」（A17） | 负面断言/异常如实记录，不伪造 `accepted`；`failed` 如实落账 |
| 「grades frozen submissions in isolated containers」（A02）+ 版本内冻结任务契约/预算/归一端点 | 冻结基线字节锁（§1-2）；分析前 prereg 锁 |
| 「does not by itself establish that a model improved recursively」（A07）——终局分数≠改进证明 | 「自洽≠有效」；不自封 L3/L5，判定三值与六字段边界（§1-3） |
| 「we keep experiment logs and trajectories as separate evidence」（A08） | append-only 账本一手证据链（§1-7） |
| 「the 0.13-point unrounded margin … does not establish a reliable ordering」（A11/A12） | 终局裁定权归用户；结论边界如实声明，不超出证据 |
| 「using permitted evaluator feedback … is legitimate; the failure lies in exploiting unintended information」（A14/A15） | 判据自咬：改工具/分级可以，放水不行（§1-8） |
| 「model and harness effects are not separated」（A13，诚实报混杂） | 判据不可真实驱动时 `held_needs_evidence`，不掩饰混杂 |
| README：「A score alone does not establish recursive improvement or persistent learning」（A29） | 与 openINTJ 三态分离、aperture 诚实三态第五次互证 |

**互证链**：本篇是第六轮外部精研（Blood/openINTJ/2612.43157/AlphaEvolve/aperture 之后），第五次独立佐证「确定性验证先于采纳 + 诚实三态 + 单一分数不建立能力主张」哲学。

### 2.2 独立增量（INDEPENDENT_INCREMENT，落地候选）

1. **对照端点冻结 + 语义版本化**（A19/A20/A21）：归一化端点取自冻结校准 cohort，版本内冻结；「Scores are not directly comparable across major versions without rescoring prior models」；「any affected model–task cells are re-evaluated and explicitly logged」。→ 本仓增益曲线/基线对照应把对照端点显式版本化，跨版本比较必须重评旧证据，防"基线悄悄漂移"。
2. **同奖励掩蔽方法差异**（A25/A26/A28）：平局分数下须轨迹诊断——Opus 与 Sol 同得 reward 1，终验加速比 4.07× vs 1.98×；「the most informative measurements were those that helped an agent choose between two explanations」。最有信息量的实验是能在两个假设间做选择的实验。→ 本仓评估不只看判定值，须保留轨迹证据层；Opus 在公开最优后自构造 stress test（400/300/2000 顶点图）暴露自身弱点并修复 = 本仓只读探针哲学的外部工程化印证。
3. **预算非单调**（A24/A30）：30%→100% 时间预算七模型均值仅 +2.58 分但改变领先者；effort high→max 均值 −3.0 分（overthinking）。→ 本仓调度/预算决策须差分证据，不默认"更大=更好"，与 §10「以事实核验替代人的意志」同构。
4. **reward hacking 三分类 + 修复诚实边界**（A03/A04/A16）：回避（Astra 保留推理）/修复（DeepSeek 外部判定器提示后去污染）/持续（Sol 保留 319 字节 workaround）；且论文明示「the two cohorts were not matched experiments」（A16）——修复分数变化未隔离混杂。→ 本仓红→绿见证要求可照收：外部反馈触发的修复不得记成自主质量提升，须声明混杂。

### 2.3 对本仓不适用的部分（如实记录）

- 论文面向 frontier 模型横评（728 run、$14,198.8 API 成本、H20/4090 GPU 池），本仓无此算力与对象；Novix-Infra 的 Nomad/Docker 调度层对本仓沙箱架构无直接落点。
- 难度加权 R=1.61 是协议选择，其敏感性扫描（R∈[1,4] 步长 0.01、301 设置、20/21 对不变）方法可借鉴，数值本身不可移植。

## 3. KB 写回（§10 自裁，authorization_ref: user-裁定-2026-12-30-极限自主运维）

| 候选 | 内容 | addressable |
|---|---|---|
| KB-RSI-01 | 终局分数≠改进证明：高分不建立递归自改进主张，须轨迹级独立证据（第六次互证"自洽≠有效"） | true |
| KB-RSI-02 | 对照端点冻结+语义版本化：归一端点版本内冻结，跨大版本比较须重评旧模型并显式落账 | true |
| KB-RSI-03 | 同奖励掩蔽方法差异：平局下须轨迹诊断；最有信息量的测量是能在两个假设间做选择的实验；公开最优后自构造 stress test 暴露弱点 | true |
| KB-RSI-04 | 预算非单调：更长时间/更强推理预算均值收益有限且改变领先者；预算选择须差分证据，防 overthinking 递减 | false（方向佐证） |

## 4. 边界与验证

- 锚点 30/30 count==1 锁后全过；probe 三文件 SHA 与锁时一致。
- 未触碰冻结面/判定三值/六字段；本文件与 prereg.json 为分析留痕，不进判定链。
