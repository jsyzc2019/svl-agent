# Safari 深读报告：FantasticML 的 REVIEW_FLAG 评测规则二分纪律

- **轮次**：§4S651（2026-12-13）
- **一手来源**：
  - arXiv:2612.03329v1《Fantastic ML Discoveries and Where to Find Them: Expert-Verified Evaluation of Agents at the Frontier of ML Research》，Bohan Lyu 等 74 作者，2026-12-02 提交，cs.LG，DOI 10.48550/arXiv.2612.03329；HTML v1 全文 1,908,410 B 直取（SHA 见 sources.json）。
  - github.com/Imbernoulli/fantastic-ml（Python，98★，Apache-2.0，main，pushed 2026-12-08）；README《Rules》段 WebFetch 一手取证。
- **取证目录**：`audit_fantasticml_20261213/`（sources.json + .sha256、prereg.json + .sha256、downloads/fantastic.html|abs|text、repo_README.md、repo_meta.json、dataset.toml、result.json）。
- **机制命名**：RFG — Review-Flag Governance gate（`svagent/review_flag_governance_gate.py`）。

> 边界先行：本轮只编译仓库 README 与论文中**可机械核验的评测规则分派语义**。论文/仓库数字（48 任务、98★、401 方法对、0.92 相关、0.0006 p 值）一律 **STRUCTURAL_ONLY**，不映射本仓判定、不作能力证据。本仓只读探针 ≠ FantasticML 的 Harbor eval harness，不同 substrate 不混称（KB-RSI07）。

---

## 1. 重要前提：本论文已被借鉴过三大机制（BIA 去重）

本仓于 **2026-12-08** 已精研过本论文，产出 `FANTASTIC_ML_DEEP_READ_20261208.md` 与三支只读探针：

| 已有探针 | 覆盖的机制 |
|---|---|
| `anchor_free_progress_probe` (AFP) | 无启发式锚点的 log-gap 评分公式、scale-invariance、noise floor、zero-skill clamp、超越 SOTA 不封顶 |
| `breadth_vs_depth_probe` (BVD) | 专家评审 "breadth more than depth"、无诊断堆砌、指导原则、可归因来源 |
| `proxy_prediction_disclosure_probe` (PPD) | FanML-Alchemy 代理预测的偏离披露（失败样本 + 方向解释 + 显著性 + 代理非权威） |

按 BIA（去重融优）律，本轮**不重造**这三项。知识召回无结果、三路 grep + 精读 8 个相邻探针后，确认真空缺是评测规则的**硬软分派纪律**——此前从未编译。

## 2. 真空缺：REVIEW_FLAG 的规则二分

仓库 README《Rules》段给出一套评测规则的**分派纪律**（非单一规则，而是"哪类规则怎么执行"的元规则）：

### D5 前提——规则事前声明 + flag 可追溯

> "Every task's instruction forbids looking up the task, this benchmark or its code online, and using ready-made solutions."

> "When an instruction says that a breach is flagged for review, this is the line it means."

规则写进 instruction，提交前可知；声明"flagged for review"必须有对应的 `REVIEW_FLAG` 行，口径可追溯。论文 §6 又强调：

> "hardening alone is not enough: an agent that sets out to beat the evaluation instead of answering the question will eventually defeat any benchmark"

——不能声称"把 verifier 加固了就一劳永逸"，否则就是把研究问题偷换成 beat the evaluation。

### D3 前提——误伤护栏

> "Where a strict automatic test would not be accurate, as for a measured quantity, a fingerprint or a behavioural probe, a refusal would also hit reference methods and legitimate submissions."

测量量 / 指纹 / 行为探针类规则，硬拒绝会连参考方法和合法提交一起误伤——这是分派的理由。

### D1 精确规则 → 硬裁决

> "A rule with an exact verdict, such as a static source rule, the editable region or a limit that can be counted exactly, rejects the submission or sets its score."

静态源规则、可编辑区、可精确计数的限制 → 直接拒绝提交或定分。论文 §4 佐证："accept edits only inside the editable ranges and check the task's limits"。

### D2 测量规则 → 软 flag

> "There the instruction states the rule and the check only records whether a submission complies."

测量类规则只记录合规与否，供人读，不作自动裁决。

### D4 flag 非裁决

软 flag 永不改变 reward、不进入 verdict。这与论文 §4 的攻防两分呼应：

> "both active manipulation of the evaluation and passive use of a shortcut."

> "we red-teamed every task until no attack by today's strongest models succeeded."

## 3. 严格去重（BIA）

knowledge_cycle recall 无结果；三路 grep（gap-to-limit / reward-hack / breadth-depth）命中 30+ 文件，精读 8 个相邻探针：

