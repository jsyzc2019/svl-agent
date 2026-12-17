# EvoReasoner 深读与借鉴笔记（2026-12-16）

> 文献：EvoReasoner: Geometry Guided Expert Specialization for Recursive Reasoning
> arXiv:2612.04990v1 [cs.LG]， submitted 2026-12-03
> 作者：Haowen Chen*、Han Li*（南京大学）、Junyu Zhong、Guozhang Chen†（北京大学）
> 一手源：arXiv HTML v1 全文（491426B，SHA `cc0ec5bf…`）+ PDF v1（21页，SHA `a1af6833…`），两源关键数字交叉核验一致。
> 纪律：只借判据诚实语义，不背书任何系统分数；所有数字按 KB-RSI07 折价；终裁权在用户。

## 一、这篇论文解决什么

递归推理模型（Universal Transformer / HRM / TRM）靠**共享参数反复迭代**扩展计算，但一个共享 transition function 必须同时服务"已解输入"和"未解困难实例"。EvoReasoner 的问题是：**能否让递归推理的内部状态同时协调"专家构造"与"专家调用"？**

答案是一个**共享几何接口**：recurrent CLS token（递归高位状态第 0 位）的表征，在中间 checkpoint 上做 PCA + binary K-means 分区，训练正确性标签标定哪个簇是 success-enriched / failure-enriched。同一几何被复用三次：

1. **选谁训练**：failure-enriched 训练子集 → 微调后继专家；
2. **怎么引导**：one-sided PC1 对齐把后继状态推向父级 success 方向；
3. **何时调用**：冻结的簇心做推理路由（本地完成 or 转发给专家）。

## 二、核心机制（逐条）

### 1. 几何诊断（§III-A / III-B）
- 诊断特征 `h_k(x) = z_{H,k}^{(s_k)}[0]`，`s_k = ⌊0.75 T_k⌋` —— 在预算 3/4 处路由，省下末端预算。
- PCA 取前两主方向 `V_k`，投影 `u_k(x) = V_kᵀ(h_k(x) − m_k)`，K-means 两簇。
- correctness labels 标定簇角色、并定向 PC1 指向 success 簇。
- 三个诊断统计量：`a_k = ARI(c,b)`（阈值 0.5）、`g_k = |EM_good − EM_bad|`（0.30）、`f_k = (μ_good−μ_bad)²/(σ_good²+σ_bad²)`（5.0）。**任一超阈即 informative split**。
- 冻结稳定性门控（Sudoku）：连续两次非空 success 簇 + 相对增长率 `0 ≤ g_j = (n_j−n_{j−1})/n_{j−1} < 0.05`。
- 为什么二簇：非终止专家就是二元决策（本地完成/转发）；K∈{2,…,12} 扫参，五任务 silhouette 都在 K=2 最高（Sudoku 0.949 等）。

### 2. 专家级联与单侧对齐（§III-C）
- 预算 16/32/64 逐级翻倍；child 继承 parent 权重、在 failure 子集微调。
- PC1 对齐损失（one-sided，λ=0.1）：
  `L_PC1 = λ Σ_t ReLU( μ_k^{*(t)} − ⟨z_{H,k+1}^{(t)}[0], v_k ⟩ )`
- 这是到半空间 `H = {z : vᵀz ≥ μ*}` 的距离，**只惩罚低于参照的投影，超过参照不罚**——"只规定方向、不锁上限"，给 child 编码细节留空间。
- 参照 step-indexed 且冻结，"keeps its meaning stable throughout the child's optimization"，防漂移自证循环。

### 3. 路由等价仿射式（§III-F）
- 最近簇心路由等价于 `wᵀh + β > 0`，其中 `w=2Vδ`、`β=‖ν_g‖²−‖ν_b‖²−wᵀm`、`δ=ν_b−ν_g`。
- PCA 分量符号翻转/平面内正交变换下路由不变（依赖相对几何）。
- `w_kᵀv_k = 2δ_{k,1} ≤ 0`（PC1 指向 success），故单侧对齐更新把表征推向父边界 success 侧——对齐方向与路由边界**一致**。

