# 十文献深读报告：AI 研究自动化 / 自改进 Agent / 技能与记忆演化

- **日期**：2026-12-03
- **任务**：用户给 10 篇文献（4 Nature + 6 arXiv/会议），要求"深入研究，看看有什么可借鉴的"
- **方法**：RD-1～RD-5。10 篇全部一手取证：4 篇 Nature 经 DOI 直达正文摘要+方法+局限；6 篇 arXiv 经官方 abs 页逐篇核实（标题/作者/版本/摘要/机制/数字）。论文自报数字仅背景不背书。
- **一手来源清单**：见文末附表。

---

## 〇、总览判定

| # | 文献 | 一句话机制 | 本仓对照 | 结论 |
|---|---|---|---|---|
| 1 | The AI Scientist (Nature 651) | 端到端科研：idea archive→树搜索实验→论文→5评审ensemble+meta-review | 评审ensemble本仓有judge_panel族；端到端wet-lab范畴外 | 部分重叠/范畴外，沉淀知识 |
| 2 | ERA (Nature 654) | 可评分任务+LLM语义变异+Flat-UCB树搜索（任意节点回溯） | self_evolving已覆盖单调递归；scorable metric本仓弱项 | 弱项→代码化V7 |
| 3 | Co-Scientist (Nature 655) | generate-debate-evolve；Elo tournament；**Evolution只新增不替换**；meta-review回流 | 全仓tournament/meta-review零命中；不替换纪律真缺项 | **真缺项→代码化V2/V3/V6** |
| 4 | Robin (Nature 655) | lab-in-the-loop；专用文献agent防幻觉引用；8轨迹meta-analysis | citation_provenance已覆盖幻觉引用溯源；wet-lab范畴外 | 重叠/范畴外，沉淀知识 |
| 5 | DGM (arXiv:2505.22954) | archive+经验验证自改+SWE-bench 20→50% | §4S22/§4S23已全文深研+audit_dgm档案 | 已覆盖，不重复 |
| 6 | HGM (arXiv:2510.21614) | **Metaproductivity-Performance Mismatch**；CMP=后代聚合性能 | metaproductivity/CMP全仓零命中 | **真缺项→代码化V1** |
| 7 | Hyperagents (arXiv:2603.19461) | 元层修改过程本身可编辑（元认知自改） | §4S22/§4S23已覆盖元层可编辑 | 已覆盖，不重复 |
| 8 | MemSkill (arXiv:2602.02474) | 记忆操作变可学技能；controller+executor+designer闭环 | skill_*系列+memory_*系列已覆盖准入/退役/生命周期 | 重叠，沉淀知识 |
| 9 | SkillMaster (arXiv:2605.08693) | 反事实效用评估技能编辑；DualAdv-GRPO训练 | skill_admission已覆盖配对反事实；训练期RL范畴外 | 部分重叠/范畴外 |
| 10 | SLD (arXiv:2507.21184) | 公式与参数共同进化；外推须优于人类基线；锁快照防泄漏 | 全仓scaling law零命中；extrapolation有他义探针 | **真缺项→代码化V4/V5** |

---

## 一、逐篇高价值机制清单与本仓对照

### [1] The AI Scientist — Nature 651:914–919 (2026-03-25)

**高价值机制**
1. idea archive 迭代增长 + novelty 过滤（Semantic Scholar 最多 10 轮检索，剔除过相似想法）。
2. 树搜索实验：四阶段（初步可行性→超参→主议程→消融），每节点带 code critique + VLM 图表反馈 + buggy/non-buggy 状态。
3. 自动评审 ensemble：5 篇独立 review + LLM area chair meta-review；与人类 balanced accuracy 69% vs 66%、F1 0.62 vs 0.49。
4. replication nodes 用不同随机种子计算 mean/s.d. 增强稳健性。
5. 明确失败模式清单（naive ideas、实现错误、方法严谨性不足、图表重复、幻觉引用）。

