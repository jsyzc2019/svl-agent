# judge scorer 特定变形测试深读报告（2026-12-03 Safari 第一百零七轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2610.28886`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2610.28886 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S423。

## 1. 论文一手要点（arXiv:2610.28886）

**标题**：SANE: Automated Scorer-Specific Metamorphic Testing for LLM Judges
**作者**：Ethan Ludwick, Yu-Chung Hsiao｜2026-10-20v1 / 10-23v2｜cs.CL/cs.AI/cs.SE｜15 页 9 图｜NeurIPS 2026 TAE workshop（非归档）。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. judge 决定仅在 judge 对影响其评分判据的变化可靠响应时有用。
2. 现有可靠性测试用已知预期效应的扰动，但主流 harness 把人工编写 perturbation recipes 与合成测试生成结合，把 scorer 特定 recipe 构想留在自动化管线之外，只能用固定扰动与预设 scorer 类型。
3. SANE 把随机评估器的行为要求编码为可复用 agent 指令；给 scorer 规格/实现/代表输入，管线先识别 scorer 特定能力，再自动派生每条 perturbation recipe 与 expected score relations。
4. 定义 scorer-independent 验证框架：判定每条 recipe 是否符合 scorer intent，以及每个实例化 case 是否实现 recipe 并支撑其预期关系。
5. recipe 清单按 scorer 定制，scorer 增加时对齐 recipe 数增长。
6. 五领域 SANE 产出 3.7 倍于 JRH 的已验证测试族、端到端效度相当，且每领域都检出 scorer 缺陷，含 JRH 零检出的 professionalism 与 toxicity。
7. faithfulness 上 SANE 测试分把 11 个 judge 排名到与 FaithBench 人类标签一致（Spearman rho=0.852），JRH 否（rho=0.100）。
8. 结论：judge 可靠性测试须 scorer 特定，并对生成测试本身作 scorer-independent 验证。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `instrument_calibration` | 已知构造 foil 校准工具 | foil 非 scorer 特定自动派生，无 recipe 自验 |
| `dose_observability` (DOS) | 剂量可测共变 | 非"识别 scorer 能力→派生 recipe→预期关系" |
| 全仓 grep | `scorer-specific` / `metamorphic` / `perturbation recipe` / `expected score relation` / `recipe intent validation` | 探针层零命中 |

**裁决**：真缺项。"scorer 特定 recipe 派生 + 自动派生 + recipe 意图一致 + 实例实现 recipe + 预期关系支撑 + 清单随 scorer 增长 + 跨领域 deficiency 检出 + 排名与人类对齐"是独立维度。

## 3. RD-2 落地：`svagent/scorer_specific_metamorphic_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| V1 scorer 特定 recipe | `check_scorer_specific` | `SANE.RECIPES_GENERIC` | `SANE.RECIPES_SCORER_SPECIFIC` |
| V2 测试生成自动化 | `check_auto_derived` | `SANE.RECIPES_HAND_AUTHORED` | `SANE.RECIPES_AUTO_DERIVED` |
| V3 recipe 意图一致（受控枚举） | `check_recipe_intent` | `SANE.RECIPE_INTENT_BLIND` | `SANE.RECIPE_INTENT_CHECKED` |
| V4 实例实现 recipe + 预期关系 | `check_instance_relation` | `SANE.INSTANCE_RELATION_BROKEN` | `SANE.INSTANCE_REALIZES_RELATION` |
| V5 清单随 scorer 增长 | `check_inventory_growth` | `SANE.INVENTORY_STATIC` | `SANE.INVENTORY_GROWS` |
| V6 跨领域 deficiency 检出 | `check_deficiencies` | `SANE.DEFICIENCIES_MISSED` | `SANE.DEFICIENCIES_DETECTED` |
| V7 排名与人类对齐 | `check_ranking_alignment` | `SANE.RANKING_UNVALIDATED` | `SANE.RANKING_ALIGNED` |

- 入参：真 bool + 受控枚举 `intent_scope`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `SANE.INVALID_INPUT`；`no` 合法触发 V3 gap。
- 四值边界六字段固定；flag `SANE_SCORED` / `SANE_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_scorer_specific_metamorphic_probe_20261203.py` 与 instrument_calibration / dose_observability 零回归全绿；flag 唯一；全仓 168 个 `_SCORED` flag 无跨文件重复。

## 4. RD-3 沉淀（实验层不代码化）

- 3.7 倍 / rho=0.852 vs 0.100 / 五领域 / 11 judge 属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - judge 可靠性测试须对影响判据的变化响应——呼应 `construct_sensitivity_validity` 构念敏感度、`instrument_calibration` 已知构造 foil；
  - scorer 特定 recipe 自动派生，人工构想留在管线外会受限固定类型——呼应自动化 vs 人工盲区；
  - 生成测试本身须 scorer-independent 验证（recipe 合意图 + 实例支撑预期关系）——呼应 `verifier_groundtruth` 验证器自身可信、`gold_by_degradation` 扰动即已知金标；
  - recipe 清单随 scorer 增长——呼应覆盖随系统扩充、`condition_sensitivity` 条件对照；
  - 跨领域含 JRH 零检出域须检出缺陷——呼应 `trustworthy_verdict` 全 cell、`judge_invariance` 盲区披露；
  - 测试分排名须与人类标签对齐才算外部效度——呼应 `criteria_alignment` 判据忠实、`construct_sensitivity_validity` 验证集自身审计。

## 5. 边界不变声明

未改权威态/判定/账本既有证据（仅追加）；未解锁 GATED；未注册 `_LAZY`；未改被评 judge；不自封 L3/L5；未开 WMA；未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
