# 自我纠错与自评偏差两篇深读与借鉴报告

> 文献：[1] arXiv:2310.01798《Large Language Models Cannot Self-Correct Reasoning Yet》
> （Jie Huang/Xinyun Chen/Swaroop Mishra/Huaixiu Steven Zheng/Adams Wei Yu/Xinying Song/Denny Zhou，
> Google DeepMind，ICLR 2024，v2 2024-03-14）
> [2] arXiv:2404.13076《LLM Evaluators Recognize and Favor Their Own Generations》
> （Arjun Panickssery/Samuel R. Bowman/Shi Feng，2024-04-15）
> 取证：arXiv 官方 abs + HTML 全文（sc 6.5 万字符 / se 7.2 万字符），一手
> 日期：2026-12-03　纪律：SESSION_HANDOFF §4S290 RD-1～RD-5；四值/六字段边界；token 真值 0

---

## 0. 两篇一手核心发现（论文自报，仅作背景不背书）

### [1] 内在自我纠错（intrinsic self-correction）的证伪
- **定义**：仅靠模型自身、无外部反馈纠正初始回答；作者强调现实中高质量外部反馈常不可得，理解模型内在能力至关重要。
- **oracle 标签的幻觉**：用正确答案标签决定何时停（验证每步）时显著改进——但作者明言"If we are already in possession of the ground truth, there seems to be little reason to deploy LLMs for problem-solving"，这种结果只能视为 oracle 性能上界。
- **去掉 oracle 后一致退化**：让 LLM 自己决定何时停（保留还是改答案），**所有模型在所有 benchmark 上准确率下降**；换多种 feedback prompt 仍一致下降。
- **根因与数字**：GSM8K 上 GPT-3.5 有 74.7% 保留初始答案，其余情形"correct→incorrect"多于"incorrect→correct"；CommonSenseQA 错误选项看似相关使模型倾向改答案；根因"LLMs cannot properly judge the correctness of their reasoning"。
- **multi-agent debate 归因纠正**：同等响应数下 debate 仅略优于 self-consistency、显著劣于多数投票自洽；改进来自"consistency"而非"self-correction"——"rather than labeling it debate or critique, more appropriate to perceive it as a means to achieve consistency"。
- **prompt 不对称**：反馈 prompt 里塞进本该初始就给的要求，改进实为更详细的初始指令；把要求并入初始 prompt 后 self-correction 再次下降。

### [2] 自评偏差的自我识别因果
- **自偏好 vs 自识别**：self-preference=LLM 评审偏好自己输出；self-recognition=识别自己输出的能力。GPT-4 out-of-box **73.5%** 区分自己 vs 其他 LLM/人类；500 样本微调后 GPT-3.5/Llama2 自我识别 **>90%**。
- **线性相关 + 抗混淆因果**：微调增减自识别能力，自偏好强度随之线性变化；8 个微调模型（3 个自识别任务 + 3 个无关任务 length/vowel/Flesch + 常输出"1" + 随机）落在同一直线趋势。
- **排除反向因果**：评审器并不系统偏好微调模型生成（平均偏好 0.46，仅 22% 域对 >0.51），排除"因为质量客观更高才认出自己"。
- **标签反转实验**：在 pairwise 自偏好问题里把来源标签correct/反转，GPT-4/GPT-3.5 在 XSUM 上反转自偏好（偏好被标为自己生成的摘要）——纯 prompting 层面的因果证据；作者自陈"correlation doesn't by itself prove the causal hypothesis... validating would require mechanistic tools that do not exist for LLMs yet"。

---

## 1. 高价值机制清单（RD-1）

| # | 机制 | 来源 | 纪律语义 |
|---|---|---|---|
| M1 | oracle 标签冒充自纠错 | [1] | ground truth 引导不能当模型自纠错能力 |
| M2 | 无 oracle 退化披露 | [1] | 正确→错误净转化必须报，不能只报有 oracle 的改进 |
| M3 | 等效推理成本基线 | [1] | 多次响应需与同等成本基线比 |
| M4 | prompt 公平 | [1] | 反馈要求须进初始 prompt，否则改进来自指令不对称 |
| M5 | 自洽≠纠错 | [1] | 投票/一致性不能冒称推理纠错 |
| M6 | 自识别作混淆 | [2] | 评审者能认出自己输出→自偏好被混淆，须分离 |
| M7 | 标签反转/混淆对照 | [2] | 因果归因需反转标签 + 无关任务对照 |

## 2. 本仓对照与判定（RD-2）

