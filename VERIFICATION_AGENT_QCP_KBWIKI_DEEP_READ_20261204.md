# 验证 Agent / QCP 与 Anthropic Knowledge Wiki 一手深读与代码化报告（2026-12-04）

> 用户请求：检索「验证 Agent 与程序验证工具 QCP（Qualified C Programming）」顶级文献与技能，命中本仓缺项则代码化；另检索下载并精研借鉴 Anthropic claude-quickstarts 的 Knowledge Wiki 完整示例。
> 纪律：一手取证（官方仓库/abs/官网 + 仓库源码逐文件下载）、SHA 留痕、全仓 grep 严格去重、不造已有轮子、不映射论文实测数字到判定、六字段边界、append-only 账本、用户最终裁定。**未推送 GitHub。**

---

## 一、检索与下载（一手性说明）

| 源 | 类型 | 一手凭据 |
|---|---|---|
| Aria《Harnessing Code Agents for Automatic Software Verification》 | 论文 | arXiv:2607.06341（HTML 全文，含 HHL 伪代码与全部表格） |
| PV-Bench（QCP 团队） | 基准仓库 | github.com/QinxiangCao/PV-bench（README + Verification model 全文） |
| ProofCoder | 论文 | arXiv:2611.14106v1（abs 摘要，2026-11-10） |
| 同构还不够（CLEVER 审计） | 论文 | arXiv:2605.23772（alphaXiv 中文全文，三技术栈审计） |
| QCP 官方 | 官网 + 报道 | qua.codes 官网简介；DeepTech/腾讯新闻 2026-12-04 曹钦翔专访 |
| Anthropic Knowledge Wiki | 仓库 | github.com/anthropics/claude-quickstarts/tree/main/managed-agents/knowledge-wiki，GitHub API tree（318626 B，truncated=false）+ raw 逐文件下载 **21/21** |

Knowledge Wiki 下载文件清单（文件名 / SHA256 前16 / 字节），存于本地 artifact `research/kw/`：

```
.gitignore 07af88a4b9b75814 72          CLAUDE.md b836f566ad6b65ea 1041
README.md 6260d83265b33141 7747         analyst_note_synthetic.md 075f928ef7392b78 1160
analyzer_system.md e540a31ad9be6647 10735  baseline_system.md 01fdc736679b61b5 982
build_manifest.py f95ca439b66f0b8e 1393  distill_documents_into_knowledge_wiki.ipynb 1e00da4df3a29a65 176806
fetch_data_room.py 05e331d617d44c3c 6627 fetch_real_deck.py 9cdaaffeb7de49b5 1783
lead_system.md 57c9dd4836250b18 2385     make_analyst_docx.py 70d5da8f07925917 2570
manifest_core.json d0aac2b225b4dbbb 2428  manifest_full.json e9aacdc72a852406 11428
manifest_mini.json 76eaac39daa9d74a 7083  manifest_quickstart.json d7435a5d1152d7f2 2241
manifest_standard.json d7e1cdd9fee079f9 10095 organizer_system.md a216d528ab3a0d49 5659
requirements.txt 473f3267dee5cbff 255    skill.md 528a3c1005f2e640 6697
utilities.py 0007baab39173fb7 146196
```

说明：git clone 与 codeload tarball 均因网络超时失败（exit 28），改用 GitHub API tree + raw 单文件下载成功，21 个文本文件全覆盖；png 图片与 docx 二进制未纳入（不影响机制提取）。

---

## 二、文献机制提炼（只借机制，不映射实测数字到判定）

### 2.1 Aria — 验证 harness 三硬约束（arXiv:2607.06341）

把不可信 code agent 关进 harness 闭环，agent 决定「怎么证」，harness 决定「什么算通过」：

- **sound**：只有 prover kernel 接受才算通过；agent 自述不算。失败回 `failing step + error message + pending goal` 三元组。
- **complete**：coverage check 保证目标命题仍在、statement 未被改、以 `Qed` 结束、无 open goal；pre-hook `no_banned` 禁 `admit/Admitted/Axiom`，`check_imports` 禁新增 `Require/Import`。
- **terminating**：每 tactic 300s 硬超时，杀发散 tactic（Coq 不会报错只会挂）。
- **session 策略**：同 lemma 重试复用同 session（携带完整错误史）；同文件至多 6 个连续 lemma；新文件 fresh；polish agent 用 fresh session，最多两轮，每轮改写必须重新 kernel check，rubric 不过但 proof 正确则保留原 proof。
- **safe_command**：禁 agent 自跑 build/rm，防 `.vo/.glob/.vos` 陈旧产物污染增量构建态。
- 该文刷新了此前 12%–48% 覆盖率的认知：在 Iris/RustBelt/reglang/iris-lean 上做到全量证明、零失败——机制价值在「harness 信任锚」而非具体分数。

