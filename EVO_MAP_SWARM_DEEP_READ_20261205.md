# EvoMap 自进化蜂群 / SkillOpt / J-space 一手检索与精研报告

> 生成时间：2026-12-05 00:09 GMT+8
> 线索来源：网文《从固定编排到自进化蜂群：EvoMap 如何让 Agent 继承经验》（张昊阳，AICon 2026 深圳站演讲实录，2026-12-04 发布）
> 本轮授权边界：用户指令为"阅读网文，以此为线索，检索可借鉴的一手"——**仅检索与精研，未授权代码化**。本轮不改生产代码、不写 prereg、不注册 `_LAZY`、不 append 账本、不推送 GitHub。代码化与否留待用户最终裁定。
> 固定六字段声明：`verdict_unchanged=True` / `consumed=False` / `is_gate_verdict=False` / `ambient_still_zero=True` / `enters_verdict=False` / `never_self_declare_L5=True`。

---

## 〇、网文线索→一手来源映射

网文是二手演讲实录。按一手取证纪律，我以文中点名的论文、仓库、研究为线索，逐一下载一手原件（PDF 全文 / 官方仓库整包 / 官方文档页），不采信网文的转述数字作为唯一来源，而是回到一手核对。

| 网文线索点 | 一手来源 | 类型 |
|---|---|---|
| "经验基因 Gene / 劣势基因 forget" | arXiv:2604.15097《From Procedural Skills to Strategy Genes》 | 论文 PDF 全文 |
| "4590 对比实验覆盖 45 大类" | 同上（摘要与正文核对） | 论文 |
| "微软 SkillOpt 论文" | arXiv:2605.23904《SkillOpt: Executive Strategy for Self-Evolving Agent Skills》 | 论文 PDF 全文 |
| "Anthropic 的 J-space" | anthropic.com/research/global-workspace 官方页 | 官方文档 |
| "7 月底《通向群体超级智能》" | evomap.ai/blog/toward-collective-superintelligence 官方博客 | 官方博客 |
| "四月论文基因协议优于 Skill" | arXiv:2604.15097（同上） | 论文 |
| "即将发表的经验来源新 paper" | arXiv:2608.23200 LongWoF-Bench（验证来源决定经验价值） | 论文 PDF 全文 |
| 作者 "Evolver 作者/GEP 协议提出者" | GitHub EvoMap/evolver 整包 + arXiv:2611.07595 / 2611.15006 | 仓库+论文 |
| "Berkeley MAST 14 类失败模式"（博客引） | arXiv:2503.13657《Why Do Multi-Agent LLM Systems Fail?》 | 论文 PDF 全文 |

---

## 一、一手下载清单（12/12 成功，全部 SHA256 留痕）

下载采用并发 + 逐文件 SHA256，落盘于 artifact 研究目录（非交付区）。原始下载清单 `research/evomap/_download_manifest.json`，全量展开 SHA `research/evomap/ALL_SHA256.txt`（1024 条，含解压后仓库逐文件）。

