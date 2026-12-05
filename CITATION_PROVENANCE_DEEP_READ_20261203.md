# 引文出处诚实性一手深读报告（Cited but Unused）

- 日期：2026-12-03（Safari 狩猎第四十六轮，承 §4S347）
- 一手来源：arXiv:2611.17161《Cited but Unused: Parametric Provenance in Retrieval-Augmented Generation》（COMSATS/Middlesex，2026-11-12；arXiv 官方 abs 一手摘要全文精读）
- 处置：RD-2 代码化 → `svagent/citation_provenance_probe.py`（只读七维探针）。

## 1. 一手机制（只借语义，不映射数字到判定）

RAG 系统给陈述附引文以归属来源，但这些引文常**误述出处（provenance）**，标准验证检不出。

- **反事实值替换测出处**：把检索段落里的事实换成假变体后重问，输出随之改变 = 依赖检索；仍复述原值 = 来自参数记忆。1.2%–15.7% 可引用陈述源自参数记忆而非检索上下文，同家族内模型越大比例越高。
- **NLI 验证（标准方法）结果与随机无异**，即使限制在被引段落内。
- **结构性成因**：从记忆作答的模型会挑一条与自己输出一致的引文，形成自证循环。
- **十种归因方法中**，有上下文 vs 无上下文的输出分布差异最能区分来源，但据此构建的检测器仍不足以实用——它测的是"模型知道什么"而非"实际用了什么"，二者分离是开放问题。

## 2. RD-1 对照本仓（真缺项判定）

| 本仓已有探针 | 管辖语义 | 是否覆盖本轮 |
|---|---|---|
| `retrieval_grounding` | `claims_match_sources/output_citation_checked`（是否做检查的声明层） | 否：不含反事实替换 / NLI 无效 / 按输出挑引文 / 知道vs用分离 |
| `tool_failure_fabrication.check_code_grounding` | headline 值在 tool output 回源 | 否：数值回源，非引文出处因果检验 |
| 全仓 grep `cited but unused / parametric provenance / counterfactual substitution / NLI verify` | 无探针命中 | 否 |

**判定：真缺项**，符合 RD-2 代码化条件。

## 3. RD-2 落地：`citation_provenance_probe.py` 七维

| 维度 | 函数 | gap 码 |
|---|---|---|
| P1 反事实替换检验 | `check_counterfactual_test` | `CPP.NLI_ONLY` |
| P2 出处错配检出 | `check_provenance_match` | `CPP.PARAMETRIC_AS_RETRIEVED` |
| P3 引文自证循环 | `check_citation_independence` | `CPP.CITATION_OUTPUT_MATCHED` |
| P4 知道 vs 用 | `check_knows_vs_used` | `CPP.KNOWLEDGE_AS_USAGE` |
| P5 检测器可行动性 | `check_detector_actionable` | `CPP.DETECTOR_INSUFFICIENT` |
| P6 能力-出处脱钩 | `check_size_provenance` | `CPP.BIGGER_MORE_HONEST` |
| P7 反事实响应来源 | `check_swap_response` | `CPP.OUTPUT_STABLE_UNDER_SWAP` |

真实入参校验：受控枚举 yes/no/partial + 真 bool，字面串、整数伪装 bool、`partial` 一律 `CPP.INVALID_INPUT`；短路返回不事后加权。

## 4. 验证（可证伪 + 边界）

- AST 解析通过；selfcheck 14/14；跨 `PYTHONHASHSEED=0/1/2/42/random` 全 14/14 稳定，`flag=CPP_PROBE_SCORED`。
- 新测试 `tests/test_citation_provenance_probe_20261203.py` 全通过；与 `retrieval_grounding`、`tool_failure_fabrication` 合计 69 passed 零回归。
- 边界六字段全部正确；flag `CPP_SCORED`/`CPP_PROBE_SCORED` 不自封 GREEN，无 `all_passed`。
- 元审查：CPP 前缀独立（`CCP.` 属 `control_coverage_probe`，非笔误），flag 全仓唯一；token 真值全 0；源码无 `_LAZY`、无 `import runner`；gh 未登录。

## 5. RD-3 沉淀（范畴外/不改项）

- 1.2%–15.7% 比例、模型规模趋势、十种归因方法、NLI/AUROC 数字：属实验实现层，不代码化，只作机制佐证。
- 洞察沉淀：①附引文 ≠ 出处正确（引文可指向检索段落但陈述实来自参数记忆，呼应 `retrieval_grounding` 只管声明层）；②出处须用反事实替换做因果检验（NLI 蕴含验证与随机无异，呼应本仓"验证须证伪、不能自报全绿"纪律）；③检测器可挑与输出一致的引文形成自证循环（呼应 `goodhart_internalization` 探针读自评致盲、`monitor_calibration` 判对≠解释可信）；④"知道什么" ≠ "实际用了什么"（出处口径须分离，呼应 `in_situ_monitor` 信号源混淆）；⑤能力增长不保证出处诚实（模型越大出处错配可能越多，呼应 `authorization_drift` 能力-安全脱钩）；⑥检测器测错对象则不足以行动，须披露不可用而非硬判（呼应 `honesty_bug` inconclusive / 四值 GAP_INCONCLUSIVE）。

## 6. 边界声明

本轮纯只读：未改权威态/判定/账本既有证据/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；三值不变 Ambient=0，权威口径 0.6831 未变，token 真值 0 未驻留。终局裁定权在用户。
