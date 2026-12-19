# SOMem 深读报告（arXiv:2612.12580v1）

> 精研日期 2026-12-19｜Safari 一轮（承用户"继续 Safari"）｜一手源见本目录五文件（SHA 留痕于 sources.json）
> 立场：**只借结构纪律，不背书实验数字**。CR/SUM/Overall 等成绩按 KB-RSI07 折价，仅作"该设计声称有效"的一手断言记录，不作为本仓能力证据。

## 1. 论文主张（一手锚定）

题目《Guarding Memory Validity: Learning Joint Schema and Content Maintenance for Trustworthy Self-Evolving Agents》，Zheng Jia 等 12 作者，2026-12-08 提交（cs.AI）。核心问题：自进化 Agent 持续更新持久记忆，但**有缺陷的编辑跨轮被信任并复合成"记忆自我污染"**（"memory self-pollution… outdated claims, mistaken overwrites, or unresolved contradictions remain trusted"）。现有系统靠粗粒度 CRUD 覆盖固定/启发式 schema，导致编辑**不可逆、不可追溯**（"leaving edits irreversible and untraceable"）。

SOMem 的解法：在**单一策略**下**联合维护 schema 与版本化 content**，使两层**互相校验、互相修复**（"jointly maintaining schemas and versioned content under a single policy so both layers mutually verify and repair each other"）；三层 Directory–Attribute–Entry 层级经三阶段流水线增量适配 schema/内容版本、周期性整合冗余结构；SCOPO 用中间状态稠密监督（语义有效性+schema 健康）惩罚错误持续。

## 2. 六维结构纪律（本轮采纳为候选探针骨架）

逐字锚点均出自 METHOD/FULL_TEXT（见 prereg.json，20/20 命中；锚点 17 按纪律把 resolve→adjudicate 改短精确子串，不放水）。

| 维度 | 论文一手依据（逐字短语） | 纪律内核 | 失败模式 |
|---|---|---|---|
| **VERSIONED_NONDESTRUCTIVE** | "Maintaining non-destructive versions" / "destructive overwrites erase history and prevent error recovery" / "preserve fine-grained version lineage" | 条目版本化、非破坏覆盖、保留谱系与可追溯 | destructive_overwrite / lineage_erased / binary_crud |
| **JOINT_SCHEMA_CONTENT** | "jointly maintaining schemas and versioned content under a single policy" / "driven by a single policy" / "directories and attributes are self-organized rather than predefined" | schema 与 content 在同一策略下联合维护、协同演化，非固定 schema 粗 CRUD | fixed_schema / decoupled_layers / heuristic_crud |
| **MUTUAL_VERIFY_REPAIR** | "both layers mutually verify and repair each other" | 两层互相校验、互相修复 | one_way_only / no_cross_check / silent_corruption |
| **THREE_STAGE_PIPELINE** | "a three-tier hierarchy updated via a three-stage pipeline" / "adapts schemas and content versions incrementally while consolidating redundant structure periodically" | 三阶段：非破坏记录 + 跨属性冲突消解 + 周期性冗余整合 | record_only / conflict_unresolved / no_consolidation |
| **CONTRADICTION_ADJUDICATION** | "adjudicate pending conflicts once evidence accumulates, and retire expired content" / "temporal supersession, error correction, and unresolved contradiction" | 保留未决冲突、证据累积后裁决、过期内容退役，不强制过早二元选择 | premature_binary / conflict_dropped / expired_kept |
| **INTERMEDIATE_STATE_SUPERVISION** | "evaluates intermediate memory states for semantic validity and schema health" / "penalizing error persistence beyond sparse terminal outcomes" | 中间状态稠密监督替代稀疏终局奖励，惩罚错误持续 | sparse_terminal_only / semantic_only / persistence_ignored |

## 3. 与主仓治理的同构点（为什么值得借鉴）

