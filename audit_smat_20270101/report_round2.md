# SMAT 第二遍深挖报告（round2）

> prereg_round2 sha8 `85162b8d`。同一 PDF 一手（sha8 f7cf99cd），针对性补读第一遍未深读面。五个目标全部命中，结论如下。

## T1 完整结果面（第一遍只深读了 ProgramBench）

- **SWE-sweep**（948 隐藏 bug，松耦合）：SMAT 10.04% 全库最高，**五仓库全部超 Union@20**，最强基线（Mini-swarm+compact 8.79%）+21%；同成本点 9.60% 且成本 -13.4%、token -8.1%；单仓用时 ≤2h vs Serial×20 平均 12.1h。
- **Terminal-Bench 4.1**（56 任务，大串行）：团队须自己识别「人多无益」——串行任务加人反而有害，SMAT 用平均极小并发应对（附录 A.1 上限 4）。组织自适应不只扩，也包括**不扩**。
- **规模≠智能（关键定量）**：Agensh 16→32 仅 +3.49pp 且成本 +60.8%；SMAT 平均仅 16.5 成员即全面超越 32 人团队（+8.91pp、成本 -43.2%）。原文判语：**Managing the team matters more than enlarging it**。

## T2 组织行为机理（§5.1–5.3）

- §5.1 组织随工作展开：50/150 成员招募；board 定向策展数据第一遍已记（484→0）。
- §5.2 **重塑工作以适配团队**：FFmpeg 运行中 A3 发现 media.py 将成为团队增长瓶颈 → 主动构建共享插件接口约定 → 13 个后来者经共享上下文直接并行加 19 个音频插件。**组织者不仅重组团队，还重组工作结构本身**（work shapes team, team reshapes work）。
- §5.3 组织容量随规模扩展（SMT 案例，第一遍已记）。

## T3 操作语义与资源上限（附录 A.2/A.1）

- 操作表精确语义：Wait=定时暂停保留上下文可被唤醒；Retire=永久退出并**释放 open claims**（已完成工作与 board 笔记对他人保留）；Edit/Delete 任何成员可改任一笔记（含已退役作者）。
- **Harness 治理分层**：上限（ProgramBench 起始 4/累计 100、SWE-sweep 2/32、TB 1/4）由 harness 强制执行（含已退役成员），上限之内组织决策完全归模型——"the harness enforces those limits... leaving organizational decisions to the models themselves"。**与本仓 §7.2 完全同构**（护栏防失控 + 护栏内极限自主）——佐证不新造卡。

## T4 瑕疵审计与 SMT 复现（附录 B.2/D.1）

- **B.2 GROMACS**：526/631 失败（83.4%）源于隐藏测试要求支持 TPR 129/110 旧版本，任务描述未记载、参考程序只产 138 版本；团队后续实现 chi/dssp 两命令 **0 分**——输入在版本检查就失败。教训：**规范不可见 → 工作浪费且不可自我诊断**，失败不能归因组织。
- **D.1 SMT 复现**：成本 $4,595.80；103,768 输入零错误答案；独立 checker 验证 24,132 unsat cores + 18,627 models，**只有通过独立验证的证书才计分**（fail-closed 评分，印证 KB-EXT-FLE-02）；无法复现赛方硬件 → 双方同机同输入重评（对照组自建而非引用数字）。

## T5 消融增量（BIA 更新）

- **fully_covered（印证）**：harness 分层治理 ≈ 本仓 §7.2；fail-closed 证书制 ≈ KB-EXT-FLE-02；Union@k 口径第一遍已立卡。
- **partial（补强不改卡义）**：SMAT-01 补 §5.2「重塑工作」维度；SMAT-02 补 Terminal-Bench「不扩也是组织」维度——两卡机制面已涵盖，仅在 report 补记。
- **structural_gap（新卡 1 条 → KB-EXT-SMAT-03）**：**评测归因三检查 + 规范可见性缺陷**——Δ≤0 归因须先核任务规范可见性（B.2：83.4% 失败是隐藏规范非机制）、再核 serving 栈方差（KB-EXT-CCBP-01）、再判机制空转；同成本规模对照（+3.49pp@+60.8% vs +8.91pp@-43.2%）提示本仓提额路径应先问「组织/策展质量是否吃满」再加量。对本仓增益差分根因审计工单（§4S909 补记二触发的连续 3 点 Δ≤0）直接适用：审计顺序 = 任务面 → 环境面 → 机制面。

- 判定边界：三值/六字段/冻结面零接触；advisor-only；采纳须真实差分验证。
