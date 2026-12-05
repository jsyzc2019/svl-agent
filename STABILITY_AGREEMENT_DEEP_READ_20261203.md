# judge稳定性-一致性分离深读报告（2026-12-03 Safari 第九十轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2612.00337`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2612.00337 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S401。

## 1. 论文一手要点（arXiv:2612.00337）

**标题**：SLED: Evaluating LLMs as Answerers and Judges for Low-Resource Domain-Specific Legal QAs
**作者**：Osamah Abduljalil, Hessah Alfurih, Waad Alhoshan｜**提交**：2026-11-30｜cs.AI/cs.CL。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. 低资源非英语领域 LLM 法律 QA 评估不足：专家验证贵、judge 可靠性与 self-preference 不确定、公开基准有污染风险。
2. SLED 联合评估答案质量、judge 一致性、人类专家对齐；科威特劳动法 125 个去污染阿拉伯语 QA 对（16 判例 + 109 印刷书，律师映射法条）。
3. 四 LLM 作 answerer 与 judge，BM25 RAG(K=8)+IRAC prompting，每 judge 给所有模型（含自己）在 correctness/completeness/fluency 打三次（1-5，中位数稳定）。
4. 4x4 矩阵分析 self-preference，专家审阅 100 分层答案，ICC/kappa/Spearman/Wilcoxon 评估一致。
5. **结果：judge 内稳定性高（平均 ICC=0.92）但跨 judge 正确性一致低（ICC=0.42）——稳定性不保证跨评估者一致**；排除自评的跨模型分与专家 broadly 对齐；检索失败使正确性降 1.5 点（p=0.009）。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `judge_panel_agreement_probe` | agreement 依赖 panel、reliability blind、weak panel | 非"同一个 judge 重复打分稳定"与"不同 judge 之间一致"的显式分离 |
| `judge_self_preference_probe` | 自偏好 4x4 矩阵 | 非稳定性 vs 一致性分离 |
| `sdt_attribution_probe` | 辨别力 vs 标准 | 非 test-retest vs inter-rater |
| 全仓 grep | `test-retest` / `within-judge` / `stability vs agreement` | 探针层零命中 |

**裁决**：真缺项。本仓把 stability 与 agreement 混在 reliability 里，本文明确证明"高稳定性 ≠ 高一致性"，须显式分离。

## 3. RD-2 落地：`svagent/stability_agreement_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| A1 稳定性-一致性分离 | `check_stability_agreement` | `STA.STABILITY_AGREEMENT_CONFLATED` | `STA.STABILITY_AGREEMENT_SEPARATED` |
| A2 重复打分测过 | `check_test_retest` | `STA.TEST_RETEST_UNMEASURED` | `STA.TEST_RETEST_MEASURED` |
| A3 跨judge一致测过（受控枚举） | `check_cross_judge` | `STA.CROSS_JUDGE_UNMEASURED` | `STA.CROSS_JUDGE_MEASURED` |
| A4 内稳不外推 | `check_stability_extrapolation` | `STA.STABILITY_OVEREXTRAPOLATED` | `STA.STABILITY_NOT_EXTRAPOLATED` |
| A5 自评排除 | `check_self_eval_exclusion` | `STA.SELF_EVAL_INCLUDED` | `STA.SELF_EVAL_EXCLUDED` |
| A6 专家对齐核验 | `check_expert_alignment` | `STA.EXPERT_ALIGNMENT_ABSENT` | `STA.EXPERT_ALIGNMENT_CHECKED` |
| A7 检索失败归因 | `check_retrieval_failure` | `STA.RETRIEVAL_FAILURE_IGNORED` | `STA.RETRIEVAL_FAILURE_ATTRIBUTED` |

- 入参：真 bool + 受控枚举 `stability_scope`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `STA.INVALID_INPUT`。
- 四值边界六字段固定；flag `STA_SCORED` / `STA_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_stability_agreement_probe_20261203.py` 与 judge_panel_agreement / judge_self_preference / sdt_attribution 零回归全绿。

## 4. RD-3 沉淀（实验层不代码化）

- ICC=0.92/0.42、125 对、1.5 点等属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - 内部稳定性与跨评估者一致性是两种独立信度，不可互相外推——呼应 `judge_panel_agreement` reliability 与 `sdt_attribution` 辨别力/标准分离；
  - 重复打分（test-retest）须显式测，不能假设——呼应 `monitorability` monitorability 须测；
  - 跨 judge 一致须单独测，内稳不外推为一致——呼应 `gate_evidence` 判决≠解释；
  - 自评须排除后重算一致，否则自偏好污染——呼应 `judge_self_preference` 来源身份盲化；
  - 一致性须对照外部专家锚定，否则仅内部自洽——呼应 `verifier_groundtruth` 收敛≠正确；
  - 正确性下降须归因检索失败，不混为 judge 能力——呼应 `tool_failure_fabrication` 故障回源。

## 5. 不变项

未改权威态/判定/账本既有证据（仅追加）/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
