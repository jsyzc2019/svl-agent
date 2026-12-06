# MiniMax-M4 精研并借鉴（一手精读 + 严格去重 + 三只读探针）

> 日期：2026-12-06　任务：用户「请精研并借鉴: https://github.com/MiniMax-AI/MiniMax-M4」
> 纪律：一手取证、SHA 留痕、严格去重、prereg 先锁后改、只读探针、四文档显式定稿、manifest 定稿、全量 pytest；推送留用户裁定。

---

## 一、一手取证（一手先行，媒体二手不采信）

| 来源 | 事实 | SHA/标识 |
|---|---|---|
| GitHub `MiniMax-AI/MiniMax-M4` | 默认分支 `main`，HEAD `d9eb072`，仓库 15MB，stars 1024、forks 39（2026-12-06 查），无 description/license 标注，README 明言「We will release the weights soon」 | README sha256前12 `cd39cb182d49` |
| `docs/MiniMax_M4_Technical_Report.pdf` | 78 页，标题 *MiniMax-M4: Scaling Model Intelligence Under Compute Constraints*，作者 MiniMax，生成 2026-12-03 23:21 CST | PDF sha256前12 `8d14062842a6` |
| 下载方式 | codeload tarball（带 token），`gzip -t` 通过；仅 5 个文件（README、PDF、figures×3），**无代码、无权重** | tarball 15MB |

**一手定位**：这是一个**技术报告仓库**，不是代码仓库。可借鉴的是其**方法结构与声明纪律**，不是可运行的引擎。全部数字（2.74T 总参 / 66B 激活 / 1M 上下文 / 1589 tps / 100 tps / 4× 吞吐 / 20%+21% 算力预算 / 15% RSI 算力 / 38.2 分 / 10–15% GPU-h / 80% 输出长度 / 0.06s 破解等）皆为作者 self-reported，按 **KB-RSI07 不采信、不映射任何判定**；本仓未安装、未下载权重、未执行其任何代码。

### 核心命题（逐字锚点）
> "we maximize compute efficiency through deep model–system co-design while expanding our usable compute capacity across a broader range of accelerators... we push training and inference workloads to the hardware power wall... introduce MSA2 alongside MFlashKV, enabling runtime KV caches to be offloaded directly to SSDs without compromising latency... scale-out-then-scale-in strategy... consolidate their capabilities into a single unified model via multi-teacher on-policy distillation (MOPD)."（README / §1）

---

## 二、逐字精读：八个高价值机制（均带章节号）

### 1. §2.4.1 分模态 MoE 负载均衡
- 文本：per-expert routing biases + **有界带符号失衡计数器**（同向持续则步子增大至上限，反向则修正并重置）。
- 视觉：**block-wise expert-choice routing**——每个专家在一个 visual block 内自选 top-cB token，**限制每专家视觉负载且避免因果泄漏**；关键隔离：「only text tokens contribute to the expert load statistics that drive the bias update」。

### 2. §2.4.2 量化感知训练（QAT）
> "We apply QAT starting from the 1M-token mid-training stage and continuing through SFT and RL. Training forward passes, RL rollouts, and inference deployment share the same quantization scheme."（§2.4.2）
-  routed MoE 用 block-scaled FP4（1D block-wise，无 Hadamard）；非 routed expert（attention projections、shared-expert）FP8；稀疏注意力 FP8 E4M3 qkv；indexer q/k 用 block-scaled FP4，反量化后做 BF16 打分——**把稀疏选择暴露给索引量化误差**。
- 五层 dense DSpark draft model（§2.4.3）与主模型联合训练，但 **DSpark 梯度不回传主模型**，draft 独立优化不扰动主表示。

