# 第三轮深挖：arXiv 2612.11844 Coding2Anything（2026-12-31）

> prereg r3 分析前锁 sha8 `f580cfd9`；锚点 19/19 全过；资产清点探针 `r3/asset_inventory.json` sha8 `3614bd15`（双工具负面断言）。
> 一手源：fulltext.txt（字节未变）+ `raw/gh_companion.zip` SHA8 `ca818fb2`（3,076,600 字节，19 文件全清点）。

## A. §2 能力基础与接口选择——新判据

### A1. 验证器必须关联需求集 R(x)（§2.4，验收设计公理）
「A useful verifier relates each check to a requirement in R(x)」——每个检查须能追溯到它验收的具体需求；不能关联的检查是装饰。配套反馈判据：「The practical value of feedback is that it can narrow the next intervention」——不同信号支持不同决策（traceback 恢复执行 vs 第二工作簿暴露硬编码=验规则），检查的价值在于**缩小下一次干预的范围**。
**不可观测处置**：「If either is occluded, record that requirement as unresolved.」——遮挡/不可观测时**记录未决，不猜**。= 本仓 `held_needs_evidence` 的外部同构（第三次互证：openINTJ 三态、evidence-policy 三态、本例执行层）。

### A2. 搜索期反馈 ≠ 独立终评（Figure 5 图注，本轮最高价值）
「Execution alone does not establish task success, and **feedback used during search does not replace independent final evaluation**.」——搜索期反馈可用于候选选择与修复，但**不得替代独立终局评估**。与本仓判定链（外部 LLM 提议不进判定链、seek 非自摄食、RSI-Exam sealed split、AlphaEvolve 评估器瓶颈）同一哲学第五方互证；且给出了精确机制表述：搜索反馈是"候选选择器"，终评是"验收器"，两者数据通路必须分离。

### A3. 模型贡献 vs harness 贡献的对照设计（§2.5.4，Table 4）
归因分离的可操作配方：**测模型贡献=固定 harness/域工具/验收测试比较 checkpoints；测接口贡献=固定 checkpoint、经不同路由暴露同一域操作**。「Keeping them distinct matters when an apparent coding improvement comes from a tool already trained for the domain.」——表观编码提升可能来自域工具先验。训练侧同理：Trice-4B 未调优时 0.07 次/rollout 工具调用（「The untuned model seldom delegated any computation, even when the tool was available.」）→ **能力必须被训练才会被使用**；本仓：机制存在≠机制被用（KB-C2A-08 判据-实践分离的机制层根源）。

### A4. S/d 复用回本判据（§2.6，可量化决策规则）
「the procedure pays off after more than S/d reuses. This assumes stable inputs and runtime. **Setup, review, and maintenance count toward the cost.**」——流程/脚本/自动化的建造成本 S（含审查与维护！）除以每次节省 d，超过 S/d 次复用才回本。本仓适用：shift-left 检查、探针脚本、调度角色的建设都应过此回本判据，且成本端必须计入人工审查与长期维护（当前仓内成本核算常漏这两项）。

### A5. 接口选择的诚实对照（§2.6）
CLI 48.2% vs GUI 59.1% 但「These are two end-to-end configurations with different model versions.」——跨配置比较须声明混杂；skills 加验证器引导 48.2→69.3%（「That diagnostic used the benchmark verifier to guide skill construction.」）——**用验收器引导技能构造**是能力层改进的合法路径（区别于用验收器信息作弊，呼应 RSI-Index reward hacking 边界：permitted feedback legitimate）。

## B. §3/§6 增量

- **依赖触发检查**（§3.1）：「Shared dependencies belong in the plan so that a change to one component triggers the checks its neighbors depend on.」= Blood（影响面分析跳测）的规划层同构：修改共享依赖自动触发邻居检查。
- **迁移检验须含 harmful transfer**（Figure 14）：「Use the same target cases and budgets to identify both **useful and harmful** transfer.」——A/B 不只测增益，须显式测损害（旧经验在新任务上可能有害）。本仓 KB/经验复用（experience_use）应设 harmful-transfer 检查位。
- **物理层闭环**（§6.3）：代码须规定「观察什么→观察如何指导下一步→何时修订计划」；§6.4 科学工作流：低仿筛选→高仿分辨→实验分辨，代码使「下一单位算力花在哪」显式可执行（分级级联 = AlphaEvolve 级联评估同构）。
- **验收随回访**（§6.4 游戏规则）：「whether the new rules coexist with existing mechanics and yield consistent effects **when the player returns to the world later**」——持久状态修改的验收在回访时点，不在修改时点。本仓：任何持久化变更（KB/账本/规则）的验收应设回访位。
- **结论研究问句**：「Which relationships must code capture …, and which observations would reveal that an assumption needs to change?」——"哪些观察会暴露假设需要修订"作为一等设计问题 = 本仓只读探针的选题判据。

## C. companion ZIP 资产清点探针（负面断言）

- 双工具：zipfile namelist（19 文件）+ GitHub API tree（18 路径）全清点。
- **129 条基准登记册未以机器可读文件发布于已考通道**（最近资产：papers.json 71 条、12-03 参考快照 177 条、reference-explorer.html）；不排除论文正文表格形态。按覆盖律声明工具与范围。
- evidence_ladder 图在 ZIP 内（三级证据阶梯有配套可视化）；revision 快照自述「preserves the 177 entries transcribed from the December 3 working bibliography」——177（快照）≠129（登记册）≠71（catalog）≠92（论文时间线），四套计数四套语义，各自唯一。

## D. 三轮汇总 → 规则充实（本目录之外的交付）

三轮全部重要发现已按用户 2026-12-31 11:04 裁定充实进仓库规则：**AGENTS.md §12「外部精研增量判据」**（10 条判据 + RULE AGENTS-EXT-001 四字段模板）+ **`tools/criteria_practice_probe.py`**（判据-实践分布确定性探针，KB-C2A-08 落地）。明细见 AGENTS.md §12 与账本 §4S876。

## E. KB 写回（§10 自裁）

| 候选 | 内容 | addressable |
|---|---|---|
| KB-C2A-09 | 搜索期反馈≠独立终评（Figure 5）：搜索反馈是候选选择器、终评是验收器，数据通路必须分离；验证器须关联 R(x)；遮挡记录未决 | true |
| KB-C2A-10 | 模型/harness 归因分离对照配方 + 能力须被训练才会被用（0.07 调用/rollout） | true |
| KB-C2A-11 | S/d 复用回本判据：S 含建造成本+审查+维护，超 S/d 次复用才回本 | false（方向判据，落地须成本核算位） |
| KB-C2A-12 | 依赖触发检查（规划层影响面）+ 迁移检验须显式测 harmful transfer + 持久修改回访验收位 | true |

## F. 边界

锚点 19/19 锁后全过；ZIP/树双工具覆盖已考发布通道；未触碰冻结面/判定三值/六字段。