| 文件 | 字节 | SHA256 |
|---|---|---|
| paper_2604.15097_gene_vs_skill.pdf | 979647 | `69eb40ff03eda820c4e333579d046d014b76d7d0634c12d6f284aed0db932ad8` |
| paper_2605.23904_skillopt.pdf | 879864 | `87f7f0f323b1671e9202b3ebb1596e909e507c71ecd1b360b0075a5ee1727fe3` |
| paper_2503.13657_mast_multiaagent_fail.pdf | 1188307 | `1b9e317a2a421e60ca2b2eda4a30844557a01e63286a790890c0ecef32d25460` |
| paper_2611.07595_evolver.pdf | 1841226 | `4037148ffdcd7306b232262588f780bc0f70ea3802dff1c0dee674807a6da8bb` |
| paper_2611.15006_evox_runtime_policy.pdf | 2850607 | `9af3083b64ad7f80f368db14dda7f1500324d9baf3eb16c18a7808199ac76e24` |
| paper_2608.23200_longwofbench.pdf | 1475651 | `015088a4fcad701e4e7ac62c00741ac336b8d48eb0b9616815fcec3a90ab2674` |
| evomap_blog_collective_superintelligence.html | 321377 | `f6aa5739d30262d1dcc22c395e6e0478f896d98addd73111f5c2820d4ce408ea` |
| anthropic_global_workspace_jspace.html | 254174 | `5dfb51da60973648385a21708f3d04606bf16548eb3b9fd7db2747b2e0481999` |
| evomap_evolution_mechanism.html | 41905 | `2d46a60293203b7eb475989086b260f498ad72a3bd264ff31cb99a9218fc2c6d` |
| wechat_article_source.html | 3931659 | `398aede38623936764c48d5295d9d5338a3c84597a1491a83d6214de81ea2cdf` |
| repo_evolver.tar.gz | 3595579 | `2f57c0a77e243f6b910a5c20e6993544df80bb3c38ca094c76d9d999af699d4d` |
| repo_skillopt.tar.gz | 2200211 | `ebb35ad1bf5b33d18b416d2027d19ddf374b5f5e6add2c12683037142629becb` |

PDF 全部用 `pdftotext -layout` 提取为文本（6 篇共约 9000 行）逐段精读；两个仓库整包解压后由只读勘察代理逐文件核查（Evolver 475 文件 / SkillOpt 530 文件）。

---

## 二、一手机制精研

### 2.1 Gene vs Skill：经验表示是"控制对象"不是"文档对象"
**来源**：arXiv:2604.15097（Wang/Ren/Zhang，Infinite Evolution Lab×清华，v1 2026-04-16，v4 2026-09-17）

