# ExperienceCompiler 深读报告（arXiv:2612.22033v1）

> 精研日期 2026-12-19｜Safari 一轮（承用户"再 Safari"）｜一手源见本目录五文件（SHA 留痕于 sources.json）
> 立场：**只借结构纪律，不背书实验数字**。47/47、84.9%、78.3% 等成绩按 KB-RSI07 折价，仅作"该设计声称有效"的一手断言记录，不作为本仓能力证据。

## 1. 论文主张（一手锚定）

题目《ExperienceCompiler: Grounding Agent Experience in Verified Instances》，Hongjun Xu、Jiaxin Bai，2026-12-14 提交（cs.CL/cs.AI）。核心问题：状态化环境里的复用工件（文本规则/检索轨迹/编译工具）**很少与它来源的执行保持链接**（"rarely kept linked to the executions it came from"）。断链导致三害，作者逐字点名：

> "gains are hard to attribute, revisions break earlier callers, and tools are called outside their scope."

即：收益难归因、修订破坏早期调用者、工具越界调用 silently 失败（"a call that falls outside the tool's source episodes often fails without raising an exception"）。

## 2. 六维结构纪律（本轮采纳为候选探针骨架）

本轮把论文可证伪的结构纪律拆为六维，逐字锚点均出自 METHOD/FULL_TEXT（见 prereg.json，20/20 命中）：

| 维度 | 论文一手依据（逐字短语） | 纪律内核 | 失败模式 |
|---|---|---|---|
| **VERIFIED_INSTANCE** | "An experience instance stores a solved request with four parts" / "failed trajectories are logged but never compiled" | 经验实例 = instruction + initial_workspace + executed_trace + final_workspace 四要素；仅首次接受或一次纠错修复后入库；失败轨迹不编译 | missing_workspace / failed_compiled / raw_trace_only |
| **SOURCE_LINKAGE** | "parameterized tools that stay linked to their sources" / "keeps links to all of them" | 编译产物保持与簇内每个来源实例的链接，发布不丢链 | link_dropped / partial_link / single_trace_skill |
| **REGRESSION_REPLAY** | "Every revision is replayed against all instances behind a tool" / "on a fresh copy of the initial workspace in an isolated sandbox" / "produce the accepted final workspace under the benchmark comparator" | 每次发布/修订在初始工作区新鲜副本的隔离沙箱中对全部链接实例重放，须产出被接受的终态 | no_replay / partial_replay / dirty_workspace |
| **COMPAT_REVISION** | "A revision is published only if it keeps earlier calls valid" / "required parameters may gain defaults but no new required parameter appears and no name is dropped" / "signature checks that keep revisions backward compatible" | 跨批修订向后兼容：必填参数只可新增默认值，不可新增必填、不可删名 | new_required / name_dropped / breaking_rewrite |
| **APPLICABILITY_MEMBERSHIP** | "applicability conditions are derived from the same instances" / "the consumer must decide whether the procedure fits" / "A blocked call returns a guard message" | 适用性由来源实例派生、调用经成员资格路由、越界调用被守卫拦截并可回退 | static_scope / no_membership_check / out_of_scope_unguarded |
| **TEST_FEEDBACK_FREEZE** | "test feedback never revises artifacts or prompts" / "freezes the library and retrieval statistics before evaluation" | 评估前冻结库与检索统计，测试反馈不得回改产物或提示词 | test_leak_revision / no_freeze / retrieval_unfrozen |

## 3. 与主仓治理的同构点（为什么值得借鉴）

本仓 `SESSION_HANDOFF.md` 的 append-only 账本 + 冻结五件套 + prereg 编译前锁 + 证据链 + 一手/二手分级，与论文的 **"工件-来源链接 + 全量重放 + 兼容修订 + 测试冻结"** 在**结构层面同构**：

1. **来源链接 ≈ 证据链**：论文要求工件保持到 verified instance 的链接；本仓要求可证伪断言有一手 SHA 落盘与 prereg 前锁。断链=不可归因，两边同判。
2. **全量重放 ≈ 全量守卫复跑**：论文每次修订 replay 全部链接实例；本仓每次改动跑全量 pytest（"黄金标准全绿"）。都是"局部改动不得使既有覆盖回归"。
3. **兼容修订 ≈ 冻结面字节锁**：论文禁止新增必填/删名（保护早期调用者）；本仓冻结五件套字节锁（保护既有判定边界）。都是向后兼容契约。
4. **测试冻结 ≈ test feedback 不回改**：论文明确 test feedback never revises artifacts/prompts；本仓明确负向自咬只改工具/措辞、不放水判据。
5. **适用成员资格 ≈ 边界诚实**：论文越界调用要 guard 拦截；本仓"负面断言覆盖律"要求先声明工具覆盖目标类、照不到就改措辞。

这组同构正是本轮把 ExperienceCompiler 判为 **genuine_gap 值得代码化** 的理由：它把本仓已在治理层遵循、但尚无独立体检探针的结构纪律，落成可反转注入的受控枚举。

## 4. 去重结论（BIA，避免重复造轮子）

- 全仓主题词：`experience instance` / `linked instances` / `verified final state` / `source linkage` / `incremental revision` **0 命中**；`applicability condition` 与 `revision replay` 各 1 命中，均为无关论文的下载文本（colombo/3d_coding），非本仓探针。
- 近亲逐行核验：`generational_evidence_audit`（代际证据）、`assumption_lineage_gate`（法则修订 vs 本維工件签名兼容）、`memory_scope_probe`（记忆范围 vs 本维适用成员资格）、`traceable_closed_loop_gate`（闭环）均非同构。
- 并行淘汰：Forth-and-Back(2612.12383) 失败回溯归因已被 `failure_causal_identifiability`/`component_attribution`/`error_first_attribution` 覆盖；EviMem(2612.27408) 已被前轮覆盖；S-Code/DejaVuBench 重合或为评测型。
- 结论：**genuine_gap**，编译候选探针 `svagent/experience_compiler_grounding_gate.py`（EC，sha8 e8ddce6f）。

## 5. 候选探针与边界

- 六维受控枚举，每维 ok + 3-4 失败模式，真 bool；字面串/整数/None/bool 伪装 → `EC.INVALID_INPUT`；六维短路首红；整体 flag `EC.INSTANCE_GROUNDING_SCORED`，**不自封 GREEN**。
- 六字段恒定：`verdict_unchanged=True, consumed=False, is_gate_verdict=False, ambient_still_zero=True, enters_verdict=False, never_self_declare_L5=True`。
- 不进 verdict/门禁、不注册 `_LAZY`、不定义 `live_regression`（纯内存 `live_checks`）、不联网/不 spawn/不读 key/不写外部。
- selfcheck 35/35、live_checks 32/32、守卫测试 17/17；负向自咬逐类反转注入被抓。
- **不改冻结面/三值六字段，不自封 L3/L5，终裁权在用户。**

## 6. 一手索引

| 文件 | 说明 | SHA256 |
|---|---|---|
| abs.html | arxiv abs 原始 HTML | ace87425… |
| full.html | arxiv HTML 全文原始字节 | 24c4817e… |
| ABS_2612.22033.txt | 摘要逐字 | 3a6b5001… |
| METHOD_2612.22033.txt | 方法章节逐字行 | b498c486… |
| FULL_TEXT.txt | 全文正文逐字 | 32f6faa7… |
| prereg.json | 编译前锁（SHA 9f085d46…） | — |
