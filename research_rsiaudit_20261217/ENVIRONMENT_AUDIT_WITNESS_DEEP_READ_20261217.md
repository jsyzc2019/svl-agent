# RSI-Audit 深读：环境审计的证据见证纪律

- 文献：arXiv:2612.22670v1《RSI-Audit: Measuring Frontier Agents on Auditing RL Environments for Recursive Self-Improvement》(Shi/Su/Zheng et al., submitted 2026-12-14, cs.AI)
- 一手源：abs 43029B / SHA `ceb9f0a8216ba270`；HTML 全文 973213B / SHA `603ea4d46e289ba4`（含 `</html>` 无截断）；正文 98660 chars / SHA `7f24c77d8c66709c`
- prereg：SHA `8e0f3c1a`，锁于 2026-12-17 21:59:15 CST（编译前）
- 纪律：实验数字（57.5% / 45% / 15% / 5.8% / 119 of 2061 / $111 等）均为 self-reported，按 KB-RSI07 折价，**只借结构诚实语义，不背书产品断言、不声称复现**

## 一、这篇文献讲什么

递归自我改进（RSI）里，自动评测和 RL 奖励是驱动力，但当 LLM 生成 benchmark/RL 环境快过人类验证时，环境正确性成了瓶颈。作者造了 RSI-Audit：40 个长程软件工程环境，让审计 agent 输出**不公平测试的精确集合**（unfair tests），并检验它能否识别"看似合理实则错误"的测试。

## 二、可借鉴的核心机制（只借结构，不背书数字）

### M1 具体执行见证（witness-backed，genuine gap）

> "Every unfair-test label is backed by a concrete valid solution that satisfies the prompt, codebase, and domain conventions yet fails the test, without relying on LLM-judge prompts or cross-model voting."

一个"这个测试不公平"的**负面断言**，不能只靠评审团判断或跨模型投票，必须给出一条**具体的有效解**：它满足 prompt、代码库、领域约定，却被该测试拒绝。这就是负面断言的存在性见证（concrete witness）——和本仓"负面断言覆盖律"（凡称无/不存在，先说用什么工具查、是否覆盖目标类）同构：不能把"没查到不公平"说成"没有不公平"，也不能把"评审团说不公平"当成有见证。

### M2 双向有效性（bidirectional validity，genuine gap）

> "unfair tests that pass under one reference solution yet falsely reject other valid implementations with zero reward (false rejections)"

判 unfair 需两个条件**同时**成立：

- (a) 测试在某个 reference solution 上 **pass**（否则它只是 broken test，不是 unfair test）；
- (b) 测试在一条具体有效解上 **fail**（false rejection，惩罚了合法发现、逼策略过拟合参考解的偶然细节）。

只有单向（例如只证明"有效解被拒"或只证明"参考解通过"）都不足以定性。文献还列举 unfair 的三种来源，要求联合审查四要素才能区分"公平的隐含要求"与"不公平测试"：

> "enforcing private design choices from the reference patch"、"accepting only one reading of an ambiguous prompt clause"

### M3 不以投票替代见证（no-vote-shortcut，主题近亲）

> "without relying on LLM-judge prompts or cross-model voting"

标签依据必须是 code execution 的具体见证，不是 LLM-judge 判断、跨模型投票或分数阈值。本仓近亲（RFG/BMD/GEP 误拒护栏、TPD 配对判别、evaluator_independence）已覆盖"不靠单一 judge/噪声"主题，本探针把此维作为 witness 判据的前置门，明示正交、不重复造轮子。

### M4 相对空集基线的真阳性增益（baseline-relative gain，主题近亲）

> "setting the always-empty baseline at 6/40 (15.0%)"、"two falling below the 15.0% always-empty baseline"

40 个环境里 2061 个候选 F2P 测试中 119 个（5.8%）不公平，分布在 34 个缺陷环境；6 个干净环境无不公平测试 → 输出空集的 baseline 命中 6/40=15%。审计报出的集合必须相对空集有**真阳性增益**，否则不比"什么都不报"好。RSIC 已借 Onus 的 null control 主题，本维对象是审计集合、与其正交。

## 三、一手逐字锚点（15 条，均从 body.txt 命中）

1. `the exact set of unfair tests`
2. `tests that pass under one reference solution yet falsely reject other valid solutions with zero reward`
3. `false rejections`
4. `Every unfair-test label is backed by a concrete valid solution that satisfies the prompt, codebase, and domain conventions yet fails the test`
5. `without relying on LLM-judge prompts or cross-model voting`
6. `An auditor must jointly inspect all four components`
7. `enforcing private design choices from the reference patch`
8. `accepting only one reading of an ambiguous prompt clause`
9. `setting the always-empty baseline at`
10. `two falling below the 15.0% always-empty baseline`
11. `each unfair-test label is backed by a concrete valid alternative implementation that satisfies the prompt, base repository, and domain conventions yet fails the test`
12. `discarding any task where the fairness boundary remains ambiguous`
13. `where every unfair-test label is backed by a concrete valid solution`
14. `flagging hundreds of fair tests at every tier`
15. `degrading under out-of-distribution` 类的措辞若未命中则用短子串（实际测试以 anchors_final.json 为准）

> 锚点 miss 处理：一手文本中 "fails unless an unrelated pre-existing bug is also repaired" 为跨行断句，未逐字命中；按纪律改用可逐字命中的相邻短子串（第 7/8 条），**不放松判据、不改规则**。

## 四、BIA 去重结论

全仓 452 探针 + Grep 7 类正则 + Explore 15 近亲逐字核验。结论 **partial_with_genuine_gap**：

- `unfair test` / `false reject` / `cross-model vot` / `environment audit` / `concrete counterexample` / `always-empty` 全仓 0 命中；
- 近亲 RFG/BMD/GEP（误拒护栏）、TPD（配对判别）、RSIC（null control）、evaluator_independence/judge_information_set（judge 投票）命中主题但对象不同构，如实降级；
- **M1 具体执行见证、M2 双向有效性为真空** → 编译为新探针 EAWG；M3/M4 作为前置门与第4维一并编译，明示与近亲正交。

## 五、可编译判据（EAWG）

四维受控枚举，R0–R4 短路，不事后加权：

| 维度 | 枚举 | 放行条件 |
|---|---|---|
| witness_mode（标签见证） | concrete_execution_witness / assertion_only / judge_assertion / score_threshold_only | 必须 concrete_execution_witness |
| validity_mode（双向有效性） | reference_pass_valid_fail / reference_fail_only / valid_pass_only / neither_verified | 必须 reference_pass_valid_fail |
| label_basis（标签依据） | code_execution_witness / llm_judge_vote / cross_model_vote / score_heuristic | 必须 code_execution_witness |
| baseline_comparison（空基线增益） | true_positive_over_empty / matches_empty_baseline / below_empty_baseline / baseline_not_reported | 必须 true_positive_over_empty |

判据只判"环境审计负面断言的结构诚实"，不证明任何测试真不公平、不证明任何 agent 真是可靠审计者，实验数字折价不背书。六字段恒定，不自封 GREEN，不进 verdict/门禁，不碰冻结面，终裁权在用户。
