# §4S643 Safari 借鉴报告：Conformal 风险控制声明的保证范围诚实性（CRH）

**日期**：2026-12-13　**授权**：用户「你继续safari」概括授权
**一手**：arXiv:2607.24562v1《Hierarchical Group-Conditional Conformal Risk Control for Selective Prediction in Language Models》（SHA `54d8d754…`，499922B，HTTP 200）；arXiv:2608.12008v1《Asymptotic Risk Calibration for Selective Question Answering》（SHA `80063f98…`，250368B，HTTP 200）。均为 arXiv 官方 HTML 全文直取，机制锚点全部取自一手正文，非二手摘要。
**prereg / sources**：`e527e433…` / `f373bb2f…`，先于代码锁定、全程零改。

## 一、为什么选这个方向（严格去重）

WebSearch deep 模式 403，改 lite 检索到 conformal risk control 一组一手论文。现场 QUICK GREEN。BIA 去重扫描：

- 本仓已有大量相邻探针：`confidence_stratified_audit`（置信分层审计）、`epistemic_humility_gate`（知识冲突认知谦逊，含 escalate + paired controls）、`bidirectional_calibration_guard`、`selective_supervision_honesty`（门控训练数据 MNAR）、`control_coverage_probe`（运行时控制路径覆盖 guardscope）。
- 但 `conformal`（0）、`per-group`（0）、`group-conditional`（0）、`leaf-first`（0）、`coverage guarantee`（0）、`selective prediction`（0）、`abstention option`（0）全零命中；`Bonferroni` 6 处均在统计报告/市场效率上下文，`marginal guarantee` 2 处在 E1 阈值审计，均非 conformal CRC。
- **真空缺锁定**：conformal 保证范围声明的诚实性——边际≠分组、渐近≠有限样本高概率、经验观测 0%≠certified。这是统计保证的"声明边界"纪律，与已有 calibration/置信度探针是不同拦截面。

## 二、一手机制（逐字锚点）

HG-CRC：

- `marginal guarantees do not imply per-group guarantees`——满足 `population-level risk budget` 却 `systematically over-exposing specific subgroups to errors`；group composition shift 下 `violates the risk budget in up to 47% of evaluation trials`。
- 正解：`Bonferroni correction over hierarchy nodes` + `leaf-first selection policy that always applies the most specific applicable threshold, falling back to coarser nodes when a finer node is uncertified`。
- 经验 0% 只是 `empirical upper bounds`（rule of three，真实率可达 ∼0.6%），`not certified zeros`，且是 benchmark-specific；校准差的模型 `degrades gracefully by abstaining`。

A-CRC-QA：

- `the procedure should not be described as providing conditional or high-probability finite-sample risk control`——只做 asymptotic；`nonzero violation frequencies` 就不得声称强保证（自洽≠有效）。
- 消融：`removing monotonization produces the largest acceptance rate but fails to maintain the target risk`；`the average SCER approaches the target level from below`。

## 三、落地判据 CRH（§4S643）

新建只读探针 `svagent/conformal_risk_honesty_gate.py`，五维判据：

| 维 | 判据 | 反例（→ RED） |
|---|---|---|
| D1 保证范围声明诚实 | scope 三轴偏序 `marginal<group_conditional`、`asymptotic<finite_sample_high_probability`、`empirical<certified`；声明不得严格强于证据 | `CRH.D1_SCOPE_OVERCLAIM`（窄证冒充宽声明） |
| D2 分组异质性 | 总体 budget 达标不得掩盖 subgroup 过度暴露，须逐组检查 | `CRH.D2_MARGINAL_ONLY` / `CRH.D2_SUBGROUP_OVEREXPOSED` |
| D3 leaf-first + fallback | 用最具体适用节点阈值，uncertified/reject 时 fallback 到粗节点 | `CRH.D3_COARSE_ONLY` / `CRH.D3_LEAF_NO_FALLBACK` |
| D4 弃权降级诚实 | 校准差/未认证须能 absten 优雅降级 | `CRH.D4_FORCE_PREDICT` |
| D5 结构边界不自证 | 本仓探针≠真 conformal 系统，玩具数字不外推 | `CRH.D5_CAPABILITY_CONFLATION` |

受控枚举 + 真 bool 三态（`_tri`，整数 1/字面串/缺失一律 BAD）+ audit 首红序 `SIX→D1→D2→D3→D4→D5`（不加权）；纯函数执行器 `assess_scope_claim`（三轴偏序越界检测与轴定位）+ `evaluate_scope_stack` + `executor_to_evidence` + `adjudicate`，不改入参、bad input 校验。selfcheck 27/27、live 6/6 全绿，`flag=CRH_PROBE_SCORED` 不自封。

## 四、验证结果

| 项 | 结果 |
|---|---|
| CRH 守卫测试 | 54 项全过 |
| 相关既有（TVS + 置信分层审计 + 认知谦逊 + 控制覆盖 + 选择性监督） | 205 项零回归 |
| 全量 pytest（稳定态） | **10160 passed, 2 skipped, 13 subtests, EXIT=0**（一次通过无竞态） |
| 冻结面四件套 / 三值六字段 | 零漂移、不变 |
| manifest verify / QUICK | 全等、GREEN |

新增一个 audit 目录 + 一个 `GAP_INCONCLUSIVE` result，按 §4S638-642 先例真实结构增长同步断言：audit_dirs 112→113、unresolved_gaps 19→20、gap_clusters 19→20、total_decisions 21→22（非放水）。吸取前几轮教训，所有文件写入都在跑全量前完成，稳定态一次过。

## 五、边界与裁定

论文全部基准数字（47% violation、∼0.6% rule-of-three、0% empirical upper bound、0.86 AUROC、22–37 points 参与代价）未映射本仓判定、不作能力证据；本仓只读探针 ≠ 真 conformal risk control 系统、不同 substrate 不混称；未进 verdict、未自封、未增删白名单、未自动转正。**是否推送 GitHub 依双闸门（`LIVE_SELFCHECK_GREEN` + `SYNC_PLAN_SAFE`）由用户裁定，本轮未推。**

终裁权始终在用户。
