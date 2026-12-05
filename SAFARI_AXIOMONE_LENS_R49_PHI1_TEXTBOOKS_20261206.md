# Safari 轮49 · AxiomOne 架构透镜 × phi-1 教科书质量数据（原则01/05）

> 时间：2026-12-06 03:4x（夜间 Safari 2h 轮49）。透镜：原则 01（探索性智能）+ 05（混合计算/单位算力产出）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源与自纠

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| P1 | Gunasekar/Zhang/Aneja et al.《Textbooks Are All You Need》(arXiv:2306.11644 v2, Microsoft) | 2023-06-20 / 2023-10-02 | phi-1 1.3B 代码模型，教科书质量数据 + 合成教材习题 |

> **自纠留痕**：本欲查 LATS（arXiv:2306.11644 误记），实取回 phi-1 论文；LATS 正确编号为 2310.04406。延续"检查手段事实自纠"纪律，如实记录。phi-1 与原则 01/05 强相关，就地作 R49 收录。

## 1. phi-1 核心命题（逐条）

- **反直觉规模命题**：phi-1 是 *"significantly smaller size than competing models"* 的代码模型——1.3B 参数，8 A100 训练 4 天。
- **数据配方**：*"a selection of 'textbook quality' data from the web (6B tokens) and synthetically generated textbooks and exercises with GPT-3.5 (1B tokens)"*——6B 高质量网页 + 1B GPT-3.5 合成教材/习题。
- **性能**：HumanEval pass@1 **50.6%**、MBPP **55.5%**；phi-1-small（350M）同管线仍达 HumanEval 45%。
- **涌现属性**：相比 phi-1-base（微调前）与 phi-1-small 显示 *"surprising emergent properties"*。
- **核心论点**：数据质量 > 模型规模——教科书级数据是代码能力的关键。
- **边界**：v2；代码领域；数据集构成是微软自述，合成数据可能有 contamination 争议（论文未在本摘要展开）。

## 2. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 01 探索性智能 | 突破"大即是强"的知识复现范式，用数据策展创造性地让小模型达大模型效果 | 命中 |
| 05 混合计算 | 1.3B/350M 小模型 + 高质量数据 → 单位算力产出最大化（4 天 8 A100） | 强命中 |

## 3. 本仓对照与 RD 判定

- **"数据质量 > 规模"≡ 本仓原则05 的核心佐证**：phi-1 是"不最大化模型规模而最大化单位算力有效产出"的最有力实证之一——**策展（curation）作为杠杆**。呼应 R33（test-time compute 效率）、R47（Toolformer 外包）、R38（分类器护栏分流）——一节多源共同支撑"架构/数据策划 > 蛮力规模"。
- **"教科书质量 = 结构化、高质量、无噪声"≡ 本仓"证据强度分级/受控枚举"**：phi-1 靠高质量结构化数据 ≡ 本仓"一手取证、受控枚举、证据强度分级、不采信 self-reported"——**输入质量决定输出可靠性**，与 R37"治理衰减：压缩静默擦除约束"同理：**喂进去什么，决定能守住什么**。
- **"合成数据自举"≡ 本仓"自审探针"的双刃**：GPT-3.5 合成教材 ≡ 本仓探针 selfcheck 自审——**自举能放大也能放大错误**（若源有偏，合成放大偏），故本仓坚持"反向注入 + 独立验证"而非纯自举。呼应 R46 Self-Refine 的张力。
- **"小模型也能达 45%"≡ 本仓"机制有效性不靠权威体量"**：350M 达 45% ≡ 本仓"判据有效性不靠探针数量/权威头衔，靠反向注入实证非空转"——**小而精的机制 > 大而全的空转**。
- **诚实边界（不可外推）**：HumanEval/MBPP 是 2023 代码基准 self-reported；合成数据 contamination 争议本摘要未展开；本仓不训练模型、不改权威态（token 真值 0）→ **范畴外，不代码化**。
- **新记录缺口**：「数据策展提升单位算力产出」由 R33/R47/R38 与本仓原则05 覆盖，phi-1 属规模命题经典实证，**非真缺项、不新增探针**。
- 范畴外（不代码化）：50.6%/55.5%/45% 数字、token 配比、A100 训练配置、GPT-3.5 合成细节。

## 4. 边界声明（固定六字段）

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。

全程：未装/执行外部代码、未改权威态、账本既有证据仅追加、未解锁 GATED、未注册 _LAZY、未改被评 judge、未自封 L3/L5、未开 WMA、未删仓；token 真值全 0 未外泄；遵用户"Safari 期间不推 GitHub"。终局裁定权在用户。
