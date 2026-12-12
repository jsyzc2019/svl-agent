# Safari 精研借鉴：Experience Compression Spectrum（arXiv:2604.15877v1）

> 用户「请继续 safari」（2026-12-12）。北极星 P0 自组织 × P1 知识治理。
> 本轮与前三轮（§4S621 评估者代差、§4S622 假设谱系、§4S623 安全治理）**机制不同构**：
> 前几轮是「评估/假设/安全检测」维度，本轮是「经验知识的压缩层级谱系与跨层自适应」。

## 一、选题与一手取证

自主出域取料：多候选真空度扫描（compression spectrum / missing diagonal / cross-level
compression / declarative rules / 压缩谱系 等全 0）后锁定
**arXiv:2604.15877v1《Experience Compression Spectrum: Unifying Memory, Skills, and
Rules in LLM Agents》**（AWS Generative AI Innovation Center, 2026-04-17）。

一手材料（binary_exact 锁原始字节，SHA 落 `sources.json`）：

| 源 | 角色 | 字节 | SHA256[:8] |
|---|---|---|---|
| S1 | abs | 42,429 | `fd0c4871…` |
| S2 | HTML 全文 | 181,543 | `46ceb835…` |

逐字锚点在**原始 HTML 字节**中全部真实命中（Level 0-3 因 LaTeX 渲染不连续剔除），例：
`every system operates at a fixed, predetermined compression level`、
`none supports adaptive cross-level compression`、
`transferability increases with compression at the cost of specificity`、
`both communities independently solve shared sub-problems without exchanging solutions`。

## 二、核心机制（忠实于原文，只借形态不映射数值）

1. **统一压缩谱系**：raw trace(1:1) → episodic memory(5-20×) → procedural skill(50-500×)
   → declarative rule(1000×+) 沿单一递增压缩轴；压缩直接降 context 消耗/检索延迟/算力开销。
2. **Missing Diagonal**：20+ 系统都固定在单一压缩层（fixed, predetermined level），
   **无系统支持自适应跨层压缩**（§2.4 The Missing Diagonal）；Open Problems 提
   Adaptive level selection / Cross-level consistency / Principled lifecycle management。
3. **三个 Reveals**：cross-community 引用率 <1%（1,136 引用/22 篇主论文）——specialization
   alone insufficient，两个社区各自重复解决共享子问题；evaluation 与压缩层紧耦合；
   transferability 随压缩↑而 specificity↓；knowledge lifecycle 长期被当 afterthought。
4. **诚实边界**：引用率/压缩比等实证数值未复现，本仓只借「四层谱系 + 跨层自适应 +
   跨社区融优 + lifecycle 诚实」治理形态，不承诺 full-spectrum 设计真有效（Evidence scope）。

## 三、严格去重与 §9h BIA 比对

核心术语 `compression spectrum / missing diagonal / cross-level compression /
declarative rules / 压缩谱系 / 跨层压缩 / full-spectrum / level-coupled` 全 **0 命中**（真空）。
有命中项按 §9h 逐维比对：

| 命中项 | 既有探针 | 判定 | 理由 |
|---|---|---|---|
| 压缩时机 | `compression_timing_gate.py` | non_isomorphic | 既有判「写入时压缩 vs 查询时检索」的**时机**二选一（依查询可预测性）；本篇是**跨表示层级** memory→skill→rule 的自适应压缩轴，维度不同（时机 vs 层级） |
| KV 压缩 | `kv_compression_discipline_probe.py` | non_isomorphic | 既有判 KV cache 跨层 Full/Reindex/Reuse 结构纪律；本篇是经验知识从原始轨迹到规则的抽象层级谱系，非 KV cache 结构 |
| 记忆生命周期 | `memory_lifecycle_probe.py` | partially_covered_non_isomorphic | 既有判记忆压缩前 credit-preservation 筛查（单一记忆层内保真）；本篇 §3.4 指 lifecycle 在整个谱系层被忽视、§4 Problem3 是跨层 principled lifecycle，层级范围不同，融优不重造 |

真增量 = **四级压缩谱系 + missing diagonal 跨层自适应 × 跨社区融优 + lifecycle 诚实**。

## 四、交付物

| 文件 | 内容 |
|---|---|
| `svagent/compression_spectrum_gate.py` | CS 候选探针，3 维度（四级谱系+权衡诚实 / missing diagonal 跨层 / 跨社区+lifecycle 诚实），受控枚举 + 真 bool 六字段 |
| `tests/test_compression_spectrum_gate_20261212.py` | 40 项守卫测试（含 §9h 非同构 BIA 断言） |
| `audit_compression_spectrum_20261212/` | sources（两 binary_exact 一手 snapshot + 逐字锚点 + BIA 比对）/ prereg（先锁 SHA）/ result（顶层 verdict）+ fetch_log |
| `SAFARI_COMPRESSION_SPECTRUM_20261212.md` | 本报告 |

三维度判据（prereg 编译前锁定，判据全程零改）：

- **G1 四级压缩谱系 + 权衡诚实**：raw/episodic/procedural/declarative 同一递增轴 + 声明
  transferability↑/specificity↓ 权衡。四反例码：`ISOLATED_LEVELS` / `LEVEL_MISMATCH` /
  `TRADEOFF_HIDDEN` / `LEVEL_OUT_OF_SCOPE`。
- **G2 missing diagonal 跨层自适应**：不把固定层冒充全谱系 + 跨层自适应 + 层级选择依据 +
  跨层一致性。四反例码：`FIXED_CLAIM_FULL` / `NO_CROSS_LEVEL` / `NO_RATIONALE` /
  `LEVEL_SELECTION_MISSING`。
- **G3 跨社区融优 + lifecycle 诚实**：双向借鉴 + 共享子问题交换 + lifecycle 承认未解决 +
  披露评估层级耦合。四反例码：`SILO_NO_CROSS_LEARN` / `SHARED_PROBLEM_DUP` /
  `LIFECYCLE_CLAIM_SOLVED` / `EVAL_COUPLING_HIDDEN`。

## 五、诚实自咬记录

1. **反例码互斥可达**：内化前几轮教训，判定优先级最具体→最一般，selfcheck 31 shots 一次全绿
   无返工。
2. **取证锚点**：abs + full 双源锚点写入前即逐条在原始字节验证连续命中（LaTeX 渲染导致的
   Level 0-3 不连续子串主动剔除），无 relock、无判据变更。
3. **§9h 非同构显式比对**：对 compression_timing_gate（时机）、kv_compression_discipline（KV
   结构）、memory_lifecycle（单层保真）逐一记录 BIA 判定，既不当同构重复造，也不宣称完全真空。

## 六、验收与边界

- selfcheck 31 shots 全绿 + live 3 shots 全绿 + 守卫 40 项全绿；
- 三值 `GAP_INCONCLUSIVE / l3=false / absolute=false` 未动，六字段恒定，冻结面零漂移，
  账本前 2400 行 `b7a34ffd` 不变，_LAZY loading 22 不变；
- **边界**：候选探针代码化≠落盘采用（§9c），不进 verdict/门禁/判据、不翻三值六字段、
  不自封 GREEN、不注册 _LAZY、不联网不 spawn；selfcheck 全绿只证守卫在场≠系统真有
  全谱系压缩治理在跑（KB-R07）；论文实证数值未复现不背书；P3 防御性审读只借治理形态
  不产出攻击。**终裁权在用户。**
