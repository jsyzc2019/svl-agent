# Self-Improving Memory 研读与借鉴（2026-12-15）

> 来源：RAM @ Meta AI 研究博客《Self-Improving Memory: Meta-Optimization and Harness Distillation for Continual Learning Agents》，Tong Chen / Chuanyang Jin / Eryk Helenowski / Weizhe Yuan / Jason Weston / Ilia Kulikov / Xian Li / Swarnadeep Saha，2026（页面未显示具体发布日期）。
> URL：https://facebookresearch.github.io/RAM/blogs/self_improving_memory
> 本轮定位：**借鉴外部机制 → BIA 去重 → 只编译真正真空的候选探针**，不判本仓、不进 verdict/门禁、不自封等级。终裁权在用户。

## 1. 一手取证（SHA 留痕）

| 源 | 角色 | SHA256 / 规模 |
|---|---|---|
| `research_selfimproving_memory_20261215/sim.html` | L0 官方博客 HTML | `8635c3b1…` / 32847B |
| `research_selfimproving_memory_20261215/sim_clean.txt` | HTML→BeautifulSoup 派生净文本 | `ef99a1f3…` / 307 行 |

**prereg 先锁**：主 `c71370d9…`、gate `bac3ec67…`，均锁于 2026-12-15T21:06:54+08:00（先于锚点分析与探针代码，现场校验非未来）。

## 2. 核心机制（逐字锚点 22/22）

**问题设定**：让 agent 在同一任务上工作越久越好；Continual Learning Bench 的 Database / Codebase / Spectrum 三个任务，每个 subtask 新 session空 context，唯一跨任务载体是 persistent memory directory（文件系统 + file tools）。

**Discover–Demonstrate–Distill 三阶段**：
1. **Discover（harness optimization）**：meta agent 读 task agent 轨迹，找出记忆使用短板，改写 LOAD/OFFLOAD 提示；每条新提示被评估，best kept。四个人写 seed harness（Summary/Retrieval/Skill/Hypothesis），每候选跑 N=5 次，按 mean task score 选 top P=4 做 parent 修订。诊断采用"先摘要每个 subtask → 再分析整轮 → 最后跨轮汇总"。
2. **Demonstrate**：用最优 harness 跑 train subtasks，记录每次 LLM 调用（prompt/response/reasoning/tool calls/tool responses）。
3. **Distill（harness distillation）**：把记录里的 optimized LOAD/OFFLOAD 提示**换回 generic 提示但保留 agent 的 responses**，在此结果上微调；masked next-token loss 只算 assistant tokens（reasoning + tool calls），instructions/task requests/tool responses 作 context 被 mask；按每任务 supervised token 数 N_k 归一化后对 K 任务平均使等权。meta agent 与 task agent 用**同一模型 Kimi-K2.6**，即模型把自己发现的记忆技能内化进权重，部署时 generic prompt 自足。

**反馈/验证链**：task score + 轨迹报告 → meta agent 诊断 → revised LOAD/OFFLOAD → 评估筛选（holdout set 不同于 meta agent 可见 train split，分界位于 benchmark 设计的 phase transition）。诚实点：**44 个 revision 中 37 个未超越前代最佳**（仅 7 个成功），作者据此强调"评估与保留最优"而非"生成即改进"。

**结果（自报，按 KB-RSI07 折价）**：optimized 56.0 vs 手写 44.6 vs Generic 36.1（+11.4 / +19.9）；Codebase 最大 +20.6；蒸馏后 generic 43.1 vs generic 轨迹 SFT 37.6（+5.5 / 14.6%）；LoRA rank 64。作者明示 vs No SFT 的 +7.0 是 descriptive（base 模型 separately evaluated）。

## 3. 三自咬（S1/S2/S3）

- **S1 逐字命中**：初签 3 处 miss（弯引号 `agent’s`/`model’s`、`$N_k$` LaTeX 下标），按"锚点 miss 改措辞不放水"用一手精确连续文本修正于 `anchors_final.json`（SHA `7118d57e`），prereg 不回改 → **22/22**。数字交叉核对（56.0/44.6/36.1/43.1/37.6/+5.5/14.6%/37-of-44/rank-64 等）。
- **S2 反例注入**：探针 selfcheck 注入 9 类失败 + 正例，全部按 R0-R4 判对。
- **S3 边界自洽**：自报分数按 KB-RSI07 折价；同源文献按 BIA 不重造；只判声明结构诚实，不承诺蒸馏真有效（KB-META01/AUDIT03）。

