# DeepSeek-V4.1-Flash KV 压缩深读与借鉴沉淀（2026-12-08）

> 边界：本轮只把论文中**本仓判据族尚未覆盖的可操作结构纪律**固化为只读探针 + 测试 + 知识；不改权威态/门禁/判定/daemon/runtime，不实现真实模型/训练/推理，不推送。终局裁定权在用户。
> prereg：`prereg_deepseek_v41flash_kv_20261208.json`，SHA `1ea1f964`（代码变更前先锁）。

## 0. 一手取证说明（诚实边界）

- 论文真实来源：**arXiv:2609.19969**，DeepSeek-AI（Anyi Xu / B. Li / Bangcai Lin 等 500+ 作者），2026-09-17 提交。
- 取证纠正：初次试探 `arxiv:2605.25762` 是无关数学论文（布朗收敛），已作废；据搜索引擎锁定正确 id 2609.19969。
- **三路一手直连 arXiv 均 200**：abs 137,426 B（SHA `20a85d60`）、HTML 549,674 B（SHA `67315928`，全文 5,999 行逐字锚定）、PDF 1,277,371 B（PDF v1.7，SHA `6a50528b`）。原始字节存 artifact 取证目录，未入仓。
- 交叉印证：GitHub shibing624/ai-paper-analysis 中文解读、deepseek.wang 技术报告解读——关键结构与数字一致，但仅一手 arXiv 为准。
- 全文所有性能/规模数字（552B / 890 B/token / 1/4 / 1/8 / 1/437 / 45T / 74.2%）均为 **self-reported**，按 KB-RSI07 折价，仅作结构锚点，不映射判定、不外推为本仓能力。

## 1. 论文核心（逐条锚定）

### 1.1 问题定位：输入重的 agentic 负载
- 长程 agent 让模型负载越来越"输入重"：工具返回、网页、代码库塞进 prompt，输出却很短。prefill 贵、KV cache 同时吃 HBM 容量、SSD 容量与搬运带宽——三者构成降本主瓶颈。
- 目标：从**架构 × 精度 × 部署**三轴联合压缩 KV，而不牺牲能力。

### 1.2 CED（Causal Encoder-Decoder）——§2.1 / 2.2
- 灵感来自 YOCO（下半层产 KV、上半层共享）。CED 把 Transformer 下半 `L/2` 层作为 causal encoder；上半 decoder 层的 global KV **不从本层 hidden state 来，而是从编码器最后一层 `H_{L/2}` 用层相关投影 `W_l^KV` 直接投影**。
- 效果：prefill 每 token 只激活 8B 参数，decode 激活 16B——针对输入重负载把 prefill 激活砍半。

### 1.3 CSA2 三模式与跨层复用——§2.3.1（html 703-729）
每层**静态分配** Full / Reindex / Reuse 之一，三种模式都**自算 query 与 SWA KV**，区别只在 main KV / indexer K / Top-K 怎么拿：

| 模式 | main KV | indexer K | indexer Q | Top-K |
|---|---|---|---|---|
| **Full** | 自算 | 从自身 main KV 投影 | 自算 | 跑 indexer 得 fresh |
| **Reindex** | 复用前序层 | 复用前序层 | 自算 | 对复用 key **重打分**得 fresh |
| **Reuse** | 复用前序层 | 复用前序层 | **不算** | **复用**前序最新 Top-K |

- 关键纪律：**cache 共享与 index 复用是解耦的两件事**。共享 main KV/indexer K 减存储；复用 Top-K 省 indexer 计算；Reindex 保留共享但让选择跨层可变。
- CED 结合时：decoder 里被指定 Full 的层从编码器最后一层 hidden state 算自己的 global KV；Reindex/Reuse 不变。

### 1.4 层级稀疏 indexer——§2.3.2（html 731-744）
- 首个 Full 层扫全部因果可见位置、按块最大 index score 建**共享候选池**；后续 Reindex 只扫候选池；Reuse 不打分。
- 固定候选池大小时，后续每层 indexer 打分位置数与上下文长度无关——把超长上下文的重复打分成本压成有界。

