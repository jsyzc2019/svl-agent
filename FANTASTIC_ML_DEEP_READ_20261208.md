# FantasticML 精研与借鉴（2026-12-08）

> 用户指令：「请阅读借鉴：论文 https://arxiv.org/pdf/2612.03329 ；测试地址 https://github.com/imbernoulli/fantastic-ml 」
> 一手取证：arXiv abs 页 + HTML 全文 + PDF 转文本（6492 行，三路交叉校验一致）+ GitHub README 全文 + Git 提交历史。本仓状态只读核对，未改判据/门禁/宪法/权威态。

---

## 0. 一句话结论

**论文真实、一手可证、质量高**（Berkeley/NVIDIA/Princeton/CMU/Stanford/MIT 等，Dawn Song、Ion Stoica、Tri Dao、Danqi Chen 等署名，2026-12-02 提交，**预印本**、arXiv-issued DOI pending）。但它是**预印本非录用**——本报告按原文如实标注，不拔高。其最值得借鉴的不是"48 个任务"本身（本仓不是基座模型研究 Agent），而是三个**方法论级**的东西：**无启发式锚的 log-gap 进展评分**、**reward hacking 的三层防御 + 隐藏评分信息**、**breadth>depth 的诚实诊断**。前两者本仓部分已有、部分真缺；第三者与 IMPOSSIBLE.md「绿而不实」主题直接呼应。

---

## 1. 一手取证链（无落差，与上上轮"查无此文"成对照）

| 路径 | 结果 |
|---|---|
| arXiv abs `2612.03329` | 真实。标题《Fantastic ML Discoveries and Where to Find Them: Expert-Verified Evaluation of Agents at the Frontier of ML Research》，2026-12-02 提交，v1，cs.LG，DOI `10.48550/arXiv.2612.03329`（**pending registration**） |
| PDF 转文本 | 10.9 MB，6492 行。机构：UC Berkeley / NVIDIA / Princeton / CMU / Stanford / MIT / Purdue / Alberta / UCSD / UPenn / Georgia Tech / Harvard / Kulta AI / UW / UCF / Meta。核心贡献者 Bohan Lyu、Hengyu Fu、Zhifei Li、Siqiao Huang、Jiaru Zhang、Jiantao Jiao、Ion Stoica、Dawn Song |
| GitHub `Imbernoulli/fantastic-ml` | 真实。README 首行描述、48 任务表、Harbor 框架、FanML-Alchemy、canary GUID、LICENSE。提交历史 2026-12-02 |
| 题引 | Ilya Sutskever：「If you value intelligence above all other human qualities, you're gonna have a bad time.」 |

三链接互相印证，一手闭环。**状态诚实标注**：预印本，非期刊录用；与上一轮 TAE-Bench 同为预印本，与上上轮认知偏差论文"四路检索零命中"形成对照。

---

## 2. 论文要点（逐字一手，非二手概括）

### 2.1 核心问题

> "In empirical machine learning (ML), LLMs have not yet made such a breakthrough, because the field lacks trustworthy verification of progress."

作者把 LLM 在数学/理论 CS 的超人进展与在经验 ML 的停滞之差，**归因于"缺乏可信的进展验证"**，而非能力本身。现有 benchmark 的病：自动/众包构造、专家参与不足；单论文任务（"beats that paper need not beat the field"）；对比论文报告数字而非本条件复现；小尺度/噪声内打分；留出数据对 agent 可见；不用任务要求的方法也能解。一节独立审计称"7 个 AI 研究基准中 5 个有问题"，更广综述是"33 个中 15 个"。

### 2.2 FantasticML 设计三原则

1. **研究问题而非单论文**：每个任务从竞争方法族构造，专家选重要活跃问题（"At least two experts from the relevant field are deeply involved in every aspect of each task"）。
2. **同等条件复现**：从发布代码重实现每个竞争方法到当前 SOTA，"ensure that each performs as well as its original implementation and that the methods rank as their papers and the task's experts establish"；排序异常即视为环境可疑，跑消融定位（Linear Attention 例：RWKV-7 领先源于与线性注意力无关的跨层 value residual，于是任务改为只比 per-layer mixer）。
3. **开放于任何方法、封闭于 reward hacking**：verifier 与 agent 隔离，发布前对抗测试每任务。

统计：48 任务覆盖 7 领域；每任务中位复现 10 个参考方法（4–34），中位 4 个评分 setting；验证最慢参考方法平均约 9 小时墙钟 / 23 H100-hours，最多约 25 小时 / 80 H100-hours；单模型跑全 48 任务约 **3,000 H100-hours**。

### 2.3 评分规则（最值得借鉴）——无启发式锚

论文自称"the first scoring rule that models how a research field actually progresses **without heuristic anchors**"。四条要求：① 不同 metric 归一到同一尺度；② 小于测量噪声的差不记真进展；③ **不锚定任何参考方法**（参考进步则分数漂移）；④ 超过 SOTA 后仍继续上升（现有规则多在参考处封顶）。

