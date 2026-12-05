# 测量优先污染审计深读报告（2026-12-03 Safari 第一百轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2610.05830`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2610.05830 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S415。

## 1. 论文一手要点（arXiv:2610.05830）

**标题**：Measurement-First Auditing of Agentic Leaderboards: Contamination Susceptibility, Matched-Control Re-evaluation, and Scorer Validation
**作者**：Dishu Yang, Qi Su, Hongbo Qin, Hansong Zhang｜2026-10-05｜cs.AI｜NeurIPS 2026 Workshop LCFM。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. agent 榜单在公开基准上评估，任务陈述与含解工件可能仍可访问。
2. 测量优先审计框架按"支持它所需的证据"区分污染主张，分离三通道：
   - 训练时暴露（training-time exposure）；
   - 评估时检索（evaluation-time retrieval）；
   - pipeline/scaffold 泄漏。
3. 每通道按 open/partial/closed/unknown 编码，用 **fail-closed** 规则。
4. 九 HAL 配置的 27 通道评估无一编码为 closed，四配置确认有事件。
5. 行为层：outcome-blind 同仓库 matched-control + 对称 prompt 泄漏筛查 + 配对与仓库感知不确定性 + scorer 验证。
6. GPT-4.1 显示 +10.0 点 pair-weighted Top-3 benchmark-associated gap，但两个 95% 区间都含零——**gap inconclusive**。
7. 复现 scorer 未过验证门：对共识人工标签无法建立足够敏感度，DeepSeek-V4-Flash 两次在正确-gold 比较上 firing 都是假阳性。
8. 结论：无 provenance 证据/适当对照/对称泄漏筛查/已验证 scorer，更强污染主张不成立；结果**不确立**训练数据成员、污染流行率或分数膨胀。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `gate_evidence` (GEP) | 门控 digest/误拒/评测器选择/门控降违规 | 非"污染主张按三通道证据分级"与 scorer 自身验证门 |
| `benchmark_claim` (BCP) | 主张匹配任务/截止/盲重标/新颖性 | 非三通道 fail-closed 编码 |
| `distribution_estimand` (DEP) | 估计量分离与外推 | 非"gap 含零则 inconclusive"证据门槛 |
| 全仓 grep | `contamination channel` / `fail-closed` / `symmetric leakage screening` / `scorer validation gate` / `inconclusive gap` | 探针层零命中 |

**裁决**：真缺项。"三通道证据分级 + fail-closed 编码 + 对称筛查 + scorer 自身验证门 + gap 含零 inconclusive + 主张限定证据范围"是独立维度。

## 3. RD-2 落地：`svagent/measurement_first_audit_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| M1 三通道分级 | `check_channels` | `MFA.CHANNELS_CONFLATED` | `MFA.CHANNELS_SEPARATED` |
| M2 fail-closed 编码（受控枚举） | `check_fail_closed` | `MFA.FAIL_OPEN_CODED` | `MFA.FAIL_CLOSED_CODED` |
| M3 对称泄漏筛查 | `check_symmetric_screening` | `MFA.ASYMMETRIC_SCREENING` | `MFA.SYMMETRIC_SCREENING` |
| M4 同仓库配对对照 | `check_matched_control` | `MFA.UNMATCHED_CONTROL` | `MFA.MATCHED_CONTROL` |
| M5 scorer 验证门 | `check_scorer_validation` | `MFA.SCORER_UNVALIDATED` | `MFA.SCORER_VALIDATED` |
| M6 区间含零 inconclusive | `check_interval` | `MFA.GAP_INCONCLUSIVE` | `MFA.INTERVAL_EXCLUDES_ZERO` |
| M7 主张限定证据 | `check_claim_scope` | `MFA.CLAIM_EXCEEDS_EVIDENCE` | `MFA.CLAIM_SCOPED_TO_EVIDENCE` |

- 入参：真 bool + 受控枚举 `channel_scope`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `MFA.INVALID_INPUT`；`no` 合法触发 M2 gap。
- 四值边界六字段固定；flag `MFA_SCORED` / `MFA_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_measurement_first_audit_probe_20261203.py` 与 gate_evidence / benchmark_claim 零回归全绿。

## 4. RD-3 沉淀（实验层不代码化）

- 27 通道 / 四配置 / +10.0 点 / 95% 含零 / scorer 假阳性属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - 污染主张按所需证据分级，三通道（训练暴露/评估检索/pipeline 泄漏）不可混——呼应 `injection_surface` 面分离、`gate_evidence` 评测器选择；
  - 未知通道按 fail-closed 编码，不把"未证"当"已排除"——呼应 `claim_rigor` 口径诚实、`gate_evidence` digest 充分性；
  - 泄漏筛查须对称，单侧筛查使差异来自筛查本身——呼应 `injection_surface` payload 恒定、`condition_sensitivity`；
  - gap 须 outcome-blind 同仓库配对对照，仓库构成是混杂源——呼应 `gain_attribution` 对照、`distribution_estimand`；
  - scorer 须自身过验证门（对人工标签敏感度），否则复现结论无效——呼应 `instrument_calibration` 已知构造校准、`verifier_groundtruth`；
  - 区间含零须判 inconclusive，不把观测 gap 当确立结论——呼应 `winners_curse` 选择乐观、`claim_rigor`；
  - 主张须限定于可得证据，不外推成员/流行率/膨胀——呼应 `benchmark_claim` 主张匹配任务、`criteria_alignment` 判据来源。

## 5. 不变项

未改权威态/判定/账本既有证据（仅追加）/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
