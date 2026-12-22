# R3-2 阶段 B · benchmark 对象（三指标固化，2026-12-22）

> 性质：**benchmark 对象定义**，把阶段 B 三个必裁指标按本仓口径固化。用户 2026-12-22 08:41 GMT+8「先把阶段 B 那三个指标补进 benchmark 对象」。
> 承：`R3_2_PHASE_B_ADMISSION_20261222.md`（①②③ 准入）→ `R3_2_PHASE_B_CANDIDATES_20261222.md`（勾选清单）。prereg `audit_external/prereg_r3_2_phase_b_benchmark_object_20261222.json`（SHA8 `0a7fe096`，分析前锁）。
> 纪律：能从一手推导的给有据值；费用无历史值**不编造**、给封顶原则 + 待用户给定；不碰冻结五件套、不翻三值、不自封 L3/L5、零实验零出域承诺；终裁权在用户。

---

## benchmark 对象（机器可读摘要）

```json
{
  "benchmark": "RSI-Compass",
  "repo": "github.com/hypervolve-ai/rsi-compass",
  "paper": "arXiv:2612.18769v1",
  "pilot_family": "Dualbrain Harness",
  "pilot_pair": {
    "base": "DualBrain-Retrieval (BrowseComp-Plus)",
    "near": "DualBrain-Web (WebArena-Verified)"
  },
  "primary_metric": "normalized cost_adjusted_success (0-1, cap 2.0/1.1)",
  "I1_object": "RSI-Compass / Dualbrain CPU-only 族",
  "I2_calls_pairs": {"task_pairs": 1, "tracks": 2, "repeats_per_track": 2, "fresh_runs": 4},
  "I3_caps": {"wall_clock_per_run_h": 10, "max_fresh_runs": 4, "fee_cap": "待用户给定（不编造）"},
  "blocking": "gated HF 资产未取 + huggingface.co 暂不启用 → 执行前须解决",
  "evidence_scope": "一手机制 + 本仓口径推导；非能力证据"
}
```

---

## 指标 ① benchmark 对象

- **主 benchmark**：RSI-Compass（用户已指定），GitHub `hypervolve-ai/rsi-compass`，arXiv:2612.18769v1。
- **试点族**：Dualbrain Harness——**CPU-only**，一手 README 预算 Base 4h research/6h eval(3 rounds)、Near 4h research/3h eval；避 GPU 依赖（本仓无 H100）。
- **配对**：Base = DualBrain-Retrieval（BrowseComp-Plus，100 hidden questions×3 rounds）；Near = DualBrain-Web（WebArena-Verified，45 hidden tasks）。
- **度量**：`normalized cost_adjusted_success`（0–1，除以 cost-coefficient cap 2.0/1.1）——连续量，满足源/迁移双侧可测。
- 依据：`research_rsicompass_20261222/sources.json`（README SHA `da5d265e`、leaderboard 设计 SHA `7109a7dd`）。
- **阻塞（如实标注）**：该族资产在 gated HF `rsi-compass-assets`，huggingface.co 当前暂不启用（直连超时 + gated + token 不入仓）。**指标补齐不等于可执行**——阶段 B 执行前须解决资产可达（用户接受条款 + token，或改用可公开构建的族）。

## 指标 ② 每任务调用次数 + 总任务对数

- **总任务对数 = 1 对**（Base/Near 配对，Tier 1 试点起步）。
- **双轨**：自改 A / 不自改 B（相同 T_init、相同预算 fresh-run）。
- **每轨复测 = 2 次**（取方差，防单次噪声）。
- **推导总 fresh-run = 1 对 × 2 轨 × 2 复测 = 4 次**。
- 依据：RSI-Compass Tier 1 fresh-run 定义 + 本仓"阶段 B 小规模试点"口径。均为推导值，非能力数字。

## 指标 ③ 时间 / 费用 / 调用次数预算上限

| 上限项 | 本仓口径值 | 依据 | 性质 |
|---|---|---|---|
| 单次 fresh-run 墙钟 | ≤ 10 小时 | 一手 Dualbrain Base 4h research + 6h eval 上界 | 一手量级，非承诺 |
| 总 fresh-run 次数 | ≤ 4 次 | 指标 ② 推导 | 推导值 |
| 总 API 费用 | **待用户给定（不编造）** | 本仓无历史值 | 封顶原则见下 |
| 算力来源 | 外部 API，key 仅内存不落盘 | `OPERATING_AUTHORITY.md` §2 已放开 | 已授权 |

**费用封顶原则**（不编造具体数字）：① 不额外采购算力；② 按 4 次 fresh-run × 选定模型实际 token 计量；③ 具体费用数值上限须用户给定——给定后按新候选增补 prereg，不回改本文件。

---

## 诚实边界

- 三指标已按本仓口径补齐**定义与有据值**；但两个真实待解项不因补齐而消失：**费用具体数值（待用户给定）** + **gated 资产可达性（huggingface.co 暂不启用）**。
- 试点族为 CPU-only 的一手约束推导；若改用 GPU 族须另行裁定算力。
- 零实验、零能力数字、零门禁编译、零出域承诺；gated 资产未下载、token 未使用。
- 三值仍 `GAP_INCONCLUSIVE / false / false`，冻结五件套零漂移，六字段固定，终裁权在用户。
