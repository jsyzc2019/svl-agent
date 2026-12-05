# 两篇文献深读借鉴：Physical RSI + EC for Trustworthy AI

> 阅读日期：2026-12-02（§4S290 阅读规则 RD-1～RD-5 执行）
> 文献 1：H. Zhou 等 30 作者，《Who Improves the Robot? Toward Physical Recursive Self-Improvement》，arXiv:2610.18842v1，2026-10-13，cs.AI/LG/RO；配套仓库 SAIL-Research-Lab/Physical-RSI（325 篇文献目录，paper-aligned evidence-auditable map）。
> 文献 2：J. Dong 等 11 作者，《Evolutionary Computation for Trustworthy AI: From Attacks and Defenses to Self-Evolving Era》，arXiv:2610.02996v1，2026-10-02，cs.NE；20 页/7 图/5 表。
> 证据分级：全一手——两篇 abs 页（标题/作者/日期/摘要全文）+ 官方 HTML v1 全文本地解析成功（18842：8013 行/191KB；02996：5056 行/122KB）+ GitHub README 完整抓取（L0-L5 分类/Boundary/Open Questions）。无二手转述、无 PDF 损坏。论文/仓库自报数字仅背景，不进本仓结论。

## 一句话结论

两篇与本仓的关系不是"补能力"而是**外部印证 + 一个真缺项**：Physical RSI 的 L5 判据（同起点/匹配预算/未选择任务评估/独立评估者）与本仓 `rsi_claim_audit_honesty`、EC 的可信留存选择与本仓 `skill_admission_calibration` **精确同构**——本仓早有的"不自封 L5/判定三值/证据隔离"纪律，在国际前沿框架里得到独立支撑；真正缺项是 Physical-RSI 独有的**任务同一性（新场景≠新任务）**、**反馈源 real/simulated/imagined 三分类留痕**与 EC 的**可采纳更新空间约束**，已按 RD-2 代码化。

## 二、RD-1 必答：高价值机制清单 × 本仓对照

| # | 机制（一手章节） | 本仓现状 | 判定 |
|---|---|---|---|
| 1 | Physical RSI L0-L5：L1/L3 执行系统更新（同任务/跨任务）、L2/L4 改进程序更新、**L5 = L4 + 独立评估者在同一代同预算下证明 Φ_k > Φ_(k−1) 的递归增益，且物理接地**（§1/§2，仓库 Capability Map） | `rsi_claim_audit_honesty` 四维已含 product/process 分离、repeatability、improver_gain_isolated（同起点+匹配预算）、selection_unused_eval（未选择任务评估） | **RD-3 沉淀（外部印证）**：精确同构，不重复代码化；本仓"不自封 L5"与国际框架同义 |
| 2 | 独立评估协议：external evaluator E 在 protected criterion 下评估；反复用评估结果选候选会破坏统计独立性，须 fresh/statistically corrected final tests（§2.1、§7 reward hacking & evaluation leakage） | `external_anchor` 统一 flip 重跑（§4S277）、口径替换（§4S278）、held-out re-split、`evidence_consistency_probe` | RD-3 沉淀：已覆盖，与 Dwork 2015 自适应数据说明一致 |
| 3 | 任务同一性 κ：技能序列定义任务身份，**"a new scene alone does not establish a new task"**（仓库 Capability Map 图注；§2 κ） | 无机器可校验入口 | **RD-2 代码化** → `check_task_identity_by_skill_sequence` |
| 4 | 反馈源三分类 real/simulated/imagined：**report which source drives each inherited change**（摘要、§2、Figure 3 卡片边框） | `evaluation_reliability` 仅把 feedback_source 当"字段是否存在"字符串，无三分类语义 | **RD-2 代码化** → `check_feedback_source_grounding` |
| 5 | 因果归因：memory/skills/workflow 错误传播+并发更新混淆归因，须受控比较隔离（§7 causal attribution across harness components） | `invariant_probe.check_feedback_source_separation` + §4S277 flip 对照 + §4S276 加总体检 | RD-3 沉淀：哲学同构、机制已覆盖 |
| 6 | 不确定性经验反馈：噪声反馈可能被继承并逐轮放大（§7 learning from uncertain physical experience） | `serving_signal_gate` + `claim_rigor_probe.check_confidence_calibration`（前一篇代码化） | RD-3 沉淀：已覆盖 |
| 7 | EC 可信自演化三机制：①约束可采纳更新空间（结构/语义/形式验证可行集，SEVerA/MermaidFlow）②可信度引导留存选择 ③攻防共演化（§VII） | ②↔`skill_admission_calibration` 已精确覆盖；③↔`serving_signal_gate` 部分覆盖；①无 | **RD-2 代码化**（①）→ `check_admissible_update_space`；②③ RD-3 沉淀 |
| 8 | EC 评价：任务设置+搜索设置（cost unit/total budget/stopping condition/independent runs）缺一不可（§VI） | `llm_capability_probe`（CI/二项检验）、`evidence_consistency_probe`、`prereg` 预算锁定 | RD-3 沉淀：已覆盖 |
| 9 | 安全随递归更新漂移：Ver 漂移会让通过本地检查的更新增加物理风险（§7 safety across recursive updates） | `append_only_integrity` + 冻结区 + 判定三值 + 删仓否决权 | RD-3 沉淀：本仓以"不自动改判据"规避漂移 |

