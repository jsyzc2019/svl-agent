# 真相源不可变、索引可重建、删除需裁定——三个 Agent 记忆运行时深度借鉴（2026-12-02）

## 0. 证据分级与边界（先声明）

| 来源 | 抓取方式 | 级别 | 说明 |
|---|---|---|---|
| 公众号「机器学习AI算法工程」2026-12-02《18 个开源 Agent 记忆项目怎么选》 | WebFetch 一手正文 | **二手综述** | 18 项目对比 + 文后 18 个 GitHub 链接；Star 数、跑分均为**转述，未核实不采信** |
| `github.com/tigerless-labs/agent-memory` README | WebFetch 一手 | **一手** | 设计承诺全文、store 结构、benchmark 自述、MIT |
| `github.com/zilliztech/memsearch` README | WebFetch 一手 | **一手** | Markdown 真相源/影子索引、SHA-256 去重、三层检索、技能蒸馏、MIT |
| `github.com/CaviraOSS/LongMemory` README | WebFetch 一手 | **一手** | Immutable/provenance/temporal truth、四召回模式、Apache 2.0 |

**未采信/边界**：
- 公众号转述的 Star 数、跑分（Mem0 92.5、Graphiti 94.8%、agent-memory 52.9% 等）**一律不作为本仓结论**。一手 README 里 agent-memory 自己的 benchmark 自述反而更诚实，见 §2.1。
- 本轮**未安装、未运行**任何项目，未出域调 API，未动 DS/OR token；只借**结构性机制**。

## 1. 为什么选这三个

18 个项目里，我判断对本仓最有价值的是 **agent-memory（Tigerless）**——它的三条设计承诺与本仓 append-only 账本纪律几乎逐条同构，且它把纪律**写进测试**而非文档。辅以 **memsearch**（SHA-256 增量去重 + 影子索引）和 **LongMemory**（immutable 内容/血缘 + 双时态）作交叉印证：三者独立收敛到同一组原则，说明这不是孤例。

## 2. 三个项目的一手机制（核实结果）

### 2.1 agent-memory（MIT）——本轮最有价值

一手 README 的设计承诺（原文关键句）：

| 机制 | 一手原文 | 含义 |
|---|---|---|
| **真相源/缓存分离** | "Markdown files in one store are the single source of truth, the SQLite index beside them is a cache you can delete at any time" | 文件是真相，索引是派生缓存 |
| **删索引零丢失=测试强制** | "**`rm -rf .index/ && mem rebuild` loses zero knowledge — enforced by a test, not promised in a doc.**" | 不变量由测试保证，不是文档承诺 |
| **删除只生成提案，需人确认** | "Sleep-time consolidation with authority tiers: an unattended pass may add and update, **deletion only ever arrives as a proposal you confirm**." | 自动可增改、删除必须人工裁定 |
| **取代链不断 + 时间回溯** | "Supersede leaves the chain intact and `recall --as-of` answers as of a date, so **updating never destroys**." | 更新不销毁历史，`valid_from`/`invalid_at` 维护取代链 |
| **append-only provenance** | `archive/  append-only, out of the retrieval surface by default`；`archive/provenance/  distillation evidence, kept forever`；`archive/sessions/  full trace copies` | 证据与全 trace 永久留档、默认不进检索面 |
| **写覆盖是系统职责** | "Write coverage is the system's job, not the agent's judgement… the full trace is copied first, so 'missed by the distiller' never means 'lost by the system'." | 先保全原始 trace 再提炼，防提炼遗漏=丢失 |
| **三读轨冗余** | deterministic `MEMORY.md` 注入 + BM25/FTS5（可选向量 RRF）+ 纯目录树 `ls`/`grep` | 一条轨 miss 不等于整体 miss |
| **库内无 LLM 客户端** | "No LLM client inside the library. Zero keys to install and no billing surface" | 不持有 key、无计费面 |

**它自己的 benchmark 自述（一手，极诚实）**："Absolute numbers are not comparable to published LongMemEval scores — the haystack is bounded to 12 sessions per episode, which makes this a **write-strategy study rather than a corpus-size one**. The system-to-system row differs in write and read together… licenses **no attribution to either half**." 并声明"决定一次测量是否算结果的协议、完整账本、原始运行记录都在 `docs/experiments.md`/`experiments/`，随源码发布而非 git 历史"。——**这与本仓「口径不可混用、pre_digest、逐条 records、不跨口径比较」完全同频**。

### 2.2 memsearch（MIT）

- "Markdown is the source of truth… Milvus is a 'shadow index': **a derived, rebuildable cache**"。
- 增量去重：文件变化→重切块→`hash each chunk (SHA-256)`→"hash unchanged? → **skip (no API call)**；hash new/changed? → embed → upsert"。
- 三层检索：search → expand → transcript（L1 切片排序 / L2 完整 Markdown 章节 / L3 原始会话 JSONL）。
- 后台维护 `PROJECT.md` / `USER.md`，**失败的输入 digest 不标成功、下次到期重试**（"failed runs record `last_error` and retry on the next due run because failed input digests are not marked successful"）——与本仓 pre_digest「失败不消费、不伪装成功」同构。
- 程序性记忆：把重复工作流蒸馏成可安装 skill（候选→人工选装）。

### 2.3 LongMemory（Apache 2.0）

- "**Immutable memory**: content, vectors, hashes, and provenance are not rewritten by recall or decay"；"**Temporal truth**: recorded time and valid time are separate"。
- 四召回模式：`strict`（施 temporal/contradiction/contract/confidence/grounding 门）、`historical`（preserves superseded truth）、`associative`（语义/词法/实体/图信号）、`world_grounded`（需当前外部证据背书）。
- "recall is bounded by relevance, contradictions, grounding, permissions, and token cost"——检索受多门控 + token 预算约束。
- 四类治理资产：Chat Memory / Skills / LLM-Wiki / CodeGraph；审计型 benchmark（LongMemEval/LoCoMo/BEAM/temporal/latency）。

