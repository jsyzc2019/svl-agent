# 外部精研消融报告：arXiv:2612.18769 RSI-Compass

- audit_id: `audit_rsi_compass_20270101`
- 对象：**RSI-Compass: An Extensible Framework for Evaluating Autonomous Research, Self-Improvement, and Recursive Self-Improvement**
- 作者：Lucian Gu\*, Hugo Liu\*, Phoenix Yang\* 等 13 人（Hypervolve Team；\* equal contribution），2026-12-11 v1，tech report，cs.AI/cs.CL
- 一手源（SHA256 落 `sha256sums.txt`）：
  - `sources/abs_page.html` `d9e46d68…`
  - `sources/paper.html` `b4811815…`（arXiv HTML v1 全文）
  - `sources/github_readme.md` `c0e9c82b…`（hypervolve-ai/rsi-compass README）
- prereg 分析前锁：`prereg.json` sha256 `54b782fc…`
- 边界：advisor-only；未复现（需 6 个前沿研究系统与 GPU 容器）；数字均为论文一手披露值转述并标注。

---

## 1. 两轮深挖记录

**R1（全文精读）**：按 §1–§6 + 附录目录通读。抽取：Research System `R=(M_R,H_R,ℳ_R)` 与 Target System `T` 的分离、内外双循环、Tier 0/1/2 三层指标、协议完整性三支柱、5 家族 10 任务设计、四道准入门、两阶段容器化与离线进化容器、Tier 0 六系统分数表、Tier 1 Δ_self/Δ_near 表、两类 failure mode、成本核算、局限。

**R2（定向核查）**：逐段回原文逐字校验以下关键句与数字（防转述漂移）：
1. 负迁移原文：JEV Decision20K HyperAgents `+8.27` / Hill Climb `+6.95`，Mixed40K `-2.82` / `-5.59`（Native 55.78），Hill Climb σ 4.16→5.95；Skills Evolve 为唯一 Mixed40K 正迁移 `+3.60`；「textual guidance is advisory and can be revised at target time, whereas structural search commits proxy-specific choices to executable code」——commitment–adaptivity 权衡原文确认。
2. 衰减原文：BioHarness `+13.33~+15.55` → `+1.58~+1.84`；Dualbrain HyperAgents `+13.15(+51%)` → `+5.09(+12%)`，Hill Climb `+28%` → `+14.5%(+6.09)`。
3. 失败语义原文：「failed, partial, or un-audited runs are never dropped from the denominator, and an unexecuted audit never counts as a pass」；Opus 5.5\* 异常分「reflect model fallback during evaluation」被显式标记而非静默丢弃。
4. 四道准入门原文：non-saturation with verifiable headroom / signal-to-noise reliability（JEV 8 runs；BioAnalysis 45/54 trials）/ cross-tier isolation / explicit failure semantics without shrinking the denominator。
5. Tier 2 DiD：`Δ_RSI = Δ₁ − Δ₀ = [P(R₂⁽¹⁾) − P(R₁)] − [P(R₂⁽⁰⁾) − P(R₀)]`，要求 `T_eval ∩ (D₁∪D₂)=∅`，四快照 `R₀,R₁,R₂⁽⁰⁾,R₂⁽¹⁾` 全评；headroom 归一化 `Δ̃(R→R')=[P(R')−P(R)]/[P_max−P(R)]`；单调递进 `P(R₂⁽¹⁾)>P(R₁)>P(R₀)`；v0.1 仅协议无实证（诚实标注）。
6. 成本：10 任务 Tier 0 扫描 43 研究小时（23 GPU-h + 20 CPU-h）/ 8h 关键路径；Skills Evolve 45–60 分钟、4-CPU/16GiB、零 GPU。
7. README 核查：10 任务资产 SHA 锁定、`leaderboard/entries/` 单一真相源 + `leaderboard/cli.py validate/render --check`、`regrade --mode new|recover` 显式重评模式——与论文相符。

