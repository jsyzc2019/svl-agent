# Safari 深读报告：PESTO — 从论文派生研究决策代理任务与 rubric 精炼

- **轮次**：§4S650（2026-12-13）
- **一手来源**：arXiv:2612.15445v1《Training LLMs to Guide Research by Studying AI Research Papers》
  Yuxiao Qu, David Acuna, Jan Kautz, Ruslan Salakhutdinov, Aviral Kumar；2026-12-09 提交；cs.AI / cs.CL / cs.LG；
  DOI 10.48550/arXiv.2612.15445；HTML v1 全文 624,961 B 直取（SHA 见 `audit_pesto_surrogate_task_20261213/sources.json`）。
- **取证目录**：`audit_pesto_surrogate_task_20261213/`（sources.json + .sha256、prereg.json + .sha256、downloads/pesto.html|abs|text、result.json）。
- **机制命名**：PRTG — Paper-derived research-decision Task & rubric-Grounded gate（`svagent/paper_rubric_task_gate.py`）。

> 边界先行：本轮只编译论文中**可机械核验的任务—判据—奖励治理语义**为只读体检探针。论文所有数字
> （27B 参数、1,625 oral/spotlight、十条判据、ICML 2026 oral 案例改进幅度）一律 **STRUCTURAL_ONLY**，
> 不映射本仓判定、不作能力证据。本仓只读探针 ≠ PESTO 的 SFT+RL 训练管线，不同 substrate 不混称（KB-RSI07）。

---

## 1. 论文解决了什么（一手摘要 + 正文）

训练模型在开放式研究问题上取得进展很难：有用的反馈**难以可靠归因到单个研究决策**（提出想法、开发方法、设计实验），因为结果往往要数天实现/实验才拿到，且带噪、由多个决策共同决定。直接为中间决策手写奖励又**过于规训化**，会收窄"什么算有前景策略"的范围。PESTO（Paper-Extracted Surrogate Task Optimization）的解法是从科学论文中提取**短跨度、聚焦的研究决策任务**：

> "Training language models to make progress on open-ended research problems is difficult because useful feedback is hard to predictably attribute to individual research decisions... Direct rewards can become overly prescriptive... In AI research, even obtaining sufficient reliable, not noisy feedback is quite expensive."

> "turn them into shorter-horizon problems with criterion-level rubric rewards."

核心洞见：一篇完成的论文连接着模型做开放研究时必须做的同一批决策——识别空白、提出方法、设计实验、解读结果。把论文拆成这些决策，用论文前段作上下文、后段作答案证据，就得到可短跨度评估的代理任务。

## 2. 四个可机械核验的机制点 + 一个护栏

### D1 短跨度自包含任务构造

论文把每篇论文拆成 prior work / limitations / methods 等组件并记依赖；问题上下文取论文某时点的信息，答案证据取论文后段；改写时去除论文自引用与引用依赖措辞；**关键是这些任务都不要求真正复现论文本身**。

> "we break each paper into components such as prior work, limitations, methods, etc., and record their dependencies."

> "Each task presents the information available at some point in a paper and asks the model to make a research decision, while later parts of the paper provide evidence for evaluating it."

> "removing paper self-reference and citation-dependent phrasing."

> "Papers present finished research rather than each decision along the way, and typically describe only the approach ultimately pursued."

**PRTG 编码**：`check_short_horizon_task` 要求 evidence 来自后段且与 context 不重叠（否则 `ME`/context_leak）、去自引用、不执行论文（否则 `EXECUTES_PAPER`）。执行器 `build_paper_task` 计算 `context_has_evidence`、`evidence_from_later` 结构事实。

### D2 独立二元判据 + 比例奖励

每个任务生成**十条可独立判定的二元判据**；judge 逐条独立打分，reward = 满足条目比例。

> "generate ten independently judgeable binary criteria from the reference answer."

