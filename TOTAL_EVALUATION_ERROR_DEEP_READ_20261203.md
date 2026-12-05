# 总评估误差 TEE 深读报告（2026-12-03 Safari 第一百一十八轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2604.11581`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实，v8）。
- 入账核对：落地前 `grep -c 2604.11581 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S435。

## 1. 论文一手要点（arXiv:2604.11581）

**标题**：Hidden Measurement Error in LLM Pipelines Distorts Annotation, Evaluation, and Benchmarking
**作者**：Solomon Messing｜2026-04-13v1 / 11-16v8｜cs.CL｜14 页 7 图｜NeurIPS 2026。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. LLM 评估驱动部署/安全标准/研究结论，但常用方式估计 autorater（LLM-as-judge）噪声时忽略 judge model choice 与 prompt phrasing 等因素的变异，导致低估误差且随数据增多恶化。
2. 这种未测方差足以反转结论；不平均该变异的 judge pipeline 更易被 benchmark hacking。
3. TEE（total evaluation error）分解 LLM pipeline 不确定性并用 design-study projections 降总误差。
4. 安全与意识形态应用中 naive SE 比 TEE 校正 SE 小 53-70%。
5. Chatbot Arena 数据上 naive 95% CI 覆盖率随 n 增长下降，TEE 校正覆盖率保持 95%。
6. TEE 引导 pipeline 把 benchmark gaming 可能范围缩约 43%。
7. 小 pilot 可估计 proper CI 并投影哪些设计改变最能提精度。
8. 同预算下用投影分配 API 调用使 MMLU 估计误差对答案键减半，Chatbot Arena 每场与人类投票一致 +5.5 点。
9. 核心：测量设置本身是不确定性来源，更多数据不能消除固定设置的方差，须分解并校正总误差。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `winners_curse` (WCP) | 选择复用通胀与点估计主张 | 非"测量设置方差随 n 增大使 CI 失真" |
| `reasoning_stability_noise` (RSN) | 分数分布 Global/Run Noise | 非"judge choice/prompt phrasing 作方差分量" |
| `evaluation_rigor` | 评测严谨度 | 非"naive SE 低估与 CI 覆盖率随 n 下降" |
| 全仓 grep | `total evaluation error` / `hidden measurement error` / `variance component` / `CI coverage drops with n` / `design-study projection` | 探针层零命中 |

**裁决**：真缺项。"测量设置方差入误差 + SE 校正 + CI 覆盖率监测 + 随 n 下降识别 + 方差分量分解 + design-study 投影 + gaming 范围约束"是独立维度。

## 3. RD-2 落地：`svagent/total_evaluation_error_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| V1 设置方差入误差 | `check_setup_variance` | `TEE.ITEM_ONLY_ERROR` | `TEE.SETUP_VARIANCE_INCLUDED` |
| V2 SE 校正 | `check_se_correction` | `TEE.SE_NAIVE` | `TEE.SE_CORRECTED` |
| V3 CI 覆盖率监测 | `check_coverage` | `TEE.COVERAGE_ASSUMED` | `TEE.COVERAGE_MONITORED` |
| V4 随 n 下降识别（受控枚举） | `check_coverage_drop` | `TEE.MORE_DATA_ASSUMED_FIX` | `TEE.COVERAGE_DROP_DETECTED` |
| V5 方差分量分解 | `check_variance_decomposition` | `TEE.VARIANCE_POOLED` | `TEE.VARIANCE_DECOMPOSED` |
| V6 design-study 投影 | `check_design_projection` | `TEE.DESIGN_UNPROJECTED` | `TEE.DESIGN_PROJECTION` |
| V7 gaming 范围约束 | `check_gaming_range` | `TEE.GAMING_RANGE_UNBOUNDED` | `TEE.GAMING_RANGE_BOUNDED` |

- 入参：真 bool + 受控枚举 `error_scope`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `TEE.INVALID_INPUT`；`no` 合法触发 V4 gap。
- 四值边界六字段固定；flag `TEE_SCORED` / `TEE_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_total_evaluation_error_probe_20261203.py` 与 winners_curse / reasoning_stability_noise / evaluation_rigor 零回归全绿；flag 唯一；全仓 192 个 `_SCORED` flag 无跨文件重复。

## 4. RD-3 沉淀（实验层不代码化）

- 53-70% / 0.93→0.78 / 43% / +5.5 点属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - 测量设置（judge choice / prompt phrasing）是不确定性来源，更多数据不能消除固定设置方差——呼应 `reasoning_stability_noise` 分布、`winners_curse` 点估计；
  - naive SE 低估须校正——呼应 `evaluation_rigor` 分母、`claim_rigor` 区间；
  - CI 实际覆盖率须监测非假设等于标称——呼应 `trustworthy_verdict` 可复现、`monitor_calibration` 判决≠解释；
  - 覆盖率随 n 增长反降是反直觉失效，加数据不修复——呼应 `benchmark_maintenance_debt` 资源预算、`condition_sensitivity` 边界；
  - 方差分量分解使误差来源可定位——呼应 `distribution_estimand` 估计量分离、`gain_attribution` 归因；
  - design-study 投影使 API 预算分配有据——呼应 `diagnose_intervene` 干预定位、`instrument_calibration` 设计；
  - benchmark gaming 范围须约束，未测方差可被利用——呼应 `measurement_first_audit` 污染审计、`winners_curse` 虚增。

## 5. 边界不变声明

未改权威态/判定/账本既有证据（仅追加）；未解锁 GATED；未注册 `_LAZY`；未改被评 judge；不自封 L3/L5；未开 WMA；未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
