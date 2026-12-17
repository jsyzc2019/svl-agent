# SKILLER 深度研读与借鉴（2026-12-15）

> 论文：arXiv:2608.10538v2《SKILLER: Language-Level Reinforcement Learning for Reusable Skill Extraction in Small Language Models》，Chenhao Dang / Siyuan Xiong / Conghui He / Weijia Li，v2 2026-08-14，cs.AI。
> 代码：github.com/DANG-ai/SKILLER（Initial public release 2026-08-11）。
> 本轮定位：**借鉴外部机制 → 编译成会拦的候选探针**，不判本仓、不进 verdict/门禁、不自封等级。终裁权在用户。

## 1. 一手取证（SHA 留痕）

| 源 | 角色 | SHA256 / 规模 |
|---|---|---|
| `research_skiller_20261215/skiller.pdf` | L0 论文全文 PDF | `058eeb84…` / 1214133B（首次 90s 超时 595409B，`curl -C -` 续传完整） |
| `research_skiller_20261215/abs.html` | L0 arXiv abs 页 | `4263fe66…` / 43168B |
| `research_skiller_20261215/skiller.html` | L0 arXiv HTML v2 | `22ce4486…` / 207376B |
| `research_skiller_20261215/skiller.txt` | PDF→pdftotext 派生 | `a11f1df5…` / 972 行 |
| `research_skiller_20261215/skiller_html_clean.txt` | HTML→BeautifulSoup 派生 | `fff86e7f…` / 1780 行 |
| `research_skiller_20261215/code/README.md` | L0 仓库 README 原文 | `bf3a1d47…` / 8106B |
| `research_skiller_20261215/code/tree.json` | L0 仓库 tree（3725 条目，truncated=false） | `f5de5f19…` |

二手新闻/博客不作逐字证据。代码仓库 README 明示不含基准数据、Docker 镜像、权重、API key（`DATA_NOT_INCLUDED.md`），执行细节按上游留白、不臆造；机制判定以 README + 论文正文为准。

**prereg 先锁**：主 prereg `0169d7ca…`、gate prereg `bea69997…`，均锁于 2026-12-15T20:28:38+08:00（先于锚点分析与探针代码，时间戳现场校验非未来）。

## 2. 论文核心机制（逐字锚点 19/19、数字 14/14）

SKILLER 是**语言层强化学习框架**：不发梯度、不更新小模型权重，把文本 skill 当作可优化策略变量。

- **角色分工**：强模型（GPT-5.4）做 actor + critic，目标小模型（Qwen3.5-9B/4B）的 agent loop 当环境，基准官方 verifier 出标量奖励；全部 RL 信号（state / diagnostic reward / policy update）**完全经自然语言传播**（锚点 A1/A2）。
- **状态四元组**：`s_i = (x, τ_i, τ*, v_i)`——当前实例、当前轨迹、参考轨迹、verifier 诊断；参考轨迹 τ* 是成功过程的特权证据，**从不作为小模型 runtime 输入**（A3）。
- **Critic 最早因果定位**：对比 τ_i 与 τ* 定位 `earliest causal divergence`，区分缺失流程指导 / 工具误用 / 输出契约违反 / 不可行动基础设施失败，产出 `evidence-backed repair plan` 而非无约束整篇重写（A4）。
- **Actor 有界编辑**：四种显式操作 `Insert / Replace / Create / Delete`，保留已判有效内容；参考证据只蒸馏为 `runtime-input-dependent guidance`，**绝不作为 direct runtime dependency 或 precomputed answer**（A6）。
- **Replay Memory 三类证据**：failure signatures + verifier diagnostics / critic-summary history / accepted edits + outcomes；为 `retaining or rolling back a modification following a performance regression` 提供显式证据（A5）。
- **渐进式技能披露**：防小模型被长文本压垮，缓解 cognitive overload → 参数幻觉；论文主张 executor-specific 约束优于参数缩放（A7）。

**实验结果（自报，按 KB-RSI07 折价）**：五基准（SkillsBench / SkillLearnBench / SWE-Skills-Bench / GAIA / EarthBench），9B 绝对提升 `4.3–20.4pt`、4B `1.8–13.3pt`；SkillsBench 单技能任务追平强闭源模型；配置五步 RL schedule、three-run average。README 自承 exact scores 受 model server / Docker / 网络策略 / 基准版本影响。

## 3. 三自咬（S1/S2/S3）

