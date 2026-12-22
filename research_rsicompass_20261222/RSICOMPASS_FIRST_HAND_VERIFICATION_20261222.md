# RSI-Compass 一手核实报告（2026-12-22）

> 性质：**benchmark 准入的一手核实**，服务于 R3-2 阶段 B 选型；非能力裁定、非实验、非门禁编译。用户 2026-12-22 00:34 GMT+8 裁定「RSI-Compass 先核实一手依据」。
> 一手源：arXiv:2612.18769v1（2026-12-11）+ GitHub `hypervolve-ai/rsi-compass`（main 分支 README / docs/design/leaderboard.md）。原始字节 SHA 见 `sources.json`（SHA8 `4ab6051e`），20/20 锚点本地字节回验通过。
> 纪律：只核机制存在性与可达性，**不采信论文/文章任何能力数字**；github.com 网页版与 huggingface.co 不在本仓正式 allowlist（仅 `api.github.com`/`arxiv.org` 在册）→ 准入 #4 须用户裁定；不碰冻结五件套、不翻判定三值、零实验零门禁编译；终裁权在用户。

---

## 0. 一句话结论

**RSI-Compass 的机制设计与本仓 R3-2 高度同构，一手证据充分；但有一个必须诚实标注的落差：其 v0.1 只实测了 Tier 0（研究）与 Tier 1（自改进 near-transfer），Tier 2（递归自改进双分支 DiD）尚为「设计已备、实证未跑」。** 这恰好对应本仓 R3-2 最想验的「递归能力增长」命题——若选它作主 benchmark，Tier 2 部分仍需本仓自建 paired 对照，与本仓既有 OOD paired 设计方向一致。

---

## 1. 一手源清单（SHA 留痕）

| 源 | URL | sha256 | bytes | 角色 |
|---|---|---|---|---|
| GitHub README | `raw.githubusercontent.com/hypervolve-ai/rsi-compass/main/README.md` | `da5d265e4f370e10…` | 20786 | 框架总览、任务表、Tier 定义 |
| Leaderboard 设计 | `…/main/docs/design/leaderboard.md` | `7109a7dd67eb80c2…` | 9593 | Tier 0/1/2 精确定义、DiD 公式、准入闸门 |
| arXiv abs | `arxiv.org/abs/2612.18769` | `d9e46d6848e0cc7e…` | 44508 | 题名/作者/摘要/日期 |
| arXiv full | `arxiv.org/html/2612.18769` | `b481181569a5c940…` | 443985 | 全文机制 |

论文：*RSI-Compass: An Extensible Framework for Evaluating Autonomous Research, Self-Improvement, and Recursive Self-Improvement*，Lucian Gu 等 13 作者，arXiv:2612.18769v1，2026-12-11，cs.AI。仓库 Apache-2.0，论文 CC BY 4.0。

---

## 2. 三层评测设计（一手精确定义）

研究系统形式化为 `R = (M_R, H_R, M_mem)`（模型 / harness / 记忆），目标系统 `T`。

| Tier | 名称 | 一手定义 | 与本仓 R3-2 的关系 |
|---|---|---|---|
| **Tier 0** | Research（0 阶） | 冻结研究系统 R₀ 在 5 族 10 任务上独立交付目标 T 的原生分数 | 对应「内循环产物」，非能力增量 |
| **Tier 1** | Self-Improvement（1 阶） | 每族 Base 任务（进化源）配同族 Near 任务；从**相同初始 T_init、相同预算** fresh-run 测 `Δ_self`(Base→Base) 与 `Δ_near`(Base→Near) | **直接对应本仓「自改 vs 不自改等预算双轨 + 源/迁移双侧」**；fresh-run 从统一起点 = 本仓「防把继承旧成果误认为能力提升」 |
| **Tier 2** | Recursive SI（2 阶） | 双分支 DiD：control 分支 `R₀→R₂⁽⁰⁾` 与 evolved 分支 `R₁→R₂⁽¹⁾` 在 **held-out 评测任务（与 Base/Near 迁移距离正交）** 上的 `Δ_RSI = Δ₁ − Δ₀`；附加严格单调 `P(R₂⁽¹⁾) > P(R₁) > P(R₀)` | **直接对应本仓「内循环产物 vs 外循环能力分离，A−B 才算增量」+ 三值守恒纪律** |

