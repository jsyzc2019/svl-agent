# 单篇精研消融：github.com/dockazor/agent-presets（Flow Presets 仓库）| 2027-01-02 18:23

- **取证**：GitHub API 元数据 + README 全文（WebFetch）+ SPEC.md 全文（4,628B，raw 一手）+ scripts/validate.mjs 全文（8,414B，raw 一手）+ 3 个代表性 flow 全文（build-a-feature/fix-a-bug/add-missing-tests）+ git trees 全树（82 文件）。CONTRIBUTING.md 与 tdd-red-green-refactor.md raw 抓取超时未取到（如实声明，不影响核心结论——SPEC 与校验器已覆盖其约束面）。
- **仓库画像（API 一手）**：dockazor/agent-presets——「Ready-to-run multi-agent flows for Dockazor」；**4 stars / 0 forks / 2026-12-31 创建（2 天龄）/ MIT / JavaScript**；82 文件=README 17.4KB + SPEC 4.6KB + validate.mjs 8.4KB + render-diagrams.mjs 21.7KB + 21 个 flow preset（13 official + 8 community，单文件 0.8-2.4KB）+ 21×2 张明暗 SVG 图 + issue/PR 模板 + validate CI workflow。
- **成熟度诚实标注**：极早期（2 天、4 stars）、单一厂商配套仓库（Dockazor 产品的营销与规范面）——**非社区验证的最佳实践**，价值在结构设计不在采用度；本文为厂商自述+一手代码，无第三方评测。

## 一、对象是什么

纯 Markdown 的**多 agent 流程 DSL 仓库**：每个 flow preset 是一个 `.md` 文件（dockazor-flow: 1 格式），定义一次可重复的多 agent 工作流——每步跑在独立 agent 会话 + 隔离 git worktree，支持并排多评审、命令步、人工检查点、**有界回退环（way back loops）**。运行时语义全部外置到 Dockazor 应用（`agent: any` = 运行时任选 Claude Code/Codex/OpenCode/Grok Build 等已装 CLI）；仓库本身零运行时代码，只有**规范（SPEC）+ 机械校验器（validate.mjs）+ 流程文本**。

## 二、消融结构识别（五处，全部一手原文）

### 1. 步骤类型消融：四类节点 × 各自不同的回退裁决权
- **agent 步**（`agent:`+`level: ask`+`brief:`）：way back 必须带 `when:`（自然语言条件，≤200 字符）——**语义裁决归 LLM**；
- **command 步**（`run:` 直接执行、不经 shell）：way back **禁止** `when:`——「exit code decides」，**裁决归退出码**；
- **human check**（`ask:` 单行问题）：way back 禁止 `when:`——「the human chooses Approve or Send Back」，**裁决归人**；
- **Side by Side 块**（≥2 个 `###` 成员）：成员**不能自定义 way back**，回退边由父块唯一持有——不变量所有权单点化。
即：**同一回退机制按节点类型分配三种不同裁决权（模型/退出码/人），且以规范+校验器双重钉死**——这正是本仓「确定性优先、判定边界三分离」的流程编排版（与 SAF23 C/P/H 三分离、SAF45 文档真值闸同域）。

### 2. 有界回退环消融：回退必须是「向后、有界、不交叉」的
SPEC 原文：way back 只能指向**更早**步骤（`to <id>, at most <1..99>`）；**crossing loops 被拒**（「a way back may only point to an earlier step, and loops may not cross」）。validate.mjs 用区间嵌套检测（O(n²) 对比对）机械拦截交叉环。即：agent 重试不是自由循环而是**带次数上限、带方向约束、带几何约束（不交叉）的结构化回退**——与 RSI 猎物（MinRSI 非单调、RSIBench held-out 反噬）的教训同构：**无界自改进循环是反噬源，有界回退才是工程解**。回退上限 `at most 2/3` 在实际 flow 里全部是小数字（无一例 >3）。

### 3. 校验器即真相源：8.4KB 机械闸覆盖规范全部可执行面
validate.mjs 七类机械检查：①头部/结构/规范格式（BOM/CR/尾换行/标题 ≤60 字符）；②**秘密形态 token**（私钥头/Bearer/sk-/ghp_/AKIA 等 4 正则）；③**隐藏 Unicode**（零宽/双向控制字符/BOM）；④**个人家目录路径**（/Users/、~/、C:\Users\——可移植性即安全）；⑤重复键/id 唯一/first step 必须 agent；⑥成员限制（group 成员必须 agent 步、禁 way back）；⑦回退环合法性（语法/上限 1-99/目标必须更早/agent 环必须有 when/command 环必须无 when/交叉环）。**README 原文「CI validates every file against SPEC.md」——规范散文与机械闸一一对应，与 SAF45（check-docs-truth 双向闸）同型但更简单：本仓库 SPEC 是手写的、闸是单机的，闸即规范的执行形态**。红→绿见证在仓库内自证：validate.mjs 独立可跑（`node validate.mjs`），任何违规 flow 文件使 CI 红。

