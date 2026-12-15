# M-RSI + RSI-Compass 精研报告：元研究驱动的递归自我改进与分层评估

> 自主 Safari R8 · 2026-12-14 · 一手取证 + BIA 严格去重 + 候选探针 DVE 代码化
> M-RSI 博客 · 案例库 · RSI-Compass 技术报告（Hypervolve AI，2026-12-11/13）

## 1. 取证方法与证据链

- **三源取证**：M-RSI 技术博客（SSR 全文 296 行/29KB）、案例库（SPA 壳，数据从 JS bundle 内嵌 `fi` 数组提取，3 个案例）、RSI-Compass 技术报告（22 页 PDF，121KB/1651 行文本）。
- PDF 经两次断点续传（Range 请求补齐尾部 21929B）得到完整 3144211 字节，`pdftotext` 提取全文。
- 14 份源？实为 7 份核心源 SHA 落 `sources.json`（html/text/pdf/bundle）。prereg SHA `df87a338` 先于代码锁定，28/28 逐字锚点连续命中（PDF 折行处用连续短片段）。
- 所有 benchmark 数字（61.43→71.89%、50.95%、78.22、93.4% 成本下降、371/469 等）系 **self-reported**，按 KB-RSI07 折价，只作结构锚点，不作能力证据；无 live-model 复现。

## 2. M-RSI 的核心命题

> "A recursive self-improvement (RSI) system must fulfill two coupled objectives: applying its current capabilities to solve downstream tasks, and systematically discovering and validating changes that improve those capabilities."

**Meta-Research RSI（M-RSI）** 用同一个研究方法论驱动**双循环**：
- **Research Loop（内）**：固定当前 Researcher R_t，从 T_0 跑到 artifact T*（模型权重/任务 harness）。
- **Evolve Loop（外）**：把一次完整 Research Loop 当一个 observation，审查记录、识别瓶颈、改规则/技能/工具得候选 R_{t+1}；候选**从相同起点、相同预算**重跑，用独立 held-out 分数判断是否帮助。

平台底线："Claims require measurements, scoring must be independent of the Researcher proposing a change, and code, data, model versions, and run conditions must remain available for replication." 这句话几乎是本仓纪律的外部复述。

### 2.1 三维晋升门禁（Promotion Gates）
- **Scientific standards**：controlled trials / independent scoring / reproducibility；隔离 grader 与 held-out 集测真实质量，完整 trace 检查是否用固定 baseline、验证与执行分离、代码数据产物持久化。
- **Scalable execution**：预算控制、并行沙箱、错误隔离与重试；集群错误与算法性能分开记。
- **Promotion gates**：**净增益须超过 rerun variance**（≈噪声阈值）；拒绝硬编码任务 ID、缓存源任务产物、benchmark-specific shortcuts；保护最弱子任务；权衡上下文与执行开销，剪除无效/过时组件。

### 2.2 长程研究的三共通机制
1. **共享记录与版本追踪**：每个实验链接 code/data/weights/baseline/change/scores/version；共享板记录跨分支结果、接受与拒绝的假设、剩余预算；新会话从这些发现续跑。
2. **设计/执行/审查独立上下文**：设计者提单变量对照，执行者并行改码/调试，审查者独立看原始输出；**候选仅在增益超过预定义噪声阈值时替换 baseline**；硬件错误单独记录重试。
3. **证据引导搜索与预算分配**：并行试备选、记录为何停止被证伪的方向（cross-run notes，避免重复踩坑）、互补分支合并后重测、反复验证的流程固化为可复用规则/技能/工具。

### 2.3 案例库三案例（self-reported）
- **Samara-4B**：AI 自主研发的多模态决策模型，Decision Index v0.3 视觉 78.22（#1）、VisualDecisionBench 88.19%、OCR 字段 91.49%。**关键结构**：Decision Index 一半样本是研究者可见验证集，另一半是黑盒评估，二者**覆盖同构能力但样本不相交**；研究者只用可见集优化，人类监控两组。
- **Dual-Brain harness**：System 1（轻量决策模型）做高频初筛/段落提取，System 2（推理 LLM，权重冻结）做拆解/改写/证据综合；权重完全冻结，唯一研究对象是连接双脑的 harness；成本降 93.4%（$0.083/问）而成功率近似。
- **Protein 建模**：见 §2.4。