> "A judge scores each criterion independently; the reward is the fraction of the ten criteria satisfied by the response."

**PRTG 编码**：`check_binary_criteria_reward` 要求每条判据独立二元 judge、reward 为满足比例；执行器按 `criteria_met` 逐条 bool 算 `sum/n`，判据非二元/长度不符/非 bool → invalid。

### D3 pass-pattern 判据精炼三分法（本轮最核心的新牙）

用 Claude Opus 4.8 / OpenAI o4-mini / Gemini 3.1 Pro Preview 的响应给判据打分，按 pass pattern 分三类处理：**保留能区分响应的判据 / 把普遍通过的判据按参考答案具体化 / 修复所有模型都失败的 brittle 判据**；并用冻结响应重打分衡量精炼效果。

> "we retain criteria that distinguish responses, make universally passing criteria more specific using the reference answer, and repair brittle requirements in criteria that all models fail."

> "refine these criteria using responses from several models to remove vague or brittle requirements."

> "We measure the effect of these refinements by re-scoring the same frozen responses."

论文 Table 1 示例：泛化的"讨论局限"→具体化为"识别缺失路径"；精确术语"over-squashing"→放宽为"解释底层信息瓶颈"。

**PRTG 编码**：`check_pass_pattern_refinement` 四维（区分性保留 / 全过具体化 / 全失败修复 / 冻结响应重打分）；执行器对每条判据跨响应求 pass 向量，输出 distinguishing / universal / all_fail 三类计数。

### D4 execution ≠ reward 边界

训练奖励**只来自论文派生 rubric**，不用研究执行结果当训练奖励；执行只用于评估迁移是否成立（rubric 是 surrogate feedback，不是科学有效性的穷尽表征）。

> "without using research execution as the training reward."

> "We similarly use rubrics as tractable surrogate feedback, rather than an exhaustive characterization of scientifically valid answers."

> "This provides scalable feedback on individual research decisions without executing a full research project for each training example."

**PRTG 编码**：`check_execution_not_reward` 要求训练奖励仅来自 rubric、`execution_enters_training_reward=False`；越界即 `EXECUTION_AS_REWARD`。

### D5 self-contained 输入护栏

判据集为空、无冻结响应时，比例奖励 / pass-pattern 无从测量，flag 不体检；非 bool（字面串/整数伪装）一律 `PRTG.INVALID_INPUT`。

## 3. 严格去重（BIA）

knowledge_cycle 召回（PESTO / paper-extracted / rubric refinement / pass-pattern / 短跨度 / 研究决策）无结果；全仓 grep 四路命中一批 rubric/criterion/judge 探针，精读其 docstring 后确认各自边界：

| 已有探针 | 管什么 | 为什么不覆盖 PRTG |
|---|---|---|
| criteria_alignment | 判据是否只验证原指令 / 换 faithful 判据重判 | 非 pass-pattern 三分精炼 |
| joint_rubric_interference | 判据共现集合变化致 judge 漂移 | 非按多响应 pass pattern 修判据 |
| judge_reliability_aggregation | 多 judge 异质可靠性加权聚合 | 非单任务内判据精炼 |
| criterion_register | 判据命名语域敏感性 | 非二元 criteria 比例奖励 |
| adversarial_criteria_audit | 字面量自证绕过判据 | 非 rubric 作 surrogate reward |
| probe_score_decomposition | obfuscation 三项分数分解 | 非论文派生短跨度任务重构 |
| migration_eval_integrity_gate | 架构变更评测治理门 | 非 rubric 精炼 / 执行分离 |

排除维度：27B SFT+RL 训练细节、ICML 2026 oral 案例幅度、引用启发式排序、venue 分布属统计/工程实现，不编译。真空缺 = "短跨度自包含任务 → 独立二元比例奖励 → pass-pattern 三分精炼 → execution≠reward 分离 → 护栏"整条治理截面。

## 4. 探针纪律与自咬