**本仓对照**：评审 ensemble/多 judge 一致性本仓有 judge_panel_agreement、judge_reliability_aggregation 等探针；replication 与稳健性本仓有 cross_provider_replication、distribution_estimand。端到端 wet-lab 与"写完整论文"属范畴外（本仓对象是可证伪规则探针，不是科研产出系统）。

**结论**：机制多为已覆盖或范畴外。可借鉴的一句纪律——"论文质量随基础模型/测试时计算提升，但自陈未达主会标准"——即**自报能力要打折、不因单篇过关就自称达标**，与本仓 `_SCORED` 不自封 GREEN 同构，已内化，不新增代码。

---

### [2] ERA — Nature 654:909–916 (2026)

**高价值机制**
1. 把软件创作定义为 **scorable task**（最大化质量指标），LLM 语义感知变异 + 树搜索。
2. **Flat-UCB / PUCT**：所有历史节点都可被选择扩展（不是从根递归），可在路线停滞时回溯。
3. 研究思路注入（高引论文/教科书/搜索引擎/AI co-scientist），方法重组（recombination 24/55 超双亲）。
4. 自陈关键区分：优化可评分预测模型 ≠ 真正科学发现（后者需理论/因果/数学框架推理）。

**本仓对照**：单调递归自进化（self_evolving Generator/Verifier/RedTeam/Calibrator/Archivist，S_{n+1}⊇S_n）已覆盖"保留全部、可回滚"；但**"声称优化却无明确质量指标"本仓无专门检测**——这是 scorable task 的前提，属弱项。

**结论**：弱项→代码化 **V7 scorable_metric_declared**（optimization_claimed 但 metric 未声明则 flag）。

---

### [3] Co-Scientist — Nature 655:487–496 (2026-05-19)

**高价值机制**
1. `generate, debate, evolve` 三范式；六 specialist agents（Generation/Reflection/Ranking/Evolution/Proximity/Meta-review）。
2. **Elo tournament**（初始分 1200）、proximity graph 去重与聚类。
3. **Evolution agent 只生成新假设，不修改/替换已有的高分假设**——原文明确："protects the quality of top-ranked hypotheses from flawed improvements, as each new hypothesis must also compete in the tournament"。这是防"自我改进把好东西改坏"的关键纪律。
4. **Meta-review agent** 汇总所有评审的模式反馈给其他 agent，实现跨轮自我改进。
5. LLM-as-judge 评估自陈"主观专家评估，不是客观 ground truth"。

**本仓对照**：全仓 tournament/Elo/meta-review 零命中（有 `Elo` 命中多为别的语义或空）。本仓 self_evolving 有"单调性由回归保证不丢区分度"，但**没有"改进只新增候选、显式保留高分旧版本"的独立检测**；**没有"评审结果回流下一轮"的检测**；**没有"自评仅排序信号、非 ground truth"的显式标注检测**。

**结论**：真缺项→代码化 **V2 new_variant_only、V3 cross_round_feedback、V6 self_eval_nonfinal**。

---

### [4] Robin — Nature 655:497–505 (2026-05-19)

**高价值机制**
1. lab-in-the-loop 闭环：文献检索→假设→实验策略→候选药物→人类执行→数据自动分析→更新假设。
2. **专用文献 agent（Crow/Falcon）防幻觉引用**：消融实证——o4-mini 直接调用 44.5±6.37% 引用为幻觉，Crow 为 0%。
3. Finch 8 条分析轨迹 + meta-analysis 共识（>50% 轨迹一致才确认差异基因）。
4. guardrails：LLM classifier 检查不安全主题、优先已有安全 profile 药物。

**本仓对照**：本仓 citation_provenance_probe（2026-12-03 第四十六轮）已用"反事实值替换"测引用出处、识别自证循环，覆盖"引用是否真用检索上下文"——与 Robin 的专用 agent 防幻觉引用同族（一个从检测侧、一个从架构侧）。lab-in-the-loop wet-lab 属范畴外。8 轨迹共识本仓有 judge_panel_agreement 族。