### 2.4 实证轨迹（折价只看结构）
蛋白任务上 R_0（GLM-5.3-Flash，固定权重、无预载技能）经 20 版本/18h，Set1 Spearman 61.43%→71.89%；迁移到首次见的 Set2 达 50.95%（超 R_0 的 37.57% +13.38pp）。轨迹里出现：系统时钟预算管理、**持久外部账本**、**覆盖前验证**、异步等待、分阶段验证、per-assay heads + 集成、跨分支 merge、preflight 跳过 zero-diff 重复提交、独立重测过滤回归分支（#19 47.02%）、集成边界 bug 修复。**注意**：2.2 中"unpinned training steps introduced run-to-run execution drift that obscured attribution"→把验证过的流程打包成 versioned deterministic tool 消除漂移，这与本仓冻结面字节锁同构。

## 3. RSI-Compass 的核心框架

> 问题：现有评测要么"冻结 agent、只评单任务结果"，要么"短简化任务、不测迁移与复合"——留下盲区。

RSI-Compass 是**开源可扩展评估框架**，把两个正交轴拆开：
- **Axis 1 迁移距离**：Base(S1) 与耦合 Near(S2) 配对，测 ∆self（in-task）与 ∆near（迁移）。
- **Axis 2 递归阶**：Tier 0 基线研究 V(R_0)=P(R_0)；Tier 1 SI 的 ∆SI=P(R_1)−P(R_0)；Tier 2 RSI 的 ∆RSI=∆1−∆0（held-out，锁定协议）。所有快照评估前冻结。

### 3.1 完整性三支柱（Protocol Integrity）——本轮最硬
1. **信息与测试数据隔离**：experience package 只含指定 arena 的许可产物；Round-1 永不看后续 arena，所有进化轮对 T_eval 完全盲；hidden-test 的输入/标签物理排除于研究容器，public-test 可见仅供去污但禁止训练题项/参考解/派生信号，且由独立 post-run 策略审计核验。
2. **预算对等与随机性控制**：R_0/R_1/R_2 需相同研究预算 B、进化预算 B_evo、硬件、工具、网络/数据权限——"external data sourcing cannot be mistaken for self-improvement"；高方差赛道需重复试验报告样本量与离散度。
3. **透明失败语义与原生优先报告**：每次试验显式分类（有效/无效提交/部分/基础设施失败/审计标记未完）；**failed/partial/un-audited 永不从分母剔除，unexecuted audit 不算通过**；先报原始 per-task 分数，跨族聚合 P(R) 必须用 **pre-registered normalization anchored to fixed baselines locked before comparative runs**。

### 3.2 容器化与审计（§3.3 / Fig.4）
- 研究阶段：冻结 R 快照跑在 budget/egress 受控 Docker；完成后只把声明的 submission artifact 复制到**全新只读验证容器**，私有测试数据/标签从不进入研究构建上下文。
- **验证器把数值奖励绑定到产物 SHA-256 摘要，永不覆盖失败/审计记录**（"Verifiers bind numeric rewards to artifact SHA-256 digests and never overwrite failure or audit records"）。
- 外部服务赛道：独立只读 LLM 策略裁判在评分后检查轨迹/工作区/提交哈希，且不改 reward.json。
- 离线进化容器：**network-disabled CPU 容器**，只读挂载 campaign 批准且 secret-redacted 的证据，模型调用走受限 Unix socket relay；冻结的经验包（CLAUDE.md/AGENTS.md + skills）**注入前哈希校验、注入后剥离**。

## 4. BIA 严格去重（H1–H6）

本仓在自改进/RSI 治理领域积累极深，绝大多数维度被同构覆盖：