## 三、RD-2 代码化落地：`svagent/recursive_gain_probe.py`

只读、不进判定、不注册 `_LAZY`、不读 key、不发网络、不写外部、不自封 L5：

| 函数 | 来源 | 检出反例 |
|---|---|---|
| `check_task_identity_by_skill_sequence` | Physical-RSI 仓库"新场景≠新任务" | 仅换场景却沿用继承改动做跨任务声称 → `SCENE_AS_TASK` |
| `check_feedback_source_grounding` | Physical-RSI real/simulated/imagined 三分类 | 继承改动的驱动源未披露 → `FEEDBACK_SOURCE_UNDISCLOSED` |
| `check_admissible_update_space` | EC §VII-A 约束可采纳更新空间 | unconstrained 却声称候选受限 → `UNCONSTRAINED_ADMISSION_CLAIM` |

**不重复造轮子**：L5 四维判据指向 `rsi_claim_audit_honesty`（同起点+匹配预算+未选择评估）；EC 留存选择指向 `skill_admission_calibration`；二者在模块 docstring 明示边界。

**可证伪**：`selfcheck()` 12 项验"能否检出注入反例"（换场景冒充新任务/反馈源未披露/无约束却声称受限/字面串伪装/边界固定/不自封 L5），flag `RECURSIVE_GAIN_PROBE_SCORED`。

## 四、验收

- 新测试 `tests/test_recursive_gain_probe_20261202.py`：17 passed；探针 selfcheck 12/12。
- 相关既有（rsi_claim_audit / skill_admission / rsi_prospect / rsis_framework_analysis / aei_verification）：80 passed，零回归。
- token 真值 0 命中；本轮未读取/未驻留 DS/OR 凭据。
- 守恒：未改任何 sha 锁证据/未解锁 GATED/未注册 `_LAZY`/未进判定/未改被评 judge/不自封 L5/删仓否决权完好；判定三值 `GAP_INCONCLUSIVE`/consumed=False/is_gate_verdict=False 不变，Ambient=0，权威口径 0.6831 未变。

## 五、RD-3 做不到代码化的部分（沉淀知识，附理由）

1. L5 递归增益的**数值实现**（同代同预算比较 Φ_k/Φ_(k−1)）：本仓 `rsi_claim_audit_honesty` 已在声明层判定其"是否被诚实隔离"，但本仓无真实机器人/物理经验可跑数值对照（范畴错误），不搬 L5 判定为自身能力宣称。
2. 物理交互的 grounding（real/simulated/imagined 的实际物理验证）：本仓无物理世界接口，只能检查"是否留痕"，不能验证留痕真伪；这是检查边界，须明示。
3. EC 的种群搜索/变异/重组/共演化算子：本仓不训练、不跑进化搜索（范畴错误），只借"可采纳空间约束"的结构纪律。
4. 论文/仓库自报的 325 篇目录规模、系统等级分布、benchmark 数字：仅背景，非本仓任务，不采信不转述为结论。

## 六、诚实边界

- 本次两篇对外部分与本仓"不自封 L5"是**同构印证**，不是"本仓已达到 L4/L5"的证据；方向相反——它们抬高了对 L5 的证据要求，本仓据此更坚决不封 L5。
- 两个新探针只做结构/声明体检，不证明任何被检声明为真；GAP 是测量事实不是 gate verdict。
- 终局裁定权在用户。
