# 记忆失败归因 packaging vs answer-formation 深读报告（2026-12-03 Safari 第一百一十二轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2611.25407`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2611.25407 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S429。
- 零缺项沉淀：`arXiv:2611.41580`（OmniMemBench）一手摘要已核实，其"聚合分数混淆检索与生成错误""Clue Coverage/Entry Relevance 评分检索内容而非 entry ID""anti-leakage 过滤 text-only 可答""distractor 扩 context 128K→1M"核心维度，检索/生成混淆部分已由本探针 packaging/answer-formation 分层承载，多模态与 context 规模属范畴外延，零缺项纪律下不另造探针。

## 1. 论文一手要点（arXiv:2611.25407）

**标题**：ChronoDossier: Long-Form Personas as Temporal Memory Representations
**作者**：Noah Sturgill, Jinho D. Choi｜2026-11-19｜cs.CL｜28 页 4 图 32 表｜Under review ICLR 2027。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. 长程 agent 依赖存储记录恢复人的状态（事实随变化），可靠答案取决于事实如何被记录/检索/呈现给读者。
2. 长文档 persona dossier 作为已知 latent state 的记忆表示：不变身份 + 绑定生命阶段的事实/常规/决策规则时间线。
3. 311 合成 dossier（1k-10k 词）由七生成器从带日期时间线写出；intrinsic metrics 按 intended states 评 records，extrinsic metrics 测五个 reader 恢复。
4. 链接的 states/records/evidence packets/answers 支持 construction 与 evidence delivery 测试。
5. contextual-stress 控制中 tag-scoped writer 输入移除检测到的 out-of-scope anchor copying。
6. staged dossier 上写的 frozen questions 迁移到同状态的 one-pass dossier 较不可靠。
7. matched evidence controls 中 whole sections 修复 29/32 GPT-5.1 与 25/30 Sonnet 4.6 被标为 packaging 的失败，对比 answer-formation 失败只修 2/8 与 1/8。
8. 归因用分离的 key-based 与 key-free support measures，保留模型分歧。
9. 长度仍与 persona/question 组成混淆，observed between-bucket widening 依 excerpt 构造。
10. 核心：记忆失败须分 packaging（证据送达但呈现坏）与 answer-formation（证据与呈现好但答错），两者修复手段不同不可混算。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `evidence_acquisition` (EAC) | 证据发现/获取/观察覆盖 | 非"证据送达后的呈现 vs 答案形成"失败分离 |
| `memory_lifecycle` (MLP) | 记忆信用/归因/筛选/衰减 | 非 packaging/formation 两类失败归因 |
| `work_report_fidelity` | 报告忠实于行为 | 非 reader 恢复失败分层 |
| 全仓 grep | `packaging failure` / `answer-formation` / `evidence packet` / `key-based key-free support` / `frozen question transfer` | 探针层零命中 |

**裁决**：真缺项。"packaging/formation 分离 + intrinsic/extrinsic 双评 + evidence packet 链接 + whole-section 修复测试 + key-based/key-free 支持分离 + frozen question 迁移披露 + 长度混淆披露"是独立维度。

## 3. RD-2 落地：`svagent/packaging_formation_attribution_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| V1 packaging/formation 分离 | `check_separation` | `PFA.FAILURES_COLLAPSED` | `PFA.PACKAGING_FORMATION_SEPARATED` |
| V2 intrinsic+extrinsic 双评 | `check_dual_metrics` | `PFA.SINGLE_METRIC` | `PFA.DUAL_METRICS` |
| V3 evidence packet 链接（受控枚举） | `check_evidence_linked` | `PFA.EVIDENCE_UNLINKED` | `PFA.EVIDENCE_LINKED` |
| V4 whole-section 修复测试 | `check_repair` | `PFA.REPAIR_UNTESTED` | `PFA.REPAIR_TESTED` |
| V5 key-based/key-free 支持分离 | `check_support_measures` | `PFA.SUPPORT_MEASURES_POOLED` | `PFA.SUPPORT_MEASURES_SEPARATED` |
| V6 frozen question 迁移披露 | `check_transfer` | `PFA.TRANSFER_UNDISCLOSED` | `PFA.TRANSFER_DISCLOSED` |
| V7 长度混淆披露 | `check_length_confound` | `PFA.LENGTH_CONFOUND_HIDDEN` | `PFA.LENGTH_CONFOUND_DISCLOSED` |

- 入参：真 bool + 受控枚举 `dossier_scope`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `PFA.INVALID_INPUT`；`no` 合法触发 V3 gap。
- 四值边界六字段固定；flag `PFA_SCORED` / `PFA_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_packaging_formation_attribution_probe_20261203.py` 与 decision_critical_memory / evidence_acquisition / memory_lifecycle 零回归全绿；flag 唯一（诊断确认 `"PFA_SCORED"`/`"PFA_PROBE_SCORED"` 各 1 次）；全仓 180 个 `_SCORED` flag 无跨文件重复。

## 4. RD-3 沉淀（实验层不代码化）

- 29/32 / 25/30 / 2/8 / 1/8 / 311 dossier 属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - 记忆失败须分 packaging（证据送达但呈现坏）与 answer-formation（证据与呈现好但答错），修复手段不同——呼应 `evidence_acquisition` 证据已得、`work_report_fidelity` 呈现；
  - intrinsic（记录对意图态）与 extrinsic（reader 恢复）双评，记录好不等于可读到——呼应 `construct_sensitivity_validity` 效度多维、`monitor_calibration` 判决≠解释；
  - evidence packet 链接 state/record/evidence/answer 使 construction 与 delivery 可测——呼应 `gate_evidence` digest 充分、`judge_information_set` 协议化；
  - whole-section 修复测试区分可修复 packaging 与不可修复 formation——呼应 `diagnose_intervene` 干预定位、`gold_by_degradation` 受控扰动；
  - key-based 与 key-free support 分离归因不靠单一线索——呼应 `condition_sensitivity` 多条件、`trustworthy_verdict` 全 cell；
  - frozen question 跨 staged/one-pass 迁移不可靠须披露——呼应 `judge_task_dependence` 任务类型依赖、`prompt_ranking_stability` 条件变异；
  - 长度与 persona/question 组成混淆须披露，bucket 差异不过度解读——呼应 `distribution_estimand` 估计量分离、`claim_rigor`。

## 5. 边界不变声明

未改权威态/判定/账本既有证据（仅追加）；未解锁 GATED；未注册 `_LAZY`；未改被评 judge；不自封 L3/L5；未开 WMA；未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
