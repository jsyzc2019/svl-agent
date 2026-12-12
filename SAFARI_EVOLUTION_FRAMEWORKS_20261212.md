# Agent 自进化四框架机制代码化借鉴报告（§4S631）· 2026-12-12

## 0. 用户请求与范围

用户 2026-12-12 提供公众号「图灵AI进化论」三张信息图 + 文字，要求"请阅读并借鉴"四框架：**Harness² / Evo² / RRSI / OO-Harness** + 三心法（分层解耦/聚合决策/换检验泛化）+ 终局公式（Loop 加速 × Graph 刹车）。

长期约定：借鉴须**机制代码化而非纸面映射**；已覆盖/部分覆盖项须走 **BIA（比对/融优/聚优/消融）**，不得简单宣称覆盖；内核层不联网。

## 1. 一手取证（先锁 SHA，全程零改）

| 源 | 类型 | SHA256（8位） | 说明 |
|---|---|---|---|
| 用户逐字 prompt | text_normalized | `8d1593ff` | 四框架/三心法/公式逐字落盘 |
| 图1 四框架总览 | binary_exact | `4bc1c05e` | PNG 1024×1365，原始字节锁 |
| 图2 三心法详解 | binary_exact | `0d8800cf` | PNG 1024×1365，原始字节锁 |
| 图3 速查表+公式 | binary_exact | `8109d018` | PNG 1024×1365，原始字节锁 |

`sources.json` SHA `6dbe71e5…`、`prereg.json` SHA `b67afa92…` 均**先于代码**锁定；图片锚点仅作图面核对，不采信信息图自述数字为普遍规律。

## 2. BIA 覆盖度盘点（比对/融优/聚优/消融）

逐框架比对本仓已有同构判据（现场核验文件与函数真实存在，不轻信探索摘要）：

| 框架机制点 | 本仓已有判据 | 覆盖 | 本轮处理 |
|---|---|---|---|
| Harness²① 冻结下从 Trace 挖错点 | `sim_framework_analysis.py:run_all`(S1 weights_frozen) | 完全 | 借用，不重造 |
| Evo²② 只挑让 Harness 变好的经验 | `improver_gain_controlled_honesty.py` + `policy_harness_coevo_gate.py:check_g1` | 完全 | 借用，不重造 |
| Evo²③ 核对真被执行(not performative) | `policy_evolution_grounding.py` + `online_repair_honesty.py` | 完全 | 借用，不重造 |
| RRSI① 提议端+选择器端双端约束 | `evaluator_independence_honesty.py` | 完全 | 借用，不重造 |
| RRSI② 换验证/留出集重测 | `transfer_holdout.py:check_transfer` + `backtest_integrity.py` | 完全 | 借用，不重造 |
| RRSI③ 防换套题翻车(刷分/泄漏) | `benchleaking_honesty.py` + `scoring_integrity.py` | 完全 | 借用，不重造 |
| Harness²②③ 分层优化 + 多 Trace 汇总裁决 | `mechanism_increment_isolation` / `judge_reliability_aggregation` 部分覆盖 | 部分 | **融优**：编成 H1 决策链 |
| Evo²① 四段经验当教材训改进器 | `improvement_memory.ImprovementRecord` 有 Predicted↔Observed 未显式闭环 | 部分 | **聚优**：编成 H2 决策链 |
| OO-Harness 封装/继承/多态 + 基础/专有/Router | 全仓 grep **无** OOP 架构解耦专名判据 | **真空缺** | **代码化**：编成 H4 决策链 |
| 三心法 + 终局公式贯穿 | 无把四者编成单一受控决策链的探针 | **真空缺** | **代码化**：四维合取 |

**消融论证**：消融任一维即失一轨——无聚合裁决→单条极端 Trace 带偏；无质量门→退化经验进教材；无双端刹车→换集翻车；无 OOP 路由→每类场景各建 Harness 架构臃肿。四维合取才对应"一个加速一个刹车"。

## 3. 机制代码化（真增量，非纸面映射）

`svagent/evolution_frameworks_gate.py`：统一受控决策链探针（EVO-FW），四维 `check_h1/h2/h3/h4`，各有受控枚举 + 真 bool + 反例码，`audit()` 按 H4→H3→H2→H1 短路取首红，verdict 恒 `GAP_INCONCLUSIVE`。

| 维 | 对应框架 | 判定骨架（关键约束） |
|---|---|---|
| H1 | Harness² | 模型冻结 + Trace 挖错点；通用变量层/领域知识层分离且固定一层调另一层；多 Trace 汇总全局裁决 + 单条极端限权 |
| H2 | Evo² | 假设-分析-修正-结果四段当教材；只留正增益经验；核对真落地(非 performative)；抽象 meta-skill 供迁移 |
| H3 | RRSI | 提议端+选择器端双端约束；改动留痕；换 holdout 集重测；换集不崩 |
| H4 | OO-Harness | 封装/继承/多态三特性（非声明式）+ 基础 Harness/少量专有 Harness/Router + 基础优先专有次之 |

边界：不进 verdict/门禁、不翻三值六字段、不自封 GREEN、不注册 `_LAZY`、不定义 `live_regression`、内核不联网不 spawn；是否采用进任何路径终裁权在用户。

## 4. 真跑证据

| 项 | 结果 |
|---|---|
| EVO-FW selfcheck | 52/52 全绿 |
| EVO-FW live | 9/9 全绿，audit first_red=NONE |
| 守卫测试 | 62 passed |
| 证据链自洽 | sources/prereg/result SHA 双向匹配，prereg 未改 |
| 冻结面/三值 | b030e858/fe56291b/5f7a2584/0f3ccb13/账本 b7a34ffd 零漂移 |

## 5. 诚实自咬

1. 首轮 selfcheck 6 项红：`audit()` 被误喂 subject 原表（缺 `code` 字段）→ `first_red=NON_DICT`；改为喂 `check_*` 判定结果后 52/52 绿，**不放水**。
2. `live()` 同步修正同一处 audit 入参错误，9/9 绿。
3. QUICK 因本轮新增文件未重建 manifest 而 RED（预期），重建后回绿。

## 6. 边界与终裁

- §9c 候选≠采用：本探针编的是四维决策链**候选**，可运行≠进任何判定路径。
- KB-R07 自洽≠有效：52/52 只证守卫在场，不宣称系统更健康。
- 信息图"越做越好/越跑越偏"是目标叙事；本仓只把其可证伪的边界条件代码化，不采信自述增益数字。
- 四框架是否组合采用、以何顺序进任何路径，终局裁定权在用户。
