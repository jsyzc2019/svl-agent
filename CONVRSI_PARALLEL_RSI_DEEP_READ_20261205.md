# ConvRSI：从递归到卷积的多智能体并行自改进 — 一手精研与借鉴报告（2026-12-05）

## 0. 本轮性质与边界

用户指令："请精研并借鉴：arXiv:2611.20891"（华为 openJiuwen 团队 ConvRSI）。本文是**一手精研 + 三只读探针落地报告**。

**诚实边界（先声明）**：
- 本仓是纯函数声明自洽体检库，**不是**多智能体运行时。本轮探针**只判机制声明是否自洽，不承诺真有图卷积/并行递归/收缩在跑**（存在≠有效性 KB-META01）。
- 下文所有数字是论文 **self-reported** 的特定 benchmark + 特定模型配置结果，按 KB-RSI07 **折价、不采信、不映射任何判定**；只借**结构纪律**。
- 未改权威口径/门禁/判定；未自封 L5；生产级复审未重跑，不宣布生产放行。终局裁定权在用户。

## 1. 一手溯源

| 项 | 内容 |
|---|---|
| 一手 | arXiv:2611.20891v1《From Recursion to Convolution: Parallel Self-Improvement for Multi-Agent Systems》 |
| 作者/机构 | openJiuwen Team, Huawei Technologies Co., Ltd. |
| 日期 | 2026-11-16（cs.AI） |
| 代码 | github.com/LYA2333/ConvRSI |
| 精读 | arXiv 官方 HTML 全文 **315 行逐段精读**（摘要/引言/相关工作/预备/方法/实验/结论/附录） |
| 关键词 | Recursive Self-Improvement, Parallel Multi-Agent Systems, GCN, LLM |

## 2. 核心论点（一句话）

把多智能体递归自改进（RSI）中**部分顺序递归计算替换为卷积更新**——intra-agent 1D 卷积联合精炼 agent 特征栈、inter-agent 按协作拓扑图卷积聚合——两阶段都在**隐空间**并行完成，从而用"每轮内空间并行"替代"堆时间迭代深度"。

## 3. 三个问题与对应的空间-时间视角

论文指出深递归自改进三难：
1. **深递归传播错误**：每轮建立在早先输出上，错误影响后续且难纠正（RecursiveMAS 的 InnerLinks/OuterLinks 依赖链、MASS 错误自评污染后续训练、Recuris 错误记忆更新）。
2. **顺序计算限制并行效率**：链式依赖迫使后续更新等待先前结果，浪费并行算力。
3. **孤立特征/链式演化限制全局协调**：单独精炼一个特征忽略其对其他特征的依赖；链式逐 agent 传递使远距 agent 只能通过中间更新间接交互。

提出的 **space–time scaling 视角**：改进不只靠增加时间迭代深度，还可扩展每轮内空间并行计算——不是简单增加独立 agent 数，而是用结构化卷积操作协调 agent 内与 agent 间的并行更新。

## 4. 方法与关键机制（逐字锚点）

### 4.1 两级卷积
- **Intra-agent convolution**：特征栈 F=5 类（*task, role, system, experience, message*），每类 K 个 slot。agent-specific 投影 `x_{i,f,k}=W_i^in LN(z_{i,f,k})+b_i`（式4）映射到公共宽度 D；对每个 slot 沿特征轴做 channel-wise 1D depthwise 卷积（默认 kernel=5, dilation=1, same padding），残差块 `V'=LN[V+GELU(Conv(V))]`（式5）；softmax 门控 β 池化 + 残差 MLP + 归一化投影 ψ 得 local message `u_{i,k}`（式6）。**特征初始化一次后复用**（"The features are initialized once and subsequently refined through convolution"）。
- **Inter-agent convolution**：邻接 A∈R_≥0^{N×N}，`A_ij>0` 表示 agent i 接收 agent j 信息；加自环 `A~=A+I`，度 `D~_ii=∑_j A~_ij`，归一化 `S=D~^-1/2 A~ D~^-1/2`（式3）；一层 GCN 同步更新所有节点 `M_k=LN[GELU(S U_k W_g + 1 b_g^T)]`（式7），"The GCN updates those nodes synchronously"。有向图 S 不必对称。