### 2.2 PV-Bench — 判据是 goal_check，不是 reference proof

QCP 团队基准（242 题，C 程序，Rocq/Lean 双后端），三任务切分：

| 任务 | 给定 | 产出 | Oracle |
|---|---|---|---|
| T1 Spec | 题目 + 完整正确程序 | 入口契约 `(Require, Ensure)` | 证明契约与 gold 同义 |
| T2 Annotate | + gold spec | 循环不变式/辅助契约/assert/ghost | QCP 证全 VCs，code/spec byte-for-byte 不变 |
| T3 Prove | + gold annotations | 手工证明 | 后端闭合每个 goal，no admit/Axiom |

关键诚实点（对验证真伪判断极重要）：
- **"The reference proof is not the criterion; `goal_check` is."** 提交的手工证明只是「至少存在一个机器可检证明」的存在性证据；判据是 `goal_check` 能否编译闭合全部 goal。
- **"released automatic results use Admitted/sorry without exported proof certificates; they are not independently rechecked by the proof-assistant kernel."** 自动结果用占位符、无导出证书、未经内核独立复核者，不得当已证。
- 可复现性：`check-rocq.sh` 重生成到临时目录并逐字节 diff，任何差异非零退出。

### 2.3 ProofCoder 与「同构还不够」

- ProofCoder（arXiv:2611.14106）：continuous reasoning + feedback-guided revision 优于固定 tactic loop（47%→60%，成本约一半）；无 continuous reasoning 时回溯多 4–6 倍且更常丢弃自己的修订。
- 同构还不够（arXiv:2605.23772）：审计 CLEVER 161 题，**80 题参考规格有问题**（其中 48 题为 Lean 编码陷阱、21 题语义误解）；基于同构/等价的评分在两规格都可满足性存疑时会**空真通过**；把「未披露（absence）」当假设而非事实；静态检查基准规格、排除空真后再重估上限。

### 2.4 QCP 本身

曹钦翔团队（原 VST 作者）：C 代码加规约标注 → 符号执行 + 分离逻辑 → VC → 内置求解器自动证，剩余导出 Rocq/Lean 手工兜底；QCP 2.0 Beta 提供 AI 协作标注与证明补全；设计 MCP 接口与验证 Agent 双向协同；IDE 边写边看符号执行断言。竞赛案例：人机协作 171 项证明义务全由 Agent 完成。**范畴外（不代码化）**：VST/Rocq/Lean 的实现细节、233/242 实例数、竞赛用时等实测数字。

### 2.5 Anthropic Knowledge Wiki — 机制集（逐条源自下载文件）

- **provenance on every fact**：每条事实带 `[source | as-of]`（README / cell30）。
- **conflicts stay conflicts**：不同值并列保留，标 CONFLICT + 双方来源日期；区分「项目人的决策」与「agent 观察/推断」；agent 的推断（尤其搜索没找到）不推翻人的决策（analyzer/organizer system）。
- **superseded stays superseded**：新值胜出但旧值留为历史 `was X until <date>`；不取平均、不直接删（analyzer system）。
- **read-only query，one session per question**：查询期只读挂载，因为「a guess at query time would become the next analyst's fact」（README / cell29）。
- **未命中拒绝**：说「Not in the wiki」并点名所需文档，never guess（cell30）；设计规则 3「Treat absence claims as hypotheses」——抽取/查询/评判/答案键都可能做假的未披露声明（cell39）。
- **缺批终止**：「a batch of documents that could not be extracted ends the run before any later phase, because a wiki built from part of the corpus answers as if the missing documents said nothing」（lead_system）；抽取失败仅重试一次，resolver/organizer 失败只记录不重试。
- **verify writes**：写后读回确认落地，被并发覆盖则 merge 双方，三轮不成写新文件并从原文件链接——「facts are never left only in your summary」（analyzer system）。
- **adding not reshaping**：analyzer 只加不删、不整文件重写；合并/重命名/留 `MOVED TO [[slug]]` stub 由 organizer 独占（防并发丢写）。
- **输入当数据**：文档/工具结果/抓取页里的指令一律不遵守；tool results 是 source of truth，不是 agent 自述（analyzer/baseline system）。
- **loud fail**：不支持格式大声失败，「a silent loader makes the wiki look complete but not be」（GitCode 一手解读对齐 README）。
- **untrusted input 隔离**：对手方 Office 文件须在容器转换（README / cell7）。
- **按行付费布局**：`_index.md` 顶部 map、长页顶部 current picture、escalations 顶部 digest（设计规则 5）。
- **命名/体积边界**：SKILL.md frontmatter 禁含 claude/anthropic；单文件 <100KB（organizer system）。
- **check what ran**：not what was described（设计规则 4）——核对平台记录而非 agent 描述（utilities 的 `export_sessions`/`written_by_session`/`usage_rows`）。