## 3. 与本仓机制的同构映射（价值核心）

| 三项目机制 | 本仓对应 | 判断 |
|---|---|---|
| `rm -rf .index && rebuild` 零丢失，**写进测试** | 本仓守恒 selfcheck `100/94/6/0`、盲区 `98/98/98`、init SHA `c56ab526` 基线对齐；`append_only_integrity.py` | **核心同构，本仓更强**：不变量由测试/自检守，非文档承诺 |
| 删除只生成提案、必须人工确认 | **用户删仓否决权**；账本 §4S278 口径替换=只加声明不删历史段落 | **核心同构**：删除权不在系统/agent，在人 |
| Supersede 保留链 + `--as-of` 回溯 | §4S278「口径替换非文件覆盖」、旧 sha 锁证据保留、§4S182 审计轨迹不篡改 | **核心同构**：更新不销毁，旧口径可回溯 |
| `archive/provenance` append-only、kept forever | 本仓 `*_PROVENANCE.json` + sha 锁 + records（无明文/key） | **核心同构** |
| "先复制 full trace，提炼遗漏≠丢失" | §4S277 补 425 条逐条 records；§4S269 真实返回体 handoff | **核心同构**：原始证据先保全 |
| 真相源=文件、索引=可重建缓存 | 账本 md + sha 锁为真相，探针/视图为派生 | **核心同构** |
| SHA-256 未变块跳过、失败 digest 不标成功 | 本仓 `pre_digest` 实现前锁定、回填 results 不影响 pre；消费/不消费三值 | **核心同构** |
| agent-memory 自述"分数不可横比、写策略研究非语料规模研究" | 本仓 §4S271 GT 错位、§4S277 加总 GAP、刚研究的 GCRL「伞形术语口径不可混用」 | **核心同构**：拒绝跨口径数值比较 |
| 三读轨冗余（一条 miss 不等于整体 miss） | 本仓多探针交叉（selfcheck + 盲区 + 一致性探针） | 哲学同构 |
| 四召回模式里的 grounding/world_grounded 门 | 本仓「不进判定、不自封 L5、裁定权在用户」的外证门 | 部分同构：本仓的门是纪律性的，非检索性 |

## 4. 三层结论

**可借鉴（机制词汇/纪律）**
1. **"enforced by a test, not promised in a doc"**——把本仓不变量（守恒基线、零漂移、判定三值）继续用可执行自检守，保持"测试强制"而非"文档承诺"。
2. **删除提案化**：任何会销毁证据的操作都只生成提案、由人裁定——这是本仓删仓否决权的通用工程形态。
3. **supersede 保留链 + `--as-of` 回溯**：口径替换只加权威声明、不删历史，旧口径随时可回溯（本仓 §4S278 已这样做，可显式化为纪律）。
4. **原始 trace 先保全**：任何提炼/摘要前先留全量原始记录（本仓逐条 records 已是）。
5. **benchmark 自述边界**：像 agent-memory 那样主动声明"这个数字不可横比、只是在测 X 不是测 Y"——本仓报告的证据分级已具备，继续强化。

**需改造（不能直接搬）**
1. 三项目是**记忆运行时**（有索引/向量/图谱），本仓是**append-only 账本 + 只读探针**，不引入向量库/图谱、不新增运行时依赖。
2. 双时态/四召回是检索机制，本仓无检索需求，只借"记录时间 vs 有效时间分离"作为口径标注思路（如 pre_digest 锁定时间 vs results 回填时间）。
3. skill 蒸馏/自动 consolidate 在本仓需人工裁定，不自动演化判据。

**不可照搬（红线）**
1. 不采信公众号转述的 Star 数/跑分，不采信任何跨口径数字比较。
2. 不引入任何持有 key / 计费面的组件（本仓 token 安全纪律：不落盘、不打印、不驻留）。
3. 不把记忆系统当判据、不进判定、不改被评 judge、不动任何 sha 锁证据。
4. 全程未出域调 API、未动 token。

## 5. 判据草案（仅设计，不实现、不注册 `_LAZY`、不进判定）

> 与前几篇 C1–C7 / F1–F6 / S1–S6 同族，非新体系。命名「**不变量强制审查清单**」：
> I1 关键不变量是否有可执行自检（而非仅文档承诺）？
> I2 任何删除/覆盖是否只生成提案、由人裁定？
> I3 口径/数据更新是否保留历史链、可按日期回溯旧状态？
> I4 提炼/摘要前是否先保全全量原始证据（trace/records）？
> I5 真相源与派生索引/视图是否分离、派生物可重建？
> I6 数字是否绑定唯一口径并主动声明不可横比边界？
> I7 裁定权是否仍在用户（不自封 L5）？
> 此清单**只写在本报告**，不落代码、不注册能力、不改被评 judge、不影响任何 gate verdict。

## 6. 不变项与验收

- 判定三值 `GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False` 不变；`Ambient=0`；不自封 L5；删仓否决权完好；不解锁 GATED、不注册 `_LAZY`、不进判定、不改被评 judge。
- 报告零外链、零 script、零 token；未读/未打印 DS/OR key、未驻留环境变量。
- 守恒 selfcheck：`total=100/pass=94/noc=6/viol=0`，盲区 `98/98/98`，三值不变，`Ambient=0`，零漂移。
- 账本追加 §4S286。终局裁定权在用户。