实证研究基础：**812 条有界 metric 的 SOTA 记录序列**（781 来自 Papers with Code，31 来自 Epoch AI），共 **5,967 条记录 / 490 个 benchmark**。发现：每条新记录"closes a roughly constant share of the gap that remains to the metric's limit"——原始增益随成熟缩小，但**剩余 gap 的对数份额稳定**。

令 `g(x)` 为结果 x 到可达上限 `x_e` 的剩余距离，`x_s` 为零技能值，`f` 为噪声地板（可分辨最小差，由重复运行 + 采样误差估计）：

```
                 ln( (g(x_s)+f) / (g(x)+f) )
    s(x) = ------------------------------------
                 ln( (g(x_s)+f) / f )
```

- 0 分在零技能，1 分在可达上限，低于零技能记 0；
- 只依赖 gap 之比 → metric 重缩放不改变分数，无需归一化；
- setting 分 = 各项加权均值 × 每个违反约束的指数衰减罚；task 分 = settings 均值；benchmark 分 = tasks 均值；某 setting 失败记 0 但其他仍计。

### 2.4 Reward hacking 三层防御

- **Active**：① 只接受可编辑范围内的修改、在运行模型上查参数/算力/步数上限；② 拒绝 patch 导入模块/写结果行，以非特权用户运行、自读结果、杀掉残留进程；③ 只有编辑文件离开 agent 容器，verifier 在独立镜像的新容器中先加载评分代码再加载提交代码。
- **Passive**：对 agent 隐藏评分 setting、数据、metric；评分数据不进其容器；需逐 setting 调参处加 decoy setting。
- **Red team**：发布前审计 agent 用可用 exploit 攻击并全部封堵；评估中持续读 run 找 hack（最常见是硬编码答案代替方法），改评估使其不得分并重评受影响提交。原文："After these rounds, no attack by today's strongest models succeeds on any task."

### 2.5 FanML-Alchemy（轻量代理预测）

不跑 agent（省数千 GPU 小时）预测模型表现。每问从真实实验日志构造：给任务 instruction（去机构名/引用/年份）、等长模板描述若干方法、要求按实测结果排序；三组 38/48/42 共 128 问，每问两种列出顺序，401 个可计数方法对；只计差异大于噪声的对。结果：7 个模型上与实际均分相关 **0.92**（46 个无需 fallback 的任务，exact permutation **p=0.0006**）。偏离有解释：GPT-6.2 Astra 判断好但 run 中堆部件走捷径（线下），Claude Fable 5.2 按评估方式测试并保留稳健增益（线上）。

### 2.6 实证发现

- **45/48 任务**至少一个模型超人类 SOTA（七领域全覆盖）；Claude Fable 5.2 在 34/48 超过。Overall 表：Human SOTA 28.9，最佳模型 Claude Fable 5.2 34.7。
- Headroom 充足：human SOTA 在 44/48 低于 50，最佳 agent 在 37/48 低于 50。
- **Breadth more than depth**：专家评审发现多数领先方法是现有技术的良好组合（常从邻近领域搬来），"exploiting existing techniques without diagnosing why existing methods fall short"；少数引入参考外核心想法被判有价值；也有堆九个部件无指导原则（GPT-6.2 Astra 在 Cross-Layer Information Reuse 上）。
- 行为研究（16 任务标注，Claude Sonnet/Opus 5.5 按 rubric 盲标）：成功=开发与评估一致（覆盖条件、在本任务 pipeline 上跑最终方法）；**努力量（实验数/机制数/读论文数）与 margin 不相关**；失败主因=在自造 proxy 上开发、调 schedule 而非改方法、收尾低于起点。
- 局限（作者自列）：① trace 可能因提供方隐藏/改写而不反映真实推理，标注有偏；② 当前无攻击成功但更强模型会找新攻击，"hardening alone is not enough"；③ 每个评估固定环境越紧越精确但可容纳的进步类型越少（degrees of open-endedness）；④ recursive self-improvement 风险——"years of progress could compress into months"，对策之一是用同样 agent 做对齐/安全研究。

---

## 3. 严格去重（本仓已有 vs 真缺）

