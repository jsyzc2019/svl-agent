# Terminal-RSI 机制代码化借鉴报告（§4S632）· 2026-12-12

## 0. 用户请求与范围

用户 2026-12-12 要求"请精研并借鉴"：**Terminal-RSI 论文原文**（arXiv:2610.22192v3）+ **开源代码与训练配方**（github.com/jyyang26/Terminal-RSI）。

长期约定：借鉴须**机制代码化而非纸面映射**；已覆盖/部分覆盖项须走 **BIA（比对/融优/聚优/消融）**，不得简单宣称覆盖；内核层不联网。

Terminal-RSI 核心（论文 §2）：面向终端智能体的递归自改进——**RSR 递归自重写**（验证轨迹→actor-only 监督）+ **RPR 递归策略精修**（继承 critic 的 PPO），交替五阶段 `Base→RSR-1→RPR-1→RSR-2→RPR-2`。三大技术支柱：**TB-GAE**（turn 级信用分配）、**FDR**（家族稠密奖励）、**SPR**（成功优先奖励），配 **Warm-up Critic + 递归 critic 交接 + 阶段化学习率**。

## 1. 一手取证（先锁 SHA，全程零改）

| 源 | 类型 | SHA256（10位） | 说明 |
|---|---|---|---|
| 用户逐字 prompt | text_normalized | `cb56f7cd6e` | 论文/代码两 URL 逐字落盘 |
| arXiv abs 页 | binary_exact | `570f989e27` | 标题/作者/摘要全文/提交历史 |
| arXiv HTML 全文 | binary_exact | `a038335905` | §2 方法、公式(5)-(13)、§3 实验、§4 局限 |
| 官方 README | binary_exact | `a2247bf4e9` | 方法/配方/结果/RSR 未开源声明 |
| partial_reward.py | binary_exact | `e7654ee1b1` | FDR/SPR 奖励实现 |
| tb_gae.py + config | binary_exact | `bd2c11048d`/`725b5777bf` | TB-GAE 主实现 + CLI flags |
| RPR-1/RPR-2 yaml | binary_exact | `6818c31b39`/`f27e589a0e` | 学习率/critic-only/TB-GAE 配置 |
| 官方 CPU 测试 ×2 | binary_exact | `6b2f81f530`/`450fc9432c` | 奖励阈值/TB-GAE 数学断言 |

`sources.json` SHA `c99bd499…`、`prereg.json` SHA `e68d3b5d…` 均**先于代码**锁定。`paper_v3.pdf` 直取 6.3MB 不完整（xref 缺失，`pdftotext` 报 "Couldn't find trailer dictionary"），弃用并以 abs+HTML 全文 binary_exact 为准，如实标注非放水。

**论文/代码双源交叉核对的关键公式**：
- FDR：`D_f = q_0.90(N|family)`（fallback 82，范围 1–795），`R_FDR = passed / D_f`，**unbounded above**；
- SPR：`R_SPR = S + C·P/(P+D'_f)`，`0 ≤ R_SPR < 2`，**每个 fail < 1、每个 success ≥ 1**，无有效 CTRF 退化严格成功；官方测试 `test_fdr_is_unbounded_and_can_rank_failure_above_success` 实证 FDR 单独会让失败排名高于成功；
- TB-GAE：`(Γ,Λ)=(1,1)` 同 turn / `(γ_turn,λ_turn)` 跨 turn；observation 只条件化 value 非递归节点；非终止尾需显式 bootstrap + continuation；跨 B 个 turn 边界衰减 `(γ_turn λ_turn)^B`，与文本长度无关；
- critic：1 epoch warm-up（actor 冻结）→ 每 RPR 阶段 joint 前 **4 次 critic-only** → actor lr `5e-7→1e-7` 递减、critic lr 固定 `1.5e-5`。

## 2. BIA 覆盖度盘点（比对/融优/聚优/消融）

探索结果现场核验——先确认被引用文件与函数真实存在（自洽≠有效）；首次 Glob 因 limit 截断，实际文件均在。

| 机制点 | 本仓已有判据 | 覆盖 | 本轮处理 |
|---|---|---|---|
| RSR② leakage screening | `benchleaking_honesty` / `backtest_integrity` / `alphalab_research_gate` | 完全 | 借用，不重造 |
| protected verifier / 严格完成 | `verifier_collapse_probe:check_anchor_guards/check_locked_test_set/check_score_cannot_certify` | 完全 | 借用，不重造 |
| family-specific 信号 | `contrastive_debias_probe:check_family_specific` | 部分 | 借用（有信号无 divisor） |
| 严格/部分 credit 分离 | `policy_harness_coevo_gate:check_g2`（ΣÃ=Ag） | 部分 | 借用（有结构无硬边界） |
| 五阶段迭代/无人工重组 | `rsi_attribution_probe` + `evolution_frameworks_gate:check_h2` | 部分 | 借用（有迭代无色序链） |
| FDR 家族除数 D_f=q0.90 + SPR 硬边界 fail<1≤success | 全仓无 family divisor / 阈值边界判据 | **真空缺** | **代码化 D1** |
| TB-GAE turn 时钟 + observation 非递归 + 非终止尾 bootstrap | 全仓无 turn 级衰减判据 | **真空缺** | **代码化 D2** |
| critic 递归交接（warm-up→继承→4次校准→lr 递减） | 全仓无 critic 继承/校准判据 | **真空缺** | **代码化 D3** |
| RSR 验证重写链（fresh executed + actor-only + terminal verifier） | 有同类语义部件无专名链 | 部分/真空缺 | **聚优 D4** |