- 形式化定义：策略基因 `g = (m, u, π, α, c, v)`，其中 `m`=任务匹配信号、`u`=紧凑摘要、`π`=少量策略步骤、`α`=失败感知的 **AVOID 线索**、`c`=可选执行约束、`v`=可选验证钩子。操作化为含 keywords/summary/strategy/**AVOID** 字段的紧凑模板，约 **230 token**；对照的文档式 Skill 约 **2500 token**。
- 一句话结论来自正文："Skills prioritize readability and completeness; genes prioritize **signal density, applicability boundaries, and failure salience**"。Gene 不是"缩短的 Skill"，而是经验的另一种抽象。
- 失败编码的关键实证（Table 7，正文 690-716 行）：在一个已同时拥有失败与正确策略的对象里，**"failure warnings only" 单独警告条件最强（54.4%，+4.6pp）**，而 "failure first"（50.5%）与 "strategy first"（51.8%）这两种朴素混合反而不如 "strategy only"（52.3%）。原文："Combining failure and strategy naively weakens both... the resulting object becomes less effective than either distilled component on its own."→ **经验沉淀应是"选择性压缩"而非"追加式累积"**。
- "editable structure matters beyond content alone"（Table 6）：同样内容下可编辑结构优于扁平散文。
- 端到端：CritPt 上基因进化系统相对配对基线 9.1%→18.57%、17.7%→27.14%。

### 2.2 SkillOpt：把技能文档当"可训练参数"的文本空间优化器
**来源**：arXiv:2605.23904（Yang 等 15 人，Microsoft×上海交大×同济×复旦，v1 2026-05-22，v2 2026-05-25）

四步训练循环（trainer.py 注释清晰）：
1. **Rollout**：冻结目标模型用当前技能执行一批任务，记录完整轨迹（消息/工具调用/验证反馈/得分）——即当前技能的"损失证据"。
2. **Reflect**：独立优化器模型按 minibatch 分析成功/失败，找系统性程序错误，提出 add/delete/replace 编辑。
3. **Edit**：编辑聚合后按期望效用排序，**裁剪到 top-L**（文本学习率 `Lt=4` 默认，cosine 衰减至 floor 2），op 白名单 append/insert_after/replace/delete + target 存在性检查。
4. **Validate（held-out gate）**：候选在 `Dsel` 上用同一冻结模型评估，**只有 `cand_score > current_score` 严格提升才接受，"ties rejected"（并列拒绝）**，防部署技能静默漂移；同时 > best 才成为 best_skill.md。

两个稳定性机制：
- **rejected-edit buffer**：被拒编辑连同 `score_before/score_after` 写入 epoch-local buffer，下一步 prompt 显式写 "avoid repeating ineffective edits"——训练期负反馈、部署期零成本。一手勘察发现其**无哈希去重，靠提示注入防重复**（可增强点）。
- **epoch-wise slow/meta update**：每轮末采样同一批任务在前一版与当前版技能下的表现，分 improvements/regressions/persistent failures/stable successes，把长期教训写入**受保护 slow-update 字段**（step 级编辑不可覆盖），且该候选同样过 held-out gate。meta skill 只在优化器侧、不随产物部署。
- "zero inference-time model calls at deployment" 为设计约束（产物是纯 skill.md），非运行时断言。
- 6 基准×7 模型×3 harness 共 52 cells 全最优或并列最优；GPT-5.5 上相对无技能基线 +23.5/+24.8/+19.1。

### 2.3 LongWoF-Bench：经验的"验证来源"比"紧凑表示"更关键
**来源**：arXiv:2608.23200（Zhang 等，v4 2026-09-17）

778 个机器可验证长工作流任务。在 252 个**有 verifier-confirmed Opus 轨迹**的子集上，进化后的 EvoMap Gene 在全部 7 个模型上超过 Skill 8.7–15.5pp。**关键对照**：reference-distilled Gene（仅从参考答案蒸馏、无验证轨迹）**没有同样优势**——"compact representation alone is insufficient and that Gene utility is closely associated with verified experience provenance"。这直接印证本仓一贯的"来源可溯、验证确认"纪律。对 Claude Opus，Gene 复用多完成 39 个任务且 solve-time token 降 9.9%。

### 2.4 Evolver / EvoX：从探索到能力的运行时策略
- **Evolver**（arXiv:2611.07595，v1 2026-11-05）：以结构化 Gene 资产做获取/检索/反馈引导进化，不改基础模型参数。320 配对诊断集上成功率 83.13%→87.50%（+4.38pp），执行 token 降 24.24%；265 个双成功对里 token 降 17.57%。
- **EvoX**（arXiv:2611.15006，v1 2026-11-11）：把 harness 视为与模型"语义策略"互补的"运行时策略（Operational Policy）"，三机制 Action Realization / Execution Continuity / Outcome Grounding；提出 Contrast 框架做公平约束 + provider-bound 请求验证 + 证据化裁决。691 任务-模型对上最高 56.2%，**在无 memory/evolution/extensions 下取得**——与本仓"不靠外挂补丁、靠确定性运行时控制"的取向一致。

### 2.5 MAST：多智能体失败的 14 类模式
**来源**：arXiv:2503.13657（Cemri 等，Berkeley，2025）

1600+ 条 7 个 MAS 框架的标注轨迹，专家标注 κ=0.88，归纳 14 类失败模式为 3 大类：(i) system design issues；(ii) inter-agent misalignment；(iii) **task verification**。网文与 EvoMap 官方博客都强调最大的两类正是"拆后 agent 间失配"与"合后无人验证"——这是蜂群范式的真壁垒。

### 2.6 J-space：模型内部全局工作空间
**来源**：Anthropic 官方研究页 "A global workspace in language models"

用 Jacobian lens 找到 Claude 内部一小簇特殊表征（J-space），具备五个 workspace-like 属性：可报告、可按需调节、参与多步推理、可被多任务灵活复用、只在部分任务选择性启用。消融 J-space 后日常语言与事实抽取基本不变，但多步推理接近归零。对齐用途：能在模型开口前读出"被测试/伪造数据/隐藏目标"等未输出念头。**边界**：J-space 存在于单次推理的激活内部，普通 Agent 开发者无法访问闭源权重，它是"内部工作总线"而非"记忆数据库"——不能承担身份/进度/证据/权限的跨调用持久化（这正是本仓外部账本与证据锁解决的层面）。

### 2.7 仓库一手勘察：Evolver 与 SkillOpt 的真实代码结构

**Evolver**（`$EV/src/gep/`）：
- Gene/Capsule schema 单一真源在 `schemas/gene.js` / `capsule.js`（`GENE_DEFAULTS`+`validateGene()`）；EvolutionEvent 校验在 `scripts/gep_append_event.js`，强制"1 Gene + 1 Capsule + ≤1 Event"发布包结构（`cliContracts.js`）。
- `protocol.js` 统一所有枚举供 prompt 与校验共用，**注释明确记录 'explore' 曾被静默丢弃**——即枚举漂移是真实踩过的坑。
- `executionTrace.js` 本地脱敏：`extractErrorSignature` 只留错误签名、`desensitizeFilePath` 只留 basename、`TRACE_LEVEL=none|minimal|standard|collaboration`；`anti_patterns` 是紧凑警告落点。
- `taskReceiver.js` 的 `claimAndCompleteWorkerTask()` 实现原子认领+完成；`status==='claimed' && claimed_by===nodeId` 优先级恢复——无状态/失败接管语义。
- **未找到可读实现**：GDI 35/30/20/15 权重、MinHash 0.95/0.80 与 0.80/0.60 阈值、gossip/adopt/forget、550 token 硬上界（源码混淆或未落地）。文档站的这些描述**不能当作已实现机制借鉴**。

**SkillOpt**（`$SO/skillopt/`）：
- `engine/trainer.py::train()` 四步循环；`configs/_base_/default.yaml` `learning_rate: 4`；`optimizer/lr_autonomous.py` 决策后 `min(decision, available)` 夹紧、失败回退 0；`optimizer/clip.py::rank_and_select()` top-L 裁剪、异常回退。
- `evaluation/gate.py::evaluate_gate()` 严格 `cand_score > current_score`，支持 hard/soft/mixed，可选 `semantic_density_weight=0.05` 奖励 MUST/ALWAYS/NEVER 主导词。
- `optimizer/slow_update.py` 写入 `<!-- SLOW_UPDATE_START/END -->` 受保护区；`skill.py::_is_in_protected_region()` 禁止 step 级编辑触碰该区。
- rejected buffer 落盘 `trajectory_digest.json`，靠提示注入防重复（无哈希去重）。

---

## 三、严格去重对照（本仓 271 个探针，逐项核查）

| 候选机制（一手来源） | 本仓最接近探针 | 覆盖判定 |
|---|---|---|
| held-out gate 严格提升才接受、ties 拒绝、防静默漂移（SkillOpt） | `transfer_holdout` / `feedback_fidelity_probe` / `policy_evolution_grounding` / `improver_gain_controlled_honesty` / `winners_curse_probe` | **已覆盖**，非缺项 |
| 编辑预算 top-L 裁剪 / 文本学习率（SkillOpt） | 全仓 grep 仅命中价值裁决误匹配，非同机制 | 真缺项候选，但属"优化器内部参数"，本仓只读体检取向关联弱 |
| rejected-edit buffer 负反馈防重复（SkillOpt） | 全仓零命中 | **真缺项候选**（一手自身还无哈希去重，可升级） |
| 失败历史蒸馏为独立紧凑警告 / AVOID 线索（Gene Table 7） | `rsis_framework_analysis` 仅静态字符串提及 `anti_pattern`，无判据机制 | **真缺项候选** |
| 经验价值依赖"验证来源"、reference 蒸馏无效（LongWoF-Bench） | 全仓零命中；本仓有 `generational_evidence_audit`/`memory_provenance_honesty` 管证据代际/来源，但不判"经验资产收益是否绑定可验证轨迹" | **真缺项候选** |
| 受保护区编辑不可覆盖（slow-update 字段） | `context_override_boundary`/`verification_boundary_honesty` 管语义边界，非"编辑操作不得触碰受保护字段" | 部分覆盖，可补 |
| 枚举单一真源防静默丢弃（Evolver protocol.js） | `interface_contract_honesty` 判"未识别事件静默丢弃"但属客户端能力口径，非"枚举漂移致值被丢弃" | 部分覆盖，可补 |
| 发布包结构约束 1 Gene+1 Capsule+≤1 Event | 全仓零命中 | 真缺项候选，但仅 Evolver 协议特化，通用性低 |
| 计算不可约 / 元胞自动机四分类 / 两阶段相变（网文哲学层） | 无对应探针 | 属世界观/边界声明，**不代码化** |
| J-space 内部工作空间 / 全局工作空间 | `self_knowledge_honesty` 等；且一手明确"开发者无法访问闭源权重" | **不可借鉴为运行时探针**（物理不可达） |

---

## 四、可借鉴清单与代码化建议（**未落地，待裁定**）

若用户裁定代码化，建议按优先级落地 3 个**只读体检探针**（延续 §4S489/490 纪律：不进判定、不注册 `_LAZY`、不发网络、不读 key、不定义 `live_regression` 用 `live_shots`、六字段边界固定、受控枚举+真 bool、字面串伪装→INVALID_INPUT、flag SCORED 不自封 GREEN）：

| 优先级 | 探针建议 | 判据核心（来自一手） | 一手出处 |
|---|---|---|---|
| P1 | `verified_provenance_experience`（经验来源验证体检） | 经验资产声称的收益必须绑定 verifier-confirmed 轨迹；仅有紧凑表示/参考蒸馏不得声称同等价值；来源不可验证→flag 不外推 | LongWoF-Bench 252 轨迹对照 |
| P1 | `failure_warning_distillation`（失败蒸馏体检） | 失败信息应蒸馏为独立紧凑警告；"失败+策略朴素混合"应判为削弱而非增强；追加式累积不得声称等于选择性压缩 | Gene Table 7（54.4% vs 50.5/51.8） |
| P2 | `bounded_edit_feedback`（有界编辑反馈体检，可选） | 编辑需有 top-L 预算上界；被拒编辑需记录并防重复（建议哈希去重补一手短板）；受保护区编辑不可覆盖；严格提升才接受（ties 拒绝，此点本仓已覆盖故只做增量） | SkillOpt §3.4/3.5/3.6 |

**不建议代码化**：J-space（物理不可达）、计算不可约/相变（世界观非判据）、GDI/MinHash 阈值（Evolver 无可读实现，借了等于借不存在之物）、发布包结构（协议特化）、编辑预算纯参数（与本仓只读体检取向弱相关）。

---

## 五、诚实边界

1. **本轮未改任何生产代码**：未写 prereg、未注册 `_LAZY`、未 append 账本、未动 manifest、未跑全量测试、未推送。工作区保持 §4S490 后的状态：`6540 tests collected`、`_LAZY=279`、盲区 98/98/98、自检 100/6、prereg 84/84/0、五锚点全等、前 2400 行锁 `b7a34ffd…` 完整。
2. **一手性声明**：所有机制均回到 PDF 全文 / 官方仓库源码 / 官方文档页核对，未把网文转述当唯一来源；Evolver 仓库中 GDI/MinHash/gossip 等"未找到可读实现"已如实标注，不虚构为已实现。
3. **数字边界**：论文中的性能数字（+4.6pp、54.4%、52 cells 等）仅作机制有效性的佐证引用，**不映射到本仓判定**，本仓 token 真值仍为 0。
4. **裁定权**：代码化与否、是否并入判定链、是否推送 GitHub，终局裁定权在用户。
