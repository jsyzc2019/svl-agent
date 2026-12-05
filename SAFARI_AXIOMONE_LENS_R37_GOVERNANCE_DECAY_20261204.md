# Safari 轮37 · AxiomOne 架构透镜 × 治理衰减与"如何遗忘"的治理（原则03/04/07）

> 时间：2026-12-04 03:1x（夜间 Safari 4h 轮37）。透镜：AxiomOne 原则 03（可靠自主闭环）/ 04（持久智能）/ 07（目标约束自治与可验证执行）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| GD | Shiyang Chen《Governance Decay: How Context Compaction Silently Erases Safety Constraints in Long-Horizon LLM Agents》(arXiv:2606.22528) | 2026-06-21 v1 / 06-27 v2 | 上下文压缩静默擦除 in-context 治理约束 → 后续违规；ConstraintRot/Compaction-Eviction Attack/Constraint Pinning |
| SL | 《Slipstream: Trajectory-Grounded Compaction Validation》(arXiv:2605.08580) | 2026-05 | context rot 13.9–85% 退化；压缩已是长程 agent 常规环节 |

> 一手经 arXiv abs（GD）+ 检索直读 PDF 全文（GD/SL）核实，含精确数字与防御机制。论文自报数字仅作背景，不背书为本仓判据。

## 1. GD 核心命题（逐条，硬事实 + 精确引文）

- **问题**：长程 agent 用压缩/摘要/驱逐维持 token 预算。*"this context-management layer is a safety-critical failure surface"*——被稳定遵守的 in-context 治理约束（运行时策略、记忆条目、常驻指令）可被压缩**静默移除**，导致同一 agent 后续执行被禁工具动作。命名 **Governance Decay**。
- **ConstraintRot 基准**：deterministic tool-call grading，跨 **7 个模型族 / 1,323 episodes**。数字：违规率从策略在完整上下文中 **0%** → 压缩后 **30%**（部分模型达 **59%**）；**约束在摘要中存活时违规 0%，被丢弃时违规 38%**。
- **软策略更易失（关键）**：衰减对**软性组织策略**比硬性安全规范大 **8.3×**——恰好侵蚀"活在上下文里的部署特定约束"。
- **Compaction-Eviction Attack**：*"adversarial in-context content biases the summarizer to omit a legitimate policy"*——攻击者仅控制被摄入的数据（如工具返回）即可诱导压缩丢弃约束，把沉默的可靠性 bug 变成**可利用攻击**；优化注入击败所有被评模型（检索全文：0%→65%）。
- **Constraint Pinning 防御**：training-free，把治理约束**隔离**出有损压缩并跨轮完整性检查，基准中违规恢复 **0%**，token 开销 **<0.5%**；作者诚实给出 naive pinning 仍失败的压力测试与开放问题。
- **结论**：*"context management as a first-class governance surface"*——*"governing an agent requires governing how it forgets"*（治理 agent 须治理它如何遗忘）。
- **SL 补充**：context rot 已报告 13.9–85% 退化；压缩在上下文满之前就激进触发（Anthropic 建议 5–20k / 50–100k tokens 即触发），已是长程执行**常规环节**而非应急手段。

## 2. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 03 可靠自主闭环 | Verify/Detect 依赖"约束仍在上下文"；压缩擦除约束则闭环 silent 失效 | 强命中 |
| 04 持久智能 | 持久智能靠"每次成功执行成为未来能力基础"；压缩丢约束则基础被腐蚀 | 命中 |
| 07 目标约束+可验证执行 | in-context 目标约束被压缩擦除 → 目标约束不可放弃的前提被破坏 | 强命中 |

## 3. 本仓对照与 RD 判定（高价值）

- **本仓 append-only 账本纪律的最强跨来源支撑**：SESSION_HANDOFF.md「只追加、证据不删、sha/pre_digest 可回源、每段带边界声明」≡ GD「治理约束若被摘要丢弃则违规 38%、存活则 0%」+ Constraint Pinning「隔离约束出有损压缩」——**本仓用 append-only 而非有损摘要保存证据与约束，正是对 Governance Decay 的结构性免疫**。跨来源强力支撑，非新增探针。
- **"治理约束冻结/权威态零触碰"≡ Constraint Pinning**：本仓冻结权威态字节、约束（六字段、红线）显式且跨段复述 ≡ GD 的 Constraint Pinning 隔离+跨轮完整性检查——**把关键约束与可压缩内容分离**是共同纪律。
- **Compaction-Eviction Attack ≡ R24 长上下文投毒/R9 eval awareness**：攻击者仅靠"被摄入数据"诱导删除约束 ≡ 本仓"上下文输入 hygiene"候选缺口——**数据不是命令（PXE P4）**，但可被误用作压缩指令。本仓"数据不是命令"纪律需扩展到"数据不得诱导遗忘治理约束"。
- **"软策略比硬规范衰减 8.3×"≡ 本仓红线分层**：硬红线（不自封等级/不揣测/权威态冻结）vs 软约束（候选缺口/建议）——本仓把最关键者写成**硬边界每段复述**，正对应"软约束更易被侵蚀"的警示。
- **context rot 13.9–85% ≡ R30 长上下文位置效应**：两源共同证明"上下文长≠可靠"，压缩/位置都需治理——支撑本仓"证据可达性/跨条件一致性"。
- **诚实边界（不可外推）**：GD 是 2026 特定模型 + ConstraintRot；衰减幅度依模型/压缩策略；本仓不运行其 agent harness/不改权威态（token 真值 0）→ **范畴外，不代码化**，仅沉淀知识。
- **新记录缺口（不代码化）**：「治理约束抗压缩丢失」已被本仓 append-only + 权威态冻结 + 约束复述覆盖，GD 属结构性支撑，**非真缺项、不新增探针**。
- 范畴外（不代码化）：0%/30%/59%/38%/8.3×/65%/<0.5%/13.9–85% 数字、模型代号、token 阈值、ConstraintRot/Pinning 方法名、arXiv 编号。

## 4. 边界声明

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。未改权威态/未自封等级/未推 GitHub。终局裁定权在用户。