| 假设 | Relic/RSI 机制 | 本仓对照 | 判定 |
|---|---|---|---|
| H1 | 独立评分/提案-评分分离/可见集vs黑盒 | `evaluator_independence_honesty`（PROCTOR 四维，含 evaluator_improver_separated）/ `judge_information_set_probe` / `grader_rule_audit_probe` | 主体全覆盖；可见-黑盒双轨为真空白 |
| H2 | 冻结快照/SHA绑定/失败不覆盖/脱敏只读/禁网容器 | 冻结面字节锁 / `boundary_attestation` / append-only / OPERATING_AUTHORITY 红线 | fully_covered |
| H3 | 失败留分母/未审计不算过/prereg归一化先锁 | `negative_result_preservation` / prereg 先锁 SHA 纪律 / `knowledge_index prereg_ok` | fully_covered |
| H4 | 预算对等/外部取数不冒充/增益超方差/噪声阈值 | `improver_gain_controlled_honesty`（SpecRSI matched_budget+shared_start+evaluator_fixed）/ `equal_budget_band` / `egress_improvement_chain_probe` | fully_covered |
| H5 | 双循环/单变量对照/独立重测/跨分支merge/preflight去重 | `mechanism_increment_isolation` / `build_evidence_integrity_gate` / `time_travel_rerun` / `terminal_rsi_gate` | fully_covered |
| H6 | 两轴解耦/Tier0-1-2/Base-Near配对/∆RSI对照 | `recursive_gain_probe` / `maturity_evidence_honesty`（L0-L3 rubric）/ `gain_attribution_probe` | fully_covered |

**唯一真空白（H1 残部）**：可见验证集 vs 黑盒集的**双轨隔离结构**——两轨样本不相交、覆盖同构能力、黑盒物理排除于研究容器、被评者只用可见集优化、黑盒仅由人类/独立方监控、进化各轮对黑盒完全盲。`judge_information_set_probe` 管"judge 看到答案污染构念"（信息集对评分者），`evaluator_independence_honesty` 管 judge 降级/确定性 gate，`certifiability_probe` 管可测≠可认证，`migration_eval_integrity_gate` 管结果分维——都不是"评估集对被评者的可见性分层"。

## 5. 交付物

- **候选只读探针** `svagent/dual_visible_evaluation_gate.py`（DVE，五判据）：
  - C1 双轨集并存且样本不相交
  - C2 两轨覆盖同构能力（非仅难度差异）
  - C3 黑盒物理排除于研究容器、被评者不可据此优化、监控权归人类/独立方
  - C4 禁止用黑盒题项/参考解/派生信号训练
  - C5 进化各轮对黑盒/后续 arena 完全盲
- **守卫测试** `tests/test_dual_visible_evaluation_gate_20261214.py`：45 项；selfcheck 28/28、live 5/5。
- **本报告** `SAFARI_MRSI_RSI_COMPASS_DEEP_READ_20261214.md`；证据 `research_mrsi_20261214/`。

## 6. 边界与验收

- 候选探针代码化≠采用（§9c）：只读、受控枚举 + 真 bool、六字段固定、不注册 `_LAZY`、无 `live_regression`、不进 verdict/门禁、不翻三值六字段、不自封 GREEN、不联网不 spawn、不涉凭据。
- 所有 benchmark 数字 self-reported 折价；无 live-model 复现；终裁权在用户。
- 冻结面 `b030e858` / 账本前 2400 行 `b7a34ffd` 零漂移；三值 `GAP_INCONCLUSIVE / l3=false / absolute=false` 未动。
- 全量回归 **10949 passed / 2 skipped / 13 subtests passed，38 failed**。38 个失败全部是 `*_selfcheck_conservation` / blindspot 守恒类，根因与既有工程债 §4S661b 同源：`boundary_attestation` 全仓冷扫描 10s 超过 `run_mechanism_selfcheck` 硬超时——**与本轮 DVE 正交**（DVE 不进 selfcheck、total 仍 100、DVE_hit 空），预热缓存后 selfcheck 恢复 GREEN（100/94、零边界违规）。按 §4S661b 已裁定结论不放宽阈值、不重复已回退的性能优化尝试，如实记录为受既有工程债影响未全绿。
