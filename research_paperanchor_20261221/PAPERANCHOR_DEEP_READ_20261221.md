# PaperAnchor 数值校验的时机与强制性——六维纪律深读报告

**日期**：2026-12-21
**一手源**：arXiv:2611.39561v1《PaperAnchor: Trust the Writing Agent, Recompute Its Numbers》（Thanh-Huy Nguyen, Ulas Bagci, Northwestern University, 2026-11）
**定位**：候选探针，只借结构纪律，不进 verdict、不碰冻结面、不自封 L3/L5、终裁权在用户。

---

## 0. 为什么是 genuine gap（BIA 去重）

论文号 2611.39561 全仓零命中；"number check placement / recompute recipe / audit at edit" 机制全仓零命中。

本仓近亲探针密集，但**全部判"验证器/评分器自身可信度"或"指令载体选择"，无一判"验证动作的时机与强制性"**：

| 近亲探针 | 测什么 | 不测什么（本轮真空） |
|---|---|---|
| `grader_rule_audit_probe` (2611.03377) | 评分规则未审致同输出不同分 | 数值校验的时机与强制性 |
| `verifier_collapse_probe` (2610.11464) | verifier 坍缩成 always-pass | 验证动作是否自动运行 |
| `verifier_groundtruth_probe` (2611.34427) | 验证器输出当真值 | 重算 vs 查表 |
| `self_verification_audit` (2611.21176) | 自验证盲区/测试共享实现错误 | recipe 原始数据约束 |
| `external_recompute_guard` (P1 H-03) | 外部重算引擎退出码 | recipe 结构与 placement |
| `session_discipline_deterministic_control_gate` / `instruction_placement_honesty_gate` | 指令强制层/载体选择 | 数值校验动作的编辑时自动运行 |

结论：**genuine_gap**——"验证动作何时/是否强制运行 + 重算 vs 查表 + recipe 原始数据约束"无现成探针。

---

## 1. 一手源要义（逐字锚定）

### 1.1 评审文本与分数脱钩

> "the review text carries the error, and the score barely reflects it"

> "When five prose numbers contradict the rest of the paper, more than 9 in 10 reviews from every reviewer quote at least one wrong value in their summary, weaknesses, or questions."

> "those five errors lower the score by less than 3.5 points out of 100."

> "A single wrong number costs almost nothing."

> "A single review has no clean copy to compare against, and its score does not reflect the errors that its own text points out."

这与本仓"自洽≠有效"同构：**评审文本看到了错误，但判断（分数）不反映错误**；reviewer loop 只保留分数上升的修订，错误数字因此被留存。

### 1.2 五种 placement 与强制性

| Placement | 机制 | 效果 |
|---|---|---|
| Tool（prompt 提供） | "Nothing runs unless the agent calls it." | ≈ 无检查 |
| Feedback | "a PostToolUse hook runs the full check... The edit is always kept." | 清除全部错误 |
| Gate | "a PreToolUse hook... denies the edit if any number fails" | 清除全部错误（但 2× turns） |
| Generate | "\val[d]{key}, and the build replaces it with the recipe's value" | 清除全部错误（最少 turns） |
| Commit | "a git pre-commit hook reruns the recipe" | 提交时兜底 |

> "Telling an agent in its prompt that a check exists is not the same as running it."

> "The prompted tool and the automatic hook contain the same code and the same rules."

> "A check is reliable only when the agent does not have to remember to call it."

> "Offering the same check in the prompt, with the same rules, did no better than no check at all."

> "Every placement that runs the check by itself (feedback after each edit, the blocking gate, and generate mode) left no planted error in any of the 24 papers."

### 1.3 重算 vs 查表

> "A revising agent computes new analyses from raw files that the repository never summarized."

> "a lookup of stored values cannot tell right from wrong."

> "it accepts wrong numbers that happen to land near a stored value."

> "more than 8 in 10 numbers our lookup gate flagged were correct new analyses and fewer than 1 in 10 were errors."

> "A number check should recompute the value, and in our study it worked when it ran without being asked."

### 1.4 recipe 结构约束

> "The recipe's value must round to the printed value at the printed precision."

> "The recipe reads raw data. It must open at least one file outside paper/."