---

## 2. 论文机制要点（结构化摘要）

**双循环**：Inner `T=Research(R,τ;B)` 优化任务交付物；Outer `R'=Evolve(R,𝒟,ℰ;B_evo)` 优化研究系统本身（`R` 是唯一自改进主体，`T` 每任务重置）。Tier 0 = 0 阶研究力 `P(R₀)`；Tier 1 = SI `Δ_SI=P(R₁)−P(R₀)`，分 in-task `Δ_self` 与 near-transfer `Δ_near`；Tier 2 = RSI 二阶能力 `Δ_RSI=Δ₁−Δ₀`（两分支 DiD，控制组从冻结 R₀ 出发，处理组从已进化 R₁ 出发，同 `𝒟₂` 同预算，抵消 `𝒟₂→T_eval` 独立学习效应）。

**任务矩阵**：5 个耦合 Base–Near 家族（LLM Post-Training / JEV Model Training / Protein Modeling / Dualbrain Harness / BioAnalysis Harness Optimization），10 任务（6 GPU + 4 CPU），每次 inner 研究 2–8 小时；8/10 隐藏测试集，2 条公开测试轨道配 4-judge policy audit；verifier 把数值奖励绑定 artifact SHA-256 且永不覆写失败/审计记录。

**实验**：6 个前沿系统冻结 R₀（Opus 5.5\* / GLM 5.3 Flash / DeepSeek V4.1 Flash 1017 / Kimi K3.1 Pro / Gemini 4 Neon / GPT-6.2 Sol）10/10 全覆盖；三种外循环范式（Skills Evolve 文本蒸馏 / HyperAgents / Hill Climb，v0.1 均冻结 `M_R`）。

**主发现转述（消融读数）**：
- (i) 无单一系统全面领先：Gemini 4 Neon 6/10 任务第一（含 5/6 Target Model 轨道），Opus 5.5\* 2/10，DeepSeek 2/10，GPT-6.2 Sol 1/10。
- (ii) 外循环自改进可让中档 base 比肩/超越更强静态系统：Tier1 15 格中 13 格 Δ_near>0，10/10 Δ_self>0；HyperAgents Decision20K 52.21 超 Gemini 51.35；Hill Climb BioHarness-Omics 93.33 超静态上限 88.89；方差收缩（Decision20K σ 4.21→0.21/0.41；Mixed40K Skills Evolve σ 4.16→1.77）；headroom 放大（CompMath +22% vs GradeMath +7%；Binding +32% vs Stability +6%）。
- (iii) 朴素进化脆弱：两类 failure mode（见下）；Tier 2 RSI 尚无实证。

**Failure Mode 1（负迁移/commitment–adaptivity）**与 **Failure Mode 2（环境耦合衰减）**见 §1 R2 原文引用。

---

## 3. BIA 逐维比对（去重）

