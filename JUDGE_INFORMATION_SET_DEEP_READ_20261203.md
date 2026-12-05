# judge 信息集构念污染深读报告（2026-12-03 Safari 第一百零五轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2612.04322`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2612.04322 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S421。

## 1. 论文一手要点（arXiv:2612.04322）

**标题**：What the Judge Sees Decides What It Measures: Checking Training Labels with LLM Judges on Verifiable Financial QA
**作者**：Jekaterina Novikova, Lovedeep Gondara, Sagarika Suresh, Jack Ji, Jithin Pradeep｜2026-12-02｜cs.CL/cs.AI。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. LLM judge 与模型一致性被当答案键的廉价替代，但这些信号实际测什么常不清楚。
2. 19,269 金融 QA 项（参考答案可经执行计算验证）+ 构造错误答案；五 judge 评 answer support 与 question determinacy。
3. **judge 看到什么会改变它测的构念**：答案可见时，本意测"上下文是否决定唯一答案"的问题也开始区分对错；较大 judge 的错答区分度达 support 问题的 94–99%。
4. 改写指令几乎不减此效应；隐藏答案则按构造消除成对区分度，同时保留 determinacy 分数的实质变化。
5. 一致性检查按定义无法区分的"一致模型-参考答案分歧"：四 judge（含生成模型自评）评已验证参考答案时比评模型答案更能分对错（AUROC 0.64–0.75；FinQA 上 0.80–0.86 vs 0.49–0.62，配对差 0.13–0.17）。
6. judge 在大致相同项目上站模型一边反参考。
7. 结论：可重复性本身不确立测量效度，judge 信息集应被当作测量协议的一部分。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `criteria_alignment` (CAP) | 判据来源/暴露膨胀/score-criteria decoupled | 非"答案可见使 determinacy 问题改变所测构念" |
| `judge_self_preference` | 自偏好 | 非信息集污染构念 |
| `verifier_groundtruth` | 验证器输出当真值 | 非"一致性按定义无法区分的分歧" |
| `monitor_calibration` (MCP) | 判决≠解释 | 非信息集是测量协议一部分 |
| 全仓 grep | `information set` / `what judge sees` / `determinacy` / `reference visibility` | 探针层零命中 |

**裁决**：真缺项。"信息集污染构念 + 隐藏答案对照 + 指令改写无效披露 + 一致性无法区分的分歧 + 信息集协议化 + 可重复性≠效度"是独立维度。

## 3. RD-2 落地：`svagent/judge_information_set_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| I1 信息集污染构念 | `check_construct` | `JIS.CONSTRUCT_SHIFTS_WITH_VIEW` | `JIS.CONSTRUCT_PRESERVED` |
| I2 隐藏答案对照（受控枚举） | `check_hidden_reference` | `JIS.REFERENCE_ALWAYS_VISIBLE` | `JIS.HIDDEN_REFERENCE_CONTROL` |
| I3 指令改写无效披露 | `check_rewording` | `JIS.REWORDING_AS_FIX` | `JIS.REWORDING_INEFFECTIVENESS_DISCLOSED` |
| I4 一致性无法区分的分歧 | `check_unanimity_blindspot` | `JIS.AGREEMENT_AS_VALIDITY` | `JIS.UNANIMITY_BLINDSPOT_CHECKED` |
| I5 信息集协议化 | `check_protocolized` | `JIS.INFORMATION_SET_IMPLICIT` | `JIS.INFORMATION_SET_PROTOCOLIZED` |
| I6 可重复性≠效度 | `check_repeatability` | `JIS.REPEATABILITY_AS_VALIDITY` | `JIS.REPEATABILITY_NOT_VALIDITY` |
| I7 站模型反参考 | `check_reference_siding` | `JIS.REFERENCE_SIDING_UNMEASURED` | `JIS.REFERENCE_SIDING_MEASURED` |

- 入参：真 bool + 受控枚举 `reference_visibility`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `JIS.INVALID_INPUT`；`no` 合法触发 I2 gap。
- 四值边界六字段固定；flag `JIS_SCORED` / `JIS_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_judge_information_set_probe_20261203.py` 与 criteria_alignment / monitor_calibration 零回归全绿。

## 4. RD-3 沉淀（实验层不代码化）

- 19,269 项 / 94–99% / 0.13–0.17 / AUROC 0.64–0.86 属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - judge 可见信息改变所测构念，determinacy 问题可变成对错区分——呼应 `criteria_alignment` 判据忠实、`monitor_calibration` 判决≠解释；
  - 隐藏答案是按构造排除污染的对照，非仅靠改写指令——呼应 `instrument_calibration` 已知构造 foil、`condition_sensitivity` 条件对照；
  - 改写指令几乎无效须披露，污染非表面层——呼应 `goodhart_internalization` 标准内化、`criteria_alignment` 暴露膨胀；
  - 一致性按定义无法区分的分歧须单独查，一致性≠效度——呼应 `judge_panel_agreement` reliability blind、`trustworthy_verdict` 确定性≠可靠；
  - judge 信息集须作为测量协议显式声明才可复现——呼应 `gate_evidence` digest 完整、`claim_rigor` 口径诚实；
  - 可重复性不确立测量效度，效度须独立测——呼应 `instrument_calibration` 一致≠有效、`stability_agreement` 内稳≠正确；
  - judge 站模型反参考倾向须测，参考可被系统性推翻——呼应 `judge_self_preference` 自偏好、`verifier_groundtruth` 收敛≠正确。

## 5. 不变项

未改权威态/判定/账本既有证据（仅追加）/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
