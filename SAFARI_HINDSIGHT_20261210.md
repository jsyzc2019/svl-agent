# Safari 借鉴报告：Hindsight（hindsightai/hindsight）

- 日期：2026-12-10
- 材料：https://github.com/hindsightai/hindsight（MIT，repo head `919ed3ef`，2026-12-10 更新）+ 论文 arXiv:2512.12818v1
- 一手取证：`audit_hindsight_20261210/sources.json`（README SHA256 `10d55314`、论文 PDF SHA256 `1c0bb9fd` 二进制级留痕 + 逐字锚点），prereg 编译前锁 SHA `7391439f`
- 取证方式：curl 下载 raw 字节 + arxiv PDF，PDF 用 pdftotext 抽 1904 行逐字精读四网络/信念演化/观察-意见分离段落

## 1. 为什么选它（去重）

召回去重（§9d）：retain/recall/reflect/observation/mental model/belief/decision model/bank isolation/memory defense/rank fusion/reranking/disposition/world fact/redact/multi-strategy **全部 n=0**。`consolidation` n=2（记忆巩固治理可信性 / 多教师巩固）、`epistemic` n=6（认知谦逊族）、`confidence` n=2（审计分层）、`provenance` n=6（溯源族）经核验均**非同构**——已有探针覆盖的是"巩固决策是否可信""溯源是否可恢复""作用域是否保持"，没有一个判"记忆按证据/推断/摘要结构性分区 + 信念置信度随证据演化 + 观察-意见分离"。逐字扫描 epistemic clarity / preference-neutral / subjective belief / cross-bank / reciprocal rank / stale page / four logical networks 全 0。确认真空新增。

## 2. 精读结论：它讲的是"让记忆可推理、可演化、可审计"

README 定调 `Agent Memory That Learns`——不是只 recall 对话历史，而是让 agent 随时间学习。论文把记忆建成**结构化一等推理基底**：四个逻辑网络 + 三个操作，明确区分 evidence 与 inference，直指现有系统"blur the line between evidence and inference"的痛点。与本仓 §9c-§9g（一手取证/证据链分级/自洽≠有效）高度同构。

### 四网络分区（H1）

论文原文：`four logical networks (world, experience, opinion, observation)`：
- **world (W)**：外部世界客观事实，不带置信度；
- **experience (B)**：第一人称自身经历，不带置信度；
- **opinion (O)**：主观判断，元组 `(t, c, τ)`，`c∈[0,1]` 置信度、τ 时间戳；
- **observation (S)**：从 W/B facts 合成的 preference-neutral 实体摘要，不带置信度。

关键纪律：**唯 opinion 带置信度**。evidence（world/experience）与 inference（opinion）结构性分离，不能同体。

### 信念随证据演化（H2）

论文示例：`c0=0.70 → c1=0.85`（Python 生态优势 strengthen）`→ c2=0.55`（Julia/Rust 替代 weaken，同时表述更 qualified）。原文 `related evidence can strengthen or weaken this belief`。纪律：置信度升降有方向、有 τ、**不静默覆盖**（README：`refined rather than overwritten ... strengthen, weaken or extend an existing belief instead of silently replacing it`），且 clamp 在 [0,1]。

### 观察-意见分离（H3）

论文原文：`Observations are generated without behavioral profile influence, whereas opinions are explicitly shaped by the bank's disposition behavioral parameters (skepticism, literalism, empathy)`；`Observations do not carry confidence scores, but opinions include a confidence score`。观察后台异步合成、preference-neutral、不受 disposition 污染；底层 facts 变更触发重算。README 补一条强纪律：full refresh 时若 cited facts 全消失须**清空页面**（`empties a page whose source is gone`），不残留旧表述。

### 三操作 + 检索融合（H4）

`retain / recall / reflect` 职责分离：retain 提取 fact+时间范围+实体+4 类 graph link（temporal/semantic/entity/causal）；recall **四策略并行**（semantic 向量 / keyword BM25 / graph 实体时间因果 / temporal 时间范围）→ `reciprocal rank fusion` → `cross-encoder reranking` → 按 token budget 裁剪；reflect 结合 bank profile（disposition）做 preference-shaped 回答并形成/强化 opinion。disposition 只在 reflect 生效，retain/recall 不得混入。