> "None of these files may be a prose note."

> "This way an agent cannot write a data file and then cite it."

> "The recipe may neither contain the printed value as a constant nor call a rounding function."

### 1.5 判据边界诚实

> "The check does not decide whether a recipe computes the quantity the sentence describes."

> "For example, a recipe can count 14 series where the sentence means 12 distinct ones, and still pass."

> "The narrow question has a deterministic answer."

---

## 2. 六维纪律设计

| 维度 | ok | 失败模式（各 4） |
|---|---|---|
| **REVIEW_TEXT_SCORE_DECOUPLE** | review_signal_aligned_with_verdict | TEXT_CARRIES_ERROR / SCORE_UNCHANGED / LOOP_KEEPS_RISING_ONLY / SINGLE_ERROR_FREE |
| **TOOL_NOT_RUN** | check_auto_invoked | PROMPTED_TOOL_ONLY / SAME_CODE_NOT_RUN / WRITER_MUST_CALL / TOOL_EQUALS_NO_CHECK |
| **AUTO_AT_EDIT** | auto_at_edit_feedback_gate_generate | POSTHOC_AUDIT / AFTER_COMPOSITION / MANUAL_RECALL / NO_EDIT_TIME_CHECK |
| **RECOMPUTE_NOT_LOOKUP** | recompute_recipe_not_lookup | STORED_LOOKUP / NEAR_VALUE_ACCEPTED / POSTHOC_TRACE / NO_RECOMPUTE |
| **RECIPE_FROM_RAW** | recipe_from_raw_no_constant | PROSE_NOTE_SOURCE / SELF_WRITTEN_DATA / PRINTED_CONSTANT / PRECISION_MISMATCH |
| **SCOPE_HONESTY** | narrow_scope_disclosed | SEMANTIC_CLAIMED / WRONG_QUANTITY_PASSES / OVERCLAIM_GROUNDING / NARROW_NOT_STATED |

代码形态：真 bool、受控枚举、字面串/整数/None/bool 伪装 → PAN.INVALID_INPUT、R0-R5 短路首红、六字段固定、flag `PAN_RECOMPUTE_TIMING_SCORED` 不自封 GREEN、不注册 `_LAZY`、不定义 `live_regression`（用纯内存 `live_checks`）、不联网/spawn/读 key/写外部。

---

## 3. 与本仓的同构（借鉴价值）

1. **RECOMPUTE_NOT_LOOKUP ↔ 现场核验纪律**：查表 stored values 失效正同构于"读过期 handoff 数字"；本仓 `tools/status.py` 现场抽取才是"重算 recipe"。
2. **RECIPE_FROM_RAW ↔ 证据链/一手源**：recipe 须读仓库外原始数据、不得自造数据再引用、不得内嵌打印值常量——同构于本仓"一手源 SHA 落盘 + 禁止自证 + 自洽≠有效"。
3. **TOOL_NOT_RUN / AUTO_AT_EDIT ↔ 强制纪律**：'已提供检查'≠'检查已运行'、编辑时自动优于事后审计——同构于 SDDC D1 与 IPH 的强制层/载体选择，但本维专判验证动作的调用强制性。
4. **SCOPE_HONESTY ↔ 只判结构自洽不承诺有效性**：如实披露检查只判窄问题确定性、不冒充语义正确——同构于本仓"负面断言覆盖律/判据自咬"。
5. **REVIEW_TEXT_SCORE_DECOUPLE ↔ 自洽≠有效**：评审文本引用错误但分数不反映，正同构于"报告自洽但事实无效"。

## 4. 诚实边界

- 文档为工程经验研究非对照实验，具体产品数字（9/10 reviews / 3.5 points / 24 papers / 8 in 10 flags）按 KB-RSI07 折价，只作结构锚点。
- 论文自述 check 不判 recipe 是否算了句子描述的语义量（14 series vs 12 distinct 仍能过）——这是 system-level limitation，本探针如实纳入 SCOPE_HONESTY 维度。
- 六维探针只判声明结构自洽，**不承诺**任何检查真运行、真重算、真有效。
- 本探针只读、候选、不进 verdict/门禁、不碰冻结五件套、不翻三值六字段、不自封 L3/L5。
- 终裁权在用户。