---

## 3. 与本仓 A1 五条准入逐条核验

| 准入 | 判定 | 一手依据 |
|---|---|---|
| ① 真实 held-out 非合成 | ✅ | 10 项任务均真实数据集（GSM8K / MATH-500 / Decision20K / Mixed40K / ProteinGym / BrowseComp-Plus / WebArena-Verified / BioMysteryBench / BiomniBench-DA），hidden cases + 独立 scoring/audit |
| ② 同机制 OOD + 源/迁移配对 | ✅ | 5 族各配 Base(`Task B`)/Near(`Task N`)；Tier 2 held-out 明确「orthogonal to Base/Near transfer distance」；Near 改变 scale/difficulty/grounding |
| ③ paired 双侧可测（源/迁移 + 资源） | ✅ | 连续量齐备：`paired_accuracy_gain` / `paired_score_gain` / `two_block_mean`(0–100) / Spearman×100 / `cost_adjusted_success`(0–1，除以 cost-coefficient cap 2.0/1.1) |
| ④ allowlist 可达 | ⚠️ **须裁定** | 代码/文档在 github.com 与 arxiv.org；**gated HF 资产 `hypervolve-ai/rsi-compass-assets` 需接受 anti-contamination 条款下载**，huggingface.co 不在本仓正式 allowlist（仅 api.github.com/arxiv.org）。新增域名须一手实测 + 用户裁定（`OPERATING_AUTHORITY.md` §3 第 5 条） |
| ⑤ 演进全程不可见强制 | ✅（部分依赖配置） | 隔离容器 + Squid allowlisting + Unix-socket model metering + 冻结 Rₖ + gated 隐藏集 + SHA-256 校验资产；Tier 2 held-out 正交设计。Harbor 0.26.0 执行层 |

---

## 4. 诚实边界（必须保留）

1. **Tier 2 未实测**：一手 README/设计文档/Abstract 一致显示 v0.1 已完成 Tier 0 摸底与 Tier 1 近迁移（文章称 15 组近迁移 13 组正迁移），但 Tier 2 递归双分支 DiD「proposed controlled test … has not yet been evaluated」。本仓若选它，Tier 2 需自建——这既是落差也是与本仓 OOD paired 设计的契合点。
2. **数字不采信**：13/15 正迁移、MATH-500 45.20→55.20、JEV +8.27/−2.82、双脑成本 95 倍单价差等均为论文/二手结果，**仅作选型背景，不采信为本仓能力证据**。
3. **规模与算力门槛**：多数任务 1×H100、2–8h research + 数小时 eval；本仓无 GPU 集群、无基准实测历史。阶段 B 算力预算（任务对数/调用次数/上限）仍未裁定，须用户给定。
4. **自洽 ≠ 有效**：本轮只核实机制存在性与一手可达性，**不等于**本仓阈值化门槛（X=10pp/Y=10pp/cap=25%）在真实任务上有效；设计冻结 ≠ 能力有效。
5. **三源不同域**：RSI-Compass 聚焦「AI 研究系统自改进」评测，与本仓「Agent 治理」是方法论同构，不声称能力等同。

---

## 5. 对勾结论（供清单同步）

- RSI-Compass 一手核实：**通过（机制与可达性）**，准入 1✅ 2✅ 3✅ 4⚠️须裁定域名 5✅。
- 关键落差：**Tier 2 未实测，须本仓自建 paired**。
- 用户已指定为主 benchmark 候选 → 清单 §1 该项标 `[x]`；新增域名裁定与算力预算仍待用户给定（§2/§3 未齐备，阶段 B 不启动）。