### bank 隔离与 Memory Defense（H5）

`Isolation is strict: no cross-bank leakage`——retain 与 recall 的 bank_id 必须一致。Memory Defense 是 opt-in per-bank 策略：`scans every retain for secrets and PII against 45 patterns and either redacts the match or blocks the item before it reaches storage`。命中必须 redact 或 block 二选一，不得原样入存储——与本仓 token 仅内存不入仓/L1 系统安全同构。

### 认知清晰性（H6）

`separate evidence, synthesize summaries better, and supports evolving beliefs, while supporting epistemic clarity and traceability`；`update beliefs in a stable, auditable manner`。decision model 用 `typed answer instead of text to parse` 减少 LLM 调用。benchmark 数字一律折价。

## 3. 同构映射

| Hindsight 机制 | 本仓对应 |
|---|---|
| evidence / inference / summary 四网络结构性分离 | §9d 一手取证、一手/二手分级、L7 证据链 |
| 信念置信度随证据 strengthen/weaken、不静默覆盖、带 τ | KB-R07 自洽≠有效、append-only 不回改历史行 |
| observation preference-neutral、不受 disposition 污染 | 作用域保持 / 溯源诚实 / 判据自咬 |
| full refresh 源消失清空旧页 | 权威态现场抽取、参数漂移即回报 |
| 四路并行检索 + RRF + rerank + budget 裁剪 | §9d 召回去重、多源融合、严格去重 |
| bank 严格隔离 no cross-bank leakage | 命名空间审计、能力层边界 |
| Memory Defense redact/block | token 仅内存不入仓、L1 系统安全 |
| decision model typed answer / 数字折价 | 受控枚举真 bool、KB-RSI07 数字折价 |

## 4. 机制代码化交付（§9c）

`svagent/hindsight_memory_gate.py`（HMEM 候选探针）6 维度：

| 维度 | 判据（原文结构编译） |
|---|---|
| four_networks | 四网络受控枚举；唯 opinion 带 c∈[0,1]+τ，objective/observation 带置信度即红；evidence+inference 同体即红 |
| belief_evolution | strengthen/weaken 方向与 c 升降一致；禁静默覆盖；必须有 τ；c clamp [0,1] |
| observation_neutrality | preference-neutral、不受 disposition 污染、不带置信度；full refresh 源消失须清空 |
| retain_recall_reflect | 三操作分离；recall 四策略齐全+RRF+rerank+budget；disposition 仅 reflect 可带 |
| bank_isolation_defense | bank_id 一致；secret 命中须 redact/block 二选一 |
| epistemic_clarity | fact/belief/summary 分离、traceable+auditable、decision typed、benchmark 折价 |

selfcheck 29 shots + live 8 shots 全绿，注入 27 类反例全红；守卫测试 58 项全绿。

## 5. 诚实边界

- **§9c**：候选探针代码化 ≠ 落盘采用生产机制；不进 verdict、不编译门禁、不翻三值/六字段、不自封。
- **KB-R07 自洽≠有效**：selfcheck 全绿只证明可证伪守卫在场，不等于机制已被生产采用。
- **observational**：LongMemEval 39→83.6%/91.4%、LoCoMo 89.61% 等是作者自述 benchmark，按 KB-RSI07 折价，只取结构纪律不取数字为判据。
- **离散化如实标注**：c∈[0,1]、四网络、四检索策略、45 patterns 是软描述，编译为受控枚举/真 bool 是解释性离散，不伪称原文精确阈值。
- **范围**：只覆盖 sources.json 逐字锚点涉及的机制；hindsight.ai 深层文档未逐字精读的不臆造细节。
- **测试修正**：两处测试用例预期写错（has_timestamp=False 合法 bool、new_evidence=False 时方向检查本就跳过），按"改测试不放水"修正用例，不改探针逻辑。
- **终裁权始终在用户**。

## 6. 结论

本批把 Hindsight 的"结构化记忆 + 信念可演化 + 观察意见分离"软性描述编译成可证伪候选探针，再次验证本仓 §9c-§9g 能把外部经验稳定转成可运行、可证伪、可追溯的知识单元。冻结面 5 项、三值、六字段、内核不联网、loading=22 全零漂移。
