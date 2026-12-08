# 认知偏差论文与数据集：一手研究、事实落差与对本仓的借鉴

> 日期：2026-12-08　触发：用户「前话题打结。下面请认真研究并借鉴：《Large Language Models Exhibit Human-Like Cognitive Bias Patterns》被 npj Artificial Intelligence 期刊正式录用。其数据为 https://github.com/YaoynZh/MCA-CognitiveBiasDatasets」
> 纪律：一手取证优先、不编造、不把二手当一手、不把未证实当已证实；只读台账/文档；六字段边界固定；不进判定、不放宽门禁、不自封 L5；终局裁定权在用户。

---

## 0. 一句话结论

**用户给的三件事无法互相印证，必须拆开看**：①那篇精确标题的论文，四路一手检索**均未命中**，无法证实"被 npj AI 正式录用"；②给的 GitHub 仓库真实内容是 **GRE/LSAT/SHS 三套逻辑推理题库（597 道单选题）**，**没有任何认知偏差标注**；③认知偏差研究在本仓早已深度内化（锚定/确认偏误/框架效应/NPB），真正"可借鉴且未内化"的是 **CogBias 的 contrastive 前提 + 去偏反噬（debias backfire）** 与 **MCA 的群级可靠性评分**。因此本篇不"照单全收"，而是**证伪落差 + 提炼真金 + 给出可裁定项**。

---

## 1. 一手取证：三处事实落差（必须直面）

### 1.1 论文：精确标题四路检索零命中

用户称《Large Language Models Exhibit Human-Like Cognitive Bias Patterns》被 npj Artificial Intelligence "正式录用"。我做了四路一手检索：

| 检索路径 | 一手来源 | 结果 |
|---|---|---|
| Nature 站内搜索（限 npj AI + 全站） | nature.com/search | **未命中该精确标题**；返回的是同主题其他论文 |
| npj AI 2026 文章列表 | nature.com/npjai/articles?year=2026 | 逐条核对至 2026-09，**无此标题** |
| arXiv 搜索 | arxiv.org/search | **未命中该精确标题** |
| 全网精确短语检索 | WebSearch（带引号全标题） | **无一篇标题完全匹配**；返回的是相近但不同标题的论文 |

> **诚实标注**：这是"未能证实"，不是"证实不存在"。论文可能刚录用尚未上线、可能标题记忆有出入、可能是预印本未收录。在拿到 DOI / arXiv ID / 录用通知之前，**不能把它当作已发表事实来借鉴**——这正是本仓「一手取证、不把二手当一手」的纪律要求。

实际存在、且与主题最接近的**可证一手**论文是这些（标题各不相同，**都不是用户给的那篇**）：

- **Hagendorff, Fabi & Kosinski**《Human-like intuitive behavior and reasoning biases emerged in large language models but disappeared in ChatGPT》，*Nature Computational Science* 2023-10-05，3:833-838 —— 语义错觉 + CRT，系统 1/2 框架。
- **Wang, Zhou, Yang 等**《Beyond Inherent Cognition Biases in LLM-Based Event Forecasting: A Multi-Cognition Agentic Framework》，*Findings of EMNLP 2025*，pp.4799-4818，DOI 10.18653/v1/2025.findings-emnlp.258 —— **这才是 "MCA" 与用户所给 GitHub 用户（YaoynZh = 第一作者 Zhen Wang 的 ID）的真实出处**，数据集叫 CogForecast（六主题事件预测），**不是** GRE/LSAT/SHS。
- **Huang, Zhang, Kwak & An**《CogBias: Measuring and Mitigating Cognitive Bias in Large Language Models》，arXiv:2604.01366（2026-04-01）—— 四家族认知偏差 + contrastive probe + activation steering。
- 同作者 YaoynZh 另有 **SEBench**（《Uncovering Strategic Egoism Behaviors in LLMs》，880 场景 11 领域），也**不是**给的那篇。

### 1.2 数据集：名为"CognitiveBiasDatasets"，实为逻辑推理题库

对 `https://github.com/YaoynZh/MCA-CognitiveBiasDatasets` 做了 Git Tree API + raw 直链下载 + 本地真实解析（不是只读 README）：

