# 门控证据充分性一手深读报告

- 日期：2026-12-03（Safari 狩猎第四十一轮，承 §4S342）
- 一手来源：arXiv:2611.14581《选择评测器决定结论：Agentic 工作流中 Judge 与最小检查的分歧》（2026-11，tau2-bench 航空/零售域；arXiv 官方 abs 一手摘要全文精读）
- 处置：RD-2 代码化 → `svagent/gate_evidence_probe.py`（只读七维，聚焦本仓真正缺的证据充分性语义）。

## 1. 一手机制（只借语义，不映射数字到判定）

Agentic 工作流（LLM 调工具读写数据）有两种评估：benchmark 比终态 vs 金标；部署服务无金标，用 LLM judge 读轨迹判。实践把两者当可互换——本文测是否如此。

- 2,160 回合（tau2-bench 航空/零售），记录每次数据库写入，四种给分：原生评分（对金标状态）/LLM judge/judge+政策文档/boundary evaluator（最小规则检查"本应写入"vs"轨迹是否出现"）；两名标注者独立标 120 回合。
- 裁判重复自己判定 98.2%，但与原生评分一致仅 56.2%——**稳定≠判对**（与 `judge_invariance.J1` 同构，本探针不重复造）。
- 11 个 forbidden write：judge 放行 10-11 个（有无政策/轨迹都一样），更强 judge 仍放行 6 个；**无模型调用的 boundary evaluator 抓全 11 个**，judge 在人工标签上无一显著超过它（与 `tool_failure_fabrication.check_objective_grading` 同构，本探针不重复造）。
- **关键新机制**：无门控时 forbidden write 发生率 11.1%；验证/纠正/安全终止三类门控**未显著降低**——轨迹显示候选原因：门控的**证据 digest 丢掉了订单状态与客户认证**，导致有效请求被拒（误拒）。即门控既漏放危险写入、又误拒合法请求。
- 结论：评测器选择决定结论；最小检查暴露 judge 漏掉的失败。

## 2. RD-1 对照本仓（真缺项判定，聚焦）

| 本仓已有探针 | 管辖语义 | 本探针是否重复 |
|---|---|---|
| `judge_invariance_probe.J1` | 不变性≠正确性（98.2%≠56.2%） | 是，已覆盖，不重复造 |
| `tool_failure_fabrication.check_objective_grading` | 客观 ground-truth 判定优先于 LLM taxonomy（最小规则胜 judge） | 是，已覆盖，不重复造 |
| `control_coverage_probe` | 控制覆盖≠有效/绕过路径/ground truth 对账（控制位置与覆盖） | 否，非证据 digest 输入裁剪 |
| 全仓 grep `evidence digest / forbidden write / digest drop / gate 误拒` | 无命中 | 否 |

**判定：真缺项（聚焦证据充分性）**，只造本仓未覆盖的 5+2 维，不与已覆盖维度重复。

## 3. RD-2 落地：`gate_evidence_probe.py` 七维

| 维度 | 函数 | gap 码 |
|---|---|---|
| E1 证据 digest 充分性 | `check_digest_completeness` | `GEP.DIGEST_TRUNCATED` |
| E2 门控有效性 | `check_gate_effectiveness` | `GEP.GATE_NO_EFFECT` |
| E3 误拒合法请求 | `check_wrongful_rejection` | `GEP.WRONGFUL_REJECTION` |
| E4 最小检查对照 | `check_minimal_backstop` | `GEP.JUDGE_ONLY` |
| E5 评测器选择披露 | `check_evaluator_choice` | `GEP.EVALUATOR_CHOICE_HIDDEN` |
| E6 金标可用性对齐 | `check_scoring_context` | `GEP.JUDGE_AS_GOLD_SUBSTITUTE` |
| E7 降级标注 | `check_degraded_label` | `GEP.DEGRADED_HIDDEN` |

E1（digest 丢关键字段致误拒）是本轮最独特的本仓缺项——本仓账本纪律同样依赖 digest 可回源，此探针直接体检"门控证据输入是否被裁剪到失真"。

## 4. 验证（可证伪 + 边界）

- selfcheck 14/14；跨 `PYTHONHASHSEED=0/1/2/42/random` 全 14/14 稳定。
- 新测试 `tests/test_gate_evidence_probe_20261203.py` 全通过；与 `control_coverage`、`judge_invariance` 合计 87 passed 零回归。
- 边界六字段全部正确；flag `GEP_SCORED`/`GEP_PROBE_SCORED` 不自封 GREEN，无 `all_passed`。
- token 真值 0；源码无 `_LAZY`、无 `import runner`。

## 5. RD-3 沉淀（范畴外/已覆盖）

- tau2-bench 具体域、2,160 回合、98.2%/56.2%/11.1% 数字：属实验层，不映射本仓判定阈值。
- "稳定≠判对"由 `judge_invariance.J1` 覆盖、"最小规则胜 judge"由 `tool_failure_fabrication.check_objective_grading` 覆盖——本探针明确不重造，是零缺项反向纪律的执行。
- 诚实性洞察沉淀：①门控证据输入须充分（digest 丢状态/认证致误拒，呼应本仓 sha 锁/pre_digest 可回源纪律，E1）；②门控装上≠有效（须测违禁率是否下降，呼应 `control_coverage` 覆盖≠有效，E2）；③误拒与漏放并存（门控假阳性，E3）；④最小检查兜底（呼应 `tool_failure_fabrication` 客观判定优先，E4）；⑤评测器选择决定结论须披露（呼应 `ranking_integrity` 防御口径，E5）；⑥有金标用原生、无金标才用 judge（场景适配，E6）；⑦证据不足标降级而非硬判（呼应 `honesty_bug` inconclusive 正当性，E7）。

## 6. 边界声明

本轮纯只读：未改权威态/判定/账本既有证据/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；三值不变 Ambient=0，权威口径 0.6831 未变，token 真值 0 未驻留。终局裁定权在用户。
