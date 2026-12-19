# BoRSI 深读与纪律借鉴（arXiv:2612.24958v1）

> 只读深读 + 候选探针代码化。一手源逐字落盘于本目录，SHA 见 `sources.json`；prereg `5a738eed…` 锁于 2026-12-19 11:29:40 CST，早于任何探针代码。实验数字按 KB-RSI07 折价，只作结构锚点、不冒充本仓能力证据。

## 一、论文主张

BoRSI（Brain-oriented Recursive Self-Improvement）由互补学习系统（complementary learning systems）与睡眠相关记忆巩固（sleep-related memory consolidation）驱动，针对"任务特定学习过拟合反馈、干扰既有知识、记忆泛化受限"的问题。核心命题：

> 保留个体证据（preserving individual evidence）的同时巩固共享关系（consolidating shared relations）。

三类记忆分工：**Episodic Memory**（具体证据）/ **Long-Term Memory**（可复用知识，内含 experience anchor）/ **Working Memory**（当前执行）。长时记忆里：

- **Abstraction**：把诊断过的情节汇聚为带显式 *roles / relations / applicability boundaries* 的 experience anchor；
- **Reverse Grounding**：把角色绑定到当前实体、重建任务特定 Chain-of-Thought Action；
- **Independent verification**：更新支持或限制后续复用的证据。

## 二、六维纪律（本仓借鉴的核心）

| 维度 | 论文机制（逐字锚点） | 探针判据 |
|---|---|---|
| ANCHOR_ROLE_BOUNDARY | "roles, relations, and applicability boundaries" | 锚点须显式三字段，非原始情节堆叠 |
| REVERSE_GROUNDING | "binds these roles to current entities"；"Current entities and interfaces replace historical identifiers" | 角色绑定当前实体、历史标识符被替换、未匹配角色剪除 |
| EVIDENCE_REVISION | "supporting or contradicting episodes revise their applicability" | supporting/contradicting 均可修订适用性 |
| INDEPENDENT_VERIFICATION | "Independent verification updates the evidence" | 证据来自独立验证，非对象自评 |
| IMMUTABLE_SNAPSHOT_PROVENANCE | "commits the revised anchors and evidence as an immutable snapshot"；"provenance retained for auditing and rollback" | 不可变快照 + 溯源留痕 |
| SOURCE_SPLIT_DISCIPLINE | "require structural cues shared by at least two source tasks"；"All source evidence must originate in the improvement split"；"excluding the current task and deduplicating" | 源来自 improvement split、跨≥2 任务、排除当前任务、去重 |

## 三、与本仓已有机制的关系（BIA 去重结论）

本轮同时检索了 EviMem(2612.27408)、EvoGraph(2612.28888)、EvoFoundry(2612.06629)、S-Code(2612.07455)、Mem-∞(2612.05129) 等，逐一核验均被已有探针覆盖：

- **EviMem**（with/without outcome 资格化）→ `counterfactual_utility_consistency` + `paired_release_gate`已覆盖，弃用；
- **EvoGraph**（历史版本图 + scope 约束）→ `assumption_lineage_gate`（revision_action/validity_scope）+ `memory_scope_probe` 已覆盖，弃用；
- **EvoFoundry**（账本单调≠无遗忘）→ `retention_quantification_probe` + `paired_release_gate` 部分覆盖，弃用；
- **BoRSI** → 全仓主题词零命中、无研究目录，确认 genuine_gap。

与最接近的既有探针区分：

- `experience_graph_discipline_gate`（EGD）判**案例分型/修复边/三源检索/提示词优先级**，不判"抽象锚点的角色-关系-边界 + 反向接地"；
- `assumption_lineage_gate`（ALG）判**法则修订动作与 scoped validity**，不判"锚点与当前实体的角色绑定"；
- `memory_consolidation_governance_honesty` 判**治理吸收/质量分离**，不判接地链的 historically-identifier 替换与未匹配剪除；
- `temporal_validity_supersession` 判**事实时序有效性**，非经验锚点复用。

## 四、边界

- 只借**结构纪律**，不背书实验数字（DeepSWE 83.93%、AppWorld 94.64% 等按 KB-RSI07 折价）。
- 候选探针 `svagent/borsi_anchor_grounding_gate.py` 不进 verdict/门禁、不注册 `_LAZY`、不定义 `live_regression`、不自封 GREEN/L3/L5、不联网/不 spawn/不读 key/不写外部；终裁权在用户。
- 不改冻结五件套、三值六字段、任何生产探针或测试锚点。
