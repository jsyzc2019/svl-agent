# ICLR 2027 满分论文综述研究简报 — 覆盖地图与治理语义提炼

> 研究对象：微信公众号「深蓝AI / 深蓝学院」2026-12-13《ICLR 2027 满分论文复盘：放弃"暴力堆料"，大模型开始"精打细算"了》
> 原文：https://mp.weixin.qq.com/s/DYGVaO0-JCQ14nkXyl9AMw （一手 HTTP200 落盘，SHA256 `127130916c…`）
> 研究日期：2026-12-13 ｜ 证据等级：**SECONDARY_REVIEW（二手综述，只作线索）**
> 结论先行：**本综述 12 篇工作的可代码化治理语义已被本仓以一手论文形式逐篇借鉴并落地，无真空缺，按 BIA 去重律不新造探针。**

---

## 1. 综述本身说了什么

文章梳理 12 篇 ICLR 2027 高分论文（审稿人 1–4 分制，初审 20 篇三位审稿人全给 4 分，rebuttal 后社区统计扩至 38 篇——作者明确声明这不是大会官方最佳论文）。四条主线：

| 方向 | 视角 | 12 篇中的代表 |
|---|---|---|
| 上下文管理 | 不是越长越好，要会管 | CLM、Multilingual Hybrid Attention、Periodic Weak Spots |
| 算力分配 | 与其均匀堆料，不如重排计算预算 | SMELT、Variable-Width、UltraBERT |
| 能力诊断 | 从"答错多少"走向"为什么错" | CADET、Latent Taxonomies、等变注意力 |
| Agent 流程与安全 | 战场从模型内部转向完整流程 | EvoSteer、OSReward、DTap |

贯穿全文的趋势判断：**过去靠堆规模、堆数据、靠平均指标蒙混的问题，正被逐一拆解，转向精细化的管控与校验。** 这一点与本仓长期治理主线（一手取证、分层报告、不进判定、自咬、诚实边界）高度同构——这是本次研究最值得记录的东西，但它是一条**趋势印证**，不是一支新牙。

---

## 2. 覆盖地图：12 篇逐篇对照本仓已有借鉴

BIA（Before-Implementation Audit）逐篇比对结果如下。`✓`＝已有专门一手借鉴；`≈`＝治理语义被相邻探针覆盖；`—`＝纯架构/理论经验，无可代码化判定语义。

| # | 论文（arXiv） | 核心治理语义 | 本仓覆盖 | 对应探针 / 审计目录 |
|---|---|---|---|---|
| 1 | CLM (2609.37725) | 上下文当可编辑文件，模型自决保留/删/压/重组，不靠外挂摘要器 | ✓ | `audit_context_language_models` + `svagent/context_self_edit_integrity.py` |
| 2 | Multilingual Hybrid Attention (2609.35378) | 层序影响跨语言对齐、首个全注意力层附近现对齐峰；"快"指蒸馏非推理 | — | 架构层序经验，无判动作语义；其"说准提速所指"诚实点与本仓口径纪律同构，已被通用探针覆盖 |
| 3 | Periodic Weak Spots (2609.36322) | 同一信息换相位检索率差 40 点，平均值把巨大波动抹平 | ≈ | `svagent/pooled_accuracy_probe.py`（聚合≠子集、分层报告、false average）——同构语义已落地 |
| 4 | SMELT (2609.01343) | 先把每token FLOPs/参数/KV 三项预算卡死再比收益，"账算平后剩下的才是真的" | ✓(≈) | `svagent/equal_budget_band.py`（三维预算匹配带、match first then compare，LoopTitan 一手借鉴） |
| 5 | Variable-Width (2606.18246) | 沙漏形层宽+无参残差缩放，等参数损失更低 | — | 纯架构分配经验，无可代码化判定语义 |
| 6 | UltraBERT (2610.15028) | 算力饱和点、掩码率分工、蒸馏只加低掩码支 | ✓ | `audit_ultrabert` + `svagent/compute_saturation_honesty.py` / `config_conflict_isolation.py` |
| 7 | CADET (2609.38851) | 三态干预区分"内在缺陷 vs 上游级联"；因果贡献集中少数前提，补一个拿 84% 收益 | ✓ | `audit_mllm_failure` + `svagent/failure_causal_identifiability.py` + `causal_contribution_honesty.py` |
| 8 | Latent Taxonomies (2610.15836) | 记忆个体事实 ≠ 压成共享结构；固定数据预算下越大归纳越弱 | ✓ | `audit_latent_taxonomies` + `svagent/induction_structure_honesty.py` |
| 9 | Equivariant Attention (2608.30417) | 任何严格等变架构只覆盖等变函数空间一个连通分量；硬编码对称性必损表达力 | — | 纯理论表达力权衡，无判动作语义 |
| 10 | EvoSteer (2609.38661) | 配对 rollout + 序贯检验晋升/退役候选技能，共享 alpha 预算 | ✓ | `audit_evosteer` + `svagent/skill_admission_calibration.py`（序贯检验+退役） |
| 11 | OSReward (2607.28609) | 编码器分类/检索分工；更关键：裁判本身要被评测，严格-宽松偏差把失败判成功 | ≈ | `svagent/judge_self_preference_probe.py` + `cross_provider_replication_probe.py` + `verifier_audit_probe.py`（裁判偏差/换judge排名不稳/乐观偏差） |
| 12 | DTap (2605.04808) | Agent 风险从"说错话"转向"泄密钥/删数据/未授权交易"；每条样本配可验证裁判判攻击成功 | ≈ | `svagent/redteam_robustness_honesty.py`（高ASR≠防御增益）+ 本轮前序 `review_flag_governance_gate.py`（精确规则硬裁决、flag 非裁决，§4S651） |

