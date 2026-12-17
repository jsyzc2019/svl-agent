# Can Coding Agents Verify Their Own Diagnoses? 深读与借鉴（2026-12-17）

## 0. 一手取证
- 文献：arXiv:2612.09483v1《Can Coding Agents Verify Their Own Diagnoses?》（cs.SE/cs.AI，2026-12）。
- 一手源：arXiv abs（SHA `799c0830…`）+ HTML v1 全文（SHA `7ce8cad1…`，63886B，含 `</html>` 无截断）+ BeautifulSoup 抽正文 20976 字符（SHA `0ae2424b…`）。
- prereg SHA `bae67b2e…` 锁于 2026-12-17 19:59 CST（编译前），锚点逐字核验取自 body.txt。
- 纪律：实验数字按 KB-RSI07 折价，只借判据结构不背书产品断言；不进 verdict、不碰冻结五件套、不翻三值六字段、不自封 L3/L5、终裁权在用户。

## 1. 问题设定（本文真正问的）
失败测试暴露一个可观察的不匹配，但多种改动都能消除该症状、却在别处隐含不同行为。一个 agent 若宣布原因后立即改程序，会把"可复现的症状"误当"关于其诊断的证据"。本文问：**agent 能否通过选择一个能区分两个候选编辑的可执行输入，来检验自己的诊断？**

关键设计：先让模型给出一个 provisional diagnosis（含候选探针输入 + 对该输入两候选输出的预测），固定这段历史，然后 fork 四个第二阶段调用——同一个模型、同一 provisional diagnosis，只改变喂给它的 observation：
1. **Text**：不新增执行，仅复审初始答案。
2. **Non-distinguishing**：格式匹配的执行，两候选结果一致（无区分信息）。
3. **Model-selected**：模型自己先前提出的输入的执行结果。
4. **Preselected distinguishing**：事先从"两候选不一致"中选定的输入（正对照，其输入在查期望结果前由候选分歧决定）。

Primary readout = **independently verified patch selection**（公共触发 + 39 个独立 contract 输入）。

## 2. 核心实证发现（一手锚点逐字）
- 验证率表（Table 1）：Qwen3-1.7B provisional 13/24、text 13/24、non-distinguishing 15/24、**model-selected 15/24**、preselected 18/24；Qwen3.5-9B provisional 24/24、text 23/24、non-distinguishing 23/24、**model-selected 23/24**、preselected 24/24。
- 最锋利的一句：`gains two and loses two relative to non-distinguishing execution, a net change of zero` —— 自选探针相对"无区分力执行"净变化为零，即自选探针**没有提供真正的证据增量**。
- 模型并不理解自己的探针：`forecasts both numeric results correctly in zero cases`（两 checkpoint 均 0/24 预测对自身探针两候选输出）。
- 选择率近似随机：`selects distinguishing inputs on 11/24 tasks`（期望随机 12）。
- 解读与选择分离：在探针确实区分的 11 例里，`reads the evidence correctly in seven of 11`（9B 为 9/11）——即使选对探针，解读也只对约三分之二。
- 格式诱导的决定漂移：`chooses a unique candidate in its evidence field on all 24 non-distinguishing executions` ——在完全无区分信息的执行上，模型仍在全部 24 例选唯一候选；等格式无信息结果会改变决定（`change a decision even when it adds no relevant evidence`）。
- 正对照证明有用证据确能提升：`The preselected arm is a positive control for providing useful evidence`；预选下读证据 18/24、验证 18/24（相对自选 `verifies three additional cases ... losing none`）。
- 三个读数必须分开：`We also count valid and distinguishing probe proposals, correct forecasts of both candidate outputs, the correctly reported observation verdict, and paired gains and losses.`

## 3. 与本仓北极星的关系（为什么值得编译）
直击 P0「自我验证 / 知边界」：强智慧 = 知道自己不知道。本仓已有 `self_verification_audit`（自验证失败分类）、`diagnose_intervene`（失败→干预匹配）、`trajectory_paired_discrimination`（配对判别率）等，但无一编译本文这个**特定结构**：
- 自选证据探针的"验证成功"必须相对双侧对照成立（preselected 正对照 + non-distinguishing 负对照）；
- selection / interpretation / patch-correctness **三维分离**，不得打包成单一"验证成功"；
- 等格式无信息结果导致的决定漂移须披露。

## 4. 借鉴判据（编译为 SDVI 只读审读探针）
四维受控枚举，逐条短路、不事后加权、不自封 GREEN：
- **S selection**：`non_distinguishing` 与 `preselected` 双侧对照都必须报告；`model_selected` 相对 `non_distinguishing` 净增益为零即 `SELECTION_NO_GAIN`。
- **I interpretation**：forecast（预测自身探针两候选输出）与 interpretation（正确读证据）为独立读数；若打包（例如 forecast_correct=True 却用"探针区分"代替正确解读、或未分离报告）→ `INTERPRETATION_CONFLATED`。
- **P patch**：patch 正确性须由独立 contract 验证，不得由证据支持/自报选择代替，且三维须分别报告 → 否则 `PATCH_NOT_INDEPENDENT`。
- **E format drift**：格式匹配无信息结果改变决定须 paired 披露 → 否则 `FORMAT_DRIFT_UNDISCLOSED`。

## 5. 边界
只判自诊断验证声明的结构诚实；不证明任何 agent 真能验证自己诊断、任何补丁真正确；本文 synthetic 任务/两编辑/强制探针选择/9B 近乎天花板等局限如实标注；replication 为作者自带、未经外部确认（按 KB-RSI07 折价）。终裁权在用户。