### 4. 流程文本内嵌的纪律条款（shift-left 语义的完整外部同构）
- build-a-feature「Write failing tests」brief 原文：**「Run them to confirm each fails because the feature is unimplemented—not due to test bugs」**——红必须归因于「功能未实现」而非「测试自身 bug」= 本仓 §8 红绿见证定义（「断言失败，不是导入错误」）的逐字同构；
- 「**Do not weaken assertions**; if a test expectation is genuinely wrong, fix it and document why」——禁放水+放水须留痕；
- 「confirm **no approved test was weakened**」（评审步明确检查）；
- add-missing-tests「Challenge tests」步：**「Mutation-check each case by introducing its target defect in a temp copy outside the worktree to confirm the test fails. Flag over-mocked assertions and run tests repeatedly and in alternate orders」**——突变测试自动化红绿见证 + 过 mock 检出 + flake/顺序依赖检出；「If a test exposes a real bug, **do not commit a failing test**—log the repro in bugs.md」——测试与修复分离；
- fix-a-bug：复现不可达时「**skip writing a test and state why**」/「If no failing test exists, **leave code unchanged and explain why**」——**不可达即显式 Inconclusive 且冻结写侧**（fail-closed），不猜不伪造；
- 复现步原文「Record any assumptions made from the report; if unreproducible, log what was tried and what evidence is missing」——假设显式声明=本仓 skill_workflow assumptions 子命令同构。

### 5. 导入即降权消融：权限只降不升
SPEC/README 原文：共享 flow 里 `level:` **MUST** be `ask`（「Permissions never elevate on import」）、`account:` **NEVER** permitted；导出时「strips accounts, blocks credentials and hidden characters, sets safe permissions automatically」。即：**流程工件的可移植性以权限单调不升为不变量**——拿到别人流程的人默认得到最小权限版本。与 sandswap「no unfiltered mode exists」（SAF24 同域）同构：规范里不存在提权取值。

## 三、工程细节补遗

- **并行写冲突预防**：交接约定「give each member its own note filename so parallel agents never overwrite each other」——并排 agent 各自命名空间写笔记，冲突在格式层消除而非运行时加锁；
- **上下文隔离出 git diff**：`.dockazor/context/` 运行时目录不进 diff——过程工件与产物分离；
- **评审分工矩阵**：review-changes 流三评审各管 correctness/security/goal-alignment；build-a-feature 评审组管 behavior（端到端成功+错误路径）×integration（调用方追踪+持久化兼容+「no approved test was weakened」）——**评审焦点显式分工**而非一个泛化 reviewer；
- **社区流 CI 门槛**：PR 模板+flow-request/flow-improve issue 模板+validate workflow——贡献面即校验面。

## 四、对本仓对齐（advisor-only）

1. **范式同构度极高**：本仓 §9 流程型 skill（svagent/skill_workflows.py 确定性纯函数 + route/check/assumptions）与该仓库是同一设计空间的两个实现——**流程纪律=可校验声明式工件**；差异：本仓 skill 是 advisor-only 不进判定链，Dockazor flow 是带运行时强制执行的产品；两者共同点=机械校验器承载规范、散文与闸一一对应。
2. **「红必须归因于功能未实现」逐字同构 §8**：该仓库用流程 brief 表达、本仓用 shift_left witness 表达——跨域独立收敛，佐证红绿见证语义的行业标准地位；突变测试步（temp copy 中注入目标缺陷确认测试失败）是本仓 witness 工具（tools/shift_left.py witness）的 agent 编排版——可借鉴点：**witness 规程可写进工单/skill 文本成为标准步骤**（无需改工具）。
3. **有界回退环是本仓缺的表达原语**：本仓多步流程（如 writeback_tx 事务）失败即整体作废（无回退环概念）；Dockazor 证明「回退到第 N 步前、至多 K 次、条件显式」可以成为可校验的一等结构——本仓未来编排多 agent/多步流程时可引入 way back 语义（ advisor-only 层），关键三条约束：只向后/有界/不交叉。
4. **裁决权按节点类型分配**：agent 环须 when（语义）、command 环禁 when（退出码）、human 环禁 when（人）——本仓若引入回退，同款三分离直接可用（与判定边界「裁定权归用户」同构：human 环=用户裁定点）。
5. **导入即降权**：本仓未来若做 skill/工单分享机制，`level` 单调不升+秘密形态正则+隐藏字符扫描是现成清单（validate.mjs 4 个 secret 正则可直读）。
6. **成熟度警示**：2 天龄 4 stars 单厂商仓库——结构可借鉴，数字/采用度不可引用；其价值在「把 §8/§9 的纪律做成了产品级 DSL」，不在实践验证。

## 五、纪律声明

- 全程只读（HTTP GET 一手抓取，无 clone 无执行）；CONTRIBUTING/tdd-red-green 两个文件抓取超时如实声明（其余 80/82 文件路径与大小经全树核验）；未实测 Dockazor 运行时（闭源产品，覆盖范围=仓库内容）；validate.mjs 未在本沙箱执行（Node 在场但无必要——静态精读已足，避免运行未审代码）。
- advisor-only，不进判定链；候选卡 2 张草案（未写回待裁定）；终局裁定权归用户。