### 4.2 隐空间并行递推
- 递推式（式10）`M^(r)=G_A(C(Z_static, Q(M^(r-1))))`：只需缓存 static slots 与上一轮 GCN 输出，**在协作 forward 之前按序跑完卷积轮并存储每轮 K-token prefix**（"we can run the convolutional rounds in order before the scheduled LLM forwards and store the resulting K-token prefix"）；Q_Π 次中间调用各自 T 步 latent forward。两阶段都在 latent representation 上操作，**不反复把消息 decode 成文本再 re-encode**。

### 4.3 稳定性分析（本轮借鉴核心之三）
- 固定图上 S 相似于行随机矩阵 `D~^-1 A~`，谱半径为 1；**有向图可致 ‖S‖₂>1**。
- 扰动递推 `‖ΔM^(r)‖_F ≤ κ‖ΔM^(r-1)‖_F`，`κ = L_LN·L_σ·‖S‖₂·‖W_g‖₂·L_C·L_Q`（式12）；**κ<1 时图消息扰动收缩**。
- 执行状态 `‖ΔV^(r)‖ ≤ a‖ΔM^(r)‖_F + b‖ΔV^(r-1)‖`（式13）；**max(κ,b)<1 是两者随轮次消失的充分条件**。

### 4.4 复杂度与协作模式
- `C_local=O(BK∑[F H_i D + J F q D + D² + D H_i])`（式14），`C_graph=O(BK[N D² + N² D])`（式15），R 轮共 R(C_local+C_graph)。
- 同一卷积算子适配 sequential/mixture/distillation/deliberation 四种协作风格，靠不同邻接构造；度矩阵 `D~_ii=1+∑_j A_ij` 由邻接派生（"it is derived from the adjacency"）。

## 5. 关键数字（如实转述，不采信）

- MATH-500：ConvRSI r=1→2→3 为 71.6%→72.4%→75.0%，领先较优递归 baseline 0.2→1.4→3.6pp；RecursiveMAS 70.1→71.4%，Recursive-TextMAS 71.4→69.6%（退化）。
- r=3 推理时间：MATH-500 1459s vs RecursiveMAS 2658s / Recursive-TextMAS 4721s（1.82×/3.24×）；MBPP+ 695s vs 1249/3575（1.80×/5.14×）；token 少 17.3%（MATH）/4.4%（MBPP+）。
- 深度增幅 r=1→3：ConvRSI runtime +25.6% vs RecursiveMAS +88.6% vs Recursive-TextMAS +109.4%。
- mixture 模式增益更大：MATH-500 60.6→65.8（+5.2pp）、MBPP+ 47.4→50.3（+2.9pp）。
- 摘要口径：5.04% 性能提升、成本 -17.27%、延迟 -45.11%。

## 6. 严格去重（已读码，诚实对照）

| 文章机制 | 本仓已覆盖探针 | 本轮判断 |
|---|---|---|
| 等预算配对对照 / 机制增量隔离 | `equal_budget_band`、`mechanism_increment_isolation`（§4S496 LoopTitan） | 已覆盖，不重建 |
| 按 prompt 难度分配推理算力 | `adaptive_compute_routing_probe` | 拦截面不同，不重建 |
| 单 agent 记忆状态递归累积不发散（GDN-2 d̄<0.866） | `memory_native_evolution_probe`（MemT-1.0） | 对象是记忆状态非图消息，拦截面不同（见下） |
| 采样轨迹单调推进无自环 | `deliberation_engine` | 非图卷积节点自环，无关 |
| agent 配置 YAML 拓扑 | `responsibility_diffusion_probe` | 非邻接矩阵一致性，无关 |
| 单调递归自进化 | `self_evolving` | 非卷积并行/图消息收缩，无关 |
| 空间并行替代顺序递归（每轮空间扩展/特征初始化一次/隐空间不重编码/并行声明） | 全仓 grep **零命中** | **真空缺 → PRG** |
| 协作拓扑邻接矩阵一致性（显式/自环/度派生/拓扑聚合/有向非对称） | 全仓 grep 仅无关语义命中 | **真空缺 → TMI** |
| 图消息扰动收缩 κ<1（有向谱风险/状态扰动有界/轮次递推） | 仅 `memory_native_evolution_probe` 的记忆状态收缩（对象不同） | **真空缺 → RCG** |