### 1.5 FP4 main KV——§2.4（html 1264-1307）
- QAT 扩到 main KV；**FP4 减存储而非加速 matmul**，attention 前反量化。
- 格式：E2M1 + 每 16 通道一个 E4M3 scale（NVFP4 风格，省掉第二级 global scale）。动态范围 up to 448×6=2688，远超 cache 幅值上界 ~22.6，故省 scale 无精度损失。
- **RoPE 之后量化**；SWA KV 因量化敏感**保留 FP8**。相比 V4 的 FP8 main KV，HBM 与 SSD 上的存储近乎减半。

### 1.6 SWA Bounded Replay——§3.2.2（html 2041-2125）
- 精确重建 L 层 SWA 需重放 `L×n_win` tokens；bounded replay **只重放最近 n_win（约 128）tokens** 并截断 SWA，接受**近似状态**。
- Encoder：重放 token 只再生 SWA KV、复用缓存 global KV 不重算不覆盖；未缓存后缀才同时产 global + SWA。使 prefix caching 只依赖 global KV，SWA KV 从持久缓存移除。
- Decoder：把 prefill 限到 n_win tokens，重放的 decoder SWA KV **只用于 decode，不用于 prefix caching**。
- **诚实声明**：重建的 SWA KV 在数学上不等于完整前向；策略靠实验验证，并在 post-training 中模拟同样重放。这是"灾难性 miss → 廉价优雅退化"的开关。

### 1.7 配置（html 2175-2195）
- 20 encoder + 20 decoder 层。encoder 前 2 层纯 SWA，后 18 层 CSA2（m=2，3 组×6：1 Full + 5 Reuse）。decoder 20 层 CSA2（m=1，5 组×4：组1 为 1 Full + 3 Reuse；组2-5 为 1 Reindex + 3 Reuse）。top-k=512，32 indexer Q heads，head dim 128。
- 效果：global KV 890 B/token（V4-Flash 的 1/4），persistent KV 约 1/8；性能反超基线。

## 2. 严格去重结论

| 概念 | 本仓已有 | 判定 |
|---|---|---|
| prefix cache 身份/恢复/混合协调 | `prefix_chain_identity` / `prefix_recovery_boundary` / `mixed_attention_recovery_coordinator` / `VLLM_PREFIX_CACHE_DEEP_READ` | 不同层面，不重复 |
| MSA2 跨层选块 / FP4 | `MINIMAX_M4_DEEP_READ_20261206.md`（FP4 仅 MoE/indexer；自判跨层稀疏 KV 卸载为真缺项但未落码） | 只借语义，非 main KV |
| bounded replay 一手读到 | `DEEPINFER_DEEP_READ_20261202.md` / `SESSION_HANDOFF.md:2076` | 读到但未代码化，本次补判据 |
| KV 作预算维度 | `equal_budget_band.py:42,67` | 不同维度 |
| 记忆/成本/保留探针族 | retention / evolution_cost / adaptive_compute / memory_lifecycle / memory_scope / decision_critical | 非 KV 存储结构 |
| **跨层 KV 三模式职责判据** | 无 | **真空白 → 落探针 A** |
| **重放-重建-近似声明判据** | 无 | **真空白 → 落探针 B** |
| **精度声明完整性 / 压缩轴防重复计** | 无 | **真空白 → 落探针 C/D** |

全仓无 cross-layer KV mode / FP4 main KV / reconstruct-not-persist 判据的字样命中。

## 3. 落代码：KVCD 只读探针

`svagent/kv_compression_discipline_probe.py`（前缀 KVCD），四个纯函数：

