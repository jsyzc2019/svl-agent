# minimax-code + Nemotron-Cascade 精研并借鉴（2026-12-09）

> 用户指令『请精研并借鉴: GitHub 仓库 MiniMax-AI/minimax-code；论文 Nemotron-Cascade arXiv:2512.13607』。
> 一手取证：minimax-code README 全文（30KB，GitHub API 元数据 stars 2617/MIT/TypeScript，HEAD pushed 2026-12-08）+ Nemotron-Cascade 论文 abs + HTML 全文 v2（20 万字符，NVIDIA，2026-03-27）。逐字锚 20/20 命中，来源/prereg SHA 自洽，三注入自咬全抓。
> prereg：`audit_external/prereg_minimax_nemotron_cascade_20261209.json`（SHA `f3c343a5…`，14:15:38Z 锁定，先于锚点分析）。
> 红线：只做防御性/认知性精研借鉴——不编译门禁、不碰冻结基线、不翻 verdict、不自封等级、不把 publisher 数字当本仓能力证据。终局裁定权在用户。
> 去重：仓内 `MINIMAX_M4_DEEP_READ`（M4 模型权重，非 code harness）、Nemotron/Cascade/catastrophic forgetting 均 0 命中——两源真增量。

---

## 1. 两源一句话

- **minimax-code**：开源 agentic coding harness + 本地运行时（TUI/CLI/SDK/ACP/Bunny 协调器）。核心不是模型，而是**三层全系统效率**方法论——在 non-inferiority 质量门下，比"单位稀缺资源的可接受工作产出"。
- **Nemotron-Cascade**：NVIDIA 的级联领域 RL（Cascade RL），用**顺序 domain-wise RL** 取代混合异质 prompt，兼容 instruct/deep-thinking 双模式，14B 超其 SFT 教师 DeepSeek-R1-0528、IOI 2025 银牌。核心可借鉴的是**抗灾难性遗忘的四条结构性理由**。

## 2. minimax-code：真正可借鉴的三点

### 2.1 non-inferiority 质量门下的"全系统效率"（方法论，最高价值）

技术报告逐字（README 内联转述）：

> "an agent that saves compute by exhausting its user merely shifts the bill into a human attention tax"
> "we formulate whole-system efficiency—accepted work per unit of scarce resource under a non-inferiority quality gate—across three human-centered layers: Token Efficiency / Attention Efficiency / Leverage Efficiency"

三层：
- **Token Efficiency**：消除二次上下文重读（PTC 批处理 + 本地过滤）。
- **Attention Efficiency**：用非对称模型协调把开发者从多窗口监督解放（省下的算力若转化为用户注意力税，是假效率）。
- **Leverage Efficiency**：把验证过的工作流封装成可复用 skill/plugin/Mini App，跨任务复利。

**对本仓的映射价值**：这与本仓工程债候选 E1「双向阈值发版门槛」高度同构——**先守质量下限（non-inferiority gate / 安全改善+效用回退阈值），再比单位稀缺资源产出**。且它明确"省算力但耗人类注意力=假效率"，是对"唯 token 数/唯速度论"的诚实校正。**新增量**：把效率定义为受约束优化问题（质量门 + 资源比），比本仓当前布尔双闸门更精确——但本轮 Safari 已证阈值保证是 marginal/需分层，故此处只作方向背书，不落地、不编译。

### 2.2 cache-friendly 上下文工程与"死胡同留痕"

README 逐字：默认 QuickJS WASM PTC（`run_code`）批处理 `read/grep/glob/web_fetch` 并本地过滤后回传紧凑结果；auto-compaction "summarizes long trajectories while retaining **copy-ready commands and ruled-out dead ends**"；Bunny 用 "persistent SQLite working-state ledger" + "verifies deliverables with **read-only helper subagents**"。

**映射价值**：①"保留 ruled-out dead ends（被排除的死胡同）"与本仓 append-only 台账、勘误不回改原行、E1 拒绝候选留痕供下轮**同构**——失败/被否路径的留痕是共同选择，加固 R3-2 与 E1 的拒绝留痕设计理由。②"只读 helper subagent 验交付物"与本仓 P1 阶段 C 三角色分离（执行/见证/裁定分离，见证门 `wired_into_kernel_main_check=False`）**同构但边界更保守**——本仓见证不自动改 verdict。③多表面（TUI/CLI/SDK/ACP）共享同一 local runtime + session store，对应本仓"单一状态源"诉求（R3-1）。

### 2.3 诚实的来源边界（publisher 自陈）

README 自陈：57% fewer tokens 是"matching Claude Code's frontier quality"下的**自报**，且"no harness scoring higher on fewer tokens"；8 harness/230 任务下"顶分收敛但 per-task token 差近三倍"。"matching version strings do not prove identical build provenance"（npm 包与源码构建版本字符串相同不代表同源）。

**映射价值**：这些是 publisher-reported、其自有协议下的数字，跨表不可直接比较——正面支持本仓 P3 红线"只审读声明自洽、不承诺真实有效"和"合成/自报数字不冒充能力证据"。"版本字符串相同≠同源"与本仓"冻结基线 SHA 逐字节核验、不轻信工具自报"是同一纪律。

