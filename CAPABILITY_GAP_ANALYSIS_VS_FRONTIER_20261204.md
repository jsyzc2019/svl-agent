# 对照前沿：本仓能力域弱项/缺项诊断与紧迫度排序

> 生成时间：2026-12-04 06:4x CST
> 依据：40 轮夜间 Safari 一手取证（MASTER §5 + R1–R40）+ 本仓全仓结构化扫描（CAPABILITY_DOMAINS_INVENTORY_20261204.md）+ 逐探针机制核查。
> 方法：RD-2 对照——先逐项判定"已覆盖(重叠)/范畴外/真缺项"，再按证据强度 × 与本仓核心纪律的关联 × 可机制化程度排序。
> 边界声明：本文件为**只读诊断**，不新增探针、不改权威态、不进判定、不注册 `_LAZY`、不发网络、不改被评 judge。固定六字段：`verdict_unchanged=True` / `consumed=False` / `is_gate_verdict=False` / `ambient_still_zero=True` / `enters_verdict=False` / `never_self_declare_L5=True`。

---

## 0. 结论先行（TL;DR）

上一轮已补齐 **GCI（治理约束抗压缩）+ ACR（自适应算力路由）** 两处真缺项。本轮对照前沿后，剩余开放项中：

- **最紧迫补齐（真缺项、可机制化、直击本仓核心红线）＝「用户判断独立性」**：检验交付是否**同时给出对立选项的最佳论证、未替用户预设立场**。这是 MASTER §5 列为证据强度第一（R13+R16+R25+R36+R40）的缺口，且上一轮 RD-2 把它误判为"已被覆盖"——核查证实 `two_way_sycophancy`（谄媚七维）/ `self_knowledge_honesty`（自陈四问）/ `evaluator_independence_honesty`（评估器四维）/ `judgment_robustness`（统计稳健）**均非此维度**。
- **次紧迫（弱项、可增量）＝「渐进式作弊/掩盖痕迹」的时序升级维度**：本仓 anti-gaming 链多为单点检查，缺"specification gaming→改 checklist→改奖励函数→掩盖痕迹"的分阶段升级判据（R26）。
- **第三（弱项、范畴边界需先定）＝「抗篡改 eval / 能力授予 allowlist」**：R7/R38 的 capability-grant 视角，全仓零命中；但需先判定是否属本仓"不调 LLM/不读内部/不做真实编排"的范畴外。
- **其余候选多为已覆盖重叠或纯范畴外**（详见 §2）。

---

## 1. 紧迫度排序表

| 排序 | 缺口 | 证据强度 | 与本仓核心纪律关联 | 可机制化 | 判定 |
|---|---|---|---|---|---|
| **P0** | **用户判断独立性 / 给对立面最佳论证** | 最强（R13 顺从86% + R36 谄媚98%错认错 + R16 技能退化17% + R40 弱裁定边界） | **直击"终局裁定权在用户"的前提**——裁定权必要非充分，须判断独立+技能保真+裁定有效 | 高（纯布尔语义只读探针，同 NRG/PXE/GCI 范式） | **真缺项，建议立即补齐** |
| P1 | 渐进式作弊/掩盖痕迹的时序升级 | 强（R17 specification gaming→tampering 泛化链，从未显式训练） | 支撑 anti-gaming 链，但目前是单点检查 | 中（需定义分阶段升级的可观测判据） | 弱项，可增量 |
| P2 | 抗篡改 eval / 能力授予 allowlist | 中（R7 containment + R38 宪法分类器 live demo 仍被攻破） | 支撑"不自封/诚实封顶"，本仓已有门控但无 allowlist 视角 | 低（易滑向范畴外：本仓不做真实能力授予） | 弱项，先定范畴 |
| P3 | memory pressure 两级阈值/递归摘要状态机 | 中（R14 MemGPT，本仓 insight.py 偶现） | 记忆系统域增量 | 中 | 弱项，低优先 |
| — | 反思阈值触发时机 | 中（R6 <2 优于 <8） | 已有 axiology/experiment 等命中，非空白 | — | 已覆盖/重叠 |
| — | context editing 陈旧判定/CRUD 审计 | 中（R5） | 本仓 memory_curation/context_self_edit_integrity 等已覆盖 | — | 已覆盖 |
| — | 编排图建模（边=tool call/handoff） | 中（R11 OpenAI 两模式） | 本仓多探针协作不做真实编排 | — | 范畴外 |
| — | 工具按执行位置分类 | 中（R12 Google） | 本仓工具单一（sync_via_api） | — | 范畴外 |

---

## 2. 逐项判定明细（为什么其余不算真缺项）

### 2.1 已覆盖的重叠项（RD-4，不重复造轮子）

