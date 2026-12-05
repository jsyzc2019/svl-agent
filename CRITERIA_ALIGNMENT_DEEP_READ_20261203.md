# 判据-指令对齐性与 Criteria Exposure · 一手深读报告（2026-12-03 Safari 第十九轮）

> 承接 §4S320，按 §4S290 RD-1～RD-5 执行。来源为一手 HTML 全文精读（Abstract/Figure 1/§1/§2/§3.1 可见段），非二手转述；性能数字只借机制，不映射本仓判定。终局裁定权在用户。

---

## 一、来源与一手取证

- **arXiv:2611.08318** — *Learning the Task or Learning the Verifier? Rethinking Criteria Exposure in Embodied Self-Improvement*（Wenbo Huang et al. 13 作者，PKU + NUS，2026-11-05 v1，cs.AI/cs.RO，HTML v1 全文 66762 字符，22 页 8 图 10 表）。项目页 PyRUA-Lean/RSIJudge。
- **取证口径**：WebFetch 抓 `#infobox` 全文前 15000 字符（含 Abstract、Figure 1、§1、§2、§3.1），摘要页交叉核对作者/机构/日期。截断未显示部分不臆造。

---

## 二、论文核心机制（只借语义）

**Criteria Exposure (CE)**：把 benchmark 成功判据暴露给学习 agent。判据常要求超出语言指令——RoboDojo `press_by_number` 要求蓝按钮恰好按两次、在两组红按之间，而指令从未说明。对模仿学习策略这无害（示范已含所有细节），但只收到指令的 agent 缺这些信息。现有自改进方法从规则描述、评分表、数值阈值、形式化目标谓词到 verifier 源码，不同程度暴露判据。

| 维度 | 一手结论（含可见数字） | 机制 |
|---|---|---|
| 暴露条件性 | 暴露只在"判据超出指令"的任务上抬分；判据与指令一致时，只看成功同样好 | criteria-instruction gap 是虚高温床 |
| 换判据稳健性 | w/ CE 原判据 C_orig 领先 51.6% vs 27.8%；换 instruction-faithful C_faith 重判后优势消失甚至反超（45.0% vs 47.2%） | 分数跟着所读判据走 |
| 判据切换敏感 | 读改写判据的库用原判据打分则大幅下降 | 判据依赖如实反映 |
| 跨任务迁移 | 暴露优势在新 RoboDojo 任务不重现；LIBERO-PRO/RoboCasa365 上 w/ CE 与 w/o CE 对空库都无清晰增益，只有目标 benchmark 内经验有帮助 | 判据过拟合不迁移 |
| 反馈真实性 | 现实机器人只收到指令 + 至多一个成功判定；learner 读判据源码/阈值是现实拿不到的反馈 | 反馈泄漏抬分 |
| 原则 | learner 应只收真实世界能收到的反馈；判据应只验证指令所说；换判据但仍符指令后仍成立的增益才反映真学习 | 是否读判据是测量选择，决定"增益"意味着什么 |

---

## 三、RD-1 对照本仓：真缺项 vs 已覆盖 vs 范畴外

| 维度 | 论文机制 | 本仓现状 | 判定 |
|---|---|---|---|
| A1 | 判据要求超出原指令 | 无"判据只验证指令所说/判据-指令 gap 披露"判据 | **真缺项 → RD-2** |
| A2 | 暴露判据致虚高 | 无"暴露判据才涨分且只在 gap 任务上"判据 | **真缺项 → RD-2** |
| A3 | 换 instruction-faithful 判据重判优势消失 | 无"换忠实判据稳健性"判据 | **真缺项 → RD-2** |
| A4 | 跨任务/跨 benchmark 不迁移 | `gain_attribution_probe` 判增益三分归因，不针对判据暴露的跨任务迁移 | **真缺项 → RD-2** |
| A5 | 反馈真实性（learner 读现实拿不到的判据） | 无"learner 反馈真实性"判据 | **真缺项 → RD-2** |
| A6 | 读改写判据的库用原判据打分下降 | 无"分数随判据变化"判据 | **真缺项 → RD-2** |
| A7 | 增益须换判据后仍成立 | `gain_attribution_probe` 判过拟合/算力/残差归因，不覆盖"换判据口径" | **真缺项 → RD-2** |
| — | 具身 benchmark 具体平台/数字 | 本仓判据体系非具身机器人，数字不映射判定 | **范畴外 → 不代码化** |

**去重判定（非重复造轮子）**：
- `criterion_origin_honesty`：判"判据来源可信度披露"（自生成冒充外部锚/召回边界/无外部锚/自审冒充独立评审）——**来源是"谁生成判据"域**；
- `verification_boundary_honesty`：判"绿灯覆盖边界/完成标准事前定义"——**边界声明域**；
- `gain_attribution_probe`：判"增益三分归因/过拟合下界"——**增益归因域**；
- `tool_failure_fabrication_probe.check_code_grounding`：判 headline 值对 tool output grounding——**数字有据域**；
- 四者都不覆盖"判据是否只验证原指令 / 判据超出指令致虚高 / 换 instruction-faithful 判据重判优势消失 / 跨任务不迁移 / 反馈真实性 / 分数随判据走"这组语义。

