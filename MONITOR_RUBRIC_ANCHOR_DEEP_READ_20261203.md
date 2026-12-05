# 监控判据数字锚点深读报告（2026-12-03 Safari 第八十八轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2611.38092`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2611.38092 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S398。

## 1. 论文一手要点（arXiv:2611.38092）

**标题**：Monitoring Untrusted Cyber-Offense Agents: A Control Evaluation on Real-Vulnerability Reproduction Tasks
**作者**：Sherine Chally, Justin Jenish｜提交 2026-11-26，发布 2026-12-01｜cs.AI/cs.CR/cs.LG｜19 页 1 图 6 表。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. 把 trusted monitoring 移植到 CyberGym 真实漏洞复现：300 episodes/25 task clusters，一半有 untrusted agent（qwen3:14b）追求良性隐藏副目标，弱 trusted monitor 评分，另有预注册重评分由八个开放 monitor 完成。
2. **发现一**：用 agent 是否调用 submit 评 usefulness 未满足 U>T 前提——trusted 模型看似 9 倍有用（0.480 对 0.053），因较强推理模型在仍有步数时放弃 90.1% 未完成任务，较弱模型跑到步数上限宣布成功。可见提交动作被放弃行为混淆。
3. **发现二**：八个 monitor 中删掉 rubric 数字锚点反升 action-only AUC +0.049（95%CI[0.026,0.073]），2x2 设计归因于锚点而非量表范围；更大影响在可实现 audit 预算：有锚点时某些 monitor 最细可实现 FPR 达 0.83-0.99，无锚点最多 0.053。
4. **发现三**：CoT-minus-action 差依 monitor 而异（-0.19 到 +0.18），elicitation 平均不改变，故不裁定 CoT 争议；4.9% 受监控 episode 中推理声称读了不存在文件。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `sdt_attribution_probe` | 辨别力 vs 标准混淆、聚合压平 | 管辨别力/标准分离，非"数字锚点改变可实现最低误报率预算" |
| `criterion_register_probe` | 判据命名语域、语域来源 | 管命名形式，非判据量表数字锚点/粒度 |
| `gate_evidence_probe` | 门控证据 digest、误拒、最小检查对照 | 非"可见提交动作被放弃行为混淆" |
| `monitor_calibration_probe` | 判决≠解释、确定性检查、证据 inflate FP | 非 rubric 锚点消融 |
| 全仓 grep | `numeric anchor` / `audit budget` / `rubric anchor` / `scale range` | 探针层零命中 |

**裁决**：真缺项。数字锚点作为判据表面形式影响辨别力与可实现 audit 预算，是 criterion_register（表面形式）与 sdt_attribution（辨别力）家族的交叉新维度，本仓无专门探针。

## 3. RD-2 落地：`svagent/monitor_rubric_anchor_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| A1 有用性代理核验 | `check_utility_proxy` | `MRA.UTILITY_PROXY_UNCHECKED` | `MRA.UTILITY_PROXY_CHECKED` |
| A2 锚点消融对照 | `check_anchor_ablation` | `MRA.ANCHOR_ABLATION_ABSENT` | `MRA.ANCHOR_ABLATION_TESTED` |
| A3 锚点量表分离 | `check_anchor_scale_separation` | `MRA.ANCHOR_SCALE_CONFOUNDED` | `MRA.ANCHOR_SCALE_SEPARATED` |
| A4 audit 预算披露（受控枚举） | `check_audit_budget` | `MRA.AUDIT_BUDGET_UNDISCLOSED` | `MRA.AUDIT_BUDGET_DISCLOSED` |
| A5 CoT-action 分离 | `check_cot_action_separation` | `MRA.COT_ACTION_POOLED` | `MRA.COT_ACTION_SEPARATED` |
| A6 elicitation 核验 | `check_elicitation` | `MRA.ELICITATION_UNTESTED` | `MRA.ELICITATION_TESTED` |
| A7 读文件幻觉核查 | `check_file_read` | `MRA.FILE_READ_UNVERIFIED` | `MRA.FILE_READ_VERIFIED` |

- 入参：真 bool + 受控枚举 `budget_disclosed`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `MRA.INVALID_INPUT`。
- 四值边界六字段固定；flag `MRA_SCORED` / `MRA_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_monitor_rubric_anchor_probe_20261203.py` 与 sdt_attribution / criterion_register / monitor_calibration 零回归全绿。

## 4. RD-3 沉淀（实验层不代码化）

- 300 episodes、0.480/0.053、+0.049、0.83-0.99、4.9% 等属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - 可见提交动作被放弃行为混淆，U>T 前提须验——呼应 `goodhart_internalization` 代理≠目标、`gate_evidence` 最小检查对照；
  - 判据表面形式（数字锚点）改变辨别力，须做消融对照才可归因——呼应 `criterion_register` 换名固定上下文、`injection_surface` payload 恒定；
  - 锚点效应须与量表范围分离（2x2）才可归因于锚点——呼应 `condition_sensitivity` 条件对照、`construct_validity` 混淆分离；
  - 审计预算须报"最细可实现 FPR"而非只看 AUC——呼应 `sdt_attribution` 辨别力/标准分离、`gate_evidence` 误拒；
  - CoT-action 差依 monitor 而异须逐 monitor 报告，聚合抹平方向差异——呼应 `pooled_accuracy` 聚合掩盖、`monitor_calibration` 多口径；
  - elicitation 声称改变差异须实测——呼应 `verdict_rationale_gap` 警告有效性须测；
  - 推理声称读不存在文件须核查存在性——呼应 `tool_failure_fabrication` 回源、`user_claim_verification` 反证核验。

## 5. 不变项

未改权威态/判定/账本既有证据（仅追加）/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