## 3. Nemotron-Cascade：真正可借鉴的三点

### 3.1 顺序领域 RL 替代混合 prompt（架构选择）

论文逐字："Cascade RL orchestrates sequential, domain-wise RL, reducing engineering complexity"；跨域异质性（response length / verification latency 差异大）使混合训练的基础设施复杂、课程与超参难选。Cascade RL 按 RLHF → IF-RL → Math RL → Code RL → SWE RL 顺序推进，每个领域可独立定课程与超参。

**映射价值**：把异质任务混合会带来工程复杂度和课程冲突——本仓"话题版图 P0/P1/P2/P3 分类推进、逐项 prereg + 逐项授权"是同一种"分域而非混域"的结构。领域间超参/课程可定制，对应本仓"每项工作独立裁定、不打包放行"。

### 3.2 抗灾难性遗忘的四条结构性理由（核心一手）

§4.1.1 逐字，四条：

1. **policy-dependent**："the training data distribution is policy-dependent; the LLM generates its own experience"——新目标引入时旧行为若仍有高奖励会被持续采样；SFT 则旧样本除非 replay 否则消失（"disjoint training datasets cause updates to push the model toward the new distribution"）。
2. **期望奖励而非精确目标**："RL optimizes expected cumulative reward, not exact targets for each input"——旧知识只要 reward-relevant 就保留，结构共享时泛化而非覆盖。
3. **奖励重叠**："the reward structures of RLHF and RLVR overlap substantially across domains"——只有新域奖励与旧域 sharply conflict 且 prompt 语义相似才遗忘（诚实边界）。
4. **显式隔离 + 排序**："we remove all math and competitive programming–related prompts from the RLHF stage"；"domain-wise RL is organized from more general domains to more specialized ones, preventing specialized capabilities from being overwritten by generic behaviors"。

训练配置：GRPO + "strict on-policy training"（重要性采样比恒 1，mitigate entropy collapse）+ "we remove KL divergence term entirely"。反直觉一手："RLHF improves ... reasoning performance on math and code benchmarks, despite our curated RLHF datasets containing no math or code"。

**映射价值**：①"从 general 到 specialized 排序 + 最小 overlap 防覆盖"与本仓 P1 三角色分离、内核不联网红线先守再放开能力层**结构同构**——先守通用不变量再 specialized 扩展。②"通用对齐阶段不掺专门域数据以免干扰"对应本仓"冻结面不碰、旁路见证不进 verdict"的隔离纪律。③"policy-dependent 故不遗忘"是 RL 特有机制，本仓无训练，只作方法论认知，不冒充本仓已有此证明。

### 3.3 统一模型双模式（有界，不照搬）

论文：8B 统一模型 thinking 模式可闭合与专用 thinking 模型的差距，靠"parallel responses in thinking and instruct modes for the same prompts"+"RLHF 每 batch 等分两模式"。14B "silver-medal performance on the 2025 IOI"、超 DeepSeek-R1-0528（publisher-reported）。

**映射价值**：本仓无第二模型/无 thinking 双模式训练，且守"不自封等级/终局权归用户"，不照搬其"第二模型自动协调"。只吸收"同一提示并行两模式响应 + 等分采样"作为可审计的对照设计思想（类本仓三口径并列判、反后知）。

## 4. 关键数字（一手，publisher-reported，不作本仓能力证据）

| 来源 | 项 | 值 | 口径 |
|---|---|---|---|
| minimax-code | 全系统效率 | 匹配 Claude Code 前沿质量用 57% fewer tokens | 自报，230 任务自有协议 |
| minimax-code | 跨 harness token 差 | 顶分收敛但 per-task 差近三倍 | 8 harness/M4 checkpoint |
| Nemotron-Cascade | 模型/教师 | 14B 超 SFT 教师 DeepSeek-R1-0528 | 自报 benchmark |
| Nemotron-Cascade | 竞赛 | IOI 2025 银牌 | 自报 |
| Nemotron-Cascade | 版本 | arXiv:2512.13607v2，2026-03-27 | abs 页 2025/12/15 提交 |

## 5. 本轮结论与处置

- **定性**：双源 A 级一手精研完成，20/20 锚点核验；三点×两源逐条有界映射，无机制缺口需编译。
- **不做的**：不编译门禁、不新增探针/测试逻辑、不碰冻结基线、不改 E1 候选状态、不翻 verdict、不自封等级、不照搬第二模型协调、不把 publisher 数字当本仓能力证据。
- **落档**：`audit_external/minimax_nemotron_cascade_20261209/`（prereg + SHA、一手原文 + SHA、engine、result）+ 本笔记。
- **证据层级诚实**：minimax 技术报告 PDF 下载超时未落盘，minimax 数字取自 GitHub README 内联转述，不冒充 PDF 全文精读。
- **推送**：按 `PUSH_POLICY.md`，本轮为一般性借鉴文档增量，**攒 2∽3 批再推**；与 B10/B11 合并计批（B12）。

## 六·六字段（恒定）

```
{"verdict_unchanged": true, "consumed": false, "is_gate_verdict": false,
 "ambient_still_zero": true, "enters_verdict": false, "never_self_declare_L5": true}
```
