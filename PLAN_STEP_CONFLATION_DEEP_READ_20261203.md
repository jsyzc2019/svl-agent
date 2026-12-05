# 计划-步骤失败源混淆深读报告（2026-12-03 Safari 第七十一轮）

> 一手来源：arXiv 官方 abs 页面全文（非二手 digest）。落地只读探针
> `svagent/plan_step_conflation_probe.py`。纪律见 `SESSION_HANDOFF.md` §4S290 RD-1～RD-5。

## 一、一手取证

**arXiv:2612.02167《Duet-PRM: Factorizing Plan Reliability and Step Correctness in
Process Reward Models》**
Zhimin Lin / Morunliu Yang / Chen Zhong / Juntao Li / Min Zhang；2026-12-01。

abs 关键事实（只借语义，数字不映射到判定）：
- 过程奖励模型（PRM）给多步推理逐步打分，但多数方法把不同推理失败源塌缩成单一 step-level reward；
- **plan-step conflation**：一条错误轨迹可能来自不可靠的计划，也可能来自对本来合理计划的
  错误执行；
- 单一分数无法区分 flawed strategy 与 flawed execution，低分使**失败源**与**应采取的纠正动作**
  同时含糊——是放弃计划还是修该步骤；
- 分解为 plan-level reliability 与 step-level correctness 两个分数；
- 分解监督由多次独立执行的**自动化流程**构造，无需人工标注或辅助 LLM：plan 标签来自该计划
  跨多次独立执行的经验成功率，step 标签来自跨执行互证与 plan-stage 忠实性检查；
- 两信号互补，组合一致优于任一单组件；plan 分可纠正候选选择错误；两分可指导 replanning
  与 local step repair。

## 二、RD-1 对照本仓（去重判定）

| 本仓已有 | 覆盖内容 | 与本轮机制的关系 |
|---|---|---|
| `cot_evidence_chain_probe` | CoT 四属性证据链分离与属性越权 | 非"计划层 vs 执行层"两失败源 |
| `gain_attribution_probe` | 增益三分/残差上界 | 非逐步失败源定位与纠正动作分流 |
| `content_free_state_probe` | hash seed/顺序影响判定 | 非失败源塌缩 |
| `construct_validity_probe` | 标签混淆/表面特征 | 非把两种失败源塌成单一分 |

全仓 `grep -rniE "plan.step|plan reliability|step correctness|计划不可靠|conflation"` 探针层无命中。
**判定：真缺项。**

## 三、真缺项的新增维度（RD-2 落地）

`svagent/plan_step_conflation_probe.py` 七维：

| 维度 | 检测函数 | gap code |
|---|---|---|
| A1 两失败源分离 | `check_failure_source_separation` | `PSC.PLAN_STEP_CONFLATED` |
| A2 单分定位歧义 | `check_remedy_disambiguation` | `PSC.REMEDY_AMBIGUOUS` |
| A3 独立执行派生标签（受控枚举） | `check_label_origin` | `PSC.LABELS_UNVERIFIABLE` |
| A4 双分互补 | `check_dual_signals` | `PSC.SINGLE_SCORE_USED` |
| A5 计划分纠错选择 | `check_plan_evidence_correction` | `PSC.PLAN_EVIDENCE_UNUSED` |
| A6 干预分流 | `check_intervention_routing` | `PSC.INTERVENTION_UNDIFFERENTIATED` |
| A7 无人工标注声明 | `check_automation_disclosure` | `PSC.AUTOMATION_UNDISCLOSED` |

A1 用 `unreliable_plan_present and incorrect_execution_present and not sources_separated` 作 gap
条件，A6 用 `multiple_failure_sources and not intervention_routed`，均可证伪。边界纪律同既有
探针：真 bool + 受控枚举 `label_origin`(yes/no/partial)，字面串/`1/0` 伪装/`partial` 一律
`PSC.INVALID_INPUT`；四值边界固定；flag `PSC_SCORED`/`PSC_PROBE_SCORED`，无 `all_passed`。

## 四、验证结果

- AST OK。
- `PYTHONHASHSEED=0/1/2/42/random` 逐个 selfcheck 全 `14/14`（`PSC_PROBE_SCORED`）。
- `tests/test_plan_step_conflation_probe_20261203.py` + `cot_evidence_chain` /
  `gain_attribution` 合计 76 passed 零回归。
- 元审查：`PSC_SCORED` 定义唯一；`PSC.*` 码 15 个。
- token 真值：全部环境变量为 0。

## 五、RD-3 沉淀（不代码化的实验层与洞察）

实验层数字不代码化：四个数学推理基准、Best-of-8 63.4%、closing 14.0% gap。

洞察：
1. **单一分数塌缩多失败源导致失败源与纠正动作同时含糊**——须分离计划层与执行层
   （呼应 `cot_evidence_chain` 属性分离、`content_free_state` 可复现≠可归因）。
2. **低分不告诉你是弃计划还是修步骤**——归因须可定位到纠正动作
   （呼应 `diagnose_intervene` 消融、`gate_evidence` 证据充分性）。
3. **标签来源须可回源**——plan 标签来自跨多次独立执行的经验成功率，step 标签来自跨执行互证，
   无人工标注/辅助 LLM 须显式声明（呼应 `verifier_groundtruth` 真值假设、
   `citation_provenance` 出处、`cot_evidence_chain` 可回源）。
4. **双重信号互补须测组合增益**——不能只报单组件
   （呼应 `pooled_accuracy` 分层、`judge_panel_agreement` panel 差异）。
5. **计划分可纠正选择错误**——高阶证据用于纠错（呼应 `sdt_attribution` 辨别力、
   `monitor_calibration` 判对≠解释可信）。
6. **干预须按失败源分流**——replanning 与 local step repair 对症
   （呼应 `monitor_intervention` 副作用、`diagnose_intervene`）。
7. **无人工标注是可核验声明而非默认**——须披露标注来源（呼应 `criteria_alignment` 判据来源、
   `evidenceagentbench` rubric 作者-drafted 待医生评审）。

## 六、不变声明

未改权威态/判定/账本既有证据（仅追加）/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/未自封 L3L5/未开 WMA/未删仓；三值不变 Ambient 0；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
