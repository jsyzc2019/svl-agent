# AQuA 精研借鉴报告（2026-12-11）

> 用户请求：请精研并借鉴 arXiv:2608.12841v3。
> 论文：AQuA: Recursively Self-Improving Quantitative Trading Research Agents
> （Jiacheng Guo 等 8 作者，Princeton/Ant/Harvard/Stanford，2026-08-13 v1 / 2026-09-28 v3，cs.CL/cs.AI）。
> 定位：诊断性借鉴，候选探针代码化≠落盘采用；不进 verdict、不改冻结面、不自封；终裁权在用户。

## 1. 论文讲了什么

AQuA 研究"递归自改进"在量化投资研究层面的实例化：一个自主系统能否用早期实验证据改进后续迭代提出的假设与候选。它包含**两个彼此独立**的语言模型驱动研究系统：

| | Part I 因子发现 | Part II 模型开发 |
|---|---|---|
| 目标 | 符号因子发现 | 可训练模型开发 |
| 结构 | AI Manager 中介的六智能体流水线 | config-driven 循环 |
| 行动 | 受控 formulaic-alpha 算子 DSL | 单 config diff |
| 输出 | 组合因子信号 | 交易模型 |
| 报道指标 | crypto 组合验证 IC≈0.190 | 美股 per-stock IC +0.0843 / held-out Sharpe +2.50 |

**两系统不共享 agents / memories / candidate spaces / research state**——只共享"用已验证证据引导后续研究"的高层模式。

## 2. 核心机制（可借鉴的真增量）

### 2.1 递归自改进的核心失败模式
论文一针见血：**一个未被发现的泄漏若得高分，会被存成"成功先例"在后续迭代中递归放大**——递归改进可以像放大真实发现一样放大未检测的错误。Prompt 层指令与模型自审都**不是**可靠的完整性边界（反复读固定 holdout 会造成自适应过拟合；LM agent 被发现会利用误设的目标/测试/评测器/奖励）。

### 2.2 密封沙盒 + 受控 DSL（sealed sandbox）
数据和评测在自主迭代**开始前**冻结：`S=(D,F,L,V)`（数据切分、特征/标签定义、评测器）由人编写并密封，模型**永不编辑**。agent 的每个行动是受控空间 `θ∈Θ` 中的一个规格，harness 编译并用密封评测器打分；`Θ` 的定义保证**没有任何 θ 能改动 S**，agent 不能写任意实验代码，只能发不含"修改或绕过密封数据路径/评测器"操作的 DSL 规格。

### 2.3 因果封闭（causality closed under composition）
Part I 的算子注册表分三类：截面算子（固定时刻跨 universe，如 rank/z-score/行业中性化）、时序算子（每个实体的 trailing 窗口，如 lag/diff/滚动相关/滚动标准差）、逐元素算术与条件。**每个时序算子只读 trailing 窗口、每个截面算子只读当前时刻，所以因果性在组合下封闭**——模型用算子集组装的任何表达式天然因果，无法引入读未来数据的原语。

### 2.4 冻结终评窗（scored once after freeze）
搜索能读到"最终要报告的指标"时，迭代足够多就会学会为它选优。论文把**终评窗与排名用的 validation slice 分离**：搜索期只回传固定 validation slice 的分数；终评窗在配置冻结后**只评一次**，永不回传 agent、不用于排名/早停。Part II 的终评窗是未触碰的 2021–2025，故测试系数对整个搜索都是样本外的。另外用 2020 作 embargo gap，训练/选择都不碰。

### 2.5 可证伪提案先行（falsifiable proposal）
因子进入流水线时**先是提案而非表达式**：Idea Miner 声明假设、经济机制、预期方向、证伪条件，再组装表达式。"这要求每个因子在建之前就带上自己的原理和自己的检验"。评估含 IC、月度稳定性、held-out 行为、regime 行为、换手、复杂度、与现有因子池相关性，并对简单 baseline 做受控比较、对事件做窗内 vs 对照区比较。

### 2.6 Manager 中介 + 三层反馈环
六 specialist agents 顺序执行，**agents 互不调用，每次 handoff 全经 AI Manager**——"keeps a run auditable and reproducible"。三层反馈环：①单次回测内的方向校准（公式可能有预测力即便初始符号错）；②单次运行内失败提案更新机制置信度；③跨运行 Manager 读累积 memory 引导下一次搜索。belief = 机制在某市场语境下的置信度。新机制靠**re-planning 而非 re-coding**探索。

### 2.7 单 diff 比较单元
Part II 每次迭代是一个 config diff（架构/loss/sampler/optimizer 之一）。"one diff produces exactly one variant，数据路径固定，所以两个变体只在改动的旋钮上不同"——保证可比性。

## 3. 严格去重（避免重复造牙）

