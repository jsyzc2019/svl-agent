# SAFARI 深读：3D Coding 综述 + Awesome-3D-Coding（2026-12-15）

> 一手：arXiv:2612.17181《3D Coding: A Survey》（v1 完整 HTML 2140787B / 24736 行 / 452KB）+ Halley-Lab/Awesome-3D-Coding raw README（85525B）+ GitHub API meta。
> prereg SHA `1e35d785` 锁于任何探针代码前；34/34 逐字锚点连续命中；取证目录 `research_3d_coding_20261215/`。
> 边界：所有 benchmark 数字 self-reported，按 KB-RSI07 折价，只作结构锚点，无 live-model 复现。

## 1. 这篇论文讲什么

3D 生成模型（mesh / radiance field / Gaussian splatting）产出逼真的静态几何，但缺少**可编辑、可仿真、可制造**的显式结构。"3D Coding"把这些空间与动态内容表示成**宿主软件执行成几何、外观、行为的程序**（sketch / 参数化 CAD / 程序化几何 / shader / 关节物理 / 交互场景 / 动画脚本 / world-state 迁移）。

论文三大贡献：
1. 统一公式化与分类法（taxonomy）；
2. 编目 **50 个数据集 + 71 个 benchmark**，并揭示**四个让分数不可比的因素**；
3. 提出**反事实可编辑性协议（Counterfactual Editability Protocol）**——检验生成的程序在编辑后是否仍保持设计意图。

 Awesome 仓库是配套索引（benchmarks / datasets / methods / applications 四大类），README 内容与论文 71/50 数字交叉一致。

## 2. 四个评测混淆因子（§7.2）——可直接迁移的诚实纪律

| 混淆因子 | 论文机制 | 本仓 BIA 判定 |
|---|---|---|
| **执行存活率**（execution survivorship） | 只在成功子集平均质量 → 执行率 r 不同者被在不同任务集上打分。给失败固定分 q₀ 后 `q̄_all = r·q̄_valid + (1-r)·q₀`。须同报 r、q₀、共同成功子集 S_A∩S_B 配对分、gain/lost 任务数。3DCodeBench 上 harness 把 r 抬到 98.6–100%，但共享成功任务上 8 个 backbone 质量几乎不变——r 与质量必须分开报。 | 部分真空白：FFE/MII/MEI 判失败对照/净效应/翻转任务，均不判「r + 共同成功子集配对口径」。折入 CEI C4。 |
| **目标线索访问**（access to target information） | 系统拿到的 target 信息可能超出输入 x（GT 相机位姿、部件尺寸）。仅加 target 包围盒/部件测量就把 Chamfer 0.0150→0.0084、Betti 误差 0.905→0.419。须披露用了哪种反馈、查了几次 target，并按单次解码/自查 agent/查目标系统分组榜单。 | 与 DVE 可见/黑盒双轨部分重叠但非同构（DVE 判评估集可见性分层，此处判同一系统的 target 查询量披露）。折入 CEI C4。 |
| **相关测试项**（correlated test items） | 共享 source 程序/template/procedural generator 的测试项相关，当独立处理会低估标准误、随机 split 致同生成器跨 train-test。须按 lineage unit 分组 CI 与 split。 | 全覆盖：lineage_guard / assumption_lineage_gate / 分组 split 纪律已覆盖，不新增。 |
| **几何归一化与对齐**（geometric normalization） | 独立缩放候选与参考到单位球会抹掉尺寸误差；24 旋转 vs 4 yaw 搜索使 Chamfer 不可比。须声明是否保留物理 scale、搜索哪些变换。 | 强 3D 领域特定，not_applicable，不新增。 |

## 3. 反事实可编辑性协议（§7.3）——本轮新牙来源

**核心洞见**：resting metric（比较 E(P̂) 与参考观测）**无法区分**「程序编码了预期设计」与「只复现了观察到的坐标」。论文经典例：法兰的螺栓孔放在 ±L/4 与固定在 ±10mm，在 L=40mm 时造出同一个零件（IoU=1.000）；一旦缩放到 64mm，固定孔就切进内肋 6mm。动力学同理——脚本轨迹能让两球看似碰撞，即使仿真器里 contact 被关掉。检测这类情况**必须改动推断出的程序并重新执行**。