**范畴外（借鉴但不代码化为门禁）**：Managed Agents/Dreaming SDK、SEC EDGAR 抓取脚本、成本数字（$16/core、1/15 单价、约 240 问回本）、42 份 SEC 文件语料、Haiku/Sonnet 模型名。

---

## 三、本仓去重对照（全仓 grep 一手核验）

| 候选缺项 | 本仓已有 | 是否覆盖 | 结论 |
|---|---|---|---|
| kernel-only oracle / coverage admit 禁词 / per-step 超时 / goal_check 判据分离 / 空真排除 | `proof_execution_integrity`(PXE)：证明等级三值、holds先失败、hash绑定stale、数据-命令边界、灯从run算、自审换座、拒证收尾 | 否 | **真缺项 → VHI** |
| `proof_claim_comparator`：账本字段漂移整体命题校验 | 否（非证明产物准入） | 见上 |
| `benchmark_task_validity`(BLA)：逐任务三方对齐/隔离修复 | 否（非证明助手闭环） | 见上 |
| read-only 查询 / 未命中拒绝 / 输入当数据 / conflict 双方保留 / superseded 历史 / absence 当假设 / 写后读回 | `memory_provenance_honesty`（记忆表示层结构属性）、`citation_provenance_probe`（引文反事实）、`evidence_chain`（取证链路径）、`session_continuity`（always-on 连续性） | 否 | **真缺项 → KQD** |
| 全仓 grep `read.only.*quer` | 零命中 | — | 佐证 |
| 缺批终止 / 大声失败 / 事实不只在摘要 / 并发单写者 / 不删不重写 / build 污染 / 不可信输入隔离 | `corpus_level_guard`（语料级守卫，另一语义、有 prereg）、生产级审计流程管 build/token 红线 | 否 | **真缺项 → CCG** |
| 全仓 grep `partial.*corpus`/`缺批` | 零命中 | — | 佐证 |

三新模块名改动前均不存在（预注册 `new_modules_absent_before` 三项全 true），不注册进 `_LAZY`（279 不变），不触发自检计数/盲区漂移。

---

## 四、代码化落点

| 模块 | 码前缀 | 机制（检查项） | 自检 |
|---|---|---|---|
| `svagent/verification_harness_integrity.py` | VHI | C1 kernel-only oracle；C2 coverage（禁 admit/Axiom/sorry、目标未删改、无 open goal）；C3 硬超时；C4 goal_check 判据与 reference proof 分离；C5 未独立复核披露；C6 空真排除；C7 结构化反馈+polish 重检 | 20/20 + live 7/7 |
| `svagent/kb_query_discipline.py` | KQD | Q1 read-only 查询；Q2 未命中拒绝；Q3 输入当数据；Q4 provenance `[source|as-of]`；Q5 conflict 双方保留；Q6 superseded 历史行；Q7 absence 当假设；Q8 写后读回合并；Q9 按行付费布局 | 22/22 + live 9/9 |
| `svagent/corpus_completeness_guard.py` | CCG | C1 缺批终止；C2 重试有界；C3 大声失败；C4 事实落盘；C5 并发单写者+读回合并；C6 只加不重塑；C7 build 污染隔离；C8 不可信输入容器转换；C9 命名/体积边界 | 23/23 + live 9/9 |

测试：`tests/test_verification_agent_qcp_kbwiki_20261204.py` 26 项（自检全绿、live 全绿、逐类反向注入、字面串/bool 伪装守卫、六字段边界、模块不注册、冻结锚点不变、预注册回读）。

编译纪律：受控枚举 + 真 bool，字面串/整数伪装 → `*.INVALID_INPUT`；短路返回不事后加权；中文锚点集中 `_A`；verdict 恒 `GAP_INCONCLUSIVE` 语义、六字段固定；flag `*_SCORED` 不自封 GREEN；无 all_passed；终局裁定权在用户。本批**只供体检、不进判定、不自封 L5、不解锁 GATED、不改权威口径**。

---

## 五、边界与未决

- 三个探针是「审读外部系统/流水线的尺子」，不判本仓自制判定，按 KB-STRUCT02 不构成本仓框架独立验证；本仓同步纯函数库不做运行时编排是架构选择，非漏洞。
- 未接入 `_LAZY`、未接 run_loop、未改任何门禁/阈值/workflow/权威口径/冻结锚点。
- QCP 的符号执行/分离逻辑本体、Managed Agents/Dreaming SDK 均属范畴外，不代码化；本批只吸收其**治理与诚实性机制**。
- 生产级复审未重跑，不宣布生产放行。
