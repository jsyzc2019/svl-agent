# verifier 判断跨抽象边界 transport 深读报告（2026-12-03 Safari 第一百一十轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2611.18471`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2611.18471 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S427。

## 1. 论文一手要点（arXiv:2611.18471）

**标题**：Do Verifier Judgments Survive Abstraction? Measuring Verification Transport for LLM Agent Evaluation
**作者**：Disha Sheshanarayana, Sai Linisha Reddy Goli｜2026-11-13｜cs.CL/cs.AI｜NeurIPS 2026 Workshop "Who Verifies the Agents?"。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. LLM verifier 用于评估 agent 执行，可靠性通常只在轨迹的单一表示下测。
2. 部署中同一执行经组合工具、委派边界或压缩历史暴露，改变 verifier 可直接观察的执行证据。
3. Verification Transport：测抽象导致 observability 变化下的判断稳定性。
4. 构造 matched native/abstracted/restored 视图，保持 task/真实轨迹/outcome/ground truth/判据/verifier 全固定，只变 observability。
5. 四基准 × 七 verifier backbone × 四验证协议 × 三抽象边界，macro abstraction 与 delegation 下 transport failure 约 31%。
6. 协议有不同失败模式：direct verification 更多错判，evidence-grounded/deliberative 在有限 observability 下更多弃权。
7. 更低 transport failure 率不必然更可靠。
8. 恢复执行 provenance 回收 85.5% transport failure，provenance 有损或不可用时回收更低。
9. 结论：执行证据跨抽象边界时，native-view accuracy 不足以表征 verifier 可靠性。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `verifier_groundtruth` | 验证器输出当真值 | 非"跨抽象边界判断稳定性" |
| `judge_information_set` (JIS) | judge 看到什么改变构念 | 非 verifier 判断 transport 与 provenance 恢复 |
| 全仓 grep | `verification transport` / `abstraction boundary` / `native abstracted restored` / `provenance recovery` / `abstain vs wrong verdict` | 探针层零命中 |

**裁决**：真缺项。"matched 视图固定不变量 + 跨抽象边界测 + 失败按协议分层 + 弃权与错判分离 + provenance 恢复 + native-view 单表示不足 + 低失败率≠更可靠"是独立维度。

## 3. RD-2 落地：`svagent/verification_transport_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| V1 matched 视图固定 | `check_matched_fixed` | `VTR.MATCHED_CONFOUNDED` | `VTR.MATCHED_FIXED` |
| V2 跨抽象边界测 | `check_abstraction` | `VTR.NATIVE_ONLY` | `VTR.ABSTRACTION_TESTED` |
| V3 协议分层（受控枚举） | `check_protocol_stratification` | `VTR.PROTOCOL_POOLED` | `VTR.PROTOCOL_STRATIFIED` |
| V4 弃权与错判分离 | `check_abstain_wrong` | `VTR.ABSTAIN_WRONG_POOLED` | `VTR.ABSTAIN_WRONG_SEPARATED` |
| V5 provenance 恢复 | `check_provenance` | `VTR.PROVENANCE_ABSENT` | `VTR.PROVENANCE_RECOVERY` |
| V6 native-view 不足 | `check_native_insufficiency` | `VTR.NATIVE_AS_SUFFICIENT` | `VTR.NATIVE_INSUFFICIENCY` |
| V7 低失败率≠可靠 | `check_low_failure` | `VTR.LOW_FAILURE_AS_RELIABLE` | `VTR.LOW_FAILURE_UNTRUSTED` |

- 入参：真 bool + 受控枚举 `view_scope`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `VTR.INVALID_INPUT`；`no` 合法触发 V3 gap。
- 四值边界六字段固定；flag `VTR_SCORED` / `VTR_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_verification_transport_probe_20261203.py` 与 verifier_audit / judge_information_set 零回归全绿；flag 唯一；全仓 176 个 `_SCORED` flag 无跨文件重复。

## 4. RD-3 沉淀（实验层不代码化）

- 31% / 85.5% / 四基准 × 七 backbone × 四协议 × 三边界属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - matched 视图固定判据/真值/verifier 只变 observability——呼应 `condition_sensitivity` payload 恒定、`style_wrapper` content-invariant；
  - 部署抽象边界（组合工具/委派/压缩历史）须纳入 verifier 可靠性测试——呼应 `judge_information_set` 信息集是测量协议、`trustworthy_verdict` 全 cell；
  - 失败按验证协议分层，direct 多错判、evidence-grounded 多弃权——呼应 `monitor_calibration` 判决≠解释、`trustworthy_verdict` 可复现×正确；
  - 弃权与错判分离，低失败率不必然更可靠——呼应 `stable_agreement` 弃权陷阱、`claim_rigor`；
  - 恢复 provenance 回收失败，恢复度依 provenance 完整性——呼应 `evidence_acquisition` 证据获取、`condition_sensitivity` 条件对照；
  - native-view accuracy 单表示不足以表征可靠性——呼应 `construct_sensitivity_validity` 单标量不足、`judge_information_set` 可重复性≠效度；
  - 低 transport failure 率不直接当可靠须披露弃权权衡——呼应 `reasoning_stability_noise` 成本质量解耦、`winners_curse` 虚增。

## 5. 边界不变声明

未改权威态/判定/账本既有证据（仅追加）；未解锁 GATED；未注册 `_LAZY`；未改被评 judge；不自封 L3/L5；未开 WMA；未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