四阶段：
1. **Log budget and target access**：记录无条件执行率 r、时间、token/成本、超出 x 拿到的 target 信息与查询次数、自反馈类型；
2. **Score resting output**：几何（声明 scale/alignment）+ 拓扑（Betti/watertight）+ 多视角外观，在 q̄_all 与 S_A∩S_B 上评分；
3. **Declare the intent**：输入 x 配一份 design-intent contract I（如"安装孔在 ±L/4"、"金镶与石头用同一纹理生成器"、"门在柜框内旋转"），并指定改动接口（命名参数/材质光照手柄/关节坐标系/场景事件），**hold out 一个生成时不披露的干预 ΔI**；
4. **Intervene and check**：经声明接口施加 ΔI 重执行成品，检查**请求的改变生效 AND 应固定项不漂移**；程序文本不必匹配参考；缺接口或 ΔI 下破坏即失败。

三条防混淆规则：同一 contract 格式跨几何/外观/运动学/动力学可比；**分离 program editability（无模型、经接口施加）与 agent edit skill（模型改写）**；Stages 1–2 并列使反事实增益不能藏 target 访问或执行率差。practical rule：contract oracle 须过 known-answer 测试（故意破坏的参考程序必须被判失败）；干预数由 pilot variance 定。

## 4. BIA 逐维判类（严格去重）

| 维度 | 判定 | 依据 |
|---|---|---|
| H1 执行存活率 | genuine_gap（部分） | FFE/MII/MEI 均不判 r+共同成功子集配对口径 → 折入 CEI C4 |
| H2 目标线索访问 | partially_covered_non_isomorphic | DVE/judge_information_set 非同构 → target 查询披露折入 CEI C4 |
| H3 相关测试项 | fully_covered_existing | lineage_guard / 分组 split 纪律 → 不新增 |
| H4 几何归一化 | not_applicable | 3D 领域特定 → 不新增 |
| **H5 反事实可编辑性** | **genuine_gap** | CUC 判反事实效用方向一致性、BEI 判最终构建重跑、IAP 判多表示权威、TTR 判时间旅行——均不判「声明接口+held-out 干预+双向检查」→ 落 CEI C1/C2/C3 |
| H6 oracle 自检/方差 | partially_covered | KB-R07 / equal_budget_band 部分覆盖 → oracle known-answer 折入 CEI C5 |

负面断言覆盖律声明：本轮用 `grep -rni` 扫描 `svagent/*.py` 全目录中 `design intent / declared interface / held-out intervention / execution survivorship / common success / 配对成功` 等短语，全部零命中——确认上述真空白判定基于对该目录的完整覆盖，而非"没查到"。

## 5. 交付物

- 候选探针 `svagent/counterfactual_editability_gate.py`（CEI，SHA8 `238ae54c`，5 判据：声明接口 / held-out 干预 / 双向检查 / 混淆因子披露 / oracle known-answer；受控枚举 + 真 bool + 六字段固定 + 无 live_regression + 不注册 _LAZY）。selfcheck 29/29、live 5/5。
- 守卫测试 `tests/test_counterfactual_editability_gate_20261215.py`（45 项：取证 SHA / 锚点 / prereg 先锁 / BIA 逐维 / 五判据反例 / 类型守卫 / audit 首红 / 六字段 / 冻结面）。
- `result.json`（verdict `CODE_INTEGRATED_CANDIDATE`）、本目录 `research_3d_coding_20261215/`（sources/anchors/prereg+downloads）。

## 6. 边界

候选探针代码化≠落盘采用（§9c）。本轮不进 verdict/门禁、不翻三值六字段、不自封 GREEN、不实现 3D 生成/编辑引擎、不联网不 spawn、不涉凭据。执行率/Chamfer/Betti 等数字均为论文 self-reported，折价只作结构锚点。终裁权在用户。
