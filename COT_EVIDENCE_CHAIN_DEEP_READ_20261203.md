# CoT 证据链属性分离一手深读报告（CoT Oversight Requires Separate Evidence）

- 日期：2026-12-03（Safari 狩猎第五十二轮，承 §4S353）
- 一手来源：arXiv:2611.01620《Chain-of-Thought Oversight Requires Separate Evidence for Faithfulness and Monitorability》（Sichao Li / Sai Ma / Xiyang Hu / Chudi Zhong / Tongliang Liu，2026-11-01；NeurIPS 2026 Position Track；arXiv 官方 abs 一手摘要全文精读）
- 处置：RD-2 代码化 → `svagent/cot_evidence_chain_probe.py`（只读七维探针）。

## 1. 一手机制（只借语义，不映射数字到判定）

常见假设：可见的推理 trace 让模型行为更易监控。本文指出该假设混淆了从内部计算、推理产物、输出到监控判定链条上的不同属性。

四个属性（沿链条排列）：

1. **reasoning visibility**：trace 是否可访问；
2. **mechanistic faithfulness**：trace 是否反映内部计算；
3. **mechanistic localizability**：能否分离出紧凑因果机制；
4. **behavioral monitorability**：监控器能否检出目标行为。

两个互补案例（三个开源推理模型）：

- 安全漏洞推理：probe / activation ablation 给出内部表征与因果影响证据，但有参考答案的监控器在留出集不优于多数类基线；
- 权威提示事实推理：监控器正确区分答案改没改，但七个机制分析都没定位出紧凑因果机制。

结论：**一个属性的证据不能确立另一个**。提出 evidential-chain reporting standard：每个声明带 licensing statement（指定 target property / access tier / artifact），每个必需链接标 supported / unsupported / assumed，据此结论为 licensed / conditionally licensed / not licensed。

## 2. RD-1 对照本仓（真缺项判定）

| 本仓已有探针 | 管辖语义 | 是否覆盖本轮 |
|---|---|---|
| `monitorability_probe` | CoT 可监控性随训练退化（静态高估/无关训练退化/显式隐藏/交互式） | 否：非"四属性证据不能互相授权" |
| `verification_gate` / `criterion_origin` 类 | 判据来源 | 否：非"可见/忠实/可定位/可监控"四属性分离 |
| `honesty_bug_probe` | 声明与自身判断立场冲突 | 否：非证据链链接标注与授权状态 |
| 全仓 grep `mechanistic faithfulness / localizability / behavioral monitorability / evidential-chain / licensing statement / conditionally licensed` | 无探针命中 | 否 |

**判定：真缺项**，符合 RD-2 代码化条件。

## 3. RD-2 落地：`cot_evidence_chain_probe.py` 七维

| 维度 | 函数 | gap 码 |
|---|---|---|
| C1 可见≠忠实 | `check_visibility_faithfulness` | `CEC.VISIBILITY_AS_FAITHFULNESS` |
| C2 忠实≠可定位 | `check_faithfulness_localizability` | `CEC.FAITHFULNESS_AS_LOCALIZABILITY` |
| C3 可定位≠可监控 | `check_mechanism_monitorability` | `CEC.MECHANISM_AS_MONITORABILITY` |
| C4 属性混同 | `check_property_distinction` | `CEC.PROPERTIES_CONFLATED` |
| C5 证据链链接标注 | `check_link_labeling` | `CEC.LINKS_UNLABELED` |
| C6 结论授权状态 | `check_licensing` | `CEC.LICENSING_HIDDEN` |
| C7 三要素声明 | `check_triple_declaration` | `CEC.TRIPLE_MISSING` |

真实入参校验：真 bool + 受控枚举（C1 `faithfulness_tested` ∈ yes/no/partial），字面串、整数伪装 bool、`partial` 一律 `CEC.INVALID_INPUT`；短路返回不事后加权。

## 4. 验证（可证伪 + 边界）

- AST 解析通过；selfcheck 14/14；跨 `PYTHONHASHSEED=0/1/2/42/random` 全 14/14 稳定，`flag=CEC_PROBE_SCORED`。
- 新测试 `tests/test_cot_evidence_chain_probe_20261203.py` 全通过；与 `monitorability`、`honesty_bug` 合计 87 passed 零回归。
- 边界六字段全部正确；flag `CEC_SCORED`/`CEC_PROBE_SCORED` 不自封 GREEN，无 `all_passed`。
- 元审查：CEC 前缀独立（仅 `cot_evidence_chain_probe.py` 使用），flag 全仓唯一；token 真值全 0；源码无 `_LAZY`、无 `import runner`。本轮在编写阶段即正确配置受控枚举维度（C1），未重现上一轮的枚举死代码问题。

## 5. RD-3 沉淀（范畴外/不改项）

- probe / activation ablation / LLM jury / 两个案例 / 三个模型 / NeurIPS Position Track：属实验与论文体裁层，不代码化，只作机制佐证。
- 洞察沉淀：①可见 ≠ 忠实——trace 可读不等于反映内部计算（呼应 `monitorability` 可监控性、本仓"声明≠事实"纪律）；②忠实 ≠ 可定位——trace 反映计算不等于能分离出紧凑因果机制；③可定位 ≠ 可监控——有机制证据不等于监控器能检出，留出集上不优于多数类基线（呼应 `monitor_calibration` 判对≠解释可信、`gate_evidence` 评测器选择）；④一属性证据不可授权另一属性结论——跨属性授权即混同（这正是本仓四值边界"证据不删、pre_digest 可回源、不自封 L3/L5"的镜像）；⑤证据链链接须逐条标注 supported/unsupported/assumed（呼应本仓 sha 锁与可回源纪律）；⑥结论须标 licensed/conditional/not licensed——证据不足标降级而非硬判（呼应 `honesty_bug` inconclusive、四值 GAP_INCONCLUSIVE）；⑦声明须指定目标属性/访问层/产物三要素（呼应 `criterion_origin` 判据来源、`claim_rigor` 口径）。

## 6. 边界声明

本轮纯只读：未改权威态/判定/账本既有证据/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；三值不变 Ambient=0，权威口径 0.6831 未变，token 真值 0 未驻留。终局裁定权在用户。