**结论**：重叠/范畴外，沉淀知识。可借鉴纪律——**"让专门 agent 承担检索、避免通用调用产生幻觉引用"**，本仓检测侧已有对应，不新增代码。

---

### [5] DGM — arXiv:2505.22954 (v3 2026-03-12)

**高价值机制**：archive of coding agents + 采样→基础模型生成新变体→coding benchmark 经验验证；SWE-bench 20→50%、Polyglot 14.2→30.7%；sandboxing + human oversight。

**本仓对照**：账本 §4S22/§4S23 已全文深研（draw from GitHub 源码 + paper.txt 270KB），`audit_dgm/`、`build_dgm_svl_compare.py`、`dgm_svl_compare.html` 已建，且已把"DGM 式读日志自改+经验验证+archive 可回滚"内化进 life_kernel 的 self_modify。self_evolving.py 的 Archivist 保留全部含被拒尝试、回归保护单调性即此机制的落地。

**结论**：已覆盖，不重复代码化。

---

### [6] HGM — arXiv:2510.21614 (v3 2025-10-29, ICLR 2026 Oral)

**高价值机制**
1. **Metaproductivity–Performance Mismatch**：agent 的"自我改进潜力（元生产力）"与其"当前 benchmark 性能"不匹配；DGM 类方法假设"当前性能高→后续自改更有前景"，HGM 指出这个假设错。
2. **CMP（Clade Metric）**：用某 agent 的所有后代的 benchmark 性能聚合，作为其自改进潜力的指标；在假设下获得 true CMP 足以模拟 Gödel Machine 行为。
3. 用估计的 CMP 引导树搜索，SWE-bench Verified/Polyglot 上以更少 CPU 小时超过先前自改进方法，且跨数据集/跨 LLM 迁移。

**本仓对照**：全仓 `metaproductivity`/`CMP`（作为该语义）/`clade` 零命中。本仓有 improvement_memory（Predicted↔Observed 配对）、gain_attribution（增益归因）、compounding_archive_view，但**没有"选自改进分支时，用当前性能还是后代聚合潜力"的区分检测**——这是真缺项，且是本批文献中最尖锐的一条纪律（直接对抗 Goodhart 式的"以当前分数选分支"）。

**结论**：真缺项→代码化 **V1 descendant_aggregate**（selecting_branch 但不用后代聚合则 flag CURRENT_PERFORMANCE_AS_POTENTIAL）。

---

### [7] Hyperagents — arXiv:2603.19461 (v2 2026-11-01)

**高价值机制**：task agent + meta agent 合成单一可编辑程序；**元层修改过程本身可编辑**（metacognitive self-modification）；DGM-H 消除"任务性能与自改技能领域对齐"假设；元层改进跨领域迁移、跨 run 累积。

**本仓对照**：账本 §4S22/§4S23 已全文深研 Hyperagents 真身（2603.19461，纠正了三次编号错配），`audit_dgm` 相关档案覆盖元层可编辑语义；life_kernel 的 constitution/pool/guard/propose/verdict 自改即元层修改落地。

**结论**：已覆盖，不重复代码化。

---

### [8] MemSkill — arXiv:2602.02474 (v3 2026-11-06, NeurIPS 2026)

**高价值机制**：把静态记忆操作重构为可学/可演化"记忆技能"（extract/consolidate/prune 的可复用 routine）；controller 选技能 + LLM executor 生成技能引导记忆；**designer 定期复查选错技能导致的 hard cases，提出改进与新技能**；闭环同时改进选择策略与技能集本身。

**本仓对照**：skill_admission_calibration（序贯检验+promote/retire）、skill_lifecycle_honesty（trial/active/stable/retired 生命周期+credit assignment 自审）、memory_lifecycle/provenance/consolidation/contagion/scope 系列已覆盖技能的准入、退役、记忆的生命周期与污染治理。MemSkill 的"designer 复查 hard case"与本仓 falsification_gated_memory、improvement_memory 的失败→沉淀同构。

