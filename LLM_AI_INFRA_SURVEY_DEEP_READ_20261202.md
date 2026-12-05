# arXiv:2611.19061《Large Language Models for AI Infrastructure》深读借鉴

> 阅读规则：§4S290 RD-1～RD-5。阅读日期 2026-12-03。零外链／零 script／零 token。
> 判定三值、`Ambient=0`、不自封 L5、删仓否决权、权威口径 `0.6831` 均未动。

## 〇、一手定位与证据分级（RD-4）

- 一手主体：arXiv 官方 HTML 全文 v1（6051 行 / 1MB，2026-11-14 提交），解析完整。
- 作者：Bolin Shen、Shaoyi Huang、Yushun Dong；分类 cs.AI / cs.CL。
- 查证：此前本仓未读过（编号、标题、主题词三重检索 0 命中），本次为首次深读。
- 论文是**综述**，无自有实验数字；其量化综合是对已发表研究的再组织。所有被综述方法的性能数字均为**各原研究自报**，本文按原生指标保留、不采信为跨研究统一事实——只借鉴其**评估方法论**。

## 一、高价值机制清单 × 本仓对照（RD-1）

| # | 论文机制（一手原文要点） | 本仓对应 | 判定 |
|---|---|---|---|
| 1 | "Their verdicts are conditional on the test coverage and execution environment; **successful evaluation is not a general correctness guarantee**." | 本仓 `check_smoke_green` 只查三种冒烟假象、`claim_rigor_probe` 查声明层，无"评估裁定条件性"统一体检 | **真缺项 → 代码化** |
| 2 | "**Each result retains its native metric, baseline, and evaluation setting rather than being collapsed into a single score**"；"compare methods horizontally only where evaluation conditions permit" | `secondary_source_probe` 管转述失真、`evaluation_rigor_probe` 管代理/权威错配，都不管"不同评估条件下压单分横比" | **真缺项 → 代码化** |
| 3 | "candidate that scores well under F may still violate the requirements or incur a higher cost when deployed"；"Evolved policies can **overfit the evaluator**... reward hacking or plateaus that required changing the policy interface" | 本仓 §4S277 统一 flip 重跑（protected evaluator 反复用破坏统计独立）在账本纪律层；无"评估者被过拟合"机器体检 | **真缺项 → 代码化** |
| 4 | "Search cost is reported inconsistently: in hours and dollars..., in simulations..., in minutes..." | 本仓无"优化开销口径披露"体检 | **真缺项 → 代码化** |
| 5 | "These results establish a **broad research agenda rather than evidence that LLMs can autonomously replace infrastructure specialists**" | 与本仓判定三值 `GAP_INCONCLUSIVE`/不自封 L5 精确同构 | 外部印证，RD-3 沉淀 |
| 6 | 分类法：artifact-centric / operational-centric / resource-centric 三资源维度 | AI Infra 领域分类，与本仓判定/证据纪律范畴错误 | RD-3 沉淀 |
| 7 | lifecycle 视角（构建→运行→数据/能源供给） | 领域叙事，无判据无 oracle | RD-3 沉淀 |

## 二、代码化产出（RD-2）

**新探针** `svagent/infra_eval_rigor_probe.py`（只读、不进判定、不注册 `_LAZY`、不读 key、不发网络、不写外部）。四维受控体检，入参必须真 bool/受控枚举，字面串 `"yes"` 与整数 `1` 一律 `ierp_.INVALID_INPUT`：

| 函数 | 检出 GAP | 论文原文依据 |
|---|---|---|
| `check_conditional_verdict` | `CONDITIONAL_AS_UNCONDITIONAL`：评估通过但条件未披露却声称普遍正确 | "successful evaluation is not a general correctness guarantee" |
| `check_cross_study_comparability` | `INCOMPARABLE_AGGREGATION`：条件不同却横比／压单分数／丢基线 | "retains native metric... rather than collapsed into a single score" |
| `check_evaluator_overfit` | `EVALUATOR_OVERFIT_UNCHECKED`：针对评估器优化却未换接口且无部署验证 | "policies can overfit the evaluator... reward hacking" |
| `check_cost_disclosure` | `OPT_COST_UNDISCLOSED`：做了优化搜索但成本口径不一致/未披露 | "Search cost is reported inconsistently" |

- `audit()` 汇总多维 GAP；`selfcheck()` 15/15 可证伪（验证能检出反例，非"声明干净"）。
- **边界四值固定**：`verdict_unchanged=True / consumed=False / is_gate_verdict=False / ambient_still_zero=True`；不自封 GREEN、不自封 L5。
- **与既有探针边界**（不重复造轮子）：`check_smoke_green`（冒烟假象）、`claim_rigor_probe`（声明层）、`secondary_source_probe`（转述保真）、`evaluation_rigor_probe`（代理/权威错配）、`invariant_probe`（控制信号/反馈源）——本模块只管"AI Infra 评估的条件性/可比性/评估者过拟合/成本口径"四维。

## 三、RD-3 举证沉淀（为何不可代码化）

- **三资源分类法 / lifecycle 视角 / 研究议程结论**：领域组织框架与愿景，无判据、无 oracle、无失败条件，无法构造可证伪体检。
- **"LLM 不能自主替代基础设施专家"结论**：与本仓判定三值同构，属外部印证（抬高证据门槛），本仓纪律已更强，不重复。

## 四、验收

- 新测试 `tests/test_infra_eval_rigor_probe_20261202.py`：**21 passed**。
- 探针 selfcheck：**15/15**，`flag=INFRA_EVAL_PROBE_SCORED`（SCORED 非 GREEN 自封）。
- 全量相关回归（infra_eval + evaluation_rigor + secondary_source + claim_rigor + feedback_compounding + noisy_supervision）：全绿零回归。
- token 真值 0 命中；报告零外链／零 script／零 token。
- 判定三值 `GAP_INCONCLUSIVE`/`consumed=False`/`is_gate_verdict=False`、`Ambient=0`、不自封 L5、删仓否决权、权威口径 `0.6831` 均未动。
