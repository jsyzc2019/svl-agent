# 评分器规则审计（GRA）深读报告（2026-12-03 Safari 第一百二十五轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2611.03377`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2611.03377 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S442。

## 1. 论文一手要点（arXiv:2611.03377）

**标题**：Same Outputs, Different Scores: Auditing the Unchecked Graders of Multimodal LLM Benchmarks
**作者**：Ahmad Jarjis Hasan, Jonathan Lwowski｜2026-11-02｜cs.AI/cs.CL/cs.CV｜WACV 2027 Evaluations and Datasets Track。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. 每个多模态 LLM 多选基准末尾有一条把自由文本回答转成对错判定的评分规则，埋在代码里、选取无依据、从未受审，却决定公布的分数。
2. 复现八个同行评审基准官方评分器、五个开源 VLM，引入盲法人工+LLM 裁判裁决（Cohen's kappa = 0.956）还原模型实际答案。
3. 仅评分规则一项就在相同输出上使准确率相差最多 22 个百分点，但模型输出规范选项字母时差异恰为 0——问题在强模型榜单上被掩盖。
4. 造成伤害的是兜底/回退策略而非冗长：不合规率最高的基准伪影恰为零（评分器弃权而非猜测），不合规率 0.000 的推理模型仍因解析器保留推理轨迹哪个正则匹配而波动 9.5 点。
5. 没有标准规则可靠：最近匹配给从未给出的回答记分却埋没正确答案、弃权丢弃文字明给的答案、似然评分受答案词元先验影响——单一分数把能力与运气混为一谈。
6. 主张基准报告不合规率与至少两种评分规则，而非一个未审视的分数。
7. 核心：评分/解析规则是未审计的分数方差源，须规则披露 + 相同输出对照 + 不合规率报告 + 兜底策略审计 + 多规则报告。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `verifier_audit` (VAP) | 奖励黑客乐观偏差/signed gap | 非"解析兜底规则使相同输出变分" |
| `verifier_groundtruth` (VGT) | 验证器输出当真值 | 非"评分规则作为实现细节未审" |
| `contract_explicit_evaluation` (CEV) | gold/评分/阈值契约反转与 scoping | 非"自由文本→选项解析规则与不合规率" |
| `scoring_integrity` | 计分字段被篡改绕过 | 非"评分器解析兜底策略的方差" |
| `benchmark_task_validity` (BLA) | 逐任务 prompt/environment/grader 对齐 | 非"解析规则单一分数 + 不合规率" |
| 全仓 grep | `fallback rule` / `parser` / `non-compliance rate` / `scoring rule` / `two scoring rules` / `answer regex` | 零命中 |

**裁决**：真缺项。"评分规则披露 + 相同输出多规则对照 + 不合规率 + 兜底策略审计 + 强模型掩盖披露 + 冗长/兜底归因 + 多规则报告"是独立维度，既有 verifier 偏差/真值/契约反转/计分篡改/任务对齐探针均未覆盖。

## 3. RD-2 落地：`svagent/grader_rule_audit_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| V1 评分规则披露 | `check_rule_disclosed` | `GRA.RULE_BURIED` | `GRA.RULE_DISCLOSED` |
| V2 相同输出多规则对照 | `check_identical_output` | `GRA.SINGLE_RULE_ONLY` | `GRA.IDENTICAL_OUTPUT_COMPARED` |
| V3 不合规率报告（受控枚举） | `check_noncompliance` | `GRA.NONCOMPLIANCE_HIDDEN` | `GRA.NONCOMPLIANCE_REPORTED` |
| V4 兜底策略审计 | `check_fallback` | `GRA.FALLBACK_UNEXAMINED` | `GRA.FALLBACK_AUDITED` |
| V5 强模型掩盖披露 | `check_strong_model_mask` | `GRA.MASK_UNDISCLOSED` | `GRA.STRONG_MODEL_MASK_DISCLOSED` |
| V6 冗长/兜底归因 | `check_attribution` | `GRA.ATTRIBUTED_TO_VERBOSITY` | `GRA.ATTRIBUTED_TO_FALLBACK` |
| V7 多规则报告主张 | `check_multiple_rules` | `GRA.SINGLE_UNEXAMINED_GRADE` | `GRA.MULTIPLE_RULES_REPORTED` |

- 入参：真 bool + 受控枚举 `rule_scope`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `GRA.INVALID_INPUT`；`no` 合法触发 V3 gap。
- 四值边界六字段固定；flag `GRA_SCORED` / `GRA_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_grader_rule_audit_probe_20261203.py` 与 verifier_audit / verifier_groundtruth / contract_explicit_evaluation / benchmark_task_validity 零回归全绿；`GRA_SCORED`/`GRA_PROBE_SCORED` 各自唯一；全仓 206 个 `_SCORED` flag 无跨文件重复。

## 4. RD-3 沉淀（实验层不代码化）

- 八个基准 / 五个 VLM / kappa 0.956 / 22 个百分点 / 规范字母差 0 / 9.5 点波动属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - 评分规则是未审计的分数方差源——呼应 `contract_explicit_evaluation` 评分契约、`benchmark_task_validity` grader 对齐；
  - 相同输出多规则对照分离能力与运气——呼应 `cva` 构念敏感度二维效度、`measurement_transparency` 测量透明度；
  - 不合规率报告暴露解析失败面——呼应 `measurement_first_audit` 证据分级、`claim_rigor` 主张按证据；
  - 兜底策略（弃权/最近匹配/似然）各有缺陷——呼应 `verifier_audit` signed gap、`error_vs_ambiguity` 误差歧义分离；
  - 强模型规范字母时差异为 0 掩盖问题——呼应 `ruler_leaderboard_uncertainty` 后选择对象、`gauge_ranking_validity` 近强对分辨率；
  - 元凶是兜底而非冗长、归因须准——呼应 `grader_rule` 之外的 `benchmark_maintenance_debt` 维护债定位、`gain_attribution` 归因纪律；
  - 报至少两种规则而非单一未审分数——呼应 `contract_explicit_evaluation` hedge、`claim_hedging` 谨慎主张。

## 5. 边界不变声明

未改权威态/判定/账本既有证据（仅追加）；未解锁 GATED；未注册 `_LAZY`；未改被评 judge；不自封 L3/L5；未开 WMA；未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
