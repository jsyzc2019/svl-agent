# Neuron-Based Attention Might Just Work：精研与结构纪律落地（§4S803）

> 用户指令：「请检索、精研并借鉴落地: Neuron-Based Attention Might Just Work」（2026-12-25 23:03:48 GMT+8）。
> 一手源：Goodfire 研究更新，Nick Cammarata、Curt Tigges（共同一作）、Mathilde Papillon、Aidan Lim、Luna、Tom McGrath，**Research · Dec 23, 2026**，[原文](https://www.goodfire.com/research/neuron-based-attention-might-just-work)。
> 性质：外部研究精研 + 能力层候选探针；不动冻结五件套、不翻 verdict、不改判据、不编译门禁、不推送；终局裁定权在用户。
> 分析前锁：`audit_neuron_based_attention_20261225/prereg.json` SHA8 **`005dd0f9`**（`probe_file_exists_at_lock=false`）；**56/56 逐字节锚点** `anchors.json` SHA8 **`495aee0b`**；一手 HTML `article.html`（365245 B，SHA `e761bdfe57b3f7b94e1e1ee9f6a8b4dc73952aa4d959949ce8bca7ca3db12f0d`）+ 提取正文 `article_text.txt`。

## 1. 覆盖声明与去重结论

- **覆盖范围**：完整抓取原文 HTML 并提取正文 3488 行（含正文、附录 1–7 节、全部方程、训练配方、表 1–8）；56 条逐字节锚点覆盖标题/作者、架构方程、稀疏与率上限、基准与开销、对照实验、分带因果、初始化与失败归因、本仓治理边界。
- **未覆盖/不声称**：未取得 Inkling-2 Mini 或 `Goodfire/Inkling-2-Mini-QK-Neurons` 权重、未复现 GPU 训练与基准、未独立验证论文数值；文中引用的百分比/KL/参数量均为**论文自报值**，不作为本仓门禁阈值。论文本身也声明模型尚不及原版、仍有相当比例信息存于多神经元复杂表示，**不宣称所有表示都可单神经元读出**。
- **全仓去重**：检索 `privileged basis` / `firing-rate cap` / `rate_cap` / `pair cancellation` / `centered attention-logit` / `split-sign ICA` / `QK neuron` 等，仅命中本次新落一手文件；判定 `genuine_gap_structural_discipline`。

## 2. 核心命题：从「事后代理」到「执行路径特权基」

注意力头的 Q/K/V 向量天然**没有特权基**：联合旋转 Q 与 K 不改变任何注意力分数，联合旋转 V 与 O 不改变头输出；而 MLP 的逐元素非线性打破了旋转对称性，才使「单个神经元」成为自然研究对象。RoPE 只部分打破该对称性（每对维度内仍可旋转），Inkling-2 Mini 原生 NoPE，改用相对位置偏置。

作者指出事后近似（QK transcoder）的根本局限：即使完美解释了 transcoder 为何关注某 token，仍须追问**原模型是否出于同一原因**——「理解一个模型而人们在使用另一个」。因此做法是把 ReLU 神经元层**直接放进 Q/K 投影**：`z = ReLU(Wx + b)`、`q = g ⊙ Σ_a z_a D_a`（Keys 同理），于是 `q·k = Σ_{a,b} z_a z_b ⟨d_a,d_b⟩`，每个注意力匹配精确分解为（query 神经元, key 神经元）对的和；OV 侧则因 Qwen 的逐元素 sigmoid gate 已具备神经元。两侧一起给出「找什么(Q)—匹配什么(K)—搬什么(OV)」的可逐单元追问路径。

**精确恒等初始化（128→256）**：先按 KV 头对原生激活做偏斜定向白化 FastICA 得解混矩阵 `W`，对 K 用 `W`、对绑定的 3 个 Q 头用精确对偶 `M_Q = (sτ) W^{-T}`；把每个有符号 ICA 轴拆成 `ReLU(+u) − ReLU(−u) = u` 两个非负神经元，零偏置时与原生 Q/K 投影**逐位恒等**；再把偏置初始化到校准预激活的 93 分位使其从目标率起步，并按原生 RMS 校准增益。导出时 K-pinning 统计与增益代数折叠进 6 个 bfloat16 张量，论文报告与未折叠版 `0.00000000 max logit difference and 0.0000000000 KL`，且对 KV-cache 与 `QKᵀ` 零额外开销。

## 3. 训练配方里的四条防退化机制

| 机制 | 论文做法 | 防的退化 |
|---|---|---|
| **Differentiable K-Pinning** | ReLU 前按神经元标准化 key 预激活；12 个循环层三次访问共享同一 EMA（匹配推理 `freeze_k_pin()`） | 死 key 坍塌；论文报告 100% alive K neurons |
| **Per-Head NorMuonH + WSD+rsqrt** | 5 步 Newton–Schulz 正交化 → 二阶矩归一化 → 固定 Frobenius 超球切空间投影与回缩 | 各头更新尺度失衡、循环层难收敛 |
| **Visit-Pooled Global-Batch Firing-Rate Cap** | 对超出 `rate_cap` 的神经元施 `ReLU(r_j − cap)²` 直通铰链；循环层先把物理神经元三次访问的活跃率池化再惩罚 | 少数稠密神经元垄断归因；同时允许循环特化神经元在某一遍多 firing |
| **两阶段课程** | Stage 1 每层独立 100M token 匹配原生注意力输出/模式；Stage 2a 24 层联合 1.0B 端到端输出 KL；2b +400M 4k 连续序列；2c +1.0B 宽原生推理轨迹 | 单层局部最优、长程位置偏置失配、推理轨迹分布外 |

## 4. 八条可迁移结构纪律（本仓借鉴的内核）

论文最有价值的不是具体数字，而是**使「可解释」与「保真」可同时检验的归因纪律**：

1. **D1 精确恒等基线**：替换/重构前必须证明与基线精确等价；不靠事后拟合优度补票。
2. **D2 执行路径特权基**：离散单元必须在真实执行路径上，禁事后代理替代执行模型。
3. **D3 访问池化率上限**：显式每单元活跃率上限 + 全局批量 + 跨循环/多轮池化；无上限时「稀疏」是假象（见 §5）。
4. **D4 正质量归因**：对中心化 logit 优势 `Δℓ(t,s) = ℓ(t,s) − mean_p ℓ(t,p)` 全量归因，分别报告正质量覆盖数与正负抵消倍数，不让 `+10` 与 `−9` 的「净分 +1」掩盖 90% 的活跃机制。
5. **D5 分带双向消融**：既做 `keep ≥ τ` 也做 `drop-only-band`，并设等幅度随机对照，区分「激活幅度」与「信息量」。
6. **D6 盲读者校准**：chance 基线 + 峰/中分层 + 同词不同上下文对照；弱激活带解释可靠性受限，不按峰值口径外推。
7. **D7 失败归因诚实**：把 token 预算耗尽、标签外污染与真正的机制缺陷分离；当前差距不等于架构根本权衡。
8. **D8 跨种子可复现性**：独立报告双种子 neuron 匹配率，不把单次漂亮案例当机制发现。

## 5. 对照实验揭示的三个反直觉陷阱

**① 中位稀疏 ≠ 机制稀疏（稠密劫持）**：在 Qwen3-1.7B 第 12 层的五种无上限基线中，query 神经元中位 firing rate 仅 0.3%，但按 credit 加权抽样会抽到 96.9% 的神经元；仅 30 个 query / 31 个 key 神经元就占 80% credit。无率上限时 ≥20% firing 的稠密神经元攫取 26.9–97.3% 的注意力 credit——QK transcoder 亦达 78–87%。给全部方法加同一率上限才使稠密 credit 归零。这直接对应本仓「少数高频钩子不能垄断判定」的治理直觉。

**② 净分充分性 ≠ 机制充分性**：QK transcoder 的 neuron 对只承载 35.4% 的中心化分数，约三分之二漏入静态 decoder bias，且剩余对有 6.88× 正负抵消，需中位 5,236 对才覆盖 80% 正质量；而作者 7% cap 版 pair share 100%、抵消 1.60×、322 对。只看净分对数（83 vs 119）会得出截然相反且错误的结论。Head-Isolated TopK 用 68 对更省，但换取 31–56% 更差的 next-token KL、27% bias 泄漏与更低稳定性——这是**诚实权衡**，不是免费午餐。

**③ 强激活的单次效力 ≠ 总因果份额**：分带消融显示 p99+ 单次 firing 的 KL 效力约为 `<p50` 的 70×（Q）/ 20×（K），但 `<p50` 占约 52% 事件而移除只花 KL 0.024；Q 侧 p50–p90 贡献 57.8% 总边际 KL，K 侧 1.9% 的 p99+ 事件贡献 19.6% 边际 KL。因此「只看最强激活」与「只看总量」都会误判，这正是 D5 双向分带消融的必要性。

盲读者层面也有同样梯度：p99.9 峰值 AUC 86.2%，典型 p50 降至 65.1%，同词不同上下文 p50 为 61.1%（chance 50%）；移除弱激活造成的损伤约为等幅度随机移除的一半（Q/K）与不到五分之一（OV）。

## 6. 失败归因与线性注意力补充

作者专设「What did we lose?」逐项拆解：MMLU-Pro / MBPP / HumanEval / IFEval 中仅原版通过的题里，本模型耗尽 token 的比例分别为 **73% / 60% / 45% / 41%**；MMLU-Pro 在双方都完成的 354 题上仅差 6 题（91.2% vs 89.5%）；RULER 常见词抽取 21 个错词中 16 个是标签外高频词 `harbor/timber/buoys`（出现 50–200 次），属于计数污染而非长程检索失效。把训练不足、预算耗尽与具体机制缺陷分开，才不会误判「可解释性存在根本代价」。

线性注意力方面，Qwen3.5-2B 的 Gated DeltaNet 输入逐元素非线性 + 输出 gate 天然自带特权基，且更简单：**key 神经元 n 只能与 query 神经元 n 配对**（与 Inkling 的任意配对不同），无需改动模型即可读出「写时间与读分钟」等 QK 神经元与性别代词 OV 神经元。这说明为性能引入的架构创新也可能顺带带来可解释性，与 Qwen 的 gated OV 同向。

## 7. 借鉴落地：`svagent/neuron_attention_privileged_basis_gate.py`（NAB-1）

按本仓候选探针惯例落地为**纯结构纪律检查器**，不实现 Transformer、不吸收外部数值作为阈值：

- 顶层 9 键严格受控 + 八组全布尔受控键 + 真 bool（禁 int 伪装）；R0–R7 短路首红，不做加权妥协。
- 失败码覆盖 D1–D8 与证据边界：`NAB.ID.NO_EXACT_IDENTITY` / `POSTHOC_PROXY`、`NAB.BASIS.PROXY_ONLY` / `BIAS_OR_SKIP_LEAK`、`NAB.CAP.NO_RATE_CAP` / `DENSE_MONOPOLY` / `NOT_VISIT_POOLED`、`NAB.CREDIT.NET_ONLY` / `UNCANCELLED_TUG_OF_WAR` / `NO_POSITIVE_N80` / `NO_SEED_STABILITY`、`NAB.BAND.ONE_SIDED` / `NO_RANDOM_CONTROL`、`NAB.READER.NO_CHANCE_BASELINE` / `WEAK_BAND_OVERCLAIM`、`NAB.FAIL.ARCHITECTURE_ESSENTIALISM` / `BUDGET_CONFOUNDED`、`NAB.EB.EXTERNAL_NUMBER_LEAK` / `OVERCLAIM`，伪装输入 `NAB.INVALID_INPUT`。
- 六字段恒定；flag `NAB.PRIVILEGED_BASIS_STRUCTURE_ONLY`，不自封 GREEN/L3/L5；不注册 `_LAZY`、无 `live_regression`；无网络/IO/spawn 字面。
- 确定性自测 **58/58 ALL_PASS**；守卫 `tests/test_neuron_attention_privileged_basis_gate_20261225.py` **4/4 PASS**（56/56 锚点、一手源 SHA、AST、外部数值零吸收、与 VH-6/VH-7/OPG-1 正交、九类负向自咬与短路首红）。

## 8. 诚实边界与裁定权

`evidence_scope=external_research_neuron_based_attention_and_candidate_probe_not_capability_evidence`。本轮不宣称复现论文实验、不认可其安全或能力结论、不把 `0.07 / 0.0062 / 86.2% / 2.11×` 等外部数值变成门禁；不编译门禁、不进 verdict、不 consumed、不自封 L3/L5、内核不联网、按『先攒批再推』本轮不推送。终局裁定权始终在用户。

## 9. 最终验收（append-only）

- 全量 pytest **EXIT 0**（7m29s，`/tmp/nab_full_pytest_final_20261225.log`）：**12901 passed, 2 skipped, 0 failed**，collected=12903，签名 `12901 '.' + 2 's'`；`tools/evolution_cycle.py accept --pytest-log ...` 返回 `ALL_OK=True`（冻结五件套、QUICK GREEN、manifest verify、旁车全景零缺失/零失配、三值六字段现场核验、`LIVE_STATE_SNAPSHOT.json` round `§4S803` 与 collected 12903 一致）。
- 执行器配套 **RDB-14** `d920a545` + **E1 rebaseline15** `3175b13c`（verify 35/35 `case_pass`），NAB-1 自测 58/58、守卫 4/4、执行器守卫 22/22，核心守卫合计 26/26 PASS。