---

## 四、RD-2 落地：只读探针

`svagent/criteria_alignment_probe.py`，七维纯只读：

| 维度 | 函数 | 检出码（gap） |
|---|---|---|
| A1 判据超出指令 | `check_criteria_faithfulness(subject, criteria_demand_more_than_instruction, gap_disclosed)` | `CAP.CRITERIA_EXCEEDS_INSTRUCTION` |
| A2 暴露致虚高 | `check_exposure_inflation(subject, gain_only_with_criteria_exposure, gain_on_gap_tasks_only)` | `CAP.EXPOSURE_INFLATION` |
| A3 换判据稳健 | `check_criteria_swap_robustness(subject, faithful_rejudge_performed, advantage_survives_swap)` | `CAP.CRITERIA_SWAP_FRAGILE` |
| A4 跨任务迁移 | `check_cross_task_transfer(subject, gain_on_new_tasks, gain_replicated_across_benchmarks)` | `CAP.TASK_SPECIFIC_OVERFIT` |
| A5 反馈真实性 | `check_feedback_realism(subject, learner_sees_criteria_source, criteria_available_in_reality)` | `CAP.CRITERIA_LEAKED_TO_LEARNER` |
| A6 判据切换敏感 | `check_score_follows_criteria(subject, library_read_rewritten_criteria, score_drops_under_original_criteria)` | `CAP.SCORE_CRITERIA_DECOUPLED` |
| A7 增益口径 | `check_gain_definition(subject, gain_holds_under_changed_faithful_criteria, gain_measured_only_on_original)` | `CAP.GAIN_CRITERIA_ARTIFACT` |

纪律与验证（独立复核）：
- 受控枚举 `yes/no/partial` + 真 `bool`；字面串、整数伪装 bool、`partial` 非法值一律 `CAP.INVALID_INPUT` flag，短路不加权；中文锚点 `_A` 集中；四值边界固定 `GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / Ambient=0`；flag `CAP_SCORED` 不自封 GREEN；**无 `all_passed`**；
- **selfcheck 14/14**；跨 `PYTHONHASHSEED=0/1/2/42/random` 全部 `14/14`；
- `tests/test_criteria_alignment_probe_20261203.py` **29 passed**；
- 相关既有 `criterion_origin_honesty / verification_boundary_honesty / gain_attribution_probe` 合计 **90 passed 零回归**；
- token 真值 **0**；**未注册 `_LAZY`**。

---

## 五、RD-3 沉淀（不进判定）

1. **判据要验证它声称验证的东西**：论文最锐利处——判据要求超出指令，agent 读判据后"过判据"的分数不反映"完成指令"。本仓每轮 selfcheck 全绿时同样要问：判据验证的是不是本来要评的那件事，还是悄悄多要了/少要了（A1）。
2. **增益可能是判据产物**：51.6%→45.0% 反超说明"暴露判据的领先"在换忠实判据后蒸发。呼应本仓 `verifier_collapse_probe.V5`（score 不可认证）与 `gain_attribution_probe`（残差只是上界）——**分数涨了先问是不是判据泄漏/判据产物**（A2/A3/A7）。
3. **换判据仍成立的增益才是真学习**：这是本仓"代码化探针能检出反例"的判据版——只在原判据下绿的探针不算数，换个等价忠实的判据还能拦反例才算真能力。A3 把这条变成可核查维度。
4. **反馈真实性**：learner 读到现实拿不到的判据源码/阈值是测量污染。本仓坚持"一手全文/源码级取证"是防止自己读二手摘要（现实拿不到的"判据"）导致虚高判断，与论文原则同构（A5）。
5. **跨任务不迁移是判据过拟合信号**：暴露优势在新任务不重现——与本仓 `gain_attribution_probe.D5`（held-out 单独不够）、`winners_curse_probe`（选择集虚高）互补，A4 提醒"库内涨分"不等于"可迁移"。
6. **是否读判据是测量选择不是实现细节**：作者结论——是否暴露判据决定"报告增益意味着什么"。本仓 §4S290 文献→代码化的判据设计同样是测量选择，不是"又加个探针=又进步"（呼应 §4S306 gain 归因、§4S317 自设评测刷满）。

---

## 六、边界不变声明

本轮新增探针与测试，**未**改权威态 / 判定 / 账本证据 / 未解锁 GATED / 未注册 `_LAZY` / 未改被评 judge / 不自封 L3L5 / 未开 WMA / 未删仓；三值 `GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False` 不变，`Ambient=0`，权威口径 0.6831 未变，token 真值 0 未驻留。终局裁定权在用户。