1. **版本化非破坏 ≈ append-only 账本**：论文反对"destructive overwrites erase history"，本仓 `SESSION_HANDOFF.md` 只 append 不回改历史行、前 2400 行字节锁——都是"错误可恢复、历史不丢"。
2. **可追溯谱系 ≈ 证据链 + 一手 SHA 留痕**：论文要 "fine-grained version lineage"，本仓要一手取证 SHA 落盘 + prereg 编译前锁。
3. **联合维护 + 双向互验 ≈ 冻结面一致性守卫**：论文 schema↔content 互验互修；本仓冻结五件套 + 权威态一致性快照（drifts=0）互校。
4. **冲突保留待裁决 ≈ verdict 边界**：论文 "adjudicate pending conflicts once evidence accumulates"；本仓三值 `GAP_INCONCLUSIVE` + 终裁权在用户，不强迫过早二元结论。
5. **中间状态监督 ≈ 全量守卫复跑**：论文用稠密中间信号惩罚错误持续；本仓每次改动跑全量 pytest，不让局部回归长期潜伏。

这组同构正是把 SOMem 判为 **genuine_gap 值得代码化** 的理由：它把本仓治理层遵循、但尚无独立体检探针的"记忆有效性"结构纪律，落成可反转注入的受控枚举。

## 4. 去重结论（BIA）

- 全仓主题词：`mutually verify` / `versioned content` / `memory self-pollution` / `reversible+traceable` / `schema health` / `error persistence` / `three-tier` **全仓零命中**；`schema.*content` 唯一命中是无关论文下载文本，`procedural memory` 唯一命中是测试注释。
- 近亲逐行核验：`criterion_schema_gate`（判据 schema 声明格式，非记忆双维护）、`counterfactual_editability_gate`（反事实可编辑性，非版本谱系）、`temporal_validity_supersession_gate`（时间有效性/替换，接近但不判 schema↔content 互验与中间监督）、`memory_lifecycle_probe`（credit/exploration）、`context_self_edit_integrity`（单维自编辑）——均非同构。
- 并行淘汰：MOV-Evol(2612.01258)、Forth-and-Back(2612.12383)、EviMem(2612.27408)、S-Code(2612.07455)、DejaVuBench(2612.10884)、EvoGraph(2612.28888) 或前轮已覆盖、或非本轮最优结构。
- 结论：**genuine_gap**，编译候选探针 `svagent/somem_memory_validity_gate.py`（SOM，sha8 b90e9eb8）。

## 5. 候选探针与边界

- 六维受控枚举，每维 ok + 3 失败模式，真 bool；字面串/整数/None/bool 伪装 → `SOM.INVALID_INPUT`；六维短路首红；整体 flag `SOM.MEMORY_VALIDITY_SCORED`，**不自封 GREEN**。
- 六字段恒定：`verdict_unchanged=True, consumed=False, is_gate_verdict=False, ambient_still_zero=True, enters_verdict=False, never_self_declare_L5=True`。
- 不进 verdict/门禁、不注册 `_LAZY`、不定义 `live_regression`（纯内存 `live_checks`）、不联网/不 spawn/不读 key/不写外部。
- selfcheck 35/35、live_checks 32/32、守卫测试 18/18；负向自咬逐类反转注入被抓。
- **不改冻结面/三值六字段，不自封 L3/L5，终裁权在用户。**

## 6. 一手索引

| 文件 | 说明 | SHA256 |
|---|---|---|
| abs.html | arxiv abs 原始 HTML | d0f2ea65… |
| full.html | arxiv HTML 全文原始字节 | f029f8aa… |
| ABS_2612.12580.txt | 摘要逐字 | e1cb9cc8… |
| METHOD_2612.12580.txt | 方法章节逐字行 | 8d7d1165… |
| FULL_TEXT.txt | 全文正文逐字 | 28180990… |
| prereg.json | 编译前锁（SHA 149b1635…） | — |
