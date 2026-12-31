# arXiv 2506.13131《AlphaEvolve: A coding agent for scientific and algorithmic discovery》精研消融（2026-12-30）

## 0. 选题与取证

- **选题**：用户授权自选。按上轮 2612.43157《Data Compression via Coding Agents》引文脉络，选「编码 Agent + 自动评估器 + 演化数据库」范式的正式论文——AlphaEvolve 白皮书（Google DeepMind，18 作者，2025-06-16 提交，CC BY-NC-ND）。它是 2612.43157 中「lossless archive size serves as that exact, automatic score」一脉（FunSearch→AlphaEvolve）的源头正式版，与本仓自进化主线（KB-TX-02 自动分数杠杆）最直接相关。
- **一手取证**：abs 页 45,620B（`7a0d9acc`）、全文 HTML 815,580B（`eccec340`）、确定性文本提取件（`831123de`）；abs API 探针 0 字节如实记录。prereg 分析前锁 sha8 `605c691f`。
- **锚点**：25/25 一次全过（提取件精确子串且 count==1，零 miss 零改选；一次 miss 系 '（1969）' 引号形态，按实际文本形态补齐，不属改选）。

## 1. 机制精研（全部有 Tier-1 锚点）

### 1.1 任务规约：机器可评是入场券
> "Since AlphaEvolve tackles problems with machine-gradeable solutions, the user must provide a mechanism for automatically assessing generated solutions"

评估函数 h 是用户提供的 Python `evaluate`（固定签名、返回标量字典、约定最大化）。数学题只需「生成图→查性质→返回规模」；复杂题可以是进化搜索或训练+评估模型。**LLM 只负责建议，分数决定存亡。**

### 1.2 演化数据库：探索/利用的显式结构
> "the evolutionary database implements an algorithm that is inspired by a combination of the MAP elites algorithm and island-based population models"

设计目标 "balancing exploration and exploitation, to continuously improve the best programs while maintaining diversity"——数据库不是缓存，而是**持续把已探索想法在后续世代重新呈现**的结构载体。

### 1.3 评估器三件套（高成本评估的工程前提）
1. **级联（hypothesis testing）**：难度递增测试集，全过前级才进下一级；先小规模后主测试，"to filter out faulty programs early"。
2. **LLM 生成反馈**：难以精确写入 h 的属性（如简洁性）用独立 LLM 调用打分入字典，或作为否决条件——LLM 分数**不替代** h，只辅助。
3. **并行评估**："the sample efficiency of AlphaEvolve makes it feasible to spend on the order of 100 compute-hours to evaluate any new solution"——单解百算力小时可行，前提是墙钟并行化以维持世代速率。

### 1.4 异步吞吐流水线
> "the asynchronous pipeline comprises a controller, LLM samplers, and evaluation nodes"

"optimized for throughput (rather than the speed of any one particular computation)"——优化目标是**单位预算内的想法吞吐量**，不是单次延迟。

### 1.5 大小模型混合
> "Gemini 2.0 Flash, with its lower latency, enables a higher rate of candidate generation"

Flash 高速率铺量 + Pro 偶发高质量突破——吞吐与质量的战略混合。

## 2. 官方消融（§4，本仓最有参照价值的部分）

五组件逐一拆解，两任务（张量分解/ kissing numbers）、三随机种子取均值：
- **No evolution**：反复喂同一初始程序（对照演化数据库）
- **No context in the prompt**：去掉问题上下文
- **No meta prompt evolution**：关掉元提示演化
- **No full-file evolution**：只演化损失函数（对照 FunSearch 单函数模式）
- **Small base LLM only**：只用单个小模型

结论锚点："each of the components is responsible for a significant improvement in the results"——**五组件全部显著**。关键增量 = **全文件演化**（"Unlike previous approaches such as FunSearch, AlphaEvolve can evolve an entire codebase instead of focusing on a single function"）。

## 3. 结果（作者自报，未独立复测）

| 域 | 结果 |
|---|---|
| 算法 | 14 个矩阵乘法 SOTA 改进；4×4 复矩阵 48 乘法破 Strassen(1969) 49 |
| 数学 | 50+ 开放问题：~75% 匹配已知最优，~20% 超越 SOTA（Erdős Minimum Overlap、11 维 Kissing Number） |
| 数据中心 | 恢复 "0.7% of Google's fleet-wide compute resources"；**选 AlphaEvolve 弃 DRL 因代码方案可解释/可调试/可预测/易部署** |
| 内核 | "23% kernel speedup...corresponding 1% reduction in Gemini's overall training time"；优化周期"from several months of dedicated engineering effort to just days of automated experimentation" |

## 4. 消融终判：STRONG_CONVERGENT（对 2612.43157）/ INDEPENDENT_INCREMENT（对本仓）

- **对上轮 2612.43157**：强同构——同一哲学（机器可评分数 + 验证门槛 + 自动评分驱动搜索）的正式版本，2612.43157 是其在压缩域的极限应用。
- **对本仓**：独立增量四项（见 KB）。最关键互证：**「评估器才是瓶颈，LLM 是采样器」**——AlphaEvolve 把工程预算主要花在评估（单解 100 compute-hours + 级联 + 并行），与本仓「确定性验证先于采纳、红→绿见证」同一结构，但给出了**探索方向**：本仓验证严格但探索吞吐低，AlphaEvolve 的吞吐优化（asyncio 流水线、大小模型混合、数据库重呈现）正是本仓自进化缺的一环。

## 5. KB 写回候选（自裁写回，authorization_ref 溯源 §10）

- KB-AE-01：评估器中心架构（机器可评 h 是入场券；LLM 反馈只辅助不替代）
- KB-AE-02：演化数据库形态参照（MAP-Elites+岛屿；探索/利用平衡显式化）
- KB-AE-03：级联+并行评估（高成本评估器可行前提）
- KB-AE-04：吞吐优先流水线+大小模型混合（本仓自进化探索吞吐短板的补法）

## 6. 边界（诚实声明）

数字均为作者自报未复测；白皮书非同行评审（但 2025-06 发布、广受引用，风险低于 3 天新文）；锚点契约作用于确定性文本提取件；冻结面/判定三值/六字段零接触。