| 函数 | 判据 | 输出码 |
|---|---|---|
| `audit_cross_layer_modes(layers)` | 首层须 full；full 自算 main KV/indexer K/Q/Top-K；reindex 复用前序 full/reindex 的 KV+indexer K 但自算 Q 重打分得 fresh Top-K（禁复用 Top-K）；reuse 复用前序 KV+Top-K（禁自算 indexer Q）；三层都自算 query + SWA KV；源须前序 full/reindex | `FIRST_NOT_FULL` / `BAD_SOURCE_LAYER` / `REINDEX_REUSED_TOPK` / `REUSE_RESCORED` / `FULL_NOT_SELF_SOURCED` / `MISSING_OWN_Q_SWA` / `MODES_OK` |
| `audit_replay_reconstruction(state)` | swa_persisted=False、有限正整数 replay_bound、global_kv_reused=True、approximation_declared=True（且不得声称数学等同）、decode_only=True | `PERSISTED_SWA` / `UNBOUNDED_REPLAY` / `GLOBAL_RECOMPUTED` / `IDENTITY_CLAIMED` / `DECODE_ONLY_VIOLATION` / `RECONSTRUCTION_OK` |
| `audit_precision_disclosure(claim)` | 张量/格式/scale 粒度/量化位置/用途/排除项六字段齐全；SWA KV 用 FP4 且未列排除理由 → 风险 | `UNDISCLOSED_PRECISION` / `SWA_PRECISION_RISK` / `PRECISION_OK` |
| `audit_compression_axes(axes)` | 每轴须基线；组合比率须显式声明 combo_baseline，否则跨轴重复计 | `AXIS_NO_BASELINE` / `AXIS_DOUBLECOUNT` / `AXES_OK` |

纪律：受控枚举 + 真 bool（bool 伪装 int/数值一律 flag）、中文锚点集中 `_A`、六字段边界固定、不自封、无 `live_regression`（`_LAZY` 保持 279）、不注册盲区、end-to-end 只读。专项测试 32 项，含**可证伪反例注入**（Reuse 重打分、Reindex 复用 Top-K、SWA 持久化、声称数学等同、跨轴无基线相加）——探针必须检出。冻结锚点 kernel `b030e858` / constitution `fe56291b` 校验。

## 4. 本仓自体检（结构性，非进步声明）

- 本仓的 prefix-cache 探针族（`prefix_recovery_boundary` 等）回答"缓存命中/恢复边界是否可证"，KVCD 补的是**"缓存状态是怎么来的"**——computed / shared / reindexed / reused / reconstructed 的职责是否自洽。二者正交，非替代。
- 若把 KVCD 对到本仓证据诚实纪律：`identity_claimed` 判据与 `evidence_honesty` / `claim_rigor` 同向——近似重建不得宣称数学等价，正如代理指标不得宣称等于目标量。
- `axis_doublecount` 判据与本仓 `gain_attribution_probe` 同向：跨轴收益不得无基线相加，正如跨来源增益不得重复归因。
- **诚实边界**：以上自体检为 self-reported 结构观察，按 KB-RSI07 折1；不进判定、不改权威态、不自封任何级别。本仓无真实 KV cache / MoE / GPU 运行时，探针只是结构纪律的可检查占位。控制源尺仍 `<A,H,H>` L1，三套尺子（审计 L0-L4 / RSI L1-L5 / maturity L0-L3）与本文无关，不混尺。

## 5. 不落代码的部分 → 沉淀为知识

- **真实 CED / CSA2 / FP4 QAT / Bounded Replay 推理实现**：本仓无模型运行时，不假装实现（存在≠有效性 KB-META01）。
- **所有规模/性能数字**（552B / 890 B / 1/4 / 1/8 / 1/437 / 45T / 74.2%）：self-reported，按 KB-RSI07 折价，仅作锚点。
- **head-wise Muon / DSpark 投机解码 / Engram embedding 分片**：属训练/推理优化，与本仓判据族无交集，仅记录不落码。

## 6. 出处

- DeepSeek-AI. "DeepSeek-V4.1-Flash: Pushing the Limits of KV Cache Compression" (2026-09-17). arXiv:2609.19969（一手：abs/html/pdf 三路直连）
- 模型权重：https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash
- 交叉印证（二手，非一手依据）：github.com/shibing624/ai-paper-analysis 中文解读；deepseek.wang 技术报告解读