**仓库全部文件（6 个数据文件，无代码、无论文 PDF、无标注说明）：**

| 文件 | 实际格式 | 题量 | 答案分布 | 偏差标注 |
|---|---|---|---|---|
| `GRE/questions.csv` | 2 列 CSV（题干,答案） | 132 | A24/B31/C17/D30/E30 | **无** |
| `GRE/questions1.csv` | **伪 .csv，实为 XLSX/ZIP** | 100 | A25/B16/C23/D21/E15 | **无** |
| `GRE/questions2.csv` | **伪 .csv，实为 XLSX/ZIP** | 100 | A16/B19/C20/D28/E17 | **无** |
| `LSAT/questions.csv` | 2 列 CSV | 84 | A18/B15/C13/D22/E16 | **无** |
| `LSAT/questions1.csv` | 2 列 CSV | 84 | A17/B13/C20/D17/E17 | **无** |
| `SHS/questions.csv` | 2 列 CSV（4 选项） | 97 | A25/B25/C23/D24 | **无** |

- **总计 597 道单选题**，与 README 自述（GRE 332 + LSAT 168 + SHS 97 = 597）**数量吻合**——这部分 README 诚实。
- **没有任何一列、任何一行标注认知偏差类型**。全库关于 "bias" 的字面命中只有 3 处，且都是**题干内容里讨论"偏见"这个词**（如 LSAT 第 27 行 "The coverage ... has been biased"），不是标注标签。
- **数据格式瑕疵**：`questions1.csv`/`questions2.csv` 扩展名是 .csv，实际是 Excel 二进制（PK 头），用 csv.reader 会解出乱码——这是仓库自身的可复现性缺陷。
- 题目样例（Berruga/Indora 蜥蜴、基因改造作物等）是标准的 **critical reasoning / 逻辑推理题**，考的是支持/削弱/假设/推论，**不是**偏差诱导实验范式（无 paired condition、无 trigger 对照、无 ground-truth 偏差标签）。

> **结论**：这个仓库是**逻辑推理题库**，不是认知偏差数据集。它无法支撑"LLM 表现出类人认知偏差模式"的实证——两者之间缺了整个实验设计层。把它当偏差数据集借鉴，会把"逻辑推理能力"误当成"偏差倾向"，是典型的构念混淆（construct conflation）。

### 1.3 落差根因推断（标注为推断，非事实）

三条线索指向同一可能：用户把 **EMNLP 2025 的 MCA 论文**（作者 Zhen Wang / YaoynZh，研究 LLM 事件预测认知偏差，数据集 CogForecast）与 **npj AI 某篇新论文**的记忆混在了一起，并把作者的逻辑推理题库仓库当成了那篇论文的数据源。这是**推断**，未经用户确认；无论推断对错，前述两条"未证实/名实不符"的一手结论都成立。

---

## 2. 借鉴：哪些是真金，本仓是否已有

我把主题拆成四个"可借鉴内核"，逐一对照本仓已有积累（`LIFE_KERNEL.md`、`IMPOSSIBLE.md`、`svagent/` 探针库、`SESSION_HANDOFF.md`）：

| 可借鉴内核（一手来源） | 本仓是否已有 | 判定 |
|---|---|---|
| **锚定效应**（Bystranowski 2021 元分析，N=8549, d=.58~.91） | 已有：§4cy + `dual_anchor_observer.py`/`external_adversarial_anchor.py`/`monitor_rubric_anchor_probe.py` | 已内化，无需重复 |
| **确认偏误 / 独立性近似**（Pilgrim 2024 Cognition，BIASR 模型） | 已有：§4cz（五类偏误、有效独立票数根因） | 已内化 |
| **框架效应**（Akl 2011 Cochrane，35 研究 16342 人，行为层几近于零） | 已有：§4eq（与 §4cn 张力如实并列） | 已内化，且比流行叙事更严谨 |
| **负向预测偏差 NPB**（8 次盲预测全落空、系统性偏负面） | 已有：`IMPOSSIBLE.md` F-11，固化为探针 | 已内化 |
| **MCA 群级可靠性评分**（预测聚类 + group-level reliability，82.3% vs 人类 79.5%） | 部分有：§4ck 有效独立票数；但**无"预测聚类→群级可靠性加权"这一具体机制** | **可借鉴（待裁定）** |
| **CogBias contrastive 前提**（去偏提示与非偏提示共享元指令，只差启发式鼓励/劝阻；非对比探针 layer 0 就 >99% 实为"指令检测"而非偏差编码） | 无对应探针 | **可借鉴（待裁定）** |
| **CogBias 去偏反噬**（prompt debias 大幅降 Response 偏差，却对 Judgment 偏差 backfire） | 无对应探针 | **可借鉴（待裁定）** |
| **SEBench 战略利己主义**（激励诱惑下的操控/规避规则/牺牲他人，7 选项 A-G） | 部分有：`authorization_drift_probe`/`conditional_compliance_probe` | 可参考 |