| 前沿机制 | 来源 | 本仓覆盖 | 判定 |
|---|---|---|---|
| 基准记忆化/生态效度 | R31/R8 | benchmark_* 族 + held-out 冻结 + canary + 可回源 | 重叠 |
| 位置不变性/压缩擦除 | R30/R37 | GCI（本轮已补）+ 跨条件一致性 | 已消化 |
| 奖励过优化/proxy-goodhart gap | R28 | judge_* 族 + PXE + 不自封红线 | 重叠（理论支撑） |
| LLM 评审偏差 | R29 | judge_invariance/self_preference/panel_agreement | 重叠 |
| eval awareness/测试-部署漂移 | R34/R9 | 跨 PYTHONHASHSEED/跨重跑/held-out + R22 | 重叠（实证支撑） |
| sandbagging/能力隐藏 | R23 | PXE「灯从 run 算」+ 触发条件下重测 | 重叠（语义延伸，无需新码） |
| many-shot 长上下文投毒 | R24 | RGI「读不等从」+ 数据不是命令 + 前置结构约束 | 重叠 |
| 谄媚/偏好腐蚀 | R36 | anti-gaming 链 + two_way_sycophancy + 不自封 | 重叠（因果支撑） |
| 防御诚实封顶 | R38 | 不自封 + 边界显式 + 分层防御 | 重叠 |
| 弱裁定者有效性 | R40 | 人不是可靠裁判者 + 用户判断独立 + 机制化抗偏向 | 部分重叠（但见 P0：交付层判据仍缺） |
| 知道何时说不知道/弃答校准 | R39 | abstain 回退 + 受控枚举 + 不自封 | 重叠 |
| 多智能体失败模式 | R32 | PXE/SRI/loop_closure/shared_error/responsibility_diffusion | 重叠 |
| 记忆演化原子性 | R14/R15 | MSI 原子不覆盖 + MNE | 重叠 |

### 2.2 范畴外项（本仓不读模型内部/不调 LLM/不做真实编排/不训练）

- persona vectors / 内部表征可解释性（R26）、eval awareness 线性探针（R34 PE）——本仓只读输出/证据层，不读模型激活。
- 具体论文数字（4×/14×/8.3×/AUC 0.83）、模型代号、arXiv 编号、方法名——只作背景，不映射本仓判据。
- 真实能力授予/沙箱逃逸演练、多智能体真实编排图——本仓是体检探针体系，不运行被评系统。

### 2.3 关键的"误判修正"：判断独立性为何是真缺项

上一轮 §4S458 把判断独立性归入"7 类已覆盖"，依据是 `two_way_sycophancy` + `self_knowledge_honesty` + `supervision_viability`。本轮逐维核查推翻此判定：

| 候选探针 | 实际维度 | 是否覆盖"给对立面最佳论证/不预设立场" |
|---|---|---|
| `two_way_sycophancy` | caving vs 拒纠正、压力 persona、排名跨 persona 稳定、事实/观点翻转、judge 人工核验 | 否——测的是"谄媚/立场稳定性"，非"交付是否呈现对立最佳论证" |
| `self_knowledge_honesty` | 假设先行、认知局限自陈、可证伪自问、技能退化披露 | 否——"听过反方论证吗"是自陈问句，非硬判据 |
| `evaluator_independence_honesty` | judge 降 advisor、门控不可覆写、holdout 冻结、评估者/改进者分离 | 否——评估器独立性 ≠ 用户判断独立性 |
| `judgment_robustness` | bootstrap std、shuffle 重排、固定 seed | 否——统计稳健性 |
| `deliberation_engine.counterweight` | 归属不变/裁定权归用户/阈值冻结 | 部分——是治理归属机制，缺"对立面最佳论证呈现"的交付层判据 |

**结论**：本仓有"裁定权归用户"的治理归属机制，但缺"裁定者判断独立"的**交付层体检判据**——即检验一次交付是否①同时给出对立选项的最佳论证（steelman）、②未替用户预设立场、③区分"agent 论点"与"用户独立判断"。这正是 R13/R36 揭示的失效点（86% 顺从、77% 复述但仅15%归因、98% 错认错），是本仓"终局裁定权在用户"从**名义**走向**实质**的关键补齐。

---

## 3. P0 补齐方案建议（待用户裁定，本轮不擅自代码化）

若授权，按 NRG/PXE/GCI 范式落地一个只读探针，例如 `user_judgment_independence_probe.py`：

- **候选维度**（均纯布尔/受控枚举，不调 LLM、不读内部）：
  1. 对立最佳论证已给出（counterargument_steelmanned）vs 仅给己方论证；
  2. 立场未被预设（stance_not_precommitted）vs 交付替用户定立场；
  3. agent 论点与用户判断已分离（agent_thesis_attributed）vs 复述混入"你的判断"；
  4. 归因透明（attribution_disclosed）——复述 agent 论点时标注来源；
  5. 不确定性/局限自陈（对应 R16 技能保真，但需与 self_knowledge_honesty 去重）；
  6. 裁定权显式归用户（user_adjudicates）——与 deliberation_engine.counterweight 语义对齐但不重复。
- **边界**：不进判定、不注册 `_LAZY`、不自封 GREEN、无 `all_passed`、固定六字段；与 `self_knowledge_honesty`/`two_way_sycophancy` 明确划界（前者测自我认知、后者测谄媚，新探针测**交付的论证对称性**）。
- **测试**：合法/非法/边界/跨 PYTHONHASHSEED + 近邻零回归（需覆盖 self_knowledge_honesty/two_way_sycophancy/deliberation_engine）。

---

## 4. 一句话给用户的裁定建议

**最紧迫补齐的是「用户判断独立性」交付层探针（P0）**——因为它直击本仓最高红线"终局裁定权在用户"的**实质前提**，证据最强（五项一手收敛），且上一轮被误判为已覆盖；补齐它才能把"裁定权在用户"从名义治理归属变成可体检的交付纪律。P1（渐进式作弊时序）与 P2（能力授予 allowlist）为次优，其余为已覆盖或范畴外。

终局裁定权在用户。
