# CANN 四项目组深读与借鉴（CANNBot / CANNBot Skills / HCCL / HCOMM，2026-12-14）

> 用户「深入细致研究并借鉴这一组文献」。北极星 P0 自组织 × P1 知识治理 × P2 工程债。
> 一手取证 10 份文档（4 README + 6 关键文档），prereg SHA `cb756087` 先于代码锁定，
> 逐字锚点 42/43 连续命中（"增量 CI"因换行剔除）；sources/anchors 同刻落盘。
> 边界：候选探针代码化≠采用（§9c）；不改权威态/门禁/判定，不实现 NPU/通信算子，不推送。终局裁定权在用户。

## 0. 取证方法与诚实边界

- gitcode 页面是 AtomGit SSR；`/raw/` 接口只返回 SPA 壳，不可用。正文从 `div.md-render` 提取，落 `research_cann_gc_20261214/downloads/*.txt` + 逐文件 SHA（`sources.json` 10 条）。原始 HTML 体积大未入仓。
- 证据分级：**FIRSTHAND_SSR_HTML_EXTRACT**。四项目的 star 数、PR 号、版本日期（如 2026/09、PR#2734）均为运营数字，不作能力证据；只借**结构纪律**。
- 这是一组**分层协作**项目，不是四篇平级论文：
  - `cannbot` = 应用编排层（Plugins/Agents/Workflows/Hooks + 统一安装器 + npm 自包含发布）
  - `cannbot-skills` = 知识能力层（可复用 Skills + 治理规范 + 测试框架）
  - `hccl` = 高性能集合通信库（算子 + 算法选择 + CostModel）
  - `hcomm` = HCCL 的通信基础库（控制面/数据面解耦）

## 1. 四项目核心（逐条锚定）

### 1.1 CANNBot —— 编排与交付
- 官方插件 11 个，覆盖 Ascend C 直调/注册、torch.compile 图模式、HCCL 通信算子（"四 Agent 状态机工作流"）、Triton/Catlass/TileLang/PyPTO、模型推理优化、性能调优。
- 仓库维护铁律（`repository-guide.md`）：Skill 源码由 `cannbot-skills` 维护，本仓以 **Git submodule 锁定确定 commit**，通过 `plugin-sources.json` 映射；**"不自动跟随远程分支"**——可复现发布靠 gitlink 锁定，不靠"最新"。
- 安装器安全纪律：路径与设置**先校验再复制**，"拒绝源/目标重叠和符号链接"；hooks 合并去重但**"不复制插件的权限放行清单"**（不替用户放权）；同名文件逐文件备份 `.cannbot-backup[.N]`，不整目录替换。

### 1.2 CANNBot Skills —— 治理与知识（信息密度最高）
**三层架构**：`Plugin 编排 Agents，Agents 绑定 Skills`（逐字锚点）。Plugin=应用编排层（`AGENTS.md` 定义协作顺序），Agent=角色执行层（architect/developer/reviewer/tester），Skill=知识能力层（知识库/工程模板/调试测试/测试开发/工具辅助五类）。

**成文法 + 判例法治理**（`GOVERNANCE.md`，最值得借鉴）：
- 成文法（格式规则）：UT 是**唯一**合规判断依据，"无人为主观裁量空间"，"测试通过则格式合规，测试不通过则禁止合入"；改规则须同步改测试，保证规则与执法一致。
- 判例法（设计决策）：提案→Committer 评审→复杂争议上 SIG；**"被驳回的意见不构成判例"**（只有被实际采纳的决策才成判例）；冲突时 **"SIG 会议纪要 > PR 评审意见"**；**"判例不单独上库，援引日期和来源即可"**（判例不膨胀成新正文，只援引）；判例生命周期＝解决一类新问题→记录→形成基础规则→争议时 SIG 重议。
- 事实溯源 vs 设计论证二分：技术声明"必须有可信来源引证，禁止编造 API/参数/行为"；设计决策禁止"我认为"式武断，须有案例对比/代价权衡/判例参考/长期演进评估。
- 责任田裁量边界：Committer 按"贡献什么部分、管理什么部分"任命，**责任田内一级裁决、责任田外不因身份扩大裁量范围**。
- 准入/升级：community→official 需 ≥1 个月实际使用数据 + 量化佐证 + 明确看护人；合入需 2 位 Committer（1 LGTM + 1 Approve）。