### 4. 净贡献分解（§III-F，本文最有借鉴价值）
级联相对"始终返回父答案"的净贡献：
`ΔA = Pr(r=1, C_p=0, C_s=1) − Pr(r=1, C_p=1, C_s=0) = α[qρ − (1−q)γ]`
- `q`=failure enrichment、`ρ`=专家救援率、`γ`=回归率（把原本正确改错）、`α`=转发比例。
- **第一项救回父错误，第二项改坏原本正确；净贡献=救援−回归。**
- 非转发区保留父预测 → preservation 显式成为架构一部分（Eq15 限定作用子集）。

### 5. 计算盈亏平衡（§III-F）
- 路径长度 16/44/100 steps；`E[S] = 16 + 28a + 56b`。
- 对 flat 64，仅当 `28a + 56b < 48` 才省步数——**可证伪的盈亏平衡不等式**。

## 三、关键数字（折价引用）

| 项 | 数值 |
|---|---|
| Sudoku Extreme 三专家 EM | 95.78% @ 28.76 mean steps |
| 对 TRM-64 | +9.45pp，去除 69.13% 错误，步数少 55.06% |
| 其余四任务增益 | +0.90 ~ +4.70pp |
| 组件消融（Sudoku） | inherited 89.22 / random routing 85.41 / standalone specialist 86.23 / full cascade 95.78 |
| 条件 PC1 对齐救援率 | 2.68%~4.98%（用 invoked subset 分母，区别于 full-test EM） |
| 推理加速 | 1.90× / 1.41× / 1.59×（Sudoku / N-Queens / Nonogram） |
| 诚实披露 | Graph Coloring 上 PCA 路由 87.9% < linear probe 90.4% < oracle 97.0%；Table V best-of-21 thresholds |

> 注：论文自己区分了条件救援率分母与 full-test EM，并公开 oracle/best-of-21 上界口径——这种"口径分离 + 上界不冒充实测"正是可借鉴的诚实性。

## 四、BIA 去重与编译决策（见 research_evoreasoner_20261216/bia.json）

按负面断言覆盖律：Grep 全仓 `svagent/*.py` + 只读 Explore 独立调查（约 60 探针）+ 5 个最贴近探针逐行一手核验。

| 维 | 结论 | 处理 |
|---|---|---|
| D1 净贡献分解 | genuine_gap（mechanism_increment_isolation 判 matched-control 净效应≈0、gain_attribution 判三分，均不做救援−回归） | **编译** |
| D2 父级保留 | genuine_gap（无 preservation 判据） | **编译** |
| D3 分母/oracle 纪律 | genuine_gap（distribution_estimand 判估计量混淆，非分母口径） | **编译** |
| D4 冻结参照稳定 | genuine_gap（scale_transition 判规模护栏、lica_landed 判治理冻结面，均不同构） | **编译** |
| D5 单侧半空间 | partial + **反向探针** bidirectional_calibration_guard（统计护栏须双侧；语境为写作语料带，与本处损失半空间不同构且方向相反） | 如实降级不重造 |
| D6 共享几何同源 | partial（distribution_estimand/lineage_guard 侧面相关） | 不重造 |
| D7 诊断-冻结门控 | 并入 D4 的 single_signal_freeze 分支 | 不单列 |

**编译**：`svagent/net_contribution_integrity_audit.py`（NIA），四维
`net_decomposition × parent_preservation × denominator_discipline × reference_stability`；
R0 类型伪装→`NIA.INVALID_INPUT`、R1–R4 逐条短路不事后加权、六字段固定、
`NIA_CONTRIBUTION_SCORED` 不自封 GREEN、live_checks 不注册 _LAZY、无网络/spawn/文件 IO。

## 五、验证

- 探针自检：14/14 全绿（含 5 R0 伪装 + 9 R1–R5/短路）。
- 守卫测试：18/18 全绿（prereg SHA `7d12b65a` / gate `068f0112`、锚点 16/16、AST 自审、类型伪装、六字段、短路顺序、dataclass frozen）。
- 三自咬：prereg 锁于编译前；锚点 miss 改措辞不放水（B2/B6/B7/B9 用纯 ASCII 连续子串重校）；D5 反向探针如实降级不硬编译。

## 六、纪律声明

NIA 只判"净贡献/参照稳定性声明"的结构诚实，不证明任何级联系统真提升或真稳定；不判本仓、不进 verdict/门禁、不碰冻结五件套、不翻三值六字段、不自封 L3/L5；终裁权在用户。