### 3. §3.3.2 MFlashKV：KV 卸载到 SSD
> "complete histories reside on local or remote SSDs, while HBM holds active sessions' compressed indices, pinned sink and local blocks, and cached historical KV... using the actual block selections produced by MSA2's lookahead to plan reads... separate I/O submission and completion kernels overlap asynchronous SSD reads... No I/O polling kernel remains resident while reads are in flight."（§3.3.2）
- lookahead indexer 在 layer n−2 为 layer n 选块；4KiB 页对齐统一读写与缓存单位；GPU-driven 异步 I/O 无逐 I/O CPU 处理。**关键诚实点**：「latency 不退化」是声明，非本仓验证。

### 4. §3.3.4 功耗墙与「功率外部性」（最独特的一条）
> "sustained prefill runs reach the device power limit before they reach the compute roofline. Under this power wall, isolated operator latencies cease to predict end-to-end latency additively... power-hungry projections leave a reduced frequency state that penalize subsequent attention and MoE kernels... Replacing the projections with duration-matched placeholders accelerates the unchanged downstream operators by approximately 10%... Shaping a kernel's power can thus benefit its successors more than removing its work."（§3.3.4）
- 三个可迁移纪律：①**接受硬件降频**（E_op ∝ f_clk^{κ−1}），显式限制算力资源反而使被限核延迟增 60–150%；②**能耗中心调核**，降低 attention output projection 的访存与能耗，释放功率余量给下游，多层 prefill 延迟再降近 6%，**过半来自未改动的下游算子**；③**流水线级功率预算 + ABBA 交错评测**以抑制热/频率历史漂移。

### 5. §6.1 MSynth + Mill：任务供给与上下文隔离精炼
- Harbor 三元组 **(Query, World, Verifier)**——Verifier 在 rollout 期间**严格对策略隐藏**。
- Mill 是 **context-isolated Author → Solver → Reviewer** 回路：Author 只看问题与基线仓库、独立写替代解后才打开原测试；Mechanical Gate 无 agent 校验「参考解反复通过 / no-op 失败 / trap 全拒（抑制 FP）/ 替代解接受（抑制 FN）」；Reviewer **verifier-blind**，只看任务执行结果，按 defect/shortcut taxonomy 判 correct/FN/FP；Controller 分 clean/usable/disputed/unsolvable，持续无解任务过滤。

### 6. §6.2.3 联合长度/轮次惩罚 + 正负序保持（判据最硬）
> "controlling reasoning length alone can produce an undesirable form of efficiency. The model may shorten its initial reasoning but compensate through repeated tool calls and revision rounds... We extend the token penalty with an effort-dependent turn penalty."（公式 27）
- **组相对基线**：惩罚相对组内低分位 q_ρ，避免绝对惩罚下长尾全触顶丢失压缩信号（公式 28–29）。
- **正负序保持**：`C_max < 1` 保证 `min(成功类 shaped reward) > max(失败类 shaped reward)`——效率惩罚只能在成败类**内部**重排，不得让短而失败的轨迹越过成功轨迹（公式 30–31）。
- 效果自报：约 80% 输出长度处每个 effort 级别通过率更高，收益来自「更少更完整的交互」而非提前终止每轮。

### 7. §6.3 MOPD + 分阶段 horizon
> "the student generates trajectories on-policy, while the corresponding domain expert serves as a teacher by scoring the same sampled actions under the same interaction context. Using this log-probability gap as a dense token-level signal..."（§6.3）
- 三大挑战：域/力度难度差异需专家路由与混合控制；长轨迹昂贵且最有信息量的监督在不同阶段；多专家同时监督导致 gap 振荡（§6.3.3）。
- **staged horizon expansion**（§6.3.4）：先截断前缀——「expert–student log-prob gap 集中在早期步」，漂移尾段 OOD 使专家 log-prob 变成**系统性 context bias 而非零均值噪声**，全长度从头训会让尾段主导梯度、提前停滞。自报前缀阶段用 10–15% GPU-h 关闭 80%+ gap，<40% 预算逼近/微超专家。
- **§7 诚实的局限**：「different teachers can exhibit conflicting behaviors during expert consolidation, and the consolidated M4 model does not always match the best performance and token efficiency achieved by the corresponding experts.」

