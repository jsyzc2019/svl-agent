# 精研消融：arXiv 2612.11844 Coding2Anything + OpenDCAI/Coding2Anything（2026-12-31）

> prereg 分析前锁 sha8 `daa46a15`；锚点 26/26 全过（Tier-1：精确子串且 count==1）。
> 一手源：`raw/fulltext.html` SHA8 `c5c2c7a3`（arxiv HTML v3）、`raw/gh_README.md` SHA8 `f796dcc3`、`raw/gh_evidence-policy.md` SHA8 `181d9d2b`（GitHub main 原始字节）。

## 1. 对象画像

- **survey**：92 条入选（39 系统+53 基准）跨七域（SE/Web/文档音视频/CAD/游戏具身/科研软件），外加 129 条基准登记册。
- **核心主张**：代码是生成与控制的**接口**——程序把任务需求表达为域工具可执行的操作序列；执行证据（证明检查器/几何内核/仿真器）驱动修订。
- **评测骨架（§4.2，五级验收目标）**：Code（可构建）→ Artifact（对用途正确）→ State（交互后终态）→ Edit（留存义务）→ Run（依赖链成集），**每级检查都会留下上一级未解的失败**（flange 五案例表）。
- **治理配套（GitHub）**：`evidence-policy.md` 定义三级证据深度，显式禁止晋升推断与不可比排名。

## 2. verdict：STRONG_CONVERGENT（附 4 项可落地增量）

### 2.1 强收敛（逐条对到本仓）

| 论文/政策机制（锚点） | 本仓对应 |
|---|---|
| 「execution confirms that the program ran. Delivery, task satisfaction, preservation through edits, and gains from reuse each require their own checks」（A25） | 自洽≠有效：运行通过≠任务完成，各验收层须独立检查；与判定三值"单值不建立主张"同构（第六次外部互证） |
| 「A repository patch can build while still failing the issue-reproducing tests」+「A successful run clears the environment and execution gate」（A03/A02） | 红线 8"判据自咬"：编译绿≠行为对；测试须覆盖求解器未用于修订的输入 |
| 「The agent used its own fill plan as the expected state and restricted its preservation check to cells outside that plan」（A06）——**循环自检失效一手案例**：Sonnet 5.5 通过全部 64 修改检查却挂 24/200 回归检查，自填计划当期望状态 | 自洽≠有效 + shift-left：检查的期望值不得来自被检对象自身的计划；须「independently specified set of permitted changes」（A07）= 本仓独立判定器/外部差分 |
| 「Requiring preservation changes those counts to 15 and 16 and reverses their ordering」（A10）：Code4Scene 加留存要求后排名反转（64/187 满目标者乱改无关内容） | 红→绿见证哲学：加一条检查即可反转结论——检查维度选择是实质判据而非形式 |
| evidence-policy：「Do not promote an entry because its identifier resolves…」（A22）、「Inclusion does not establish completeness, independent reproduction, or endorsement」（A21）、「Missing code or results should remain absent, not be inferred」（A25'） | 负面断言覆盖律（红线 6）+ 一手/二手分级：metadata/abstract/full_text_checked 三级不混用，"未报道≠不适用≠未检查"三态分离 |
| 「Do not rank results obtained under incompatible conditions.」（A23） | RSI-Index §5.2 同款（30-50 分分差被复合分掩蔽）+ 本仓"判据不可真实驱动时 held_needs_evidence" |
| 「Record any reproduction separately, with configuration and results.」（A24） | 复现单独落账不并入主张；本仓 prereg+result+账本链 |
| 「unverified labels from its Agent-as-a-Verifier baseline counted as disagreements」（A11，VeriGame 度量评估器本身） | KB-AE-01"评估器才是瓶颈"互证：未验证的评审标签计入分歧而非默认正确 |

### 2.2 独立增量（INDEPENDENT_INCREMENT，落地候选）

1. **五级验收阶梯**（A18/A19 附近 Table 11/12）：Code→Artifact→State→Edit→Run 每级各有专属检查与专属失败形态（"Correct feature code permits geometry inspection, and static geometry inspection leaves the assembly path to be tested"）。→ 本仓大任务看板 12 项的 PASS/GAP 可按"该检查到达哪一级交付义务"分层，防"上一层绿掩盖下一层红"。
2. **留存义务单独计分**（Eq. 6 retention score M_k）：修订时把"已满足且仍适用"的旧义务加权独立评分，且**把实际提交状态传给下一请求**让回归影响下游（EvoWeb carry state）。→ 本仓多轮迭代任务应区分"新需求满足分"与"旧义务留存分"，并让真实交付物（而非干净副本）进入下一轮。
3. **区分性检查优先**（A05）："Choose the test that would expose the strongest alternative explanation for the reported success."→ 本仓红→绿见证与 prereg 判据设计的显式原则：每个检查都要回答"它能暴露哪个最强替代解释"；暴露不了的检查是装饰。
4. **双汇总强制**（PaperBenchX：59.08% 均值 vs 仅 13/93 超过 90%）：均值与高完成率分布须同时报告，均值可掩蔽"少而近完整"。→ 本仓增益/采纳报告同时给均值与分布尾部，防均值幻觉。

### 2.3 不适用部分（如实记录）

- survey 面向 GUI/CAD/游戏/具身等域工具生态，本仓无对应执行器；其 92/129 条目登记方法（catalog+evidence levels JSON）是治理层借鉴对象而非执行层。
- 五级阶梯中 State/Edit/Run 级需有状态化域运行时，本仓沙箱内仅有 Code/Artifact 级可直接落点。

## 3. KB 写回（§10 自裁）

| 候选 | 内容 | addressable |
|---|---|---|
| KB-C2A-01 | 执行成功≠任务完成：五级验收目标各需独立检查，每级检查留下上一级未解失败 | true |
| KB-C2A-02 | 循环自检失效：被检对象自己的计划不得充当期望状态；留存义务须独立指定集合回归计分（M_k），实际状态传入下一轮 | true |
| KB-C2A-03 | 区分性检查优先：选能暴露最强替代解释的测试；加留存要求可反转排名 | true |
| KB-C2A-04 | 证据三级分级政策：metadata/abstract/full_text_checked 不混用不晋升；未报道≠不适用≠未检查；复现单独记录；不可比条件不排名 | true |

## 4. 边界与验证

- 锚点 26/26 锁后全过；probe 四文件 SHA 与锁时一致（fulltext.txt `3f99ed1e`）。
- README 基于 v2、论文已到 v3——按 evidence-policy 自身规则，v2 相对 v3 的差异**未检查**，如实标注不推断。
- 未触碰冻结面/判定三值/六字段；不进判定链。
