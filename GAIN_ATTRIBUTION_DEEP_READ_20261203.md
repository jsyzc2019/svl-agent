# 进化增益三分归因深读（2026-12-03 · Safari 狩猎第四轮）

> 承 §4S305。用户“请持续至中午12时”——本轮锁定 arXiv:2610.22466。
> 按 §4S290 RD-1～RD-5，不进判定、不解锁、不自封。

## 0. 一句话结论

arXiv:2610.22466 提出 HDA 协议，把 harness 进化在 search set 上观察到的增益 ΔS 拆成 **过拟合 O / 测试时算力 T / 残差 G** 三份，并明确 **G 只是"可泛化改进的上界、不是迁移证据"**。实证：21 个显著设置里 overfitting 平均占 54%、test-time scaling 占 14%，validation 信号不足以防过拟合（14/16 设置 validation 增益仍低于 search 增益），held-out 单独也不够（ALFWorld 表面强 transfer 实为 89% 过拟合）。本仓 `component_attribution` 只归因"失败到组件"，从未把**增益**拆三份。已落 `gain_attribution_probe.py`（7 维、selfcheck 14/14、跨 5 seed 稳定）。

## 1. 证据分级

| 来源 | 级别 | 取证 | 采信 |
|---|---|---|---|
| arXiv:2610.22466 HTML v1 | **S1 一手全文** | 官方 HTML §2/§3/§4/§5 + Appendix D–G | ΔS=O+T+G 公式、操作定义、上界口径、反直觉结论 |
| RSI 清单 | S2 线索 | 发现入口 | 只提供 ID，数字不采信 |

> 论文百分比（54%/14%/89%）**只借机制不映射进判定**（KB-RSI07）。

## 2. 高价值机制（RD-1）

1. **三分公式**：T=S(H₀^scale)−S(H₀)；O=S(Ĥ)−S(Ĥ^neutral)；G=S(Ĥ^neutral)−S(H₀^scale)；有符号分量满足 ΔS=O+T+G。
2. **算力匹配**：把 baseline 推理预算放大到与 evolved 相当（如每任务跑 10 次 majority vote），T 衡量"不经 harness 进化、仅靠 test-time scaling 能复现多少增益"。若 evolved 未增算力，H₀^scale=H₀、T=0。
3. **过拟合中性化**：审计 harness code/prompts/执行证据，识别 direct shortcuts（消除 LLM 调用、常量答案、item-specific gates、硬编码查表）与 benchmark-derived heuristics（拟合阈値、逆向构造规则、dataset-specific priors）；做最小干预禁用，O 是**下界估计**（隐式/纠缠机制残留）。
4. **G 是上界不是证据**：中性化只移除可禁用的过拟合，G 可能仍混入过拟合；generalizability 另在 §5 用 held-out 直接评估。
5. **validation 不足**：14/16 设置 validation-selected 的 held-out 增益仍低于 search-selected 的 search 增益。
6. **held-out 单独也不够**：ALFWorld 平均 89% 增益来自 overfitting；LiveMath meta-option 在含该线索的 test 题 100%（53/53）vs 其他 31%（22/71）。
7. **显著性门**：归因前 paired bootstrap 检验，ΔS 不显著则报 within noise、不做归因。

## 3. 与本仓逐条对照（RD-1 → 分流）

| 他方机制 | 本仓现状 | 判定 | 处置 |
|---|---|---|---|
| 增益拆 O/T/G 三分 | `component_attribution` 拆的是失败到组件，非增益三分 | 真缺项 | RD-2 → D1 |
| G 作上界非迁移证据 | 无 | 真缺项 | RD-2 → D2 |
| O 是下界估计 | 无 | 真缺项 | RD-2 → D3 |
| validation 不足防过拟合 | `infra_eval_rigor` 有 evaluator overfit，无此结论 | 真缺项 | RD-2 → D4 |
| held-out 单独不够 | `evaluation_rigor_probe` 有 frozen holdout，无归因要求 | 真缺项 | RD-2 → D5 |
| 算力匹配对照 | `infra_eval_rigor.cost_disclosure` 只判成本披露，不做匹配对照 | 真缺项 | RD-2 → D6 |
| 归因前显著性门 | `evaluation_rigor.delta_vs_noise` 判增益超噪声，非"是否做归因"的门 | 真缺项 | RD-2 → D7 |
| 失败归因到 Prompt/Memory/Skill/Harness | `component_attribution` 已实现 | 已覆盖 | RD-3，不重造 |
| evaluator overfit/成本披露 | `infra_eval_rigor` 已实现 | 已覆盖 | RD-3，不重造 |

**去重**：`component_attribution` / `infra_eval_rigor_probe` / `evaluation_rigor_probe` 均无 D1–D7 这组语义（增益三分 + 上界口径 + 下界估计 + validation 不足 + held-out 不足 + 算力匹配 + 显著性门），新探针非重复。

## 4. RD-2 落地：`svagent/gain_attribution_probe.py`

| 维度 | 函数 | 检出反例 → code |
|---|---|---|
| D1 三分 | `check_trichotomy` | 增益未拆过拟合/算力/残差 → `ATTRIBUTION_UNDISSECTED` |
| D2 上界 | `check_residual_upperbound` | 残差当已证实迁移 → `RESIDUAL_AS_PROOF` |
| D3 下界 | `check_overfit_lowerbound` | 过拟合份额当精确全量 → `OVERFIT_POINT_EXACT` |
| D4 validation | `check_validation_insufficient` | 称 validation 即防过拟合、无 held-out 复验 → `VALIDATION_OVERSOLD` |
| D5 held-out+归因 | `check_heldout_plus_attribution` | 只靠 held-out、无归因 → `HELDOUT_ONLY` |
| D6 算力匹配 | `check_compute_matching` | 增算力却无匹配对照 → `COMPUTE_UNMATCHED` |
| D7 显著性门 | `check_significance_gate` | 不显著仍归因 → `NOISE_ATTRIBUTED` |

纪律：受控枚举 + 真 bool，字面串/整数伪装/partial 一律 `GDA.INVALID_INPUT`；短路不加权；中文锚点 `_A` 集中；四值边界固定；`GDA_SCORED` 不自封 GREEN；无 `all_passed`。

**验收**：selfcheck 14/14；跨 5 seed 全稳；`tests/test_gain_attribution_probe_20261203.py` 23 passed；相关既有（winners_curse/component_attribution/infra_eval_rigor）合计 **89 passed 零回归**；token 真值 0；未注册 `_LAZY`。

## 5. RD-3 沉淀（不进判定）

1. **增益必须拆来源**——本仓每轮"新增探针 N 个、测试 M passed"式的表述，只是活动量，不等于可泛化能力提升；须拆出过拟合（针对已知反例写死）、算力（多跑了几轮）、残差（真正新区分能力）。
2. **残差是上界不是证据**——本仓"可证伪 selfcheck 全绿"只证明探针能检出反例，不证明体系能力迁移；呼应"GAP_INCONCLUSIVE 不等于证成"。
3. **validation 与 held-out 都不是免死金牌**——validation-selected 14/16 仍虚高、ALFWorld held-out 89% 过拟合；本仓不能靠"又测了一遍"自重。
4. **成本要匹配再比**——多花算力的增益不是能力增益，与 infra_eval_rigor 成本披露互补。

## 6. 边界

未动权威态/判定/账本证据、未解锁 GATED、未注册 `_LAZY`、未改被评 judge、不自封 L3/L5、未开 WMA、未删仓；三值不变、Ambient=0、权威口径 0.6831 未变、token 真值 0 未驻留。终局裁定权在用户。