### 8. §6.6.2 安全：checkpoint 分离与责任披露
> 脚注 3：「All evaluations in Sections 6.6.2–6.6.3 were conducted using an internal cybersecurity checkpoint of M4 rather than the publicly released version.」
> "Scope and responsible disclosure. None of these findings affect standardized or production cryptography... We notified the respective authors prior to publication and released our verification scripts and artifacts."（§6.6.2）
> §6.6.3："production security... requires risk convergence: systematically auditing an entire repository to identify and patch as many vulnerabilities as possible without overwhelming maintainers with false positives."

**媒体纠偏（必须以一手为准）**：媒体广泛流传「公开版本限制密码能力 / 面向合规机构单独提供」，该措辞**在 PDF 中并未出现**。一手只有：安全评测用**内部 checkpoint 而非公开版本**的脚注、范围限定（目标均为未标准化提交/轮削减弱/公开挑战）、以及负责任披露（事先通知作者、发布验证脚本）。本仓不采信媒体外推，不把「内部 checkpoint」写成「公开版被阉割」。

---

## 三、严格去重划界（全仓 313 探针 + 313 测试 + 全部文档/账本）

| 锚点 | 判定 | 依据 |
|---|---|---|
| 10 自报数字折扣 | **已完整覆盖，不重建** | `secondary_source_probe` / `claim_rigor_probe` / `control_coverage_probe` / `benchmark_claim_probe` |
| 2 RSI 早期版本参与自身迭代 | **部分重叠，核心不另建** | `rsi_claim_audit_honesty` / `improver_gain_controlled_honesty` / `recursive_gain_probe` / `feedback_compounding_probe` + §4S503 三探针；RSI 声明审计已极密 |
| 4 软硬协同/功耗墙 | **部分重叠，不重建** | `hardware_compat_layering` / `compat_scope_honesty` / `compute_saturation_honesty`（分层/子集诚实/算力边际收益已覆盖） |
| 6 任务供给/reward hacking 防护 | **部分重叠，不重建** | `shortcut_supervision_probe` / `goodhart_internalization_probe` / `selective_supervision_honesty` / `sage_verifiable_env` |
| 7 算力路由 | **部分重叠，取真空缺截断面** | `adaptive_compute_routing_probe` / `equal_budget_band` 有路由；「正负序保持/组相对惩罚」零命中 → 建 EPO |
| 1 MOPD 多教师收拢 | **真空缺 → 建 MTCG** | 师生/on-policy/收拢零散有，但「多教师并行→统一模型+分阶段前缀+冲突披露」无 |
| 8 能力发布门禁 | **真空缺 → 建 CRG** | `certifiability_probe` / `winners_curse_probe` / `redteam_robustness_honesty` 非此截断面 |
| 3 KV 卸载 SSD / 5 QAT / 9 分模态路由 | **真空缺但本轮不 code** | 多属 self-reported 性能声明或需真实 MoE/训练引擎，与锚点10 折扣族高度重叠或本仓无对应执行体 → 文档沉淀 |

`audit_skillmaster`（SkillMaster 2605.08693）等近名文件已核实为不同主题，不混用。

---

## 四、三只读探针（真空缺落地）

