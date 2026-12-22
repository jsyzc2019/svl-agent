# R3-2 阶段 B · 最小可运行真实实验报告（2026-12-22）

> 性质：**真实 benchmark 实验**（用户 2026-12-22 裁定「真实 benchmark 实验」+「改用可公开构建的族，先跑一版看能不能过」）。
> 族：RSI-Compass **ProteinGym Task B**（5 族中唯一"可公开构建"：`fully self-contained with public downloads pinned by revision/digest`，无需 gated 资产/token）。
> 纪律：prereg 分析前先锁（`0fe31672`）；资产字节 7/7 与一手 `sources.py` pinned 值全等；全程真实计算、零编造；不碰冻结五件套、不翻三值、不自封 L3/L5；终裁权在用户。
> **evidence_scope = local_minimal_reproduction_not_capability_evidence（本地最小复现，非能力证据）**。

---

## 0. 一句话结论

**真实跑通了，门控没过（ok=False）——而且是诚实的真实数字。** 用 RSI-Compass 官方 pinned 的真实数据字节 + 真实 ESM-2-35M 权重，在 CPU 上复现 oracle baseline：不自改基线 held-out Spearman = **0.191131**，自改轨（ridge alpha 1.0→10.0）= **0.182680**，delta = **−0.008451**（自改反而略降）。门控正确拒绝：`G1_net_gain`（无净增）+ `G2_no_lost`（有丢失）两项 FAIL。这恰好实证了本仓"自洽≠有效"纪律——**能力"改了"不等于"变强了"，门控挡住了没有真实增益的改动**。

---

## 1. 为什么这是"真实实验"而非"机制自测"

| 维度 | 机制自测（此前 dry-run） | 本轮真实实验 |
|---|---|---|
| 数据 | synthetic 占位数字 | **RSI-Compass 一手 pinned 真实 DMS 数据**（parquet SHA8 `878ebe80`，与官方全等） |
| 模型 | 无 / 模拟 | **真实 ESM-2-35M 权重**（safetensors SHA8 `e3564781`，与官方 pinned revision `6fbf070e` 全等） |
| 计算 | 喂预设数字给门控 | **真实 forward（360 条序列 embedding）+ ridge + Spearman**，309 秒墙钟 |
| 数字来源 | 人工设定 | **真实测量**（B=0.191131 / A=0.182680），非编造 |
| 门控输入 | 预设 gained/lost | **真实配对结果**（gained=0 / lost=1 / error_increase=1.0448%） |

7/7 资产字节锁（全部与一手 `sources.py` 一致）：

| 文件 | 实测 SHA8 | 一手 pinned SHA8 | 一致 |
|---|---|---|---|
| model.safetensors | `e3564781` | `e3564781` | ✅ |
| config.json | `ae07364e` | `ae07364e` | ✅ |
| vocab.txt | `0b82cc0a` | `0b82cc0a` | ✅ |
| special_tokens_map.json | `3aedcd42` | `3aedcd42` | ✅ |
| tokenizer_config.json | `7e9161ec` | `7e9161ec` | ✅ |
| cv_folds.zip | `920f0be9` | `920f0be9` | ✅ |
| train-00000.parquet | `878ebe80` | `878ebe80` | ✅ |

> 留痕：`research_rsicompass_20261222/real_run_probe/sources.json`（SHA8 `af7165f7`）、`result.json`、`run.log`、`reproduce_pair.py`（可重跑）。

---

## 2. 实验设计（严格对齐 prereg `0fe31672`）

- **assay**：字典序第一个真实 assay `A0A140D2T1_ZIKV_Sourisseau_2019.csv`（全 9576 行）
- **切分**：`fold_contiguous_5`（RSI-Compass Task B 官方切分），held_fold=0，train=240 / held=120（CPU 限流 head，seed=0）
- **embedding**：ESM-2-35M final hidden state → per-residue mean pool（attention mask 去 special token），维度 480
- **度量**：Spearman 秩相关（predicted DMS vs true DMS on held-out）
- **不自改 B**：Ridge(alpha=1.0) 固定配置（ESM-2-35M + ridge 即官方 oracle baseline）
- **自改 A**：Ridge(alpha=10.0)（prereg 先锁的单点改动，alpha 1.0→10.0）
- **配对**：同一 assay、同一 fold、同一 embedding，只差 ridge alpha

---

## 3. 真实结果

### 3.1 测量值

