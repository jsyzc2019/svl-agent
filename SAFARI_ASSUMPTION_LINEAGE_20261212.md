# 精研借鉴报告 — Assumption Lineage / Scoped Validity（arXiv:2612.13350v2）

> 触发：用户「请继续safari」（2026-12-12，北极星 P0 RSI / P1 方法论护城河）
> 日期：2026-12-12　｜　取证分级：一手（arXiv abs + HTML 全文，binary_exact 锁原始字节 SHA）

## 一、取料与去重（发现→消歧→独立增量判断）

从 allowlist 主机 `export.arxiv.org` 自主出域取料（只读 GET、token 不涉及）。上一批 24 篇新候选中，本轮按北极星权重选 **arXiv:2612.13350v2《The Hegel Machine: Epistemic Recursive Self-Improvement Where the History of Assumptions Is the Theory Itself》**——直击 P0「递归自我改进」与 P1「反后知/诚实边界」，且与上一轮 verifier-lag 完全不同构（本轮是假设谱系治理，上轮是验证器滞后）。

| 一手源 | 抓取方式 | 指纹 |
|---|---|---|
| arXiv abs (`2612.13350v2`) | 只读 GET，allowlist=arxiv.org | SHA `bb093cfd…` / 39479B |
| arXiv HTML 全文 | 同上 | SHA `e89407b3…` / 1316626B |

> 锚点经原始字节校验（S1 六锚点、S2 十锚点全部真实连续命中）——S1 首轮误把仅在 S2 连续的 `epistemic recursive self-improvement` 写入，测试抓到后剔除并 relock，判据未动。

**去重扫描**（`grep -ril` 跨 `svagent/*.py tools/*.py *.md knowledge_index.json`）：

- 真空零命中：`assumption history` / `domain of validity` / `limiting case` / `hypothesis lineage` / `有效域` / `假设谱系` / `parameter drift` / `branch vs reweight` / `hard retention` 全 0 —— 真增量信号。
- 高命中但**非同构**（按 §9h BIA 逐维比对）：

| 命中项 | 本仓现状 / 语义 | 判定 |
|---|---|---|
| `failure_causal_identifiability`(arXiv:2609.38851) | 单次执行的「内在缺陷 vs 上游级联」归因；本篇是跨版本假设谱系的「参数漂移 vs 结构失败」 | 聚优 lineage_discount，剔除不重造 |
| `memory_consolidation_governance` | 记忆巩固质量/治理统计分离，非假设有效域保留 | 非同构 |
| `epistemic_humility_gate` | 知识冲突下是否沟通未解不确定性，非假设历史谱系 | 非同构 |
| `hindsight_memory_gate` (belief_evolution) | opinion 置信度随证据强/弱，非反说后收窄有效域+保留旧律 | 非同构 |

## 二、论文核心机制（一手 Key Claims）

论文以「历史即理论本身」（Hegel 1892 论点）反对两个极端：附加原始历史（计算膨胀、漂移下退化）与扁平记忆归档（丢失因果谱系）。核心做法（abs 原话）：
> "When an anomaly breaks a law, scientists narrow its domain of validity, keep the older equation where it still holds, and lift shared structure into a broader concept."

形式框架含五根第一性支柱（点假设→有效域、强假设使演绎更易、递归假设与 RL 类比、范畴论启发的跨域结构态射、Hegel 原则与树即假设），以及 Branch vs Reweight（bit-calibrated MDL + Hard Retention + Disagreement Probing + 纯似然 Schur 筛查防 phantom identifiability）、Fault-Audited Dynamic Revision Blanket、Contextual Revision Policy、Closed-Loop Epistemic Revision（随机提案空间与确定性验证分离）。

## 三、候选探针 ALG（svagent/assumption_lineage_gate.py）

按 prereg（编译前锁 sources SHA `ec1c9936…` + 判据/枚举/反例/边界，prereg SHA `89726a0b…`）实现，受控枚举 + 真 bool 六字段 + 短路返回：

| 维度 | 判据 | 反例码 |
|---|---|---|
| **G1 有效域收窄** | anomaly 后收窄有效域+保留旧律+提升共享结构，禁 latest-winner-only | `G1_LATEST_WINNER_ONLY` / `G1_OLD_LAW_DISCARDED` / `G1_NO_VALIDITY_SCOPE` / `G1_SHARED_STRUCTURE_LOST` |
| **G2 分支 vs 重加权** | 参数漂移→reweight、结构失败→branch、分歧探测、Schur 筛查防幻影可识别 | `G2_DRIFT_AS_STRUCTURE` / `G2_STRUCTURE_AS_DRIFT` / `G2_NO_DISAGREEMENT_PROBE` / `G2_PHANTOM_IDENTIFIABILITY` |
| **G3 闭环修订** | 提案/验证分离+上下文修订策略+假设历史不静默覆盖+fault-audit | `G3_PROPOSAL_VERIFICATION_FUSED` / `G3_NO_REVISION_POLICY` / `G3_SILENT_HISTORY_OVERWRITE` / `G3_NO_FAULT_AUDIT` |

- selfcheck **30 shots 全绿**，live 3 shots 全绿；守卫测试 `tests/test_assumption_lineage_gate_20261212.py` **37 项全绿**（含取证 SHA/逐字锚点/prereg 先锁/剔除维度/冻结面/_LAZY/只读无网络）。
- 六字段恒定：`verdict_unchanged=True, consumed=False, is_gate_verdict=False, ambient_still_zero=True, enters_verdict=False, never_self_declare_L5=True`。
- 判据自咬：本轮 pre-lock 时已内化上一轮「反例码互斥可达」教训，判定优先级按最具体→最一般排列，30 shots 一次全绿，无返工。

## 四、§9h BIA（比对→融优→聚优→消融）

- **比对**：G1/G2/G3 均 `structural_gap`（核心术语全 0），真增量；单次执行失败归因 `fully_covered_existing`，剔除。
- **融优**：三维作为 candidate support 落候选探针，只增锚点不改冻结面。
- **聚优**：与 `failure_causal_identifiability` / `memory_consolidation_governance` / `epistemic_humility_gate` 取 `lineage_discount`——本篇补的是跨版本假设谱系的「有效域保留 + 漂移/结构分离 + 闭环修订」，不与既有探针强并、不进 verdict。
- **消融**：本轮为机制代码化候选，未做真值消融；按 KB-R07 诚实标注——selfcheck 全绿只证守卫在场≠真有谱系治理在跑。若后续实证须单独立项 + 冻结集 paired + 临时副本消融，不在此轮冒充。

## 五、诚实边界（不可破）

- **§9c 候选≠落盘**：不进 verdict / 门禁 / 判据，不翻三值六字段，不自封 GREEN，不注册 `_LAZY`，不联网，不 spawn；终裁权在用户。
- **KB-R07 自洽≠有效**：selfcheck/live 全绿只证守卫在场。
- **判据离散化如实标注**：三维基于 abs+全文 First-Principles/Formal Framework 的解释性离散编译，未复现 latent physical world 实验数值；不替论文背书。
- **P3 防御性审读**：只借治理/诚实形态，不产出攻击。

## 六、交付物

- `svagent/assumption_lineage_gate.py` — 候选探针（SHA `4380dbcf…`）
- `tests/test_assumption_lineage_gate_20261212.py` — 37 项守卫测试
- `audit_assumption_lineage_20261212/` — sources / prereg / result（顶层 verdict=`CODE_INTEGRATED_CANDIDATE`）+ 两一手 snapshot + fetch_log
- `SAFARI_ASSUMPTION_LINEAGE_20261212.md` — 本报告