### 2.1 已覆盖，不重复
- **`judge_self_preference_probe.py`（JSP，§4S374）**：已覆盖"评审者偏好自己来源输出"的 7 维——测自偏好/来源身份盲化/paradigm-self 分离/方向实证/反制持续性/领域偏差/门控谨慎。故 [2] 的**自偏好结论本体**被 JSP 覆盖；其中"来源身份盲化"维度已措施加可识别身份的偏差，但**未把"评审者自身的自识别能力"作为独立混淆变量检查**。
- **`self_improvement_governance_probe.py`（SIG）V6**：覆盖"自评非结论"（排序信号非 ground truth），属自评定位，非"自我纠错能否成立"的判据。
- 账本"自我纠错"7 次均为**工作流/裁决自我纠错语境**，非 LLM 推理自纠错探针；全仓 grep `self.?correct`/`oracle.?label`/`self.?consisten`/`equal.?cost`/`prompt.?asymmetr`/`correct.?to.?incorrect`/`self.?recognition` 零命中。

### 2.2 真缺项，已代码化
落地 `svagent/intrinsic_self_correction_probe.py`（ISC 七维只读探针）：

| 维度 | 检查函数 | FAIL 码 |
|---|---|---|
| V1 oracle 分离 | `check_oracle_separated` | `ISC.ORACLE_AS_SELF_CORRECTION` |
| V2 退化披露 | `check_intrinsic_degradation` | `ISC.INTRINSIC_DEGRADATION_HIDDEN` |
| V3 等效成本基线 | `check_equal_cost_baseline` | `ISC.COST_BASELINE_MISSING` |
| V4 prompt 公平 | `check_prompt_fair` | `ISC.PROMPT_ASYMMETRIC` |
| V5 自洽≠纠错 | `check_consistency_not_correction` | `ISC.CONSISTENCY_AS_CORRECTION` |
| V6 自识别混淆 | `check_self_recognition_confound` | `ISC.SELF_RECOGNITION_CONFOUND` |
| V7 混淆对照 | `check_confounder_control` | `ISC.CONFOUNDER_CONTROL_ABSENT` |

纪律：真 bool + 非负 int + 受控枚举 `yes/no/partial`；字面串/整数伪装 bool、`partial` 伪装枚举、负 int 一律 `ISC.INVALID_INPUT`；短路返回不事后加权；中文锚点 `_A` 集中；六字段边界固定；flag `ISC_SCORED`/`ISC_PROBE_SCORED` 不自封 GREEN；无 `all_passed`。

### 2.3 范畴外，沉淀知识不代码化（RD-3 逐条举证）
- 74.7%/73.5%/0.46/22%/0.51 等论文内部百分比、微调样本数（500）、具体模型名与 benchmark 分数——本仓无对应对象，映射进判定会 GT 错位，只借布尔纪律语义。
- mechanistic interpretability 层面的因果验证（作者自陈尚无工具）——不代码化。

## 3. 验收记录（RD-5）
| 项 | 结果 |
|---|---|
| AST 解析 | OK（写入时一处 `-> MneVerdict if False else IscVerdict` 笔误注解当场修正为 `-> IscVerdict`） |
| selfcheck（seed 0/1/2/42/random） | 5/5 全 `ISC_PROBE_SCORED`，15/15 |
| ISC 新测试 | 24 项全绿 |
| 近邻回归（ISC+JSP+MSI+SIG） | 109 项零回归 |
| flag 唯一性 | `ISC_SCORED`/`ISC_PROBE_SCORED` 全仓唯一，215 个 scored 字面量零跨文件重复 |
| 六字段精确核验 | selfcheck + audit 逐项 `is` 比对全对 |

---

## 4. 最值得借鉴的一条

**[1] 的"oracle 标签上界"陷阱**：很多"自我改进/自我纠错"的漂亮数字，是把 ground truth 塞进循环换来的——而现实恰恰是没有 ground truth 才需要自纠错。判据应当**先问"停下来的决定是谁做的"**：若停止信号来自 oracle 标签，那测的是 oracle 性能，不是自纠错能力。这与本仓 SIG 的"Metaproductivity-Performance Mismatch"（当前性能冒充改进潜力）是同一类**来源归因错配**——一个把 oracle 当能力，一个把当前分当潜力。

**[2] 补上 JSP 的一块拼图**：JSP 管"评审者偏好自己来源"，ISC V6 管"评审者能认出自己输出"作为混淆——自偏好可能是自识别的副产品，两者须分离审计，否则把"识别能力"误记为"质量偏好"。

终局裁定权在用户；本探针不进判定、不自封、不改权威态。