**测试分层**（`tests/README.md`）：静态 UT 秒级完成、无 AI CLI、CI 硬门禁（S-STR/A-STR/T-STR/DG 规则集）；动态 ST 需 Linux+OpenCode+模型配置；增量模式仅测变更组件。

**知识依赖单向性**（`STANDARDS.md`）：标识**真源 skill**＝某领域知识唯一上游数据源，下游消费上游，"禁止反向自引用"；改真源只在真源处更新，避免下游漂移。

**AI 归因**（`CONTRIBUTING.md`）：git-ai 行级归因由后台 daemon 采集、**"不依赖 git hooks"**，`git-ai blame` 可查；不安装则 AI 改动**"显示为 unknown"**（未标注≠人类编写，显式区分）。

### 1.3 HCCL —— 算法选择与扩展
- 集合通信原语（AllReduce/Broadcast/AllGather/ReduceScatter/AlltoAll）+ 算法（Ring/Mesh/RHD）+ 链路（HCCS/RoCE/PCIe/UB）。
- `src/.../op_common/` 把 **selector（算法选择 + cost model）**、algorithm（executor/template/topo_match）、topo_info 分层解耦。
- 生态扩展：2026/09 "自定义算法在 experimental 目录扩展"；2026/08 "CostModel 评估机制支持灵活算法选择"。
- 版本纪律："Using the master branch may cause version mismatch risks"——按 CANN 版本选匹配 tag，不追最新。

### 1.4 HCOMM —— 通信基础库
- **控制面/数据面解耦**（逐字）："控制面提供拓扑查询与通信资源管理，数据面提供数据传输与计算；控制面提供资源，数据面提供操作资源的方法"，让算子开发者聚焦业务创新、不碰芯片细节。
- 多引擎（AIV/CCU）+ 多协议（PCIe/HCCS/RDMA）；`legacy/ascend910`、`legacy/ascend950` 保留历史兼容；`experimental` 社区实验目录；N 秒快速恢复、对称内存窗口、AIV 直驱 URMA 通道。

## 2. §9h BIA 严格去重（H1–H7）

| 维 | 候选（CANN 纪律） | 本仓已有 | 判定 |
|---|---|---|---|
| H1 | 判例"被驳回不成判例"/冲突优先级 SIG>PR/判例不单独上库 | 本仓 append-only 账本 + 终裁权在用户 + evidence_lineage；全仓"判例"命中均为 FantasticML 论文语境非本仓治理判例机制 | **partially_covered_non_isomorphic**：治理哲学层同向（来源分级、终裁在用户），但"被驳回不成判例/判例不膨胀"无可检占位，结构上可融优但本轮不单列落码 |
| H2 | 责任田裁量边界（田内裁决、田外不扩大） | `OPERATING_AUTHORITY.md` 红线 + 已放开范围 + `temporary_authorization_window` / `credential_boundary_integrity` | **structurally_isomorphic**：本仓"内核不联网红线 + 能力层放开但三条除外仍需裁定"即责任田式裁量边界，且不自封、终裁在用户；不新增探针 |
| H3 | 知识依赖单向性/真源禁止反向自引用 | `assumption_lineage_gate` / `conceded_axiom_lineage_gate` / `implementation_authority_probe` / `foundation_anchor_consistency` / 单一真值源纪律 | **fully_covered_existing**：真源单向、禁止反向、单一真值源已多探针覆盖；不重造 |
| H4 | 同一最终构建重跑 + 禁跨构建拼接结论 + 局部/共享变更复验范围 | `time_travel_rerun`（同一 Run ID 回退）、`mechanism_increment_isolation`/`gain_attribution`/`equal_budget_band`（归因/预算）、`incremental_stack_gate`（增量栈）、`verbatim_overlap_guard`（文本重叠）——均非"多分支证据收敛到同一构建、结论的构建归属、变更影响面决定复验范围" | **genuine_gap → 落候选探针 BEI** |
| H5 | AI 行级归因 + unknown 显式 | `ai4ai_control_source_probe`（D/S/E 控制权来源）、`decision_lineage` 族 | **non_isomorphic**：既有判"AI 是否控制支配选择的判据"，非"行级作者归属与未标注显式化"；本仓无真实 git 提交归因场景，属工程实践，仅沉淀不落码 |
| H6 | 控制面/数据面解耦 + 版本锁定 gitlink + 权限不放行 | 内核红线 1 + `capability_bound` 族 + 冻结面字节锁（b030e858 等）+ `credential_boundary_integrity` | **structurally_isomorphic/governance**：解耦与冻结面字节锁、"token 不入仓不打印"同向；属架构/供应链纪律，不新增探针 |
| H7 | 成文法 UT 唯一裁决 + 增量 CI 仅测变更 | `tools/status.py --quick`（秒级核心守卫）/ `--deep`（全量 18 分钟）+ 全量 pytest + gate 族 | **fully_covered_existing**：本仓 quick/deep 分层 + 全量回归已同构；不重造 |