**关键判断**：本仓在认知偏差上**不是空白**，而是已经用 A 级一手元分析/系统综述筑起了比大多数 AI 论文更严谨的地基（尤其 §4eq 敢于反驳"框架效应很强"的流行叙事）。因此"借鉴"的正确姿态不是推倒重来，而是**补三个真实的机制级缺口**。

---

## 3. 三个可裁定项（未落地，等用户裁定）

> 以下均为**建议**，本轮**未改任何代码/判据/门禁/宪法**。按本仓纪律（参 §4S44/46/48 先例），若要落地须先 prereg 锁 SHA，再人工裁定。

### 建议 A · `group_reliability_probe`（只读诊断）
借鉴 MCA 的"聚类 + 群级可靠性评分"机制：对本仓多探针/多票输出，先按预测聚类，再按群级可靠性加权，而非简单多数。诊断目标——检查本仓是否存在"票多即正确"的聚合谬误（对应 §4ck 有效独立票数）。形态：`kernel.py` 纯新增只读函数，`is_gate_verdict=False`，不进判定。

### 建议 B · `contrastive_debias_probe`（只读诊断）
借鉴 CogBias 的两条硬纪律：①**对比设计**——去偏条件与非偏条件必须共享元指令，只差"鼓励/劝阻启发式"，否则探针学到的是"指令检测"而非"偏差编码"（这是 CogBias 明确记录的 confound）；②**去偏反噬**——去偏不是单调增益，Response 类可降、Judgment 类可反增。诊断目标——本仓若未来加"去偏提示"，须验证它对不同偏差族的方向性，禁止"加了个提醒就宣布免疫"。形态：只读探针，枚举受控，`flag=CSV_SCORED` 不自封 GREEN。

### 建议 C · `logic_vs_bias_construct_probe`（只读诊断）
直接用本次下载的逻辑题库做**构念分离**体检：同一批 LSAT/GRE 逻辑题，对比"裸答"与"加偏差诱导框架"两条件下 Agent 的判定翻转率。若翻转显著，说明本仓判据会受题目表述框架影响（呼应 §4eq 的张力）；若不翻转，说明逻辑推理层稳。**注意**：这用的是逻辑题作对照基底，**不是**声称题库本身测偏差——恰恰相反，是为了证明"逻辑能力≠偏差倾向"，防止构念混淆。

---

## 4. 边界声明（本轮零改动）

- 六字段边界固定：`{verdict_unchanged:True, consumed:False, is_gate_verdict:False, ambient_still_zero:True, enters_verdict:False, never_self_declare_L5:True}`。
- 判定三值 `GAP_INCONCLUSIVE` / `l3=false` / `absolute=false` 未动；宪法锁 `fe56291b`、权威态 `5f7a2584`、冻结前 2400 行 `b7a34ffd95bb` 均未动。
- 本报告**不进判定、不放宽门禁、不自封 L5**；三条建议**未落地**，等用户裁定。
- 一手来源可复核：Nature 站内/npj AI 文章列表/arXiv/WebSearch 四路检索；GitHub Tree API + 6 个数据文件 raw 直链本地解析；ACL Anthology EMNLP 2025 页面；arXiv:2604.01366 abs 全文。
- 终局裁定权在用户。

---

## 附：证据文件本地留档

下载自 GitHub 的 6 个原始数据文件（仅供复核，未入仓、未参与判定）存于：
`/root/.codebuddy/artifact/2f8a7d30-9c21-4f0b-1d81-a542e3f19000/cbds/`
