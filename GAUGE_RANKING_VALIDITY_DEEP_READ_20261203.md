# 用户模拟评估闸门排名效度深读报告（2026-12-03 Safari 第一百一十六轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2609.12191`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2609.12191 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S433。

## 1. 论文一手要点（arXiv:2609.12191）

**标题**：GAUGE: When Not to Trust LLM-as-a-Judge in User-Simulated Evaluation of Task-Oriented Agents
**作者**：Umesh Bodhwani, Thanh Tran, Kai Wei｜2026-09-10｜cs.CL/cs.LG｜EMNLP 2026 Industry Track。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. 任务型 LLM agent 的比较选择日益依赖低成本离线评估闸门：persona 驱动的 LLM 用户模拟器与各候选对话，LLM judge 给 transcript 打分，高分 agent 晋级。
2. GAUGE 是可复用离线协议，测该闸门排名是否匹配 grounded verifiable reward，跨 τ²-bench 与 SimulatorArena 六供应商 25 agent，分离发布实践混为一谈的两类效度：ranking validity 与 construct validity。
3. 满意度-成功鸿沟：满意度对任务成功几乎无信息，盲评小组判满意的对话与实际成功去相关，57.5% 满意对话实际未完成客户任务，跨五种 rater 群体、两基准、各主观维度一致。
4. 闸门排名在宽能力跨度稳健，但在近等强 agent 间失去分辨率：决策分歧率从宽 reward 对 <1% 跳到 close 对 31%。
5. 闸门是 human-validated yet mis-anchored（人类验证但锚定错误）。
6. 补救：calibrate-then-trust 节奏，judge-free completion bit 作零成本 tripwire 检测截断回归。
7. 核心：用户模拟闸门的排名效度与构念效度须分离，满意≠成功，近强对排名不可靠，须低成本 tripwire 校准后再信。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `judge_self_preference` | 自偏好 | 非"用户模拟闸门 ranking vs construct 效度分离" |
| `construct_sensitivity_validity` (CVA) | judge 构念敏感度 S/R | 非"满意度-成功鸿沟 + 近强对分辨率" |
| `prompt_ranking_stability` (PRS) | 提示词榜单 top-1 稳定 | 非"闸门 human-validated yet mis-anchored" |
| 全仓 grep | `satisfaction-success gap` / `ranking vs construct validity` / `close pairs resolution` / `mis-anchored` / `completion bit tripwire` | 探针层零命中 |

**裁决**：真缺项。"两类效度分离 + 满意度-成功鸿沟 + 近强对分辨率 + mis-anchored 披露 + 零成本 tripwire + 跨 rater/benchmark 一致性 + calibrate-then-trust"是独立维度。

## 3. RD-2 落地：`svagent/gauge_ranking_validity_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| V1 两类效度分离 | `check_validities` | `GAG.VALIDITIES_CONFLATED` | `GAG.VALIDITIES_SEPARATED` |
| V2 满意度-成功鸿沟 | `check_satisfaction_gap` | `GAG.SATISFACTION_AS_SUCCESS` | `GAG.SATISFACTION_SUCCESS_GAP` |
| V3 近强对分辨率（受控枚举） | `check_close_pairs` | `GAG.CLOSE_PAIRS_UNMEASURED` | `GAG.CLOSE_PAIRS_MEASURED` |
| V4 mis-anchored 披露 | `check_misanchored` | `GAG.MISANCHORED_HIDDEN` | `GAG.MISANCHORED_DISCLOSED` |
| V5 零成本 tripwire | `check_tripwire` | `GAG.TRIPWIRE_ABSENT` | `GAG.TRIPWIRE_PRESENT` |
| V6 跨 rater/benchmark 一致性 | `check_cross_population` | `GAG.SINGLE_POPULATION` | `GAG.CROSS_POPULATION_CHECKED` |
| V7 calibrate-then-trust | `check_calibrate_trust` | `GAG.TRUST_BEFORE_CALIBRATION` | `GAG.CALIBRATE_THEN_TRUST` |

- 入参：真 bool + 受控枚举 `anchor_scope`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `GAG.INVALID_INPUT`；`no` 合法触发 V3 gap。
- 四值边界六字段固定；flag `GAG_SCORED` / `GAG_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_gauge_ranking_validity_probe_20261203.py` 与 judge_self_preference / construct_sensitivity_validity / prompt_ranking_stability 零回归全绿；flag 唯一；全仓 188 个 `_SCORED` flag 无跨文件重复。

## 4. RD-3 沉淀（实验层不代码化）

- 57.5% / <1%→31% / 25 agent / 六供应商属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - 排名效度与构念效度须分离，发布实践常混为一谈——呼应 `construct_sensitivity_validity` 可靠≠效度、`monitor_calibration` 判决≠解释；
  - 满意度-成功鸿沟，满意对话 57.5% 实际失败——呼应 `criteria_alignment` 判据忠实、`construct_sensitivity_validity` 构念敏感；
  - 近强对排名失去分辨率须报，宽跨度稳健不外推——呼应 `prompt_ranking_stability` top-1 身份、`trustworthy_verdict` item-specific；
  - human-validated 不等于锚定正确须披露——呼应 `judge_information_set` 可重复性≠效度、`construct_sensitivity_validity` 验证集审计；
  - judge-free completion bit 零成本 tripwire 检测截断回归——呼应 `gate_evidence` digest、`benchmark_maintenance_debt` 资源预算；
  - 鸿沟须跨 rater 群体与基准检验，非单一群体假象——呼应 `judge_panel_agreement` 面板、`condition_sensitivity` 多条件；
  - calibrate-then-trust 校准后再用排名——呼应 `instrument_calibration` 已知构造校准、`winners_curse` 虚增。

## 5. 边界不变声明

未改权威态/判定/账本既有证据（仅追加）；未解锁 GATED；未注册 `_LAZY`；未改被评 judge；不自封 L3/L5；未开 WMA；未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
