# Safari 借鉴报告：AlphaLab（arXiv:2604.08590，Morgan Stanley）

- 日期：2026-12-10
- 材料：arXiv:2604.08590v1《AlphaLab: Autonomous Multi-Agent Research Across Optimization Domains with Frontier LLMs》（Morgan Stanley，2026-03-31，43 pages / 12 figures）+ 作者项目页 https://brendanhogan.github.io/alphalab-paper
- 一手取证：`audit_alphalab_20261210/sources.json`——arXiv 官方 HTML 全文 curl 原始字节 SHA256 `fd1a3089`/491845 字节（二进制级）；项目页 curl 原始字节 SHA256 `55a32838`/21600 字节（二进制级）；arXiv abstract 页 WebFetch 正文锚点。prereg 编译前锁 SHA `5c64a678`
- 取证分级：S1/S2 为 curl 二进制级指纹；S3 为 WebFetch 正文锚点，不混同、不伪称 curl 取证。PDF 下载 20 分钟未完成（约 7.2MB/16MB，arXiv 限速），已删除、不纳入取证链，诚实标注。
- 代码仓库：https://github.com/morganstanley/MSML/tree/main/projects/alpha-lab（本次未逐字精读代码，只做论文 + 项目页机制借鉴）

## 1. 为什么选它（严格去重）

召回去重（§9d）：playbook / domain adapter / adversarial evaluation / fresh critic / strategist / worker loop / budget graduation / multi-model / online prompt optimization / data leakage / lookahead bias / research report / explorer agent / evaluation correctness / prompt engineering by model 共 **15/15 全部 n=0**。

逐字扫描（负面断言覆盖律）：persistent playbook / do-not-attempt / online prompt optimization / fresh critic / no shared context / lookahead bias / budget graduation / broad exploration / focused refinement / multi-model campaign / complementary search / domain adapter / Worker loop / error rate spike / patch domain knowledge 全 0；`data leakage` 命中 2（LIFE_KERNEL / SELF_IMPROVEMENT_GOVERNANCE_DEEP_READ 治理文档）、`adversarial evaluation` 命中 1（`deployment_fidelity_probe` 部署保真），经核验**非同构**。

相邻探针核验：
- `multi_agent_orchestration_gate`（MAO）：通用多智能体角色边界/编排/状态机/恢复/上下文治理/自进化闭环——其 `self_evolution_loop` 是 executed→evaluated→reflected→optimized 通用闭环，**不含** "fresh Critic 无共享上下文独立审计评估框架"与"评估正确性为最高属性"；
- `demolab_research_design_gate`（DRD）：研究纪律/掉队者/未决诚实/UI 版式守卫——`design_guard` 判字体/对比度/装饰，**不是**评估框架正确性；
- `code_review_pipeline_gate`（CRP）：代码评审风险分级/审批绑 commit/findings 分级——是评审门禁，**不是**自主研究的对抗式评估构建；
- `deployment_fidelity_probe`：adversarial 命中为部署保真对照，非 Critic 无共享上下文审计。

**结论**：五个维度是真新增量，非重复造牙。

## 2. 精读结论：它把"自主研究"做成评估正确性优先、知识可累积的工程闭环

摘要定调：给定数据集 + 自然语言目标，AlphaLab 无需人工干预走三阶段——(1) 适应领域并探索数据、写分析代码、出研究报告；(2) **构建并对抗式验证自己的评估框架**；(3) 经 Strategist/Worker loop 跑大规模 GPU 实验，在 persistent playbook 中积累领域知识，**作为一种在线提示优化**。所有领域特定行为由**模型自己生成的 adapter** 参数化，同一管线处理性质不同的任务。与本仓 §9c-§9g（一手取证/严格去重/知识自循环/元原则反哺/自动运行）高度同构。

### 对抗式评估构建（A1）

论文原文：

> Evaluation correctness is the single most important property of an autonomous research system.
> If the metric is wrong, every experiment optimizes the wrong objective, the playbook fills with false knowledge, and errors compound silently.

Phase 2 是对抗循环：`Builder --code--> Critic --review--> {Tester if no critical issues; Builder otherwise}`。

> The Critic, a fresh agent with no shared context, audits for data leakage, lookahead bias, and metric errors.
> The Tester writes and runs an automated test suite; the loop terminates when all tests pass or a maximum iteration count I_max is reached.

关键纪律：① Critic 是**无共享上下文**的 fresh agent（独立视角，避免上下文偏见）；② 发现 critical issue 必须回 Builder，**不得直接进 Tester**；③ 全测试通过才终止，且设 I_max 上限——作者诚实指出"被要求找问题的 LLM 会一直找到可挑的毛病"，实践中 5–10 轮解决实质问题后剩余是风格性的。

这条与本仓"一手取证/严格去重/改工具不放水/自洽≠有效"同构：**评估正确性（判据）优先于实验产出**，且用独立审计者 + 上限防无限挑刺。

### persistent playbook 在线提示优化（A2）

> It is injected into the context of every subsequent Strategist and Worker call, creating a feedback loop that functions as online prompt optimization: by the end of a campaign, it contains domain-specific methodology that did not exist at launch.
> Workers do not communicate directly; the playbook is the sole channel through which one Worker's findings reach the next.

项目页：

> It starts empty; by the end of a campaign it contains domain-specific methodology that did not exist anywhere in AlphaLab's prompts or code at launch. The "do not attempt" entries are as valuable as positive findings, preventing budget waste on disproven approaches.