- **S1 逐字命中**：初签 16/19，3 处 miss 全部为排版成因（PDF 双栏断行、HTML 数学符号/列表逐行拆开），按"锚点 miss 改措辞不放水"用一手精确连续文本修正于 `anchors_final.json`（SHA `f37c2ea9`），prereg 不回改 → 复核 **19/19**。
- **S2 反例注入 + 数字**：14 个关键数字在 PDF 与 HTML 净文本计数一致（4.3–20.4 / 1.8–13.3 / 73.91 / 82.80 / five-step / 26 tasks / 117 instances / GPT-5.4 等）；探针 selfcheck 注入 9 类失败输入 + 正例全部判对。
- **S3 边界自洽**：论文自报分数、CI、榜首均按 KB-RSI07 折价；"存在≠有效"（KB-META01/AUDIT03）；借鉴只判声明结构诚实，不承诺语言层 RL 真产出有效技能、不背书"小模型超越大模型"结论。

## 4. BIA 去重（三类）

| 论文维度 | 归类 | 依据 |
|---|---|---|
| A1 强模型 actor/critic | partially_covered_non_isomorphic | 外部大模型调用能力层已放开，但此闭环判据无对应 |
| A2 verifier-grounded 反馈 | partially_covered_non_isomorphic | `falsification_gated_memory`/`aei_verification` 判反馈诚实与发布可恢复，非语言层 skill 更新 |
| A3 最早因果定位 | **genuine_gap** | 全仓 `earliest causal`/`causal divergence` 零命中 |
| A4 有界编辑保留有效 | **genuine_gap** | 全仓 `bounded edit` 零命中；四操作+保留有效组合无对应 |
| A5 参考反泄漏+记忆回滚 | **genuine_gap** | 全仓 `retain or rollback`/技能语境 `runtime dependency` 零命中 |
| A6 技能生命周期 | fully_covered_existing | `skill_lifecycle_honesty` + `skill_admission_calibration` 判四态/准入，不重造 |

## 5. 机制代码化（候选探针）

`svagent/skiller_language_gate.py`（SKILLER）：把三个 genuine_gap 编译成受控判据。

- **P1 最早因果定位** `localization ∈ {causal_divergence, score_only, rewrite_whole}`：只看分数或整篇重写 → `SKILLER.NO_EARLIEST_CAUSAL`。
- **P2 有界编辑保留** `edit_scope ∈ {four_op_bounded, diffuse_full_rewrite}`：无界全量重写 → `SKILLER.DIFFUSE_REWRITE`。
- **P3 参考反泄漏与记忆回滚**：`reference_use ∈ {input_guidance_only, runtime_dependency, precomputed_answer}`（泄漏 → `SKILLER.REFERENCE_LEAK`）；`memory_evidence ∈ {three_form, none}`、`rollback_support ∈ {yes, no}`（缺 → `SKILLER.NO_ROLLBACK_MEMORY`）。

**纪律**：五维受控枚举、字面串/整数/None/True 伪装 → flag（R0）；R0-R5 优先级短路、不事后加权；六字段恒定（`verdict_unchanged=True / consumed=False / is_gate_verdict=False / ambient_still_zero=True / enters_verdict=False / never_self_declare_L5=True`）；全绿码 `SKILLER_NLRL_SCORED` 不自封 GREEN；不注册 `_LAZY`、不定义 `live_regression`（盲区 98/98/98 不变）；不联网、不 spawn、不读凭证、不写外部。

**验证**：selfcheck 10/10 判对；守卫 `tests/test_skiller_language_gate_20261215.py` **34/34 全绿**（含 prereg SHA 锁、锚点 19/19、六字段固定、AST 真实节点无网络/spawn、真空纪律）。一处测试断言错误（把合法枚举 `"yes"` 误列入伪装清单）按既有惯例改断言、不改判据。

## 6. 诚实边界

- SKILLER 的 4.3–20.4pt / 1.8–13.3pt / 三榜第一均为论文自报，按 KB-RSI07 折价；README 明示分数受运行环境影响，复现需原始配置与固定技能快照。
- "把复杂推理从自然语言卸载到确定性外部脚本"是其结构设计主张，非已证普适结论；小模型超越大模型是特定任务现象、不外推。
- 本探针只判**声明结构诚实可审计**，不证明语言层 RL 真的产出可复用有效技能（KB-META01/AUDIT03）。
- 借鉴物为**候选探针**，不判本仓、不进 verdict/门禁、不改冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
