# 第二轮深挖：arXiv 2612.11844 Coding2Anything（2026-12-31）

> prereg r2 分析前锁 sha8 `d769d4d7`；锚点 22/22 全过；探针结果 `r2/probe_result.json` sha8 `63317698`（确定性脚本，71 条逐条枚举校验）。
> 一手源增补：`raw/gh_papers.json`、`raw/gh_catalog-evidence.md`、`raw/gh_scope.md`、`raw/gh_LITERATURE_UPDATES.md`（GitHub main 原始字节）。

## A. 深挖新发现（第一轮未覆盖章节）

### A1. 内核接受 ≠ 形式化正确——判定器自身的输入可错（§5.7.5，最高价值）

- PutnamBench 评 DeepSeek-Prover-V2：**初数 49 个解，剔除 2 个误形式化题面后留 47**。周期-词问题：编码把「k<N 的自然数周期」写成了排除 0 的形态，而 W(i+0)=W(i) 恒成立——**前提自相矛盾时可以不用任何组合论证即"证明"结论**（空洞为真）。
- AlphaProof Nexus 问题 125：专家复核把形式化目标从 natural density 改为 lower density——agent 证明的是改后目标的零，**原问题的 natural-density 极限是否存在仍未决**。
- **对本仓的映射**：判定三值的**输入（命题形式化）本身需要审计**；判定器通过可能只是命题被掏空。本仓任何"检查通过"都隐含一个"命题被正确形式化"的前提，这一层目前依赖 prereg 契约的字面性，可增设 statement-level 复核位。

### A2. 自洽互检的数学边界——共同错误盲区（§5.7.2，Eq.8）

FrontierSWE v2 用中心差分检验提交求解器的力与自身能量是否一致（F ≈ −ΔE/2h）。论文明示：**「A common error in both routes may still preserve the relation」**——力与能量同源实现错时互检双双通过，故参照计算必须并列。这是「自洽≠有效」的**精确数学陈述及其适用边界**：自洽检查只能捕获两路独立的错，不能捕获共同模式的错。本仓 self-check 类守卫（如 manifest verify 对 digest 的复算）同样存在"同源错误"盲区，需异源参照。

### A3. 重放绿 ≠ 结果对（§5.7.3）

- Muttakin 等：**100 个已发表论文包能执行 40 个，能复现报告结果仅 14 个**；Zhang & Zhu 插入的缺陷保持包可执行、甚至**保留报告估计值**——「A successful replay can therefore be followed by an inspection of how the result was obtained.」
- ChatCFD：315 例 **82.1% 跑通 vs 68.12% 达物理保真**——执行门与保真门之间 14 个百分点是空洞为真带。

### A4. 贡献归因纪律（§5.7.5）

Anthropic 1000-agent 团队重建 Lean FLT：「Some supplied milestones lay on alternative routes and were unnecessary」——**「The starting materials consequently matter as much as the final check when assessing which parts of the argument the team supplied.」** 最终检查通过≠agent 自主贡献；供给材料（59 中间目标+47 引理）占多少须单独核算。对本仓 §7.5（外部 LLM 作提议器）是直接判据：采纳外部产出时须区分供给材料与自主增量。

### A5. 程序何时值得（§5.8 三决策规则 + 归因定位）

「A program earns its role when it makes a task easier to control, check or repeat」；失败归因靠**区分性观察**：指令位置对而终态错→指向执行；目标本身错→指向解释。「A single success score records the outcome and leaves these causes unresolved.」迁移检验：**同一目标运行时与验收检查下，带/不带该过程对照**（A/B 差分，§6.2）。

## B. catalog 数据 vs evidence-policy：确定性合规探针（Q1–Q7）

| # | 检查 | 结果 |
|---|---|---|
| Q1 | 每条恰一个合法 evidence_level | ✅ PASS（0 非法） |
| Q2 | 三级深度分布 | **abstract_checked 71，full_text_checked 0，metadata_checked 0** |
| Q3 | 十字段结构完整性 | ✅ PASS（全 71 条零空缺，含 note/source_urls/checked_on） |
| Q4 | catalog-evidence.md 与 papers.json 交叉 | ✅ PASS（71/0/0 完全一致） |
| Q5 | 三处计数语义 | ✅ 论文 92（时间线）与 129（基准登记册）各自唯一，catalog 71 与 README 一致，互不混用 |
| Q6 | note 中三态措辞（not reported/not applicable/not yet checked） | **0/71** |
| Q7 | 版本漂移 | checked_on 窗 2026-11-21~25（早于论文 v3 12-22）；README 停 v2；LITERATURE_UPDATES 12-11 且明示「based on the authors' abstracts」 |

**判读**：
1. 政策**枚举与结构层被执行**（Q1/Q3/Q4/Q5 全过）——不是空转制度。
2. 但**最深证据级零使用**（full_text_checked=0）且**三态词汇未进入实践**（Q6=0/71）。对照政策自身声明「This policy guides further checks; it does not claim that those checks have already been completed」——作者**没有宣称已做完**，属"判据已定义、深化未开始"的诚实中间态，与 catalog 全部为摘要级证据的事实自洽。
3. kind 分布：47 method / 21 benchmark / 2 tool / 1 dataset；core 69 / context 2；七域和=71（每作恰计一次，scope 纪律落实）。
4. **对本仓的镜像教训**：本仓 §9 流程型 skill 也是 advisor-only——「判据已定义」与「判据被执行」是两个状态位，须像 Q2 这样**定期用确定性探针数一数实践侧的分布**，而非只检查定义存在。FORBIDDEN_LIST 守卫（checks=5/5）正是实践侧探针，本探针是同构方法的外部印证。

## C. verdict 增量

第一轮 STRONG_CONVERGENT 维持；本轮新增 **3 条深挖增量**（A1/A2/A4 各为独立机制）+ 1 条治理镜像（B.4）。

## D. KB 写回（§10 自裁）

| 候选 | 内容 | addressable |
|---|---|---|
| KB-C2A-05 | 内核接受≠形式化正确：误形式化前提可空洞为真（PutnamBench 49→47）；判定链输入（命题形式化）本身须 statement-level 复核位 | true |
| KB-C2A-06 | 自洽互检存在共同错误盲区（Eq.8 力-能量互检）：同源实现错时互检双双通过，自洽检查必须配异源参照；重放绿≠结果对（40/100 执行、14 复现） | true |
| KB-C2A-07 | 贡献归因纪律：最终检查通过≠自主贡献，供给材料与 agent 增量分开核算（1000-agent FLT 案例含不必要里程碑） | true |
| KB-C2A-08 | 判据定义≠判据执行：catalog 探针显示政策枚举层被执行（Q1/Q3/Q4/Q5 过）但最深证据级 0 使用、三态词汇 0/71——须定期对实践侧跑确定性分布探针（FORBIDDEN 守卫同构） | false（方向佐证，本仓已有守卫实践） |

## E. 边界与验证

- 锚点 22/22 锁后全过；probe 五文件 SHA 与锁时一致。
- Q6/Q7 的判读不构成对原作者的指控：政策文本已自我限定，漂移如实记录不推断。
- 未触碰冻结面/判定三值/六字段；不进判定链。