关键纪律：① playbook **从空开始**（不预置结论）；② 正向方法与 **do-not-attempt 负向条目并存**，负向条目同等重要、防止预算浪费；③ worker 间**唯一通信通道**是 playbook，不得直连；④ 注入每次后续调用形成反馈；⑤ 不得声称含 launch 时已有方法。

这与本仓 §9d 知识循环 / 知识卡 / §9f 自动运行 / §9g 元原则反哺同构——知识从空积累、可证伪条目（do-not-attempt ≈ 本仓"负面断言覆盖律/判据自咬"）、跨 agent 只经知识通道。

### 预算成熟度渐变（A3）

> Budget management is graduated from broad exploration (B>20) to focused refinement (B<=10) to stopping (B=0).

三阶段与预算严格绑定；stopping 后不提实验。映射本仓"按阶段/约定节奏推进、攒批推送、不越界"。

### domain adapter 自生成（A4）

> a collection of 11 files comprising a manifest (metric definitions, experiment structure, entry points), 9 prompt templates (one per agent role), and a domain knowledge document that is injected into every agent's context for the entire campaign.
> Phase 0 resolves the adapter by resuming from a prior campaign, customizing a built-in template, or, for novel domains, generating all 11 files from scratch by examining the dataset and searching the web for relevant prior work.

项目页：

> prompt engineering is performed by the model, grounded in the actual data.

关键纪律：adapter 含 manifest + 9 个 prompt 模板（每角色一个）+ domain knowledge 文档；novel domain 由模型从数据 + 文献**自生成全部文件**；知识文档注入每个 agent 全程上下文。映射本仓 §9f 自动运行 + 元原则凝炼（prompt/原则由系统基于材料生成而非人工写死）。

### 多模型互补搜索（A5）

> The two models discover qualitatively different solutions in every domain (neither dominates uniformly), suggesting that multi-model campaigns provide complementary search coverage.

两个 frontier 模型（GPT-5.2 / Claude Opus 4.6）每域都发现性质不同的解、无统一支配者；即便同族 Opus 与 Sonnet 4.6 也不同。纪律：单模型不得宣称互补覆盖、不得宣称统一支配、同域多模型发现须独立记录。映射本仓双闸门 / 独立回源 / 多源融合不互相代替。

## 3. 与本仓 §9c-§9g 的同构映射

| AlphaLab 机制 | 本仓同构锚点 | 判据 |
|---|---|---|
| 评估正确性最高属性 + fresh Critic 独立审计 | §9c 一手取证、改工具不放水、KB-R07 自洽≠有效 | critical issue 必回 Builder，不进 Tester |
| playbook 从空开始 + do-not-attempt 负向条目 | §9d 知识循环/知识卡、负面断言覆盖律、判据自咬 | 正负条目并存，缺负向即红 |
| worker 唯一通道 playbook | §9d 跨 agent 只经知识库、token 仅内存 | worker 直连即红 |
| 预算三阶段严格绑定 B 值 | 按阶段/攒批节奏推进、不越界 | stopping 严格 B=0，之后不提实验 |
| adapter 由模型自生成 + 知识文档全程注入 | §9f 自动运行+元原则凝炼、grounded in data | novel domain 不模型生成即红 |
| 多模型互补、无统一 dominator | 双闸门/独立回源/多源融合 | 单模型宣称互补即红 |

## 4. 交付物

| 文件 | 内容 |
|---|---|
| `svagent/alphalab_research_gate.py` | ALP 候选探针，5 维度机制代码化：adversarial_evaluation / playbook_online_prompt_opt / budget_graduation / domain_adapter_selfgen / multi_model_complementarity；7 个受控枚举；六字段真 bool 恒等；selfcheck 30 shots + live 全绿，反例全红 |
| `tests/test_alphalab_research_gate_20261210.py` | 58 项可证伪守卫（含一手 SHA 完整性、冻结面、_LAZY 22 守恒） |
| `audit_alphalab_20261210/` | sources（S1/S2 二进制级指纹 + S3 正文锚点）/ prereg（编译前锁 SHA `5c64a678`）/ result |
| 本报告 | 精读结论 + 同构映射 + 诚实边界 |

## 5. 自我纠错（如实记录）

守卫测试 `test_a3_phase_mismatch[15-stopping]` 暴露探针语义漏洞：过渡区间（B=15）原允许声称 stopping。按"改工具不放水"**收紧探针判据**——stopping 严格对应 B=0，`budget!=0 且 phase=stopping` 一律判 BUDGET_PHASE_MISMATCH。这是收紧（更符合论文原文 "stopping (B=0)"）而非改测试预期、非扩权，不改变 prereg 已锁的 claim 与维度集合。

## 6. 诚实边界

- 候选探针代码化 ≠ 落盘采用生产机制（§9c）：不进 verdict、不编译门禁、不翻三值六字段、不自封 GREEN、不注册 _LAZY、不联网、不 spawn。
- 自洽≠有效（KB-R07）：selfcheck 全绿只证明可证伪守卫在场，不等于机制已被生产采用。
- benchmark 数字（CUDA 4.4×/91×、pretrain 22%、traffic 23–25%）与 API 成本 $150–200 为作者自述，按 KB-RSI07 折价，只取结构纪律、不取数字为判据。
- 软描述编译为受控枚举/真 bool 是解释性离散化，离散边界（B>20/B≤10/B=0、I_max、tau=0.4）来自论文逐字锚点，如实标注。
- S1/S2 为 curl 二进制级指纹；S3 为 WebFetch 正文锚点；PDF 下载未完成已删除、不纳入取证链，不伪称取证。
- AlphaLab 代码仓库未逐字精读，只做论文 + 项目页机制借鉴；不臆造代码层细节。
- 终裁权始终在用户。
