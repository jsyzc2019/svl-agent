# Safari R2 · HarnessKG: Evolving Hypergraph Memory for LLM Context Engineering

> 自主 Safari 第 2 轮（2026-12-14）。北极星 P1「诚实边界」× 自组织记忆。结论：**编译 1 个真缺项候选探针（外部记忆图结构作为优化目标 + n-ary 保真反规模 Goodhart），G2 同构融优不重造；不进判定、终裁权在用户**。

## 一手取证

| 项 | 值 |
|---|---|
| 来源 | arXiv:2612.19018v1《HarnessKG: Evolving Hypergraph Memory for LLM Context Engineering》 |
| 取料 | allowlist 内 `export.arxiv.org` 只读 GET（abs/HTML），SHA 留痕 |
| abs SHA256 | `3800c5b4a5c5…` |
| HTML SHA256 | `3dab04e6c019…`（COMPLETE_HTML） |
| prereg SHA256 | `87c19f83441f…`（锁定时间早于逐字锚点提取与代码编写） |
| 锚点 | 7/7 命中（其中 3 个因原始 HTML 字节被标签/换行分隔，按 §4S621 先例替换为原始字节真实连续短锚点，SHA 不变、判据未改，如实记 relock_note） |

## 核心机制（STRUCTURAL_ONLY，不映射判定）

LLM 性能取决于 weights 与 harness 两者；context engineering 在推理时优化 what is stored/retrieved/presented。HarnessKG 的核心主张：

- 「treats the memory graph itself as the optimization target and searches for graph content that maximizes downstream validation accuracy under fixed context and evaluation budgets」——把外部记忆图内容当搜索对象，而非固定预处理；
- 「Validation scores from the frozen executor drive」——冻结执行器的验证分驱动演化；
- 超图「keep n-ary relations intact as single hyperedges」，对比 GraphRAG 把多元关系拍平成二元边；目标「not maximal graph size or retrieval volume」——固定预算下不以图规模/检索量冒充质量。

对本仓的价值：一个反 Goodhart 纪律——**在固定预算下，质量提升不能用规模/检索量冒充，多元关系结构不得被拍平丢失**。

## BIA 逐维去重（关键：声称覆盖≠覆盖）

| 维度 | 判定 | 依据 |
|---|---|---|
| G1 记忆图结构作为优化目标 | `vacancy_compiled` | `memory_native_evolution_probe` 管架构层 token 状态机制、`policy_harness_coevo_gate` 管策略+harness 交互逻辑 co-evo，优化对象都不是外部知识图结构；svagent 层精确 grep knowledge graph/hyperedge/n-ary/graph optimization target 全零命中 |
| G2 冻结执行器验证分驱动 + 正增益保留 | `covered_by_existing_not_rebuilt` | `policy_harness_coevo_gate` G1（诊断→修订→ΔV>0 保留）同构，按 §9h 融优律不重造 |
| G3 n-ary 保真 + 固定预算反规模 Goodhart | `vacancy_compiled` | `retrieval_grounding` 管检索文本溯源、`context_collapse_guard` 管上下文有界，均不管「n-ary 关系不被拍平」与「不以规模冒充质量」 |

**澄清"声称覆盖≠覆盖"**：逐维读了 `memory_native_evolution_probe` / `policy_harness_coevo_gate` 的 `_A` 判据与 check 函数体，确认它们同构的是架构层状态机制与策略 co-evo，不是"用冻结执行器验证分搜索外部超图记忆的内容结构"，据此判 G1/G3 真实真空缺、G2 不重造。

## 编译产出

`svagent/hypergraph_memory_evolution_gate.py`（HME 候选探针）：两真维度——G1 优化对象（memory_graph_content vs policy/harness/fixed_preprocessing，含"声称优化记忆图实则固定预处理"的假优化反例）+ G3 n-ary 保真（hyperedge_intact vs flattened_to_binary）与反规模 Goodhart（accuracy_under_budget vs size_or_volume_as_quality）。受控枚举 + 真 bool、字面串/整数伪装 `HME.INVALID_INPUT`、audit 短路取首红（造假优先于缺失）、六字段固定、不自封 GREEN。selfcheck 21/21、live 3/3 全绿。

## 判定

候选探针**代码化 ≠ 落盘采用**（§9c）：不进 verdict、不注册 `_LAZY`、不定义 live_regression、不联网、不 spawn、不翻三值六字段、不自封 L3/L5。冻结面四件套零漂移，判定三值不变。终裁权在用户。
