# 《Measuring model capabilities for pacing the frontier》一手精研与借鉴报告

- 日期：2026-12-05
- 一手来源：Anthropic 官方研究页 `https://www.anthropic.com/research/measuring-capabilities-pacing-frontier`，作者 Jared Kaplan（联合创始人兼首席科学官），发布 2026-12-04，WebFetch 一手全文 24.1KB 逐段精读
- 二手定位（数字以一手为准）：同花顺财经、explainx.ai、alphasignal.ai、thespecialtynews.com 等转述
- 纪律：一手为准，二手数字无一手锚不采信；本轮只读体检 + 代码化真空缺，不碰权威口径/门禁/判定；终局裁定权在用户

---

## 一、文章核心（一手逐条）

回应 OpenAI 首席科学家 Jakub Pachocki 2026-11 公开的预训练 loss 曲线与"共同上限"提案。Kaplan 赞同透明与共享控速，回应式公开 Anthropic 自 Claude 1 以来的 loss 曲线与内部 AECI，并论证**单用 loss 作上限的三个缺点**：

1. **Loss 遗漏大量能力来源**：大规模 RL 使 ECI 大增而 loss 几乎不变。GPT-4o(loss≈0.904,ECI127) / o1(≈0.904,142.5) / o3(≈0.902,149)；GPT-4.5 loss≈0.876 更低但 ECI 仅 137。基于 loss 的上限会**先卡住 GPT-4.5 而非更强的 o3**。Claude 3.5/3.6/3.7 loss 近同而 AECI 130/133/140。
2. **Loss 易被 Goodhart 化**：可让 loss 看起来差而不削弱最终模型（训练日程 LR 衰减 / 辅助目标或非交叉熵 / 评测分布偏移）。作者强调主要担忧不是蓄意作弊，而是理性响应限制。
3. **只限 pretraining 会把实验室推向更多 RL**：更多 RL 可能更危险（RL 直接决定 agentic 行为与性格，坏环境训出错误目标；Anthropic 有数千 RL 环境；score-seeking）。

**关键认识论**：loss 与能力下限相关但不提供上限——"low loss ⇒ at least that good; high loss might be weak, or might be neglected distribution/objective"。METR 估计 OpenAI loss 自 2026 初降约 4–10 倍而 ECI 无相当加速。

**替代框架（多指标篮子）**：post-training 总能力(ECI) / 模型能否规避监控(evasion eval) / AI 加速 AI 研究的程度与 human-in-the-loop / embedded evaluators 独立审计。核心句："The closer a capability measurement is to how models are actually used, the harder it is to make models look weak without them actually being weak." 并引 Dario 延迟提案（前沿内部模型训练后若干天不用于 AI 能力 R&D）作为配合手段。

**诚实边界（作者自述）**：各 lab 用自家 codebase 测 loss，跨 lab 数值不可比只看形状；AECI 比 loss 噪声大、依赖 benchmark 选择、旧 benchmark 饱和；"we do not have a solid science of alignment"，所有迹象 preliminary and circumstantial。

---

## 二、严格去重（RD）

| 候选知识点 | 本仓已有探针 | 判定 |
|---|---|---|
| Goodhart/计分作弊 | `scoring_integrity`（计分检测逻辑被改写→分数作废）、`benchleaking_honesty`、`criterion_origin_honesty` | 已覆盖，不重建 |
| 代理涨权威没涨的外推 | `evaluation_rigor_probe.check_proxy_authority_divergence` | 已覆盖，不重建 |
| 监控规避 / 独立评估 | `monitorability_probe`、`monitor_intervention_probe`、`evaluator_independence_honesty` | 已覆盖，不重建 |
| 下游分数不能认证 verifier | `verifier_collapse_probe` | 已覆盖，不重建 |
| **单一指标作门禁的决策结构** | grep 零命中（`forensic_gates_ext3` 的 "only metric" 是论文红旗锚点，非门禁结构） | 真空缺 → MDG |
| **下界代理误当上界 / 用途距离** | grep 零命中；与 `evaluation_rigor` 的"已发生外推"互补（本条判指标选取时的方向纪律） | 真空缺 → PBD |

---

## 三、代码化两个只读探针

| 模块 | 判据（受控枚举 + 真 bool） | selfcheck | live |
|---|---|---|---|
| `svagent/metric_diversity_gate.py` (MDG) | 决策须 ≥2 指标且交叉验证；须独立评估者且能自跑测试；指标成优化目标且可被做弱时须第二指标兜底 | 16/16 | GREEN |
| `svagent/proxy_bound_discipline.py` (PBD) | 下界代理不得当上界用；门禁指标须贴近真实用途；代理与目标关系不稳定/已背离时不得当权威 | 15/15 | GREEN |

两探针共性纪律：不注册 `_LAZY`、不定义 `live_regression`（用 `live_shots`）、字面串/整数伪装 → `INVALID_INPUT`、六字段边界固定、`flag=SCORED` 不自封 GREEN、盲区 98/98/98 与主自检 100/6 不变。

新增测试 `tests/test_pacing_metrics_20261205.py` 24 项：每类注入反向用例、守卫、边界恒定、未注册、冻结锚点、prereg 回读与 SHA 锁。

---

## 四、借鉴结论（可直接复用的工程纪律）

1. **门禁不得依赖单一指标**：任何能力/速度/放行判定至少两指标交叉验证 + 独立评估者能自跑测试；单指标一旦成优化目标就会被 Goodhart 化，必须有第二指标兜底。
2. **分清下界与上界**：低分只能给"至少如此"的下界保证，不能当"至多如此"的上界权威；需要上界时必须换能直接测上界的指标（如直接测规避能力）。
3. **指标贴近真实用途**：门禁指标越接近真实使用方式，越难"看起来弱而不真弱"；远离用途的代理做门禁须额外警惕。
4. **代理稳定性前提**：代理与目标关系随时间漂移或已观测背离时，不得继续把代理当权威；这与本仓"关系不稳不采信"纪律同构。
5. **诚实边界**：跨系统数值不可比只看形状；综合指标噪声大且依赖构成；证据 preliminary 时只报结构性纪律、不承诺能力真值（KB-META01）。

---

## 五、局限声明

- 本轮未复跑生产级端到端审计，不宣布生产放行；未自封 L5、未解锁 GATED、未开 WMA、未改权威口径/门禁/判定。
- 本轮不推送（本地 `/workspace` 当前非 git 仓库，`.git` 未挂载）；推送留待用户裁定。
- 一手全文的抓取产物存于会话 tool-results；报告/prereg/探针/测试/账本为交付物。
