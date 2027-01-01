# arXiv:2612.36912《Learning to Surpass》精研消融报告

- 审计目录：`audit_anchored_surpass_2612_36912_20261231/`；prereg SHA256 `fc9736dd…11eaca`（分析前锁）
- 一手源：`sources/abs_page.html` + `sources/paper.html`（arXiv v1，2026-12-22 提交，**NeurIPS 2026**，cs.AI/cs.CL/cs.LG）
- 论文：Gkountouras, Wang, Castelli, Kumar —— **Learning to Surpass: Training Tool-Using Agents with Anchored Feedback**
- 纪律：只读 GET 取文，未跑对方代码（RL 训练管线不可本仓复现），数字全为转述未复现；advisor-only

## 1. 论文命题与机制

**命题**：高质量示范只有最终结果、无中间工具轨迹时，主流做法（补全轨迹 imputation + 模仿学习）**结构上封顶于参考水平**——模仿的优化目标就是匹配参考。论文提出 **anchored comparative feedback**：不模仿参考计划，训练 agent 在对比 LLM judge 下**超越锚**，同时硬约束不妥协。

**机制三件**：
1. **锚定比较**：judge 对候选与锚同渲染对比（win/tie/loss，1–5 分派生）；同渲染中和表面偏差；训练时随机交换位置防位置偏差学习；
2. **硬门控奖励**：`R = C(τ)·(r_pref + r_rule)`——任一可验证约束失败，R=0，judge 偏好再高也无优化压力；**约束是不可协商的可行性门**，策略只在可行集内受优化，防止拿约束换 judge 偏好；
3. **偏差中和协议**：双序评估平均、训练 judge（Gemini）与评测 judge（GPT-4o/Claude）跨族隔离、judge 与锚渲染降长度/格式敏感。

## 2. 消融数据（转述，未复现；TripTailor 703 请求）

- **主结果**：Anchored GRPO 80.1% Final Surpass vs SFT（imputed traces）43.7%、基线 34.1%、Gemini-3.0-Pro teacher 52.6%——**4B 学生超过教师 27.5 点**；macro rationality 47.5%→94.5%。
- **模仿上限的直接实证**：SFT 的 LLM win rate 反而**低于基线**（39.5% vs 45.4%）——模仿输出趋同锚，严格 win 判据下只记 tie。
- **Table 2 消融拆解**（贡献分解）：
  | 配置 | Valid | RM win | 结论 |
  |---|---|---|---|
  | Final-plan-only SFT | **0.0** | 19.1 | 无工具轨迹连实体都落不了地——补轨迹模仿的执行面失败 |
  | Best-of-8 + 约束过滤 | 64.6 | — | 采样上限；**LLM rerank 随 N 增大反而降低 validity**（judge 不查约束）——无硬门控时主观选择破坏可行性 |
  | Anchored DPO | 64.2 | 57.5 | 同比较信号但离线 pairs，工具调用无直接学习信号 |
  | Constraint-only GRPO（去 judge） | 88.6 | 61.6 | 门+规则贡献 validity；**锚定比较的贡献恰是约束之外的部分**（RM win 61.6→67.7、Valid∧RM 54.5→62.0） |
- **增益来源分解**（4.5）：Final Surpass +46 点中，约束失败 53.3%→8.4% 是主因，偏好损失率基本不动（12.5%→11.5%）——**不是学会讨好 evaluator，是学会满足约束**；保留 87.1% 基线已解样本、转化 76.5% 基线失败样本（净 +323）；推理时不需 judge 也不需锚。
- **评估器鲁棒**（4.6）：held-out rubric（Paraphrased 用户中心改写 / Balanced 正交判据）下 win rate 全条件最高（Balanced 68.0% vs teacher 62.1%）；合成锚（Syn-Anchored）在正交 rubric 下迁移更差——**锚质量依赖声明**。
- **跨域迁移**（4.7）：TravelPlanner 1.1→5.6%（5 倍，该基准 Qwen3-8B/32B 近零分，规模不解决）；τ²-Bench retail 等 OOD 域亦增益——技能部分可迁移。
- **适用域**（4.8）：轨迹可得性 × 目标可规约性四象限，anchored comparative 只解决第四象限（outcome-only + 部分可规约）；无高质量参考/judge 不可靠/held-out 技能超训练奖励覆盖时退化，均显式声明。

## 3. BIA 逐维比对（6 维）——本仓覆盖面高，无实现层真缺项

| # | 论文机制 | 本仓对应 | 判定 |
|---|---|---|---|
| 1 | 超越型 vs 匹配型目标 | §8 shift-left 红绿见证（「只见到修复后通过不算检查」）正是超越型验收语义——摘除即失败=相对锚的区分力 | **fully_covered——独立收敛**（语义层面；本仓 §8 早于论文确立） |
| 2 | 硬门控奖励（约束不绿偏好分无效） | CAE4 R2 `hard_gate_separate_from_weighted_score`（fail=score_only_promotion/gate_mixed_in_score）+ §7.2「护栏是可持续迭代前提」+ PUSH 双闸门 | **fully_covered**——审读面+实践面均已收敛 |
| 3 | judge 偏差中和（双序/跨族/同渲染） | 两臂消融同渲染、held-out 差分、独立复核、judge/判据隔离（MemOrch 轮已核） | fully_covered |
| 4 | 锚质量依赖（合成锚迁移差） | KB-C2A-04 证据三级分级（abstract 级不冒充 full_text 级） | fully_covered |
| 5 | 适用域四象限+退化条件声明 | 各探针 docstring 诚实边界、NO_LIVE_INPUT 判据、MOP「无落点不适用」先例 | **partial——判据化为 KB 卡**（ALS-02） |
| 6 | GRPO/DPO 训练通路 | 本仓无 RL 训练环节 | **structural 不适用**——不建空转探针 |

**独立收敛证据两条**（1/2）：论文用 4703 请求的受控实验证明「匹配型目标封顶于锚、硬约束必须先于偏好」——与本仓 §8 和 §7.2 无交集长出同一条纪律。特别有价值的是 Table 2 的「LLM rerank 随 N 增大反而降低 validity」：**无硬门控时，主观偏好选择主动破坏硬约束**——这是「护栏优先」的最强外部实证。

## 4. 落地

- **KB 判据卡两条**（`kb_writeback_candidates.json`）：KB-EXT-ALS-01 超越型目标判据（匹配型只证无回归、超越型才证检查有效；偏好增益在约束不绿时不计入）+ KB-EXT-ALS-02 适用域四象限卡（新判据先定位象限、显式声明退化条件与数据面依赖）。
- **写回状态：BLOCKED_BY_GUARD，如实上报**——writeback_tx 守卫要求 authorization-ref 形如 `user-裁定-YYYY-MM-DD-<主题>`（写 KB 是治理动作须用户裁定溯源）。该守卫属 §10.2「护栏本身」，不属被解除的操作性闸门；按 AGENTS-EVO-001 §3 不自行放宽。判据卡全文已在本目录候选文件中，**用户一句话裁定（同意/修改/拒绝）即可执行**。
- 无新探针：按 prereg 假设 4，BIA 未发现实现层真缺项，不造空转探针。

## 5. 限制与诚实边界

- 未复现论文任何数字（RL 训练管线不可确定性复现）；本仓无训练环节，机制映射为语义级；报告结论「覆盖面高」基于 2026-12-31 现场勘察（CAE4/shift-left/KB-C2A-04 均为在位模块一手核验）。
