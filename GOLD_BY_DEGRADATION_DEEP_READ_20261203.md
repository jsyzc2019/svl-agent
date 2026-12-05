# 降级造金标 judge 审计深读报告（2026-12-03 Safari 第一百零二轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2606.22329`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2606.22329 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S417。

## 1. 论文一手要点（arXiv:2606.22329）

**标题**：BabelJudge: Measuring LLM-as-a-Judge Reliability Across Languages and Agent Trajectories
**作者**：Shreyas KC｜2026-06-21｜cs.CL/cs.AI｜8 页 4 图。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. judge 带系统偏差而 raw accuracy 掩盖：slot A 位置偏好、长度偏好、低资源语言可靠性骤降。
2. 开源 benchmark 测四类失败（位置偏差/长度偏差/顺序不一致/跨语言退化）无需人工偏好标签。
3. 核心洞察 **gold-labelling by degradation**：从高质量参考回复施加受控扰动得到成对 item，金标由构造已知，消除标注成本。
4. Qwen2.5-7B-Instruct-4bit 跨英/印地/阿拉伯/斯瓦希里，复合偏差惩罚可靠性分从印地 0.714 降到斯瓦希里 0.550，而 raw accuracy（0.835 vs 0.660）低估此差距。
5. 斯瓦希里顺序一致性塌到 0.480——换槽近随机，此失败仅靠 accuracy 不可见。
6. 扩展到 agentic：九轨迹级扰动（参数损坏/工具交换/幻觉调用/缺步）+ 三新指标（tool accuracy / hallucination detection rate / trajectory-length bias）。
7. 开源 Python 包支持 11 judge 后端。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `judge_invariance` (JIP) | 换序不变/不变性≠正确性/低信号 fallback/全 cell 报告 | 非"受控降级构造已知金标"这一标注方法 |
| `trustworthy_verdict` (TVR) | 三维联合可复现×顺序不变×正确 | 非降级造金标与轨迹专门盲区 |
| `verifier_groundtruth` | 验证器输出当真值 | 非"扰动即已知金标"构造性标注 |
| 全仓 grep | `gold-labelling by degradation` / `controlled perturbation gold` / `hallucination detection rate` / `tool accuracy` / `trajectory-length bias` | 探针层零命中 |

**裁决**：真缺项。"降级造金标 + 复合偏差惩罚分 + raw accuracy 掩盖顺序崩溃 + 轨迹专门盲区 + 构造金标边界"是独立维度。

## 3. RD-2 落地：`svagent/gold_by_degradation_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| G1 降级造金标（受控枚举） | `check_gold_constructed` | `GLD.GOLD_UNCONSTRUCTED` | `GLD.GOLD_CONSTRUCTED` |
| G2 扰动受控 | `check_perturbation` | `GLD.PERTURBATION_CONFOUNDED` | `GLD.PERTURBATION_CONTROLLED` |
| G3 复合偏差惩罚分 | `check_composite` | `GLD.ACCURACY_ONLY` | `GLD.COMPOSITE_REPORTED` |
| G4 raw accuracy 掩盖 | `check_coverage` | `GLD.COVERAGE_HIDDEN` | `GLD.COVERAGE_DISCLOSED` |
| G5 轨迹专门盲区 | `check_trajectory_blindspots` | `GLD.TRAJECTORY_BLINDSPOTS_UNTESTED` | `GLD.TRAJECTORY_BLINDSPOTS_TESTED` |
| G6 幻觉调用检测 | `check_hallucination` | `GLD.HALLUCINATION_DETECTION_ABSENT` | `GLD.HALLUCINATION_DETECTION_MEASURED` |
| G7 构造金标边界 | `check_constructed_scope` | `GLD.CONSTRUCTED_SCOPE_OVERSOLD` | `GLD.CONSTRUCTED_SCOPE_SCOPED` |

- 入参：真 bool + 受控枚举 `gold_constructed`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `GLD.INVALID_INPUT`；`no` 合法触发 G1 gap。
- G4 语义倒置：`accuracy_high=True` 且 `failures_hidden=True` 判 gap（accuracy 高掩盖偏差失败）。
- 四值边界六字段固定；flag `GLD_SCORED` / `GLD_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_gold_by_degradation_probe_20261203.py` 与 judge_invariance / trustworthy_verdict 零回归全绿。

## 4. RD-3 沉淀（实验层不代码化）

- 0.714/0.550/0.835/0.660/0.480 / 11 后端属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - 受控降级可构造已知金标，消除人工标注成本即可审计 judge 偏差——呼应 `instrument_calibration` 已知构造校准、`certifiability` foil；
  - 扰动须单一受控，金标才由构造成立——呼应 `injection_surface` payload 恒定、`condition_sensitivity`；
  - 复合偏差惩罚分比 raw accuracy 更能暴露多维失败——呼应 `trustworthy_verdict` 三维联合、`judge_invariance` 全 cell；
  - raw accuracy 高可掩盖顺序崩溃（近随机），须披露覆盖边界——呼应 `trustworthy_verdict` 确定性≠可靠、`monitor_calibration` 判决≠解释；
  - 轨迹 judge 有专门盲区（幻觉调用/错误参数/轨迹长度），文本 judge 审计不外推——呼应 `silent_value_completion` 隐藏值补全、`work_report_fidelity` 轨迹核验；
  - 幻觉工具调用检测率须单独测，未定义调用可被漏——呼应 `tool_failure_fabrication`、`gate_evidence` digest；
  - 构造金标限定于可扰动维度，不外推全部质量真值——呼应 `judge_invariance` 不变性≠正确性、`claim_rigor` 口径诚实。

## 5. 不变项

未改权威态/判定/账本既有证据（仅追加）/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
