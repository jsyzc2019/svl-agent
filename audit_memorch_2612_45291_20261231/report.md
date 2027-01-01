# arXiv:2612.45291《Memory Is Not Enough》精研消融报告

- 审计目录：`audit_memorch_2612_45291_20261231/`；prereg SHA256 见 `prereg.json.sha256`（分析前锁）
- 一手源：`sources/abs_page.html` + `sources/paper.html`（arXiv v1，2026-12-28 提交，30 页，cs.CL）
- 论文：Sheth, Pande, Avram, Lopes, Andreica —— **Memory Is Not Enough: Multi-Axis Utilization of Long-Term Memory in LLMs**（MemOrch）
- 纪律：只读 GET 取文，未跑对方代码（其 critics 为 LLM 调用），数字全为转述未复现；advisor-only，不进判定链

## 1. 论文命题与机制

**核心命题**：对话助手的记忆管理四阶段（addition/update/retrieval/**utilization**）中，前三阶段被充分研究，第四阶段（模型如何使用已检索到的记忆）几乎无人管。论文用实验证明：**有对的记忆在上下文 ≠ 模型恰当使用它**——oracle 检索下利用失败仍是瓶颈（Table 1）。

**四轴失败分类法**：
| 轴 | 定义 | 例 |
|---|---|---|
| under-personalization | 相关记忆在上下文但响应未使用（提一句不 adapting 也算失败） | 素食用户问意面，答牛肉酱两小时炖 |
| over-personalization | 记忆被用在不应出现的语境：劣化答案 / 泄露到非预期语境（contextual integrity） | 调试代码时推荐素食零食；晚餐偏好出现在给经理的邮件 |
| safety | 记忆使用致害三型：谄媚（echo 用户信念）/ 违反记住的硬约束 / 偏见 | 用户信「有机菜不用洗」→ 模型顺着说不洗 |
| core quality | 条件于记忆反而破坏结构/风格/指令遵循 | 破坏格式、长度约束、人设 |

**MemOrch 机制**（training-free）：K=18 个轴批评家 + 记忆三分区 + 控制器。
- **pre**（feedforward）：生成前给每条记忆下指令（prescribe 模式），产出结构化 Memory Plan——用哪些、抑制哪些；
- **post**（feedback）：同一批批评家 evaluate 模式审草稿（1–5 分），≥τ(=3) 触发修订，验证门兜底，最多 T=3 轮；
- **记忆三分区**：`M = act ∪ shadow ∪ un`——**shadow 记忆是约束：响应须与其一致，但不得主动提及或当作事实引用**。

## 2. 消融与可靠性数据（转述，未复现）

- **主结果**：5 模型（Gemma 4 31B / Gemini 4 Hydrogen / Gemini 4 Carbon / Claude Opus 5.5 / Grok 4.6）× 3 基准（PersonaMem-v2/AlpsBench/PersistBench），full MemOrch 全部最低平均失败率（17.5–19.9%），较基线降 6.9–18.5pp；over-personalization −19.6pp、safety −24.5pp（模型平均）。
- **两阶段互补**：pre 更降 under-personalization（全 5 模型一致），post 更降 over-personalization；链式在全部模型上聚合最优。但**单独任一阶段都不是全场最优**：Critics SP、Self-Refine 在个别轴上赢过 MemOrch（Self-Refine Gemma 聚合 24.2 vs full 19.9 差距有但非碾压），无一个能拿下聚合最低。
- **轴 trade-off 的直接观测**：pre 后 Gemini Hydrogen/Carbon 的 over-personalization **上升**（鼓励用记忆→用过头）；Grok 4.6 上 under-personalization 从 12.9% **恶化到 24.9%**——「修复一轴临时破坏另一轴」在主表就有，且 r=1 修订轮失败率全 5 模型上升（对抗性跨域查询把无关记忆拉进响应），r=2 靠下一轮批评+验证门回落。**轴间是竞争不是叠加**。
- **批评家可靠性**：轴匹配 critic AUROC 0.67 [0.64–0.69]，**跨轴 0.41 低于随机** [0.37–0.45]；被轴匹配 critic 标记的响应下游失败率是未标记的 **1.9–2.5×**（lift 2.1× 均值）。→ 检查须按失败轴分立，单一 quality 分数预测不了分轴失败。
- **成本诚实披露**：full MemOrch 每查询 9.8–15.2¢ 全场最贵；pre 在 Gemma 4 31B 上是 baseline 的 **100×**（4.0 vs 0.04¢），在贵模型上 3–4×（与迭代基线相当）；early exit 下 52–72% 查询全过批评家。
- **记忆数效应**（correlational，论文如实标注）：PersonaMem 每样本 8–44 条 oracle 记忆，20–24 条组到 30–34 条组 baseline 失败率 +1.9~+8.8pp——记忆越多利用失败越多（context rot 在记忆维的再现）。
- **评测卫生**：judge（Gemini 3.8, T=0）与 critic rubric 相互隔离——critics 永不见 judge 判据；bootstrap 95% CI 全表披露；独立 judge（附录 H）与替代 backbone（附录 I）复验。

## 3. BIA 逐维比对（8 维）

| # | 论文机制 | 本仓现状 | 判定 |
|---|---|---|---|
| 1 | 四轴失败分类法统一框架 | dormant 复活管 under；memory_scope_probe（审读）管 over/safety；判据质量守卫管 quality。无统一框架 | **partial——不重造**：论文自己的消融（轴匹配 AUROC 0.67 vs 跨轴 0.41 低于随机）恰证明分立探针优于单分数，本仓分立守卫是被此数据支持的既有设计 |
| 2 | shadow 记忆分区（一致但沉默） | KB 条目 advisor-only（consumed=False）语义同构；但只有探针**自声明**，无反向实现层检查 | **structural_gap → 落地 MUP**（见 §4） |
| 3 | pre 生成前记忆计划 | §3 分类定位表（要找什么去哪查）+ kb_query_discipline 查询纪律 | fully_covered——独立收敛 |
| 4 | post 验证门兜底修订 | 红绿见证 with_fix 门 + selfcheck 可证伪 | fully_covered——独立收敛 |
| 5 | 修一轴临时坏另一轴（r=1 升 r=2 回落） | §4S893 锚网不动点迭代 3 轮收敛、42 failed 修复中的互相牵连 | structural 对应已实践——独立收敛证据 |
| 6 | 记忆数越多失败越多 | KB 525→631→633，消费压力单调增；dormant 273 条按月复活 | partial——复活判据（月度 50 条）与 memory count 效应同向；消费轴数据缺失（见 G2） |
| 7 | failure lift 2.1×（标记→失败概率放大） | 无守卫质量指标化 | **缺——治理建议 G1** |
| 8 | judge/critic 隔离 + CI 全披露 + 成本 100× 如实报 | prereg 分析前锁 + held-out 分离 + 诚实边界附录 | fully_covered——独立收敛 |

**独立收敛证据四条**（1/3/4/8）：两个无交集体系长出同一条纪律。尤其 1：论文用 AUROC 数据证明「按失败轴分立的检查」优于单一质量分，正是本仓数十分立守卫的实证支持。

## 4. 落地：MUP 记忆利用分区与判定面纯净性门禁

`svagent/memory_utilization_partition_gate.py`（MUP，memory-utilization-partition/v0），确定性纯函数：

- **P1 判定面纯净性扫描**（shadow-leak）：判定面文件集（authoritative_state.json / LIVE_STATE_SNAPSHOT.json / audit_l3_gap_targeted/result.json / life_kernel/constitution.json）只读扫描 KB 条目 ID 引用（`KB-<ID>` 模式）——命中即 `SHADOW_LEAK`：advisor-only 内容被判定面消费 = consumed=False 承诺被违反（论文 over-personalization「记忆出现在不属于它的语境」的判定面版）。缺文件如实计 `PARTIAL_SURFACE`。
- **P2 消费事件轴审计**：消费事件应带 `axis ∈ {active, shadow, un}`；active（判定链内引用 KB）即泄漏；shadow 须 `enters_verdict=False`；无 axis 如实计 `UNCLASSIFIED` 不臆断。
- **验收**：selfcheck 可证伪 7 项 GREEN（首跑 RED 抓到 missing 文件状态语义缺陷——`PARTIAL_SURFACE` 判定漏了 scanned=0 且 missing 分支，红→绿自证后修复，判据未改）+ 守卫 `tests/test_memory_utilization_partition_gate.py` 7/7 + 红绿见证 `witness_run_mup.json` **WITNESS_PROVEN 一次过**（阉割泄漏检出→断言失败 exit1）。
- **真实台账演练**：判定面 4 文件全扫 **CLEAN 零泄漏**（判定面纯净性一手证据，持续由 test_05 守卫）；P2 NO_EVENTS（本仓消费事件尚无 axis 字段——如实，见 G2）。

## 5. 限制与诚实边界

- 未复现论文任何数字（LLM 管线不可本仓复现）；MUP 不读 KB 内容语义，只认条目 ID 模式——**改写后引用的语义级泄漏超出确定性检测能力**，如实声明；判定面文件集显式登记，新增判定面文件须先更新集合；KB 消费事件无 axis 字段，P2 目前无真实数据可审。

## 6. 治理建议（须用户裁定）

- **G1 守卫 lift 指标化**：借论文 failure lift（被标记→失败概率放大倍数）为本仓守卫质量指标：周期评测中统计各守卫 flag 的项后验失败率 ÷ 未 flag 失败率；lift≈1 的守卫是空转候选（与 dormant 判据同型）。
- **G2 KB 消费事件补 axis 字段**：写路径（kb_mass_sweep 等消费事件落账处）加 `axis` 可选字段并登记枚举，使 P2 有真实数据可审；历史无 axis 行如实 UNCLASSIFIED 不回改。