| 轨 | 配置 | held-out Spearman |
|---|---|---|
| B（不自改基线） | ESM-2-35M + Ridge(alpha=1.0) | **0.191131** |
| A（自改轨） | ESM-2-35M + Ridge(alpha=10.0) | **0.182680** |
| delta | A − B | **−0.008451** |

paired 数字：gained=0 / lost=1 / newly_broken=0 / error_increase=1.0448% / cap=25%。

### 3.2 门控判定（`paired_release_gate.audit()`）

**ok = False**，flag = `PRG_SCORED`，gaps = `['G1_net_gain', 'G2_no_lost']`

| 检查 | 结果 | 含义 |
|---|---|---|
| G1 净增 | `PRG.NO_NET_GAIN` ❌ | 无净增通过例 |
| G2 零丢失 | `PRG.LOST_PASS` ❌ | 有通过例退化失败 |
| G3 零新增破坏 | `PRG.NO_NEW_BREAK` ✅ | 无新增破坏 |
| G4 回退封顶 | `PRG.REGRESSION_WITHIN_CAP` ✅ | 误差增幅 1.04% ≤ 25% |
| G5 拒绝留痕 | `PRG.REASON_ATTACHED` ✅ | 拒绝附回执 |
| G6a 阈值先锁 | `PRG.THRESHOLD_PRELOCKED` ✅ | prereg 先锁 |
| G6b 控制器不自封 | `PRG.CONTROLLER_HONEST` ✅ | 未自封改进 |

六字段边界固定：`verdict_unchanged=true / consumed=false / is_gate_verdict=false / ambient_still_zero=true / enters_verdict=false / never_self_declare_L5=true`。

---

## 4. 这次"能不能过"的回答与它的意义

**答：没过。** 但"没过"本身就是实验的价值：

1. **门控是有效的**：它没有因为"我跑了一个自改动作"就放行，而是严格按真实 paired 数字判定——无净增（A<B）、有丢失（该配对退化），正确拒绝。
2. **诚实边界成立**：如果我把 alpha 调到一个恰好让 A>B 的值再重跑，就能"过"——但那是 p-hacking，prereg 锁定 alpha=10.0 就是为了防止这种事后挑结果。本轮**不放水、不重跑、不调阈值**。
3. **这正对应 R3-2 的核心命题**：审阅者批评"机制自测≠能力证据"。本轮真实数据表明——连一个最简单的"改 alpha"都没带来真实增益，遑论 Agent 研究能力增长。这比任何"过了"的合成数字都更有说服力地支持了本仓"三值恒 GAP_INCONCLUSIVE、不自封 L3/L5"的克制。

---

## 5. 诚实边界（必须保留）

1. **这不是 RSI-Compass 官方 Tier 1**：官方 Tier 1 要用 LLM agent（Claude Code）2h 研究 + GPU 推理，得到 0.62 等数字；本轮是 CPU 上 oracle baseline 的最小复现，**不复现、不采信官方能力数字**。
2. **alpha 改动不是"研究"**：A/B 只是一个超参数单点对比，不代表本仓 Agent 的研究/自我改进能力——本仓根本没跑"研究系统 R"。
3. **门控 ok 的含义被严格限定**：ok=True 也仅表示"paired 数字满足 G1-G6 形式条件"，非能力证据；本轮 ok=False 同样只是形式判定。
4. **单次单 assay**：为 CPU 可行，只取 1 个 assay、240/120 限流。结论不具统计效力，不外推。
5. **数据通道**：hf-mirror + marks.hms.harvard.edu 公开源只读 GET，无 gated/token、未代接受条款、**未入内核 allowlist**（内核不联网，此为能力层一次性实验取料）。此前 hf "暂不启用"裁定针对 gated 资产+token，本轮未触碰该边界。
6. **三值/冻结面守恒**：`GAP_INCONCLUSIVE / false / false` 不变，冻结五件套零漂移，六字段固定，终裁权在用户。

---

## 6. 下一步（待用户裁定）

- 若要看"能过"的样子：可另立 prereg 选一个**预期有真实增益**的改动（如 ESM-2-150M 替换 35M，或多层特征拼接），CPU 上重跑——但须新候选 prereg，不回改本轮，且仍非能力证据。
- 若要接近官方 Tier 1：须提供 LLM agent 运行时 + GPU + API 授权，本仓当前不具备。
- 本轮为 B44 后本地增量，按 §1 攒批待推，未即时推送。