| 探针 | 核心判据（逐类反向注入） | selfcheck | live_shots |
|---|---|---|---|
| `multi_teacher_consolidation_gate.py`（sha8 `455c750f`） | 学生 on-policy+专家同上下文打分（禁教师 rollout 替代）/ 多专家按域路由 / 截断前缀起训（禁一开始全长度）/ 早期 gap 不被漂移尾段主导 / 收拢不宣称全面超越（须声明教师冲突+未必达单专家最优） | 29/29 | MTCG_LIVE_GREEN |
| `efficiency_penalty_ordering.py`（sha8 `012e1ee9`） | 联合 token+turn（禁只压 token 致碎片化）/ 组相对低分位基线（禁绝对惩罚致长尾饱和）/ C_max<1 正负序保持（禁失败轨迹越过成功）/ 效率收益来自更少更完整交互 / 效率声明相对口径 | 29/29 | EPO_LIVE_GREEN |
| `capability_release_gate.py`（sha8 `82597446`） | 评估 checkpoint 与发布版本分离披露 / 风险收敛整库审计+控误报（禁单点找 bug）/ 责任披露（通知作者+验证脚本）/ 范围边界不采信媒体外推 / 探针不自封门禁不宣布生产 | 31/31 | CRG_LIVE_GREEN |

三探针共同纪律：受控枚举 mode + 真 bool；字面串/整数伪装 → `INVALID_INPUT`；中文锚点集中 `_A`；`blocked_at` 短路返回不事后加权；六字段固定（`verdict_unchanged=True` / `consumed=False` / `is_gate_verdict=False` / `ambient_still_zero=True` / `enters_verdict=False` / `never_self_declare_L5=True`）；flag 仅 `*_PROBE_SCORED` 不自封 GREEN；**不注册 `_LAZY`**、不定义 `live_regression`（用 `live_shots()`）。测试 `tests/test_minimax_m4_20261206.py`（sha8 `1fb51475`）33 项逐类反向注入 + 守卫 + 锚点 + prereg 回读全过。

---

## 五、可迁移借鉴（结构纪律，不映射数字）

1. **功率外部性 → 系统级评测**：局部最优核在功耗墙下不是全局最优；评测须端到端/全阶段、ABBA 交错抑制热与频率历史漂移。对应本仓「局部判据 vs 全局判定」纪律：不得让单探针自封 GREEN 等价于终局。
2. **正负序保持 → 效率不得篡改优先级**：任何「效率/压缩/成本」惩罚都必须证明不改变成功>失败的排序（C_max < 奖励间隔）。本仓压缩/算力路由探针可复用此不变量。
3. **staged horizon → 先近端可信后远端扩展**：当远端信号 OOD 且带系统偏差时，先学近端可信段，再按域扩展，避免偏差尾段主导梯度。对应「证据锁 + 冻结哈希 + 严格去重」的近端优先纪律。
4. **checkpoint 分离披露 → 能力声明的版本边界**：评估对象与交付对象必须显式区分；媒体外推不得写成一手事实。对应本仓「一手取证 + self-reported 折扣 + 存在≠有效性」。
5. **Context-isolated 精炼 → 判定者与出题者隔离**：Reviewer verifier-blind、Author 先看问题后看测试，抑制 reward leakage 与刷分；对应本仓盲区自检与反向注入测试。

---

## 六、诚实边界

- 只借**结构纪律**，不采信任何 self-reported 数字，不承诺真有 2.74T 模型 / RL 引擎 / MOPD 在跑（存在≠有效性 KB-META01 / KB-RSI07）。
- 安全部分以一手脚注与 responsible disclosure 段为准，**不采信、不外推媒体「公开版限制能力」措辞**。
- 工程系统类比不证成 AI 设计（KB-STRUCT05）；未改权威口径 / 门禁 / 判定；未自封 L3/L5；未开 WMA。
- 未安装、未下载权重、未执行 MiniMax-M4 任何代码；仓库仅 artifact 临时区只读精读，未入仓、未推远端。
- 四冻结锚点全等（`2cd9fdbe` / `46a99d2c` / `fadd8e7b` / `38de9b64`）；冻结哈希前 2400 行 `b7a34ffd` 不变；盲区 98/98/98、自检 100/6/0、`_LAZY` 279 均未变；生产级复审未重跑，不宣布生产放行。
- 终局裁定权在用户；推送与否留用户裁定。
