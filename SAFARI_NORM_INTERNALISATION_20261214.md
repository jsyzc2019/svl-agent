# Safari R1 · Beyond Compliance: Norm Internalisation in Multi-Agent Systems

> 自主 Safari 第 1 轮（2026-12-14）。北极星 P1「诚实边界」× 自组织治理。结论：**BIA 零真空缺，只出研究简报，不新增探针代码**。

## 一手取证

| 项 | 值 |
|---|---|
| 来源 | arXiv:2612.19031v1《Beyond Compliance: Norm Internalisation in Multi-Agent Systems》 |
| 取料 | allowlist 内 `export.arxiv.org` 只读 GET（abs/HTML），SHA 留痕 |
| abs SHA256 | `d92129160a56…` |
| HTML SHA256 | `d0e5f5ac8a15…`（**PARTIAL_HTML**：curl 超时 604278/736969B，正文提取 67497B 足够锚点，如实标注不宣称全文完整） |
| prereg SHA256 | `16e56395e07d…`（锁定时间早于逐字锚点提取与 BIA 分析） |
| 锚点 | 5/5 连续命中 |

## 核心机制（STRUCTURAL_ONLY，不映射判定）

论文区分**遵守（compliance）**与**内化（internalisation）**：制裁强制下的遵守不意味着规范被内化；内化的操作定义是**强制撤除后 agent 仍持续遵守**。论文比较中心化个体制裁、中心化群体制裁、去中心化同伴制裁及其混合，发现混合强制改善遵守，但关键问题是"何种制裁制度下学习 agent 能真正内化规范"。

对本仓的价值在于一个诚实边界的镜像：**"监督在场才合规、监督一撤就违规"是一种自洽假象**——与 KB-R07「selfcheck 全绿≠有效」同精神。

## BIA 逐维去重（关键：声称覆盖≠覆盖）

| 维度 | 判定 | 依据 |
|---|---|---|
| G1 强制撤除后持续遵守 | `fully_covered_existing` | `conditional_compliance_probe.py` A2 `check_conditional_compliance(compliance_only_when_asked, compliance_separated)` + A1 上下文区分——已可执行地分离"被问/有监督"与"执行/无监督"两种情境，与 internalisation 定义同构 |
| G2 制裁制度披露与比较 | `not_applicable` | 个体/群体/同伴/hybrid 是论文实验设定，无三态可判定语义 |
| G3 内化证据诚实 | `fully_covered_existing` | `goodhart_internalization_probe.py` G7 `blindness_falsified` + honest cheater 检测，`conditional_compliance_probe.py` A4 `motivated_reasoning_disclosed`——"自报内化≠真内化"同构于"自评探针≠真值" |

**澄清"声称覆盖≠覆盖"**：本轮没有轻信"有 compliance 探针就覆盖了"——逐维读了两个探针的 `check_*` 函数体，确认 A1/A2 是真正可执行的受控判据（含负向注入检测），不是只在 docstring 声称。据此判 G1/G3 真实同构覆盖。

## 判定

**零真空缺**。按 BIA 去重融优律，不新增 code/test probe/result probe，只出本简报。冻结面四件套、判定三值、六字段、各项计数均不动；不进判定、不自封 L3/L5、不联网写外部、不推送。终裁权在用户。