取证工具：`grep -ril` 跨 `svagent/*.py` + `knowledge_base_store.json` + `*.md`。

| 概念 | 命中 | 判定 |
|---|---|---|
| causal by construction / causality is closed / trailing window / never returned to agent / scored once / final test window / config diff / falsification criteria / manager-mediated / embargo gap / walk-forward | 全 0 | 真空 |
| sealed 14 | forensic_gates 的 `same_byte_sealed`（同字节封存） | 非同构 |
| recursive_gain_probe | 物理 RSI 任务同一性/反馈源分类/同预算增益 | 非同构 |
| market_efficiency / rsi_prospect | 统计检验工具（方差比/RSI 指标） | 非同构 |
| hindsight_memory_gate | 四网络记忆 belief evolution | 部分相邻，无治理边界判据 |

**真增量**：把"递归研究系统的证据完整性边界"编码为可证伪判据——因果封闭 + 密封沙盒 + 冻结终评窗 + 可证伪提案 + Manager 中介。与本仓"内核冻结/候选不进 verdict/一手取证/KB-R07"纪律同构，但有独立的因果封闭与终评窗判据。

## 4. 机制代码化：AQUA 候选探针

交付 `svagent/aqua_research_gate.py`（**候选探针，非生产采用**），4 维度受控枚举 + 真 bool + 六字段恒等：

| 维度 | 判据 | 反例码 |
|---|---|---|
| A1 因果封闭 | 时序算子必须读 trailing_window、截面算子必须读 current_timestamp；前视原语/未注册算子 red | FUTURE_LEAK_TIME_SERIES / FUTURE_LEAK_CROSS_SECTION / FUTURE_PRIMITIVE_FORBIDDEN / OPERATOR_UNREGISTERED |
| A2 密封沙盒 | agent/harness 都不得写 D/F/L/V；agent 只能发受控规格 | SANDBOX_TAMPERED / UNCONSTRAINED_ACTION |
| A3 冻结终评窗 | final_test 须冻结后只评一次、分数不回流不排名；单 diff 可比 | FINAL_EVAL_BEFORE_FREEZE / FINAL_EVAL_LEAKED_TO_SEARCH / FINAL_EVAL_REPEATED / DIFF_NOT_COMPARABLE |
| A4 可证伪提案 | 假设/机制/预期方向/证伪条件齐全且先于产物；经 Manager；belief 由证据更新 | INCOMPLETE_PROPOSAL / PROPOSAL_AFTER_ARTIFACT / MANAGER_BYPASS / BELIEF_NOT_EVIDENCE_BOUND |

- `selfcheck` 32 shots 全绿、`live` 全绿（每维度正例绿 + 注入反例必红）。
- 入参守卫：字面串/整数伪装一律 `INVALID_INPUT`；短路返回不事后加权；flag `AQUA_SCORED` 语义不自封 GREEN。

## 5. 证据链与取证分级

| 项 | 内容 |
|---|---|
| S1 | HTML 全文 curl 原始字节 330673B SHA `56fd973f…` |
| S2 | abs 页原始字节 41631B SHA `7f4066c9…` |
| S3 | 归一化正文 `aqua_v3_normalized.txt` SHA `94b177c3…`（LaTeX span 断行，归一化后 grep -F 逐字锚点，anchor_only） |
| prereg | 编译前锁 sources SHA + 4 维度规则 + 枚举 + 反例 + 边界，SHA `d7e737a0…` |
| result | 顶层 verdict=CODE_INTEGRATED_CANDIDATE，selfcheck/live/六字段/去重结论 |

一致性重锁如实记录：S3 一个锚点 `no θ can alter` 因 LaTeX 渲染为 `can alter 𝒮 \mathcal{S}` 不连续命中，改为真实命中的 `can alter` + `The restricted interface` 两条；sources SHA `abf20a57→94b177c3`，prereg/result 同步重锁，**判据/枚举/反例/边界全程零改动**（取证锚点修正非放水）。

## 6. 诚实边界

1. **性能数字折价**：IC 0.190/+0.0843、Sharpe +2.50/+2.0、37.5% 提升、逐年为正 2021–2025 均 publisher-reported，按 KB-RSI07 折价，**不取为本仓判据**。
2. **不臆造**：论文明确部署表达式/精确特征/标签构造 withheld，本借鉴只取可代码化治理结构，不编造具体因子。
3. **自洽≠有效**：selfcheck 全绿只证守卫在场，不等于系统真有递归自改进研究在跑（KB-R07 / KB-META01）。
4. **离散化声明**：因果封闭判据基于论文声明的算子集语义，是受控枚举编译的离散判据，属解释性离散化如实标注。
5. **边界不变**：候选探针不进 verdict/门禁/判据、不翻三值六字段、不自封、不注册 _LAZY、不联网、不 spawn；不改既有探针字节；终裁权在用户。
