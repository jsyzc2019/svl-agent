# EXG 经验图自进化机制精研与借鉴（2026-12-18）

## 来源与取证
- 论文：Yuxin Jin, Siyuan Zhang, Hanchen Wang, Lu Qin, Ying Zhang, Wenjie Zhang，《EXG: Self-Evolving Agents with Experience Graphs》，arXiv:2605.17721v1，2026-05-18，cs.AI。
- 一手源落盘：`ABS_2605.17721.txt`（SHA `fef8cfa0…`）、`METHOD_2605.17721.txt`（SHA `1826efda…`），渲染正文逐字摘录。
- 只借**经验图的结构诚实纪律**，不背书 pass@1/延迟等实验数字，不判任何 agent 架构优劣（KB-R07：存在≠有效）。

## EXG 机制骨架（逐字锚定）
经验以 **case 原子单元** 表示 `c=(τ, x, y, r∈{0,1}, σ)`：成功为 golden case、失败为 warning case。经验图 `G=(V,E)` 含两类节点（case node / task anchor node）与三类类型化边：
- `contain`：task anchor → case（任务级入口）；
- `similar_to`：case 间语义相似（无向）；
- `fixed_by`：warning case → 修复它的 case（错误-修复关系，有向；消融掉该边性能掉最多）。
论文**没有** temporal/causal 边，也没有 pruning/refinement/过期/冲突消解/错误回滚等机制——负面断言已逐字核实。

检索 `C = Cap(Deduplicate(C_task ∪ C_sim ∪ C_fix))`：三源合取（任务本地 + 相似 one-hop + 修复追踪），seed 优先 warning。重排相似度 `s=α⟨e_p,e_p⟩+(1-α)h(ci)h(cj)⟨e_f,e_f⟩`，失败项仅在双方都有 failure signal 时生效；relevance `ρ` **只排序不改图**（"used solely to order cases for selection"/"does not modify the experience graph"）。hint 三级优先：fixed-by > warning > golden，固定预算内去重注入。online 实时并入图立即复用；offline 冻结图无更新以防测试集泄漏；全程 inference-time 不改模型参数。

## 本仓可借鉴点 → EGD 候选探针（六维）
| 维度 | EXG 纪律 | 反向（被 flag 的模式） |
|---|---|---|
| D1 CASE_TYPING | case 二分 golden/warning + 异构节点 + 类型化边 | 扁平无差别日志 / 仅成功无 warning / 无类型图 |
| D2 REPAIR_EDGE | warning 必须 directed 连到修复它的 case | 只记失败无修复边 / 修复边缺目标 / 边无标签 |
| D3 THREE_SOURCE_RETRIEVAL | 三源合取 + Deduplicate+Cap + warning seed | 单源 / 无去重无上限 / 无 warning seed |
| D4 FAILURE_GATE_NO_MUTATION | 双门控 h(ci)h(cj) + score 只排序不改图 | 单侧失败项 / score 改图 / 无门控 |
| D5 HINT_PRIORITY_BUDGET | fixed-by>warning>golden 三级优先 + 预算内去重 | golden 优先倒置 / 无优先扁平 / 预算无界 |
| D6 ONLINE_OFFLINE_SPLIT | online 并入 / offline 冻结防泄漏 / inference-only | 评估时更新图 / 仅在线无复用 / 改模型参数 |

## BIA 去重结论（六维全 genuine_gap）
Grep 全仓 `svagent/*.py` 六组关键词 + Explore 逐行核验 10 强近亲（HME/MNE/ENGINE/EDG/SIM/DIP/DRR/MLP/SRI/TCLC）：
- D1/D5 零命中；D2/D4/D6 关键词各命中 1 个，逐行复核均为异对象（"诊断→干预"选择 / 跨夜漂移审计 / 离线筛查），非经验图同构判据。
- `golden` 全仓仅 `testdata/golden` 权威源语义（`contract_authority_boundary`），与 golden case 不同构。
- HME 判"记忆图是否为优化目标+反规模 Goodhart"，与本探针判"经验图结构完整性"对象不同。

结论：编译新候选探针 `svagent/experience_graph_discipline_gate.py`（EGD），不改任何既有探针。

## 纪律状态
- prereg SHA `2a4123d2` 锁于编译前（11:22:37 < 编译），20/20 锚点逐字命中；两处初拟锚点 miss 按原文精确措辞修正，不放水判据。
- 探针 selfcheck 36/36、守卫测试 37/37 全绿（一次通过）；六字段固定、flag `EGD.EXPERIENCE_GRAPH_DISCIPLINE_SCORED` 不自封 GREEN、纯内存无 IO、不注册 `_LAZY`、不进 verdict。
- 候选探针代码化 ≠ 落盘采用、不进 verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5。终裁权在用户。