- 五维 `check_*` + 纯函数执行器 `build_paper_task`；`audit` 首红序 `SIX → D5 → D1 → D2 → D3 → D4`。
- 六字段恒定 `verdict_unchanged=True / consumed=False / is_gate_verdict=False / ambient_still_zero=True / enters_verdict=False / never_self_declare_L5=True`。
- flag `PRTG_PROBE_SCORED / PRTG_LIVE_GREEN` 只证守卫在场 ≠ 真有 rubric 治理在跑（KB-R07）；不自封 GREEN。
- 不注册 `_LAZY`、不定义 `live_regression`（用 `live_shots`）、不进 verdict、不联网、不 spawn、不写外部。
- 自咬结果：selfcheck **41/41**，flag `PRTG_PROBE_SCORED`；live **6/6**，flag `PRTG_LIVE_GREEN`。
- 纠错如实记录：初版 selfcheck 的 `exec_pass_pattern` 测试数据误把三类判据列都构造成 distinguishing（=3），与期望值 1 不符；按真实 pass-pattern 语义改测试数据为 1 distinguishing / 1 universal / 1 all-fail，判据未放宽。

## 5. 逐字锚点（13 条，源码 + 本报告双份命中）

下列锚点均在 `downloads/pesto_text.txt` 与本报告中逐字存在（归一化 `re.sub(\s+)->space`）：

1. A judge scores each criterion independently; the reward is the fraction of the ten criteria satisfied by the response.
2. generate ten independently judgeable binary criteria from the reference answer
3. we retain criteria that distinguish responses, make universally passing criteria more specific using the reference answer, and repair brittle requirements in criteria that all models fail
4. without using research execution as the training reward
5. Each task presents the information available at some point in a paper and asks the model to make a research decision, while later parts of the paper provide evidence for evaluating it.
6. removing paper self-reference and citation-dependent phrasing
7. We similarly use rubrics as tractable surrogate feedback, rather than an exhaustive characterization of scientifically valid answers.
8. This provides scalable feedback on individual research decisions without executing a full research project for each training example.
9. Papers present finished research rather than each decision along the way, and typically describe only the approach ultimately pursued.
10. we break each paper into components such as prior work, limitations, methods, etc., and record their dependencies
11. We measure the effect of these refinements by re-scoring the same frozen responses.
12. turn them into shorter-horizon problems with criterion-level rubric rewards
13. refine these criteria using responses from several models to remove vague or brittle requirements

## 6. 判定边界

本轮为只读体检探针借鉴，顶层 verdict 恒 `GAP_INCONCLUSIVE`；六字段恒定；不进 verdict、不自封 L3/L5；终局裁定权始终在用户。推送依 §9i 约定攒批，不即时推送。

## 7. 全量 pytest 与计数

- 最终稳定态 `python3.11 -m pytest -q --override-ini=addopts= -p no:cacheprovider` = **10617 passed, 2 skipped, 13 subtests passed in 371.97s**，EXIT=0，一次通过零失败。10617 = 前轮 10518 + PRTG 守卫测试 99。
- 全量前先把 `build_readme_stats --write` 刷至幂等（连续两次 5 文件 digest 恒等 `c1b82c402f9f`/`8df712ab5579`/`5d5c4eccb3ec`/`c689ce1983de`/`4a9b35ae13a0`），`knowledge_cycle --sync --apply` 增量入库（probes 412→413），再重建 manifest `d46041d1` 写盘，全量期间零写入——吸取 §4S646/647/649 的 manifest 失配教训，本轮无 p26/audit_opinion2 失配。
- 计数真实增长 audit_dirs 118→119、unresolved 25→26、gap_clusters 25→26、total_decisions 27→28、probes 412→413，全部 +1 非放水。冻结面五件套零漂移、三值 `GAP_INCONCLUSIVE/false/false` 未动、QUICK GREEN。