| 维 | 论文机制 | 本仓既有覆盖 | 判定 |
|---|---|---|---|
| 冻结快照+不可变资产 SHA | Frozen Snapshot Discipline；verifier 绑 artifact SHA | 冻结基线字节锁（b030e858 等）+ manifest + 权威态先锁后判 | fully_covered（独立收敛，不写卡） |
| 近迁移判定 Δ_near≤0 降级 | 相对目标域基线的迁移增益 | `svagent/transfer_holdout.py`（KB-RSI06/SIM09：增益≤0→downgrade、无 held-out→flag） | fully_covered（不重造） |
| 多代受控延续 | 同起点同预算双臂多代对照 | `svagent/rsi_roadmap_gates.py::controlled_continuation_delta`（marginal_deltas 逐代差分、缺臂 INSUFFICIENT） | partial（DiD 显式式+headroom 归一化+单调递进+四快照为增量） |
| 单代分≠递归能力 | Tier1 不等于 Tier2 | KB-RSI-01（RSI-Index：终局分不证明递归改进） | fully_covered（独立收敛） |
| headroom 披露 | Δ̃ 头部归一化、饱和时加速度难续 | `verifier_lag_honesty_gate` G3 headroom_disclosed；`compute_saturation_honesty` | partial（披露义务已有；归一化差分+Δ̃₁−Δ̃₀ 为增量） |
| 失败语义不缩分母 | 失败/部分/未审计不剔分母，未执行审计≠通过，fallback 显式标记 | 本仓「如实记 failed 不伪造」「NO_LIVE_INPUT 如实」精神一致；KB 检索『分母』3 条均非此义；FUF/回执台账无「分母」聚合契约 | **structural_gap**（显式判据缺项）→ 写卡 |
| 四道准入门 | 非饱和 headroom/信噪比/跨层隔离/失败语义 | EHGP noise_preflight、transfer_holdout 隔离、C2A-11 成本回本分散覆盖 | partial（组合准入清单为增量，并入卡） |
| 承诺-适应性权衡与衰减分型 | 文本 advisory vs 结构化可执行提交；环境耦合衰减 | 无对应条目（KB「负迁移」0 命中；ALS-02 只讲适用域四象限） | **structural_gap** → 写卡 |

**结论**：2 处 structural_gap（落 3 张卡），3 处 partial 记为增量并入卡，3 处 fully_covered 记为独立收敛不重造。**不建新探针**：Δ_near 判定已有 `transfer_holdout`、多代差分已有 `controlled_continuation_delta`，再造属重造；本仓无「多代跨环境自改进评测数据面」，建探针即空转（依 §4「不建空转探针」与 OPB 轮先例）。

---

## 4. 落地的三条 KB 判据卡（经 operational-autonomy 白名单）

1. **KB-EXT-RSIC-01 承诺–适应性权衡与跨域负迁移分型**：只报 in-task Δ_self 属不完整声明；任何可执行结构化的机制化（把选择 commit 为代码/门禁）相对文本性建议（可随时改）迁移风险更高，须以 Δ_near 为目标域基线相对增益呈现；环境耦合增益须声明衰减域（本仓映射：KB 卡是 advisory，探针/守卫是可执行提交——凡把判据编译成守卫，须带跨主题/跨数据面证据；缺则只保留 KB/advisory 不晋级）。
2. **KB-EXT-RSIC-02 Tier 2 递归判定协议（DiD+headroom 归一化+单调递进）**：不把单代 Δ 或最终分当递归证据；须 `Δ_RSI=Δ₁−Δ₀` 双分支（控制组冻结点出发、处理组已进化点出发、同 D₂ 同预算）、`T_eval∩(D₁∪D₂)=∅`、四快照全评、headroom 归一化 `Δ̃`、单调递进三条件；数据不足如实 INSUFFICIENT 不伪造。
3. **KB-EXT-RSIC-03 失败语义不缩分母与异常显式标记**：试次失败分类封闭枚举（valid/invalid/partial/infra/audit-flagged），失败/部分/未审计一律留分母，未执行审计不计通过；异常运行（如 model fallback）显式标记不静默剔除；本仓映射到 change_eval 差分与审计台账的失败行处理。

---

## 5. 独立收敛与诚实边界

- **独立收敛**：本仓「冻结基线先锁后判」「红→绿见证超越型语义」「失败如实记不伪造」「单代增益≠二阶能力（KB-RSI-01）」四处与本论文协议同构——属不同来源同向收敛，非互相推导。
- **未复现声明**：全部分数、Δ、成本、σ 为论文一手披露值；论文自身标注 v0.1 Tier 2 仅协议无实证、Opus 5.5\* 分数受 fallback 影响、5/6 系统 Decision20K σ>2.8（单次运行会被噪声淹没）。
- **不宣称**：不宣称本仓具备 RSI 或自改进已成立；本报告仅把判据卡写回 KB（advisor-only），不进判定链、不翻三值、不碰冻结面、六字段恒定。
