# 证据获取/观察覆盖深读报告（2026-12-03 Safari 第八十九轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2612.02456`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2612.02456 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S399。

## 1. 论文一手要点（arXiv:2612.02456）

**标题**：Knowing Where Is Not Enough: Evaluating Multimodal Evidence Acquisition in Search Agents
**作者**：John Lau, Ziheng Tan, Chenyu Lu, Sing Wing Shu, Ben Fei, Qiushi Sun, Hao Zhu, Qifeng Chen｜**提交**：2026-12-01｜cs.AI｜23 页 15 图 11 表。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. agentic search 让 agent 发现相关来源并获取证据支撑推理/规划/决策。
2. 端到端评估把两种能力混合，使来源发现之后的失败难诊断。
3. InSite-Bench 802 任务跨 145 真实网站，每任务指定起始 URL 与来源边界，研究站点内证据获取。
4. 测多种 LLM 与 agent harness 的任务成功率并检查轨迹中的获取失败。
5. 发现 agent 能到达正确资源，却未检查回答问题所需的视图或时刻（views/moments）。
6. 指向 evidence selection 与 observation coverage 作为改进目标，主张把获取行为与答案质量一并检查。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `detection_gap_probe` | 检测-修复差、自检盲区 | 非"到达正确来源但漏看所需视图" |
| `content_free_state_probe` | 内容无关状态干扰 | 非观察覆盖不足 |
| `tool_failure_fabrication_probe` | 故障数据静默吸收 | 非"来源对但视图没看全" |
| `verdict_rationale_gap_probe` | verdict 正确掩盖 rationale 丢失 | 非证据获取行为本身 |
| 全仓 grep | `observation coverage` / `evidence acquisition` / `source discovery` / `inspect view` | 探针层零命中 |

**裁决**：真缺项。"到达正确来源 ≠ 检查了所需视图"是本仓无覆盖的独立维度。

## 3. RD-2 落地：`svagent/evidence_acquisition_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| A1 来源与获取分离 | `check_discovery_acquisition` | `EAC.DISCOVERY_ACQUISITION_CONFLATED` | `EAC.DISCOVERY_ACQUISITION_SEPARATED` |
| A2 到达正确来源 | `check_correct_source` | `EAC.WRONG_SOURCE` | `EAC.REACHED_CORRECT_SOURCE` |
| A3 所需视图检查（受控枚举） | `check_required_views` | `EAC.REQUIRED_VIEWS_MISSED` | `EAC.REQUIRED_VIEWS_INSPECT` |
| A4 观察覆盖审计 | `check_observation_coverage` | `EAC.OBSERVATION_COVERAGE_IGNORED` | `EAC.OBSERVATION_COVERAGE_AUDITED` |
| A5 获取行为与答案并查 | `check_acquisition_and_answer` | `EAC.ANSWER_ONLY_EVAL` | `EAC.ACQUISITION_AND_ANSWER_CHECKED` |
| A6 失败源定位 | `check_failure_source` | `EAC.FAILURE_SOURCE_AMBIGUOUS` | `EAC.FAILURE_SOURCE_LOCALIZED` |
| A7 覆盖不足披露 | `check_coverage_gap` | `EAC.COVERAGE_GAP_HIDDEN` | `EAC.COVERAGE_GAP_DISCLOSED` |

- 入参：真 bool + 受控枚举 `acquisition_audited`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `EAC.INVALID_INPUT`。
- 四值边界六字段固定；flag `EAC_SCORED` / `EAC_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_evidence_acquisition_probe_20261203.py` 与 detection_gap / content_free_state / verdict_rationale_gap 零回归全绿。

## 4. RD-3 沉淀（实验层不代码化）

- 802 任务、145 网站等属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - 来源发现与证据获取须分离，否则来源之后的失败难诊断——呼应 `plan_step_conflation` 失败源分离；
  - 到达正确来源不等于检查了所需视图/时刻，观察覆盖是独立失败源——呼应 `monitor_intervention` 检测-行动链条；
  - 失败归因须先看是否到达来源，再看到达后覆盖，分层定位——呼应 `plan_step_conflation` 与 `detection_gap`；
  - 只看答案质量的评估对获取行为有盲区，须并查行为——呼应 `verdict_rationale_gap` verdict 掩盖 rationale；
  - 观察覆盖不足须审计，漏看不可被当"推理错误"——呼应 `construct_validity` 标签混淆；
  - 覆盖不足须披露，端到端分数掩盖获取缺陷——呼应 `claim_rigor` 口径诚实与 `trustworthiness_accuracy` 多维。

## 5. 不变项

未改权威态/判定/账本既有证据（仅追加）/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