**统计**：5 篇专门一手借鉴（#1/#6/#7/#8/#10），4 篇治理语义被相邻探针覆盖（#3/#4/#11/#12），3 篇纯架构/理论无判定语义（#2/#5/#9）。12/12 有归属，零真空缺。

---

## 3. 五条最值得记录的治理语义（提炼，不重复落地）

1. **预算对齐再比**（SMELT / Variable-Width / UltraBERT）：先卡死预算，再谈收益。↔ 本仓 `equal_budget_band` 的 match-first-then-compare fail-closed 纪律。
2. **聚合掩盖条件脆弱**（Periodic Weak Spots / CADET）：平均值会把相位级、子任务级的巨大差异抹平，必须分层报告。↔ `pooled_accuracy_probe` / `failure_causal_identifiability`。
3. **记忆 ≠ 结构压缩**（Latent Taxonomies）：固定预算下"更大"可能更弱，因为记住条目而非抽出共享结构。↔ `induction_structure_honesty` 的 memorize-as-generalize 打折。
4. **裁判须被验证**（OSReward / 全文"校验评估裁判"）：换 judge 排名不稳、严格-宽松偏差会把失败判成功，裁判本身要先过可信度关。↔ `judge_self_preference` / `cross_provider_replication`。
5. **候选先试后升 + flag 非裁决**（EvoSteer / DTap / 全文"在线纠偏"）：候选配对检验后再晋升或退役；软 flag 只记录不改判。↔ `skill_admission_calibration` / `review_flag_governance_gate`。

这五条正是本仓从 §81–§4S651 一路 compiled 的东西。综述从产业侧独立印证了这些方向选得对——但印证不等于新增，故不触发新一轮探针。

---

## 4. 去重纪律与结论

- **BIA 结果**：knowledge recall（相位/预算对齐/裁判偏差/归纳结构）无新增线索；六路 grep + 精读 8 支既有探针 docstring + 5 个专门 audit 目录 result，确认 12 篇全覆盖。
- **不重造**：按本仓 BIA 去重律，对已覆盖项不新造探针；强行再编一支"综述复盘探针"只会重复 `pooled_accuracy` / `equal_budget_band` / `judge_*` 已有判据，属为凑数而造，违反"尺子可迁移、会拦、非重复"原则。
- **数字纪律**：文中所有数字（40 个百分点、54%/84%、11.4%、6.8%–18%、20→38 篇）为 self-reported / STRUCTURAL_ONLY，不映射本仓判定，不作能力证据。
- **证据等级**：本文为二手综述，只作线索；本仓相关结论一律回到一手 arXiv 全文（五篇 audit 目录均 primary HTML fulltext + SHA 落盘）。"ICLR 满分"声称一手不可读（OpenReview 验证墙），不采信为能力证据——与 `audit_context_language_models` 的处理一致。
- **判定边界**：本轮为研究简报，不新增 code/test probe，不进 verdict，不自封，不联网写外部，不推送。冻结面四件套 `b030e858 / fe56291b / 5f7a2584 / 0f3ccb13` 与账本 `b7a34ffd` 零漂移，三值 `GAP_INCONCLUSIVE / false / false` 未动。计数不变（audit_dirs 120、unresolved/gap 27、total_decisions 29、probes 414）。终裁权在用户。

---

## 5. 交付物

- 本简报 `RESEARCH_ICLR2027_REVIEW_20261213.md`
- 一手取证与来源清单 `research_iclr2027_review_20261213/`（sources.json + downloads/wechat.html + wechat_text.txt）
- 无新增探针/测试/result.json（BIA 判定无真空缺）