真增量仅 **H4**，且可机制代码化 → 落只读候选探针 BEI。

## 3. 落代码：BEI 构建证据完整性只读探针

`svagent/build_evidence_integrity_gate.py`（前缀 BEI），三判据：

| 函数 | 判据 | 反例码 |
|---|---|---|
| `check_final_build_rerun` | 分支全闭环后须在**同一最终构建**上重跑完整精度+性能、全过才下结论 | `BRANCH_NOT_CLOSED` / `NO_FINAL_RERUN` / `NOT_ALL_PASS` |
| `check_no_cross_build_stitch` | 禁把不同构建的分支记录片段拼成一条最终结论 | `CROSS_BUILD_STITCH` |
| `check_reverify_scope` | 局部修改只重开受影响分支；共享修改按依赖扩大复验（mode=local/shared） | `SCOPE_TOO_NARROW` / `SCOPE_TOO_WIDE` |

纪律：受控枚举 + 真 bool（字面串/整数伪装一律 `BEI.INVALID_INPUT`）、短路返回不事后加权、中文锚点集中 `_A`、六字段边界固定、flag `BEI_PROBE_SCORED` 不自封 GREEN、无 `live_regression`（用 `live_shots`）、不注册 `_LAZY`、盲区计数不变、不联网不 spawn。守卫 `tests/test_build_evidence_integrity_gate_20261214.py` **40 项**，selfcheck **20/20**、live **5/5**。

## 4. 本仓自体检（结构性，非进步声明）

- BEI 与本仓"一手/二手分级 + 自洽≠有效"同向：分支记录自洽不等于算子级结论有效，结论必须有**单一构建的正式证据**（对应 `docs/validation.md` 的角色）。
- `check_reverify_scope` 与 §9c"候选探针代码化≠采用"及全量回归纪律同向：变更影响面决定复验范围——局部不扩大、共享不遗漏，既防过度也防遗漏。
- `check_no_cross_build_stitch` 与本仓"跨来源增益不得重复归因"（`gain_attribution`）同向，但正交：后者管增益归因，前者管证据的构建归属。
- **诚实边界**：以上为结构观察，self-reported，按 KB-RSI07 折价；不进判定、不改权威态、不自封；本仓无真实 NPU/通信算子构建，探针只是证据纪律的只读占位；三套尺子（审计 L0-L4 / RSI L1-L5 / maturity L0-L3）与本文无关，不混尺。

## 5. 不落代码的部分（沉淀为知识）

- **成文法 UT 唯一裁决 / 判例冲突优先级 / 责任田裁量 / 事实溯源 vs 设计论证**：治理哲学层，本仓已有同向纪律（终裁在用户、一手分级、红线+放开），融优不重造、不膨胀账本。
- **AI 行级归因（git-ai）**：属 git 工程实践，本仓无对应运行时；记录"未标注显式为 unknown"这一诚实口径。
- **HCCL/HCOMM 的算子、CostModel、控制面/数据面、URMA/CCU**：属 NPU 通信库实现，本仓无硬件运行时，不假装实现（存在≠有效性 KB-META01）。
- **所有 star 数/PR 号/版本日期**：运营数字，不作能力证据。

## 6. 出处（一手，10 份）

- CANNBot: https://gitcode.com/cann/cannbot
- CANNBot Skills: https://gitcode.com/cann/cannbot-skills（README + GOVERNANCE.md + STANDARDS.md + architecture-design.md + tests/README.md + CONTRIBUTING.md）
- HCCL: https://gitcode.com/cann/hccl
- HCOMM: https://gitcode.com/cann/hcomm
- 证据目录：`research_cann_gc_20261214/`（10 份正文 txt + SHA、anchors、sources、prereg + SHA）