**消融论证**：FDR 消融 SPR → unbounded（失败可排名高于成功，官方测试实证），故探针把 `reward_scheme=FDR_ONLY` 判 D1_GAP 不做豁免；TB-GAE 消融 turn clock → 退化为文本长度驱动衰减；critic 消融校准/继承 → value drift；验证链消融 fresh execution → 未执行轨迹当监督。四维合取才对应论文"每阶段固化已发现行为、从局部修补推进到严格验证"。

## 3. 机制代码化（真增量，非纸面映射）

`svagent/terminal_rsi_gate.py`：统一受控边界探针（TRSI），四维 `check_d1/d2/d3/d4`，各有受控枚举 + 真 bool + 反例码，`audit()` 按 D4→D3→D2→D1 短路取首红，verdict 恒 `GAP_INCONCLUSIVE`。

| 维 | 对应机制 | 判定骨架（关键约束） |
|---|---|---|
| D1 | FDR/SPR 奖励校准 | family_divisor_scoped 必需；FDR_ONLY 判 unbounded 缺陷；SPR 要求 success_dominates + STRICT_VERIFIED（非 DECLARED/PARTIAL）；无 CTRF 退化严格成功 |
| D2 | TB-GAE turn 信用 | 拒绝 text_length_decay 与 observation_as_node；跨 turn 必须 decay_applied_cross_turn；termination 零后继不查不存在 turn；非终止尾需 bootstrap+continuation |
| D3 | critic 递归交接 | critic 非 RESET/UNINITIALIZED；4 次 critic-only 校准且 joint 在其后；actor lr DECREASING、critic lr 恒定 |
| D4 | 验证重写链 | rewrite_fresh_verified + actor_only 保留 critic + strict_success_verified；五阶段枚举有序；除 BASE 外每阶段 consolidate prior |

边界：不进 verdict/门禁、不翻三值六字段、不自封 GREEN、不注册 `_LAZY`、不定义 `live_regression`、内核不联网不 spawn；**不实现任何在线 RL 训练栈**（PPO/Megatron/SGLang/Harbor 均不碰），只代码化可验证边界。是否采用进任何路径终裁权在用户。

## 4. 真跑证据

| 项 | 结果 |
|---|---|
| TRSI selfcheck | 54/54 全绿 |
| TRSI live | 11/11 全绿，audit first_red=NONE |
| 守卫测试 | 65 passed |
| 证据链自洽 | sources/prereg/result 四项 SHA 双向匹配，prereg 未改 |
| 冻结面/三值 | b030e858/fe56291b/5f7a2584/0f3ccb13/账本 b7a34ffd 零漂移 |

## 5. 诚实自咬

1. 首轮 `prio_d4_over_d3` 又把 subject 原表误喂 audit 的 d3 参数（缺 `code` 字段）→ 红；改为喂 `check_d3()` 结果后 54/54 绿，**不放水**。与前几轮同型坑，已再次确认。
2. `test_06` 断言了 prereg 中不存在的字面串 `gamma_turn*lambda_turn` → 改为实际存在的 `(gamma_turn,lambda_turn)` + `Gamma_j Lambda_j`；prereg 已锁不改测试对象。
3. `test_94` 自造 handoff 哈希算法（`split` 前 2400 段）与权威口径不符 → 改用仓库统一 `splitlines(keepends=True)[:2400]` 拼接口径，不改冻结面。
4. PDF 直取不完整，弃用并如实标注；论文/代码公式以 abs + HTML 全文 + 官方源码/测试四源交叉核对。

## 6. 边界与终裁

- §9c 候选≠采用：本探针编的是四类边界条件**候选**，可运行≠进任何判定路径。
- KB-META01 存在≠有效性 / KB-R07 selfcheck 全绿≠有效：全绿只证明边界被正确编码，不宣称 Terminal-RSI 方法或本仓更健康。
- 本仓非 RL 训练系统，只取"可验证的奖励数学/turn 时钟/critic 交接/验证链"边界，不复制训练栈。
- 终裁权在用户。
