# 精研借鉴报告 — Verification Plateau / Verifier-Lag（arXiv:2612.12902v1）

> 触发：用户「请自行Safari」（2026-12-12，北极星 P0 自进化 / P1 方法论护城河）
> 日期：2026-12-12　｜　取证分级：一手（arXiv abs + HTML 全文，binary_exact 锁原始字节 SHA）

## 一、取料与去重（发现→消歧→独立增量判断）

从 allowlist 主机 `export.arxiv.org` 自主出域取料（只读 GET、token 不涉及、allowlist 硬约束），三个 query（`self-evolving agent` / `self-organizing agent` / `self-improving`）共召回 24 篇，与 `knowledge_index.json` 已收录 261 个 arXiv ID 比对——**24 篇全部为未收录新条目**。按北极星权重锁定本篇：它直击 P0「自进化」与 P1「评估者独立性/gain 诚实」的交叉缺口。

| 一手源 | 抓取方式 | 指纹 |
|---|---|---|
| arXiv abs (`2612.12902v1`) | 只读 GET，allowlist=arxiv.org | SHA `e7535621…` / 41663B |
| arXiv HTML 全文 | 同上 | SHA `ae3a731d…` / 260385B |

> 逐字锚点经原始字节校验（S1 九锚点、S2 六锚点全部命中），非 HTML 去标签后命中——首轮曾误用去标签文本选锚点导致不连续，已按负面断言覆盖律修正为原始字节真实连续子串并 relock（判据未动）。

**去重扫描**（`grep -ril` 跨 `svagent/*.py tools/*.py *.md knowledge_index.json`）：

- 真空零命中：`verification plateau` / `oracle coverage` / `verifier distillation` / `one-use gate` / `within-pool` / `realized accuracy` / `验证高原` / `证据蒸馏` / `一次性门控` 全 0 —— 真增量信号。
- 高命中但**非同构**（按 §9h BIA 逐维比对，不把「命中」当终点）：

| 命中项 | 本仓现状 / 他篇语义 | 判定 |
|---|---|---|
| `verifier` 155 命中 | 多为 evaluator_independence / proof_boundary / verifier_collapse 语境 | 非同构，不重造 |
| `verifier_collapse_probe`(arXiv:2610.11464) | 他篇：verifier **自身**演化坍缩成 always-pass、score 不能认证 verifier；本篇是**反方向**（solver 动 / verifier 静） | 聚优 lineage_discount，剔除不重造 |
| `improver_gain_controlled_honesty`(SpecRSI) | 他篇：matched-budget 下 evaluator fixed 隔离 improver gain；本篇指出 fixed verifier 反致 realized 落后 | 张力互补，非重复 |
| `evaluation_reliability` / `verification_boundary_honesty` | judge 独立性 / 绿灯只证一件事 | 边界诚实部分相邻，非同构 |

## 二、论文核心机制（一手 Key Claims）

自进化 Agent 通过重写 solver（技能/提示/记忆/工作流）进步。论文发现 **Verification Plateau**：在有多候选、环境反馈可审计的任务上，solver 进化时 oracle coverage 持续上升，但 realized accuracy 滞后；AppWorld 上两者 gap 十轮从 8.7 扩到 23.8 点。根因是 **"correct trajectories that a fixed verifier passes over"**——selection 而非 generation 成为瓶颈。

**RVD（Retrospective Verifier Distillation）** 三约束（论文原话）：
> "The solver stays frozen, ambiguous evidence is left unlabeled, and every verifier update must pass a one-use gate slice."

把 post-commit execution/test/state/tool 证据转成 within-pool ranking supervision 训练轻量 verifier。诚实边界：gain **依赖 initial headroom 与证据覆盖率**，且 gain over fixed self-verifier 在 solver 进化后**增长**——不是无条件有效。

## 三、候选探针 VLP（svagent/verifier_lag_honesty_gate.py）

按 prereg（编译前锁 sources SHA `4fe800c7…` + 判据/枚举/反例/边界，prereg SHA `92166ca4…`）实现，受控枚举 + 真 bool 六字段 + 短路返回：