**结论**：重叠，沉淀知识。不新增代码。

---

### [9] SkillMaster — arXiv:2605.08693 (v3 2026-09-30)

**高价值机制**：trajectory-informed skill review（基于已完成 episode 证据 propose/update/retain）；**候选技能编辑用相关 probe tasks 上的反事实效用评估**；DualAdv-GRPO 分离 task-solving 与 skill-editing 优势估计；ALFWorld +8.8%、WebShop +9.3%。

**本仓对照**：skill_admission_calibration 已用"paired rollouts differing only in candidate + sequential sign test"实现反事实效用思想（同源 EvoSteer 一手）；DualAdv-GRPO 是训练期 RL 算法（需改模型权重/训练流程），属范畴外（RD-3 范畴错误：本仓无对应训练对象）。

**结论**：部分重叠/范畴外，沉淀知识。不新增代码。

---

### [10] SLD: Can Language Models Discover Scaling Laws? — arXiv:2507.21184 (v5 2026-01-22, ICLR 2026)

**高价值机制**
1. **公式与参数共同进化**（evolution-based agent co-optimize the law model and parameters），自主探索变量间复杂关系。
2. 5000+ 实验、8 个发现任务；发现的定律在所有任务上外推一致优于人类推导的对照定律。
3. 数据快照与榜单泄漏纪律：固定 2025-05-18 快照，避开后来因"test data leakage"重新定义的 zero-shot 协议。
4. 自陈范式意义："AI 可以理解自己的 scaling 行为"。

**本仓对照**：全仓 scaling law 作为发现对象零命中；`extrapolation`/`外推`命中为别的语义（benchleaking、claim_rigor、distribution_estimand 等，非"发现公式须外推优于基线才采信"）。真缺项两点：①**声称发现规律但只在内插区间拟合好**；②**声称外推但未锁留出区间/数据快照**。

**结论**：真缺项→代码化 **V4 extrapolation_beats_baseline、V5 heldout_extrapolation**。

---

## 二、代码化落地：SIG 七维只读探针

**文件**：`svagent/self_improvement_governance_probe.py` + `tests/test_self_improvement_governance_probe_20261203.py`

| 维度 | 检测函数 | 好状态 | 反例 flag |
|---|---|---|---|
| V1 潜力用后代聚合(HGM) | `check_descendant_aggregate` | DEScendant_AGGREGATE | CURRENT_PERFORMANCE_AS_POTENTIAL |
| V2 不替换高分旧版本(Co-Sci) | `check_new_variant_only` | NEW_VARIANT_ONLY | OVERWRITE_TOP |
| V3 meta-review 回流(Co-Sci) | `check_cross_round_feedback` | CROSS_ROUND_FEEDBACK | NO_CROSS_ROUND_FEEDBACK |
| V4 外推优于基线(SLD) | `check_extrapolation_beats_baseline` | EXTRAPOLATION_BEATS_BASELINE | IN_SAMPLE_ONLY |
| V5 留出外推+锁快照(SLD) | `check_heldout_extrapolation` | HELDOUT_EXTRAPOLATION | INTERPOLATION_AS_EXTRAPOLATION |
| V6 自评非结论(Co-Sci/AI Scientist) | `check_self_eval_nonfinal` | SELF_EVAL_NONFINAL | SELF_EVAL_AS_TRUTH |
| V7 可评分指标显式(ERA) | `check_scorable_metric` | SCORABLE_METRIC_DECLARED | METRIC_UNDECLARED |

**验收**：AST OK；5 seed（0/1/2/42/random）全 14/14 selfcheck；新测试 33 项 + 近邻（EDG/HDG）82 项零回归；SIG_SCORED 字面量全仓唯一（98 个 scored 字面量零跨文件重复）；六字段逐项精确 True/False 核验通过。

