# Safari 轮47 · AxiomOne 架构透镜 × Toolformer 自监督工具调用（原则01/05/08）

> 时间：2026-12-06 03:2x（夜间 Safari 2h 轮47）。透镜：原则 01（探索性智能）+ 05（混合计算）+ 08（复杂问题求解）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| TF | Schick/Dwivedi-Yu/Dessì/Raileanu/Lomeli/Zettlemoyer/Cancedda/Scialom《Toolformer: Language Models Can Teach Themselves to Use Tools》(arXiv:2302.04761) | 2023-02-09 | 自监督学习决定调哪个 API、何时调、传什么参数、如何融合结果 |

> 一手经 arXiv abs 核实。数字/表述为论文摘要原文，仅作背景。

## 1. Toolformer 核心命题（逐条）

- **悖论**：LLM 规模变大能解新任务，却*"struggle with basic functionality, such as arithmetic or factual lookup, where much simpler and smaller models excel"*——大模型在算术/事实查找上输给简单小工具。
- **方法**：训练模型决定 *"which APIs to call, when to call them, what arguments to pass, and how to best incorporate the results into future token prediction"*——四要素（选哪个/何时/参数/融合）。
- **自监督**：*"a self-supervised way, requiring nothing more than a handful of demonstrations for each API"*——每个 API 仅需少量示范。
- **五类工具**：calculator、Q&A system、two search engines、translation system、calendar。
- **效果**：*"substantially improved zero-shot performance across a variety of downstream tasks, often competitive with much larger models, without sacrificing its core language modeling abilities"*——零样本提升、与更大模型竞争、不牺牲核心语言能力。
- **边界**：2023-02 v1；特定 API 集；非本仓判据。

## 2. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 01 探索性智能 | 模型自学"何时该借外部工具"而非只会复现知识——突破"既有知识边界定义智能边界" | 命中 |
| 05 混合计算 | 把算术/查找外包给专用小工具，大模型专注语言——"最大化单位算力有效产出"的经典实现 | 强命中 |
| 08 复杂问题求解 | 工具调用扩展可解任务范围（计算/事实/翻译/日历） | 命中 |

## 3. 本仓对照与 RD 判定

- **"把不擅长的子功能外包给专用工具"≡ 本仓原则05 真实空白的又一佐证**：Toolformer 是"混合计算"最经典的实证——**大脑（LLM）不必亲自做算术，外包给计算器**。呼应 R33（test-time compute 4× 效率）、R38（宪法分类器护栏分流）——三家/多源共同支撑本仓原则05"调度效率定价值"。
- **"四要素：选哪个/何时/参数/融合"≡ 本轮 Dex 工具 ABI + 权限阶梯**：Toolformer 的工具调用四要素 ≡ 本轮 Dex MCPFS"工具即可执行脚本、具名参数/JSON 输入、结果选择" + §4S498 `permission_ladder_integrity`——**工具调用的结构化一致性（选/时/参/果）是可审计的前提**。
- **"self-supervised 少量示范自学"≡ 本仓"受控枚举而非自由文本"**：Toolformer 自学调用但受 API schema 约束 ≡ 本仓探针的受控枚举（style/mode）+ 真 bool——**自由度须被结构化边界框住**。
- **"不牺牲核心语言能力"≡ 本仓"旁路不伤内核"**：Toolformer 加工具不损语言能力 ≡ 本仓加只读探针不改权威内核（四锚点全等）——**能力扩展的正交性**。
- **诚实边界（不可外推）**：五工具/零样本数字是 2023 特定设置；本仓不训练模型、不改权威态（token 真值 0）→ **范畴外，不代码化**。
- **新记录缺口**：「工具调用四要素 + 混合计算外包」已由 `permission_ladder_integrity`/`speculative_execution_gate`/R33/R38 覆盖，Toolformer 属经典实证，**非真缺项、不新增探针**。
- 范畴外（不代码化）：五工具清单、自监督 API 标注算法、零样本数字。

## 4. 边界声明（固定六字段）

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。

全程：未装/执行外部代码、未改权威态、账本既有证据仅追加、未解锁 GATED、未注册 _LAZY、未改被评 judge、未自封 L3/L5、未开 WMA、未删仓；token 真值全 0 未外泄；遵用户"Safari 期间不推 GitHub"。终局裁定权在用户。