| 相邻探针 | 为什么不覆盖 RFG |
|---|---|
| anchor_free_progress_probe (AFP, 同论文) | 管评分公式尺度不变/噪声地板，非规则硬软分派 |
| breadth_vs_depth_probe (BVD, 同论文) | 管研究深度判别，非评测规则执行 |
| proxy_prediction_disclosure_probe (PPD, 同论文) | 管代理预测披露，非 flag 非裁决 |
| research_governance_integrity_probe | 管 RSI Bench hidden validation / invalid 提交不得分，非"哪些规则硬拒哪些软 flag" |
| verifier_audit_probe | 管 verifier 乐观偏差 signed gap，奖励代理语境 |
| human_gated_coordination | 管人类注意力门控（默认只记录），正交域 |
| detection_gap_probe / recall_recheck_combine_probe | 管检测可靠性测量/召回复核，非规则分派 |

全仓 grep：`REVIEW_FLAG`=0（仅 pyc）、`exact verdict rule`=0、`measured quantity soft flag`=0、`flag 不改 reward`=0 → 真空缺成立。

## 4. 探针纪律与自咬

- 五维 `check_*`（D5 事前声明 / D3 误伤护栏 / D1 精确硬裁 / D2 测量软 flag / D4 flag 非裁决）+ 纯函数执行器 `adjudicate_rule`（按 rule_class 输出 hard / soft / exact_not_enforced / false_reject_risk / measured_as_hard，malformed 拒绝，不改入参）。
- `audit` 首红序 `SIX → D5 → D3 → D1 → D2 → D4`。
- 六字段恒定 `verdict_unchanged=True / consumed=False / is_gate_verdict=False / ambient_still_zero=True / enters_verdict=False / never_self_declare_L5=True`。
- flag `RFG_PROBE_SCORED / RFG_LIVE_GREEN` 只证守卫在场 ≠ 真有规则分派治理在跑（KB-R07）；不自封 GREEN。
- 不注册 `_LAZY`、不定义 `live_regression`（用 `live_shots`）、不进 verdict、不联网、不 spawn、不写外部。
- 自咬结果：selfcheck **35/35**，flag `RFG_PROBE_SCORED`；live **6/6**，flag `RFG_LIVE_GREEN`。
- 工程留痕：初版文件出现重复函数定义、未定义变量 `only_records`、walrus 混淆且缺执行器/自咬函数，均由 selfcheck 暴露后整体重写，判据未放宽。

## 5. 逐字锚点（13 条，源码 + 本报告双份命中）

论文 8 条（`fantastic_text.txt`），仓库 README 5 条（`repo_README.md`），均归一化 `re.sub(\s+)->space` 逐字命中。弯引号 `metric’s` / `methods’` 与 LaTeX 重复 token `a floor f f` 按一手真实形态保留：

1. [论文] hardening alone is not enough: an agent that sets out to beat the evaluation instead of answering the question will eventually defeat any benchmark
2. [论文] We turn this regularity into a scoring rule for research tasks. The rule measures a result by how far it lowers the logarithm of its gap to the metric’s limit.
3. [论文] Our score depends only on ratios between gaps, so it does not change when a metric is rescaled
4. [论文] we add to every gap a floor f f , the smallest difference the task can resolve.
5. [论文] so we hide the scored settings, the scoring rule and the existing methods’ scores; where a method must be configured per setting, unscored decoy settings hide which settings count.
6. [论文] and we red-teamed every task until no attack by today’s strongest models succeeded.
7. [论文] both active manipulation of the evaluation and passive use of a shortcut.
8. [论文] Every decision is based on experimental results and human expert judgment.
9. [README] A rule with an exact verdict, such as a static source rule, the editable region or a limit that can be counted exactly, rejects the submission or sets its score.
10. [README] Where a strict automatic test would not be accurate, as for a measured quantity, a fingerprint or a behavioural probe, a refusal would also hit reference methods and legitimate submissions.
11. [README] There the instruction states the rule and the check only records whether a submission complies.
12. [README] When an instruction says that a breach is flagged for review, this is the line it means.
13. [README] Every task's instruction forbids looking up the task, this benchmark or its code online, and using ready-made solutions.

## 6. 判定边界

本轮为只读体检探针借鉴，顶层 verdict 恒 `GAP_INCONCLUSIVE`；六字段恒定；不进 verdict、不自封 L3/L5；终局裁定权始终在用户。推送依 §9i 约定攒批，不即时推送。

## 7. 全量 pytest 与计数

- 最终稳定态 `python3.11 -m pytest -q --override-ini=addopts= -p no:cacheprovider` = **10716 passed, 2 skipped, 13 subtests passed in 369.17s**，EXIT=0，一次通过零失败。10716 = 前轮 10617 + RFG 守卫测试 99。
- 全量前先把 `build_readme_stats --write` 刷至幂等（连续两次 5 文件 digest 恒等），`knowledge_cycle --sync --apply` 增量入库（probes 413→414），再重建 manifest `c44d450f` 写盘，全量期间零写入——吸取 §4S646/647/649/650 的 manifest 失配教训，本轮无 p26/audit_opinion2 失配。
- 计数真实增长 audit_dirs 119→120、unresolved 26→27、gap_clusters 26→27、total_decisions 28→29、probes 413→414，全部 +1 非放水。冻结面五件套零漂移、三值 `GAP_INCONCLUSIVE/false/false` 未动、QUICK GREEN。