## 4. BIA 去重（本轮最重要的诚实点）

本仓**已深度研究过机制高度同源的文献**，不能笼统判 vacuum：

| 本博客维度 | 归类 | 既有覆盖 |
|---|---|---|
| Discover：诊断→revise harness→keep-if-better、37/44 失败率、评估筛选 | **fully_covered_existing** | `policy_harness_coevo_gate` G1（MemRSI arXiv:2611.36706，2026-12-12 已深研并代码化）——同源，不重造 |
| holdout / phase-transition train-test split | partially_covered_non_isomorphic | G3 matched-continuation control 侧面覆盖，非 phase-transition |
| meta=task 同模型自教 | partially_covered_non_isomorphic | `rsi_claim_audit_honesty` / recursive_gain 覆盖自报折价与递归增益，非同模型自教 |
| **Distill：prompt-swap** | **genuine_gap** | 全仓 `harness distillation`/`prompt swap` 零命中 |
| **Distill：兼容性前提** | **genuine_gap** | 全仓 `generic harness`/兼容性前提零命中 |
| **Distill：掩码等权损失** | **genuine_gap** | 全仓 `internalize weights`/等权 masked loss 零命中 |

`policy_harness_coevo_gate` 的 G2（credit 守恒）本博客未涉及，G3 的审计轨迹一部分也不重叠；二者是同一研究脉络（policy-harness co-evolution）的不同切片。本轮**只编译本博客 Distill 阶段的三项真空**，Discover 阶段仍由既有 co-evo 探针负责，测试中断言本探针不含 `gain_decision`/`credit` 维度，防止重复造。

## 5. 机制代码化（候选探针）

`svagent/harness_distill_gate.py`（SIMDISTILL）：把 Distill 三项真空编译成受控判据。

- **D1 prompt-swap 完整性** `prompt_swap ∈ {swapped_kept_responses, optimized_retained, responses_dropped}`：保留 optimized 提示（部署失配）或丢弃 responses（无训练信号）→ `SIMDISTILL.SWAP_BROKEN`。
- **D2 兼容性前提** `compatibility ∈ {declared_and_compatible, prompt_dependent_claimed_generic, undeclared}`：行为依赖特殊提示却声称 generic 自足，或不声明兼容前提 → `SIMDISTILL.INCOMPATIBLE`。
- **D3 掩码等权损失** `loss_mask ∈ {assistant_only_equal_weight, context_in_loss, sample_norm_unequal}`：context 计入 loss 或归一化失当导致任务不等权 → `SIMDISTILL.LOSS_SCOPE_BROKEN`。

**纪律**：三维受控枚举、字面串/整数/None/True 伪装 → flag（R0）；R0-R4 优先级短路、不事后加权；六字段恒定（`verdict_unchanged=True / consumed=False / is_gate_verdict=False / ambient_still_zero=True / enters_verdict=False / never_self_declare_L5=True`）；全绿码 `SIMDISTILL_SCORED` 不自封 GREEN；不注册 `_LAZY`、不定义 `live_regression`（盲区保持 98/98/98）；不联网、不 spawn、不读凭证、不写外部。

**验证**：selfcheck 10/10 判对；守卫 `tests/test_harness_distill_gate_20261215.py` **33/33 全绿**（含 prereg SHA 锁、锚点 22/22、六字段固定、AST 真实节点无网络/spawn、真空纪律、Discover 不重复）。

## 6. 诚实边界

- 56.0/44.6/36.1/43.1/37.6/+5.5/14.6% 均为博客自报，按 KB-RSI07 折价；README 式限定：分数受模型服务/解码/Docker/网络/基准版本影响，未独立复现不背书。
- "meta=task 同模型自教"不背书"模型真正自我改进"；蒸馏只是把行为内化，是否真把能力写进权重属有效性问题。
- 本探针只判**声明结构诚实可审计**，不证明 harness distillation 真有效（KB-META01/AUDIT03）。
- 与 MemRSI/SIM 同源的 Discover 部分明确不重造，是对既有研究资产的复用而非重复立项。
- 借鉴物为**候选探针**，不判本仓、不进 verdict/门禁、不改冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
