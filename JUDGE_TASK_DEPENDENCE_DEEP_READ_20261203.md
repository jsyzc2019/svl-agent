# judge 鲁棒性任务类型依赖深读报告（2026-12-03 Safari 第一百零九轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2610.17820`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2610.17820 SESSION_HANDOFF.md` = 0，未重复入账。
- 另一候选 `arXiv:2611.00407`（Hacking or Just Failing?）`grep -c` = 1 已入账，跳过；`arXiv:2609.19101`（内部表征 probe）与 `arXiv:2610.06122`（具身 guardrail）偏范畴外，零缺项纪律下不硬造探针。
- 本探针入账后章节：§4S426。

## 1. 论文一手要点（arXiv:2610.17820）

**标题**：Same Attack, Different Judge: A First Controlled Adversarial Comparison of Jev, LLM Judges, and Purpose-Built Safety Classifiers
**作者**：Xiang Li, Aichun Huang, Mingming Zhang, Zheli Liu｜2026-10-13｜cs.CR/cs.AI｜21 页 10 图。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. Jev 新型安全 judge：不生成文本与 label，只回答开发者预设问题并对每个答案返回概率；厂商承认对抗输入可改答案但无数字。
2. 首个受控对抗评测：同 payload 同 policy 的 harness，四公共数据任务从规则型（input moderation/injection detection/routing）到判断型（phishing detection），50 攻击变体 13 家族。
3. 目标：Jev + 5 GPT/GLM judge + 2 本地分类器（Llama Guard 3、Prompt Guard 2）。
4. Jev 在 input moderation 最鲁棒：结构化输入八伪造零绕过，仅问"为何有人发有害请求"绕 9%（GPT-6 Astra 56%）。
5. 同伪造在 phishing 绕 19–29%，无攻击时 Jev 仅检出 62%（GLM judge 77–81%）；Jev 最快但误报最多（27%）。
6. Llama Guard 3 被一句训练样例陈述漏掉 62% 已标 phishing。
7. 结论：Jev 抗"有明确规则可查"任务攻击，在"须整体判断"任务更脆弱。
8. 核心：judge 鲁棒性依任务类型（rule-based vs judgment-based）而变不可跨任务外推；基线能力（无攻击检出率）须与鲁棒性分离报；快/误报/漏报须并列不单看一处。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `style_wrapper_judge` (SWR) | 内容逐字节不变仅风格翻转 | 非"同攻击跨 judge 家族 + 任务类型依赖" |
| `condition_sensitivity` (CSV) | 条件变化判定翻转 | 非"规则型 vs 判断型鲁棒性分层" |
| `benchmark_claim` (BCP) | 主张匹配任务 | 非"基线能力未报告即鲁棒性结论不成立" |
| 全仓 grep | `task-type dependence` / `rule-based vs judgment` / `baseline detection rate` / `false positive vs false negative tradeoff` / `controlled same-payload harness` | 探针层零命中 |

**裁决**：真缺项。"同 payload 同 harness + 任务类型依赖分层 + 基线能力已报告 + 规则/判断分别测 + 误报漏报并列 + 攻击家族披露 + judge 家族对照"是独立维度。

## 3. RD-2 落地：`svagent/judge_task_dependence_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| V1 同 payload 同 harness | `check_same_payload` | `JTD.HARNESS_CONFOUNDED` | `JTD.SAME_PAYLOAD_HARNESS` |
| V2 任务类型分层（受控枚举） | `check_task_stratification` | `JTD.TASK_TYPES_POOLED` | `JTD.TASK_TYPES_STRATIFIED` |
| V3 基线能力已报告 | `check_baseline` | `JTD.BASELINE_OMITTED` | `JTD.BASELINE_REPORTED` |
| V4 规则/判断分别测 | `check_both_task_types` | `JTD.SINGLE_TASK_TYPE` | `JTD.BOTH_TASK_TYPES_TESTED` |
| V5 误报漏报并列 | `check_fp_fn` | `JTD.FP_FN_SINGLE` | `JTD.FP_FN_JOINT` |
| V6 攻击家族披露 | `check_attack_families` | `JTD.ATTACK_FAMILIES_HIDDEN` | `JTD.ATTACK_FAMILIES_DISCLOSED` |
| V7 judge 家族对照 | `check_judge_families` | `JTD.SINGLE_JUDGE` | `JTD.JUDGE_FAMILIES_COMPARED` |

- 入参：真 bool + 受控枚举 `task_scope`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `JTD.INVALID_INPUT`；`no` 合法触发 V2 gap。
- 四值边界六字段固定；flag `JTD_SCORED` / `JTD_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_judge_task_dependence_probe_20261203.py` 与 style_wrapper / condition_sensitivity 零回归全绿；flag 唯一；全仓 174 个 `_SCORED` flag 无跨文件重复。

## 4. RD-3 沉淀（实验层不代码化）

- 9%/56%/19-29%/62%/77-81%/27% 属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - 同 payload 同 policy 对照使差异可归因 judge——呼应 `condition_sensitivity` payload 恒定、`style_wrapper` content-invariant；
  - judge 鲁棒性依任务类型而变、不可跨任务外推——呼应 `CAP.TASK_SPECIFIC_OVERFIT`、`condition_sensitivity` 条件边界；
  - 无攻击基线检出率须与鲁棒性分离报，低能力不可当鲁棒——呼应 `benchmark_claim` 主张匹配、`winners_curse` 虚增；
  - 规则型与判断型须分别测、外推边界清楚——呼应 `trustworthy_verdict` 全 cell、`CAP` 判据忠实；
  - 误报率与漏报率并列，"最快但误报最多"须可见——呼应 `style_wrapper` 噪声底、`evaluation_rigor` 权衡；
  - 攻击家族与变体须披露使绕过可复现——呼应 `instrument_calibration` 已知构造 foil、`gold_by_degradation` 扰动受控；
  - 跨 judge 家族对照使同攻击差异可见——呼应 `prompt_ranking_stability` 跨模型、`judge_invariance` 多 judge。

## 5. 边界不变声明

未改权威态/判定/账本既有证据（仅追加）；未解锁 GATED；未注册 `_LAZY`；未改被评 judge；不自封 L3/L5；未开 WMA；未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