**关于 RCG 与 memory_native_evolution_probe 的严谨区分**：后者判单 agent 记忆状态递归 `S_t` 的累积不发散（`‖S_t‖≤R/(1-ρ)`，GDN-2 稳定 token 更新）；本轮 RCG 判多 agent **图消息** `M^(r)` 在协作拓扑上的扰动收缩（`κ<1`）、有向图 `‖S‖₂>1` 风险标注、`max(κ,b)<1` 保障**执行状态**也消失。对象（记忆状态 vs 图消息）、判据（d̄<0.866 vs κ·‖S‖₂）、风险点（容量-保真 vs 有向谱）均不同，故为独立真空缺。

## 7. 三只读探针落点

| 探针 | 判据（受控枚举 + 真 bool，字面串/整数伪装 → INVALID_INPUT） | selfcheck | live_shots |
|---|---|---|---|
| `parallel_refinement_gate.py`（PRG） | 卷积式须声明每轮空间扩展；特征初始化一次后原地精炼；隐空间操作不重复 decode/re-encode；声明并行更新与独立输入并发 | 19/19 | GREEN |
| `topology_matrix_integrity.py`（TMI） | 邻接矩阵与"行接收列发送"约定显式；加自环且度计入自环；度由邻接派生并声明归一化；按拓扑同步聚合；无向对称/有向可非对称 | 23/23 | GREEN |
| `recurrence_contraction_guard.py`（RCG） | 声明图消息收缩且 κ<1；有向图 ‖S‖₂>1 风险标注；执行状态扰动有界且 max(κ,b)<1；显式轮次递推复用上一轮消息 | 22/22 | GREEN |

六字段边界固定：`verdict_unchanged=True`、`consumed=False`、`is_gate_verdict=False`、`ambient_still_zero=True`、`enters_verdict=False`、`never_self_declare_L5=True`。flag `*_PROBE_SCORED` / `*_LIVE_GREEN` 是探针自身体检状态，**不是判定、不自封 L5**、不进任何 gate。三模块不注册 `_LAZY`、不定义 `live_regression`（用 `live_shots`）。

## 8. 落地纪律与验证

- **prereg 先锁后改**：`prereg_convrsi_parallel_rsi_20261205.json`（SHA `4f292c54…`，JSON 一次通过），锁前 2400 行 `b7a34ffd…`、四锚点、_LAZY 279、盲区 98/98/98、prereg 95/95/0、collected 6890、三新模块 absent。完整性 95→96/96/0。
- **反向注入测试**：`tests/test_convrsi_parallel_rsi_20261205.py`，33 项逐类反向注入 + 守卫 + 六字段 + 不注册 + 锚点 + prereg 回读 SHA 锁，全过。
- **固定顺序收尾**：账本 append → 四文档显式定稿 → manifest 重建 → 全量 pytest（稳定态）。
- collected 6890→6923（+33）。

## 9. 可迁移的借鉴（给使用者，非本仓判定）

1. **空间-时间双轴**：改进系统时不只堆迭代深度，可问"每轮内能否并行精炼相关特征/聚合跨单元信息"——用结构化并行替代部分串行依赖。
2. **特征初始化一次后原地精炼**：避免每轮重新编码同一静态输入；在隐空间完成更新，减少反复解码-编码损耗。
3. **拓扑显式化**：协作结构用邻接矩阵表达（行接收列发送），加自环、度由邻接派生、按拓扑聚合、区分有向/无向——不要退化为无结构平均。
4. **稳定性可证伪**：递归更新要有收缩条件（κ<1）、识别有向谱风险（‖S‖₂>1）、保证状态扰动也随轮次消失（max(κ,b)<1），否则深递归会发散。
5. **归因纪律**：性能增益须在 matched time / matched compute 下对照（论文与 RecursiveMAS 同配置、与 ModularRSI/Hermes+/MASS 换同一 solver backbone）——此纪律本仓已由等预算/机制隔离探针覆盖。

## 10. 诚实边界（复述）

只借结构纪律，不映射任何 self-reported 数字到判定；本仓不做 MAS 产品探针，只判声明自洽，不承诺真有图卷积/并行递归/收缩在跑（KB-META01/KB-RSI07）；物理卷积/图神经网络类比不证成 AI 设计（KB-STRUCT05）；四冻结锚点全等、盲区 98/98/98、自检 100/6/0、_LAZY 279、token 敏感 0；生产级复审未重跑，不宣布生产放行。