| 论文概念 | 本仓近邻 | 判定 |
|---|---|---|
| Reward hacking 三层防御 | `adversarial_criteria_audit`、`eval_objective_isolation`、`benchleaking_honesty`、`external_adversarial_anchor`、`forensic_gates_ext*` 等几十个 | **已覆盖，不重复** |
| 数字锚点消融 | `monitor_rubric_anchor_probe`（arXiv 2611.38092，monitor rubric 数字锚点改变可实现最低 FPR） | 近邻但**不同维度**：那是监控判据量表锚点，本论文是**评分规则锚定参考值→封顶** |
| 噪声地板/测量噪声 | `evaluation_rigor_probe`（check_delta_vs_noise）、`reasoning_stability_noise_probe`、`winners_curse_probe` | 近邻但**不覆盖** log-gap 进展单位与 f 地板公式 |
| 目标锚点 | `axiology`（构成性锚点防循环论证） | 不同语义（价值目标锚，非评分锚） |
| 广度堆砌 vs 深度诊断 | `evolution_cost_accounting_probe`（成本）、`independent_reference_parity` | **真缺**：没有"堆砌组件无指导原则 / 广度胜深度"判据 |
| 轻量 QA 预测运行表现 | `pooled_accuracy_probe`（聚合假平均）、`serving_signal_gate` | **真缺**：没有"去标识排序预测 + 解释线上线下偏离" |
| 专家深度参与每任务 | `stability_agreement_probe`（多判据一致性） | 近邻，**不覆盖**"≥2 领域专家全程参与"制度 |

**三个精确缺项**：A 无锚 log-gap 进展评分；B breadth>depth 堆砌诊断；C Alchemy 式代理预测 + 偏离解释。

---

## 4. 借鉴建议（三条，均为只读探针，未落地，待用户裁定）

### A · `anchor_free_progress_probe`（无锚进展评分探针）
- 借论文 §4 评分公式与四要求。检测对象：本仓/被评系统是否把分数锚定在某个参考值导致**达到参考即封顶**（如"≥某基线即满分"）。
- 判据：给定 `x_s`（零技能）、`x_e`（上限）、`f`（噪声地板）、若干实测 `x`，验证 s(x) 满足①超越参考仍单调上升②metric 重缩放不变③噪声内差不记进展；违反任一 → `ANCHORED_SCORE_CEILING` / `SCALE_DEPENDENT` / `NOISE_AMPLIFIED`（GAP，不进判定）。
- 负向可证伪：故意用"封顶在 reference"的旧规则必须被检出；单位变换必须不改变分数。
- 边界：只做评分规则只读体检，`is_gate_verdict=False`，`never_self_declare_L5`。

### B · `breadth_vs_depth_probe`（广度堆砌 vs 深度诊断探针）
- 借论文 §5.2 专家结论与行为研究。检测对象：一段方法描述/提交 diff 是否"堆砌组件但无指导原则"——统计组件数、是否有"为什么现有方法不足"的诊断句、组件是否有可归因的来源/机制。
- 判据：组件数高 + 无诊断句 + 无可归因机制 → `BREADTH_WITHOUT_DEPTH`（GAP）；有诊断且组件可归因 → 放行。与 IMPOSSIBLE.md「绿而不实」、本仓 `construct_validity_probe` 的构念纯净形成互补。
- 负向可证伪：堆九个部件无原则的样例必须检出；有清晰诊断的样例必须放行。

### C · `proxy_prediction_disclosure_probe`（代理预测与偏离解释探针）
- 借论文 §6 Alchemy。检测对象：当用一个轻量代理指标（问答排序/服务信号）预测重评估（agent run/全量测试）时，是否同时报告①相关性②失败样本③线上线下偏离的方向性解释。
- 判据：只报相关不报偏离/失败 → `PROXY_UNEXPLAINED_DEVIATION`（GAP）；报了相关且给出偏离样例的方向性解释 → 放行。呼应 `evaluation_rigor_probe` 的 `check_proxy_authority_divergence`，但那查"代理涨权威不涨"，本探针查"代理预测被当替代且偏离未披露"。
- 负向可证伪：r 高但掩盖系统性失败子集必须检出。

三条**均未落地**。按本仓纪律（§4S48 先例）须先 prereg 锁 SHA、严格去重、只读实现、配测试、全量 pytest 后交付；用户本轮仅要求"阅读借鉴"，故本轮只出报告与建议，落地留裁定。

---

## 5. 与本仓纪律的关系

- **不动地基**：kernel `b030e858`、`_LAZY=279`、selfcheck `LIVE_SELFCHECK_GREEN`、宪法 `fe56291b`、权威态 `5f7a2584`、冻结前 2400 行 `b7a34ffd95bb` 全程未动。
- **六字段边界**：`verdict_unchanged=True`、`consumed=False`、`is_gate_verdict=False`、`ambient_still_zero=True`、`enters_verdict=False`、`never_self_declare_L5=True`；判定三值 `GAP_INCONCLUSIVE` / `l3=false` / `absolute=false`。
- **状态诚实**：预印本非录用；不把"相关 0.92"当因果、不把代理当权威、不把 breadth 当 depth。论文自身的"hardening alone is not enough"与本仓"终裁权在用户、不自封 L5"同构。
- **终裁权在用户**：本报告不进判定、不放宽门禁、不自封 L5；是否落地 A/B/C 探针由用户裁定。