**自检自纠**：首次 selfcheck 误用参数名 `overwrite_top`（audit 实际参数 `preserves_existing`）致 TypeError，当场识别改为 `preserves_existing=False`，复验全绿。如实记录。

---

## 三、范畴外沉淀知识（不代码化，逐条举证 RD-3）

| 机制 | 为何不代码化 |
|---|---|
| AI Scientist / Robin 端到端 wet-lab 闭环 | 范畴错误：本仓对象是只读规则探针，无实验室/湿实验对象；代码化会变成假动作 |
| SkillMaster DualAdv-GRPO、SLD 进化搜索算法内部 | 范畴错误：训练期 RL/模型权重，本仓无对应训练对象（RD-3 范畴错误条） |
| HGM 求 true CMP 的假设模拟、ERA PUCT 公式、Elo 数值 | 无 oracle 且与判定无关：数值是论文内部测算，本仓无 GT，映射进判定会触发 §4S271 GT 错位 |
| 各论文自报百分比（50%、44.5%、+8.8% 等） | 论文自报数字仅背景不背书（RD-4），不进代码化 |
| DGM/Hyperagents/MemSkill/SkillMaster 已覆盖部分 | 重叠：本仓已有对应探针或已全文深研档案，重复代码化违反零缺项反向纪律 |

---

## 四、给使用者的可借鉴要点（一句话级）

1. **选自改进分支别看当前分数，看后代潜力**（HGM 的 CMP）——这是对抗"以当前指标选路径"Goodhart 的最锋利一条。
2. **自我改进只新增候选、保留高分旧版本**（Co-Scientist Evolution agent）——改进失败不得破坏已有好结果。
3. **评审要回流下一轮**（meta-review），但**自评只是排序信号、不是 ground truth**。
4. **声称发现规律，必须在留出的更大尺度外推优于基线**，且**锁住数据快照防泄漏**——内插好不算发现。
5. **声称优化必须有明确可评分指标**——无指标的"优化"是空话。
6. 引用溯源（Robin 专用 agent / 本仓 citation_provenance）与技能准入退役（MemSkill/SkillMaster/本仓 skill_*）本仓已具备，保持即可。

---

## 五、一手来源附表

| # | 文献 | 一手源 |
|---|---|---|
| 1 | Lu et al. 2026 | https://doi.org/10.1038/s41586-026-10265-5 （Nature 651:914–919, 2026-03-25；正文摘要+方法+局限） |
| 2 | Aygün et al. 2026 | https://doi.org/10.1038/s41586-026-10658-6 （Nature 654:909–916） |
| 3 | Gottweis et al. 2026 | https://doi.org/10.1038/s41586-026-10644-y （Nature 655:487–496, 2026-05-19） |
| 4 | Ghareeb et al. 2026 | https://doi.org/10.1038/s41586-026-10652-y （Nature 655:497–505, 2026-05-19） |
| 5 | Zhang et al. 2026 | https://arxiv.org/abs/2505.22954 （v1 2025-05-29, v3 2026-03-12） |
| 6 | Wang et al. 2026 | https://arxiv.org/abs/2510.21614 （v1 2025-10-24, v3 2025-10-29） |
| 7 | Zhang et al. 2026 | https://arxiv.org/abs/2603.19461 （v1 2026-03-19, v2 2026-11-01） |
| 8 | Zhang et al. 2026 | https://arxiv.org/abs/2602.02474 （v1 2026-02-02, v3 2026-11-06） |
| 9 | Yang et al. 2026 | https://arxiv.org/abs/2605.08693 （v1 2026-05-09, v3 2026-09-30） |
| 10 | Lin et al. 2026 | https://arxiv.org/abs/2507.21184 （v1 2025-07-27, v5 2026-01-22） |

**边界声明**：本轮未安装/执行任何论文代码、未改权威态与既有账本证据（仅追加）、未解锁 GATED、未注册 _LAZY、未改被评 judge、未自封 L3/L5、未删仓；权威口径 0.6831 未变；token 真值 0。终局裁定权在用户。