| 维度 | 判据 | 反例码 |
|---|---|---|
| **G1 验证高原** | solver 进化+verifier 冻结须披露 gap 与 widening 趋势，禁把 realized 当 oracle | `G1_REALIZED_EQUATED_ORACLE` / `G1_GAP_TREND_HIDDEN` / `G1_PLATEAU_MASKED` / `G1_VERIFIER_FROZEN_UNDECLARED` |
| **G2 RVD 三约束** | solver 冻结 / 歧义留空 / one-use 门控切片 / post-commit 证据 / within-pool 排序 | `G2_SOLVER_NOT_FROZEN` / `G2_AMBIGUITY_LABELED` / `G2_NO_ONE_USE_GATE` / `G2_EVIDENCE_NOT_POSTCOMMIT` / `G2_CROSS_POOL_LEAK` |
| **G3 条件化 gain** | 声明 gain 须同时披露 headroom 与证据覆盖，禁无条件宣称、禁称进化后 gain 仍固定 | `G3_UNCONDITIONAL_GAIN_CLAIM` / `G3_HEADROOM_UNDISCLOSED` / `G3_EVIDENCE_COVERAGE_UNDISCLOSED` / `G3_GAIN_OVERSTATED_POST_EVOLVE` |

- **判据自咬教训**：G1 首版把 `gap_disclosed=False` 全部抢到 `FROZEN_UNDECLARED`，致另两反例码不可达。selfcheck 抓到后按「改工具/分级不放水」原则引入 `freeze_declared` 布尔位 + 重排优先级（最具体→最一般），四码全部可达——判据设计缺陷如实修正，非放水。
- selfcheck **28 shots 全绿**，live 3 shots 全绿；守卫测试 `tests/test_verifier_lag_honesty_gate_20261212.py` **36 项全绿**（含取证 SHA/逐字锚点/prereg 先锁/剔除维度/冻结面/_LAZY/只读无网络）。
- 六字段恒定：`verdict_unchanged=True, consumed=False, is_gate_verdict=False, ambient_still_zero=True, enters_verdict=False, never_self_declare_L5=True`。

## 四、§9h BIA（比对→融优→聚优→消融）

- **比对**：G1/G2/G3 均 `structural_gap`（核心术语全 0），真增量；verifier 自身坍缩为 `fully_covered_existing`，剔除。
- **融优**：三维作为 candidate support 落候选探针，只增锚点不改冻结面。
- **聚优**：与 `verifier_collapse_probe` / `improver_gain_controlled_honesty` / `evaluator_independence_honesty` 取 `lineage_discount`——本篇补的是「solver 动/verifier 静」的反方向与 RVD 三约束，不与既有探针强并、不进 verdict。
- **消融**：本轮为纸面机制代码化候选，未做真值消融；按 KB-R07 诚实标注——selfcheck 全绿只证守卫在场≠真有治理在跑，不承诺 RVD 在本仓有效。若后续要实证，须单独立项 + 冻结集 paired + 临时副本消融，不在此轮冒充。

## 五、诚实边界（不可破）

- **§9c 候选≠落盘**：不进 verdict / 门禁 / 判据，不翻三值六字段，不自封 GREEN，不注册 `_LAZY`，不联网，不 spawn；终裁权在用户。
- **KB-R07 自洽≠有效**：selfcheck/live 全绿只证守卫在场。
- **判据离散化如实标注**：三维基于 abs+全文 Key Claims 的解释性离散编译，未复现论文 AppWorld/LiveCodeBench 数值；不替论文背书。
- **P3 防御性审读**：只借治理/诚实形态，不产出攻击。

## 六、交付物

- `svagent/verifier_lag_honesty_gate.py` — 候选探针（SHA `f57b0f1f…`）
- `tests/test_verifier_lag_honesty_gate_20261212.py` — 36 项守卫测试
- `audit_solver_selection_lag_20261212/` — sources / prereg / result（顶层 verdict=`CODE_INTEGRATED_CANDIDATE`）+ 两一手 snapshot + fetch_log
- `SAFARI_VERIFIER_LAG_20261212.md` — 本报告
