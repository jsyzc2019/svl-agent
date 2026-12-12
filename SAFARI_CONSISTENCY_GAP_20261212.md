# Safari 精研借鉴：Closing the Consistency Gap（arXiv:2609.08832v1）

> 用户「请自行 safari」（2026-12-12）。北极星 P0 自我验证/知边界 × P1 方法论护城河。
> 本轮与前四轮（§4S621 评估者代差、§4S622 假设谱系、§4S623 误进化检测、§4S624 压缩谱系）**机制不同构**：
> 前几轮是「评估/假设/安全检测/知识压缩」维度，本轮是「平均准确率掩盖运行间不一致」的可靠性诚实维度。

## 一、选题与一手取证

自主出域取料：多候选真空度扫描后锁定
**arXiv:2609.08832v1《Closing the Consistency Gap: Self-Evolving Agents That Learn to Stay on
Course》**（IBM Software Innovation Lab / IBM Research，2026-09-08）。

一手材料（binary_exact 锁原始字节，SHA 落 `sources.json`）：

| 源 | 角色 | 字节 | SHA256[:8] |
|---|---|---|---|
| S1 | abs | 40,991 | `d3605859…` |
| S2 | HTML 全文 | 317,791 | `4331fe2d…` |

逐字锚点在原始 HTML 字节中全部真实命中（13 条，abs/full 双源），例：
`accurate on average yet unreliable in production`、
`succeeds in all five runs only 53% of the time, even though its per-run pass rate averages 77%`、
`We call this 24-point shortfall the consistency gap`、
`a Consistency Analyzer that pinpoints where and why a trajectory is likely to flip across executions`、
`Why Greedy Decoding Is Not Enough`。

## 二、核心机制（忠实于原文，只借形态不映射数值）

1. **一致性缺口**：同一任务跑 5 次全成功仅 53%、per-run pass rate 却平均 77%，24 点落差 =
   consistency gap。口径有 absolute gap（绝对落差）与 normalized consistency（归一化一致性）。
   核心洞察：平均准确率掩盖运行间不可靠，是"准确却不可信"的诚实盲区。
2. **Consistency Analyzer**：resampling 定位会 flip 的不稳定步骤（where + why），响应分
   free-text / code / categorical / structured 四类；greedy 单次解码不足以测一致性
   （Why Greedy Decoding Is Not Enough）；轨迹级一致性聚合。
3. **Guideline Generator**：把诊断转成 targeted guideline 提交记忆、注入后续相似任务执行；
   same-task(+16) / similar-task(+13) 两段评测分别报告；trajectory consistency 可作 outcome
   predictor（§4.4，相关性观察）。
4. **诚实边界**：53/77/24 点、+16/+13 等实证数值未复现；本仓只借"缺口披露 + flip 步骤定位
   + guideline 闭环 + 两段评测诚实"治理形态，不承诺一致性机制真有效（Evidence scope）。

## 三、严格去重与 §9h BIA 比对

核心术语 `consistency gap / consistency analyzer / guideline generator / normalized consistency /
step consistency / trajectory consistency / all five runs / per-run pass rate` 全 **0 命中**（真空）。
有命中项按 §9h 逐维比对：

| 命中项 | 既有探针 | 判定 | 理由 |
|---|---|---|---|
| judge 稳定性-一致性 | `stability_agreement_probe.py`、`reasoning_stability_noise_probe.py` | partially_covered_non_isomorphic | 既有判 judge/推理分数的重复采样稳定性（评估器层、分数方差）；本篇判 agent 执行轨迹 all-5-success vs per-run 落差（执行轨迹层），融优"平均冒充可靠"披露维度，不重造 |
| judge 可靠性聚合/准确率 | `judge_reliability_aggregation_probe.py`、`pooled_accuracy_probe.py`、`group_reliability_probe.py` | non_isomorphic | 既有判评估聚合口径；本篇是同一 agent 同任务重复执行的轨迹一致性 + guideline 闭环，维度不同 |
| 评估可靠性 | `evaluation_reliability.py` | partially_covered_non_isomorphic | 既有判 judge 独立性/同源偏向；本篇 reliability 指 agent 轨迹 run-to-run 一致性（生产可靠性），融优不重造 |

**聚优/消融落点**：`trajectory consistency as outcome predictor`（§4.4）是相关性观察，只作
candidate support，不把相关性当因果、不承诺真实有效（KB-R07 自洽≠有效）。

## 四、交付物

| 文件 | 说明 |
|---|---|
| `svagent/consistency_gap_gate.py` | 候选探针（三维 + 真 bool 六字段 + audit 短路 + selfcheck/live + main） |
| `tests/test_consistency_gap_gate_20261212.py` | 守卫测试 57 项（全绿） |
| `audit_consistency_gap_20261212/sources.json` | 一手源 SHA + 13 锚点 + BIA 比对 + 真空/剔除维度 |
| `audit_consistency_gap_20261212/prereg.json` | 编译前锁判据/枚举/反例/边界（SHA `312532c5…`） |
| `audit_consistency_gap_20261212/result.json` | 结果（verdict=CODE_INTEGRATED_CANDIDATE） |
| `audit_consistency_gap_20261212/downloads/` | abs+full 原始字节 + fetch_log |
| `SAFARI_CONSISTENCY_GAP_20261212.md` | 本报告 |

- selfcheck：`CG_SELFCHECK_GREEN`，28 shots 全绿；live：`CG_LIVE_GREEN`，3 shots 全绿。
- 探针 SHA `cd01473f…`；守卫测试 57 项全绿。

## 五、诚实自咬记录

- 反例码互斥可达：越界 > 隐藏/混报 > 冒充/充分，selfcheck 一次全绿无返工；守卫测试首次 57 项中
  1 项真空断言因探针自身 docstring 含 "Trajectory Consistency" 命中而失败，修正为"排除本轮新增
  探针"后全绿——**改测试逻辑，不放水判据**。
- 取证锚点 13 条写入前逐条原始字节连续验证，LaTeX 渲染不连续者已剔除，无 relock、无判据变更。
- 核心术语真空经 grep 跨 svagent/*.py / *.md / knowledge_index.json 核实，部分覆盖项均显式 BIA 画像。
- 三值 `GAP_INCONCLUSIVE / l3=false / absolute=false` 未动，六字段恒定，冻结面零漂移。

## 六、验收与边界

- selfcheck 28 + live 3 全绿；守卫测试 57 项全绿；全量 pytest 与双闸门推送见账本 §4S625。
- **边界**：候选探针代码化≠落盘采用（§9c），不进 verdict/门禁/判据、不翻三值六字段、不自封
  GREEN、不注册 `_LAZY`、不联网、不 spawn；selfcheck 全绿只证守卫在场≠系统真有轨迹一致性治理
  （KB-R07）；论文实证数值未复现不背书；只借治理形态守 P3 防御性审读，不产出攻击。
- **终裁权在用户。**
