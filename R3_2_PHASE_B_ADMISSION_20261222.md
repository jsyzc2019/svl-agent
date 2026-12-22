# R3-2 阶段 B 准入决议（①②③，2026-12-22）

> 性质：**治理准入文档**，落实用户 2026-12-22 00:38 GMT+8 裁定「①②③按本仓口径先做」。①域名准入 ②算力预算框架 ③Tier 2 自建 paired 口径。非实验、非能力裁定、非门禁编译。
> 承：`R3_2_FORMAL_CHARTER_20261222.md` → `R3_2_PHASE_A_DESIGN_20261222.md`（含增补 1 源/迁移双侧）→ RSI-Compass 一手核实（`research_rsicompass_20261222/`）。
> 纪律：新增域名须一手实测 + 用户裁定（本文件只做**分层建议**，不擅自加入 allowlist）；预算数字不编造，只给口径与量级；不碰冻结五件套、不翻判定三值、不自封 L3/L5、零实验零出域承诺；终裁权在用户。

---

## ① 域名准入（分层，不 blanket 通过）

本仓正式 allowlist 在册：`arxiv.org` / `api.github.com` / `api.crossref.org` / `api.semanticscholar.org` 等（`prereg_egress_preprints_20261209.json`）。RSI-Compass 依赖三类域，按双通道实测 + 门槛分层如下。证据：`research_rsicompass_20261222/domain_admission/fetch_log.json`（SHA8 `80f35dab`）。

| 域 | 通道实测 | 在 allowlist | 门槛 | 分层结论 |
|---|---|---|---|---|
| `github.com`（网页版） | curl http=200，331956 B，`7e8876cf` | 否（仅 api.github.com 在册） | 无 gated、无 token | **建议加入**（readonly GET），待用户裁定后生效 |
| `raw.githubusercontent.com` | curl http=200，20786 B，`da5d265e` | 否 | 无 gated、无 token | **建议加入**（readonly GET），与已取 README 字节一致 |
| `huggingface.co` | curl 直连 TCP 超时（exit 28，connect=0）；另一通道 http=200 但**确认 gated** | 否 | 须接受 anti-contamination 条款 + `HF_TOKEN` | **有条件、暂不启用**：资产 gated + token 不入仓 + "接受条款"属外部承诺，不由本仓代做 |
| `hf-mirror.com` | curl http=200 | 否 | — | 仅诊断，**不申请加入**（新增域名须单独裁定） |

**负面断言覆盖声明**：huggingface.co "不可达"只在 **curl 直连通道**成立；DNS 解析成功（`2a03:2880:f10c:283:…`），另一通道可达并确认 gated。故不写"huggingface.co 不可达"，而写"直连超时 + 另一通道可达但 gated"，覆盖两种通道、不夸大。

**裁定请求**：是否把 `github.com` + `raw.githubusercontent.com` 加入只读 allowlist（GET + SHA 留痕）？`huggingface.co` 是否维持"暂不启用"（直到用户自行接受条款并提供 token，且 token 仅内存不落盘）？

---

## ② 算力预算框架（按本仓口径，不编造）

本仓**无 GPU 集群、无基准实测历史**，不给精确 GPU·h 数字。RSI-Compass 一手 README 给出各任务默认预算（下表"一手预算"列，均非本仓承诺）。阶段 B 小规模试点按本仓口径只取**量级上界 + 用户体验封顶**：

| 预算项 | 一手预算（RSI-Compass README，非本仓承诺） | 本仓口径试点值（建议，待裁定） | 本仓已证 |
|---|---|---|---|
| 任务对数 | 5 族 × 2（Base/Near） | 先取 **1 对**（如 Dualbrain Harness：CPU-only，成本最低）作 paired 试点 | ❌ 未指定 |
| 每任务调用次数 | 双轨 × 多轮（Tier 1 fresh-run） | 双轨（自改 A / 不自改 B）× 每轨 **≥2 复测**取方差 | ❌ 未实测 |
| 单次硬件 | 多数 1×H100（5h research/2h eval）；Dualbrain/BioAnalysis **CPU-only** | 优先 **CPU-only 族**避开 GPU 依赖 | ❌ 无集群 |
| 单次调用成本 | 双脑单价差文章称 ~95×（二手，不采信） | 按选定模型定价 × token 量，模型与单价由用户指定 | ❌ 未指定 |
| 时间上限 | 2–8h research + 数小时 eval | 墙钟封顶由用户裁定 | ❌ 未裁定 |
| 费用上限 | 本仓无历史值 | 总 API 费用封顶由用户裁定 | ❌ 未裁定 |
| 调用次数上限 | 本仓无历史值 | 总调用封顶由用户裁定（防失控） | ❌ 未裁定 |
| 算力来源 | 外部 API（key 仅内存） | `OPERATING_AUTHORITY.md` §2 已放开外部大模型调用 | ✅ 已放开 |

**三个必裁数**：① benchmark 对象（已定 RSI-Compass）；② 每任务调用次数 + 任务对数；③ 时间/费用/调用次数上限。三者齐备前阶段 B 不启动。CPU-only 族（Dualbrain/BioAnalysis）为避开 GPU 依赖的优先建议，但仍需资产（见① gated 门槛）。

---

## ③ Tier 2 自建 paired 口径（本仓 R3-2 核心命题）

RSI-Compass v0.1 只实测 Tier 0/1，Tier 2（递归双分支 DiD）尚未实测。若选它作主 benchmark，Tier 2 须本仓自建 paired。按本仓"内外循环分离 + 三值守恒 + 双向门控"口径定义：

- **DiD 估计量**：`Δ_RSI = Δ₁ − Δ₀`。其中 control 分支 `R₀ → R₂⁽⁰⁾`（不自改），evolved 分支 `R₁ → R₂⁽¹⁾`（自改）；两分支在**同一 held-out 评测任务**、**相同初始 T_init**、**相同预算**下 fresh-run，只差"研究方法是否改进"一个变量。
- **四分支原始分齐备**（RSI anti-ceiling 约束）：必须同时提供 `P(R₀) / P(R₂⁽⁰⁾) / P(R₁) / P(R₂⁽¹⁾)`，由 `Δ₀/Δ₁/Δ_RSI` 自动计算并核单调性；缺任一分支不得判 eligible。
- **严格单调辅助条件**：`P(R₂⁽¹⁾) > P(R₁) > P(R₀)`（递归能力递增旁证）；不满足则标 evidence_scope，不作能力裁定。
- **held-out 正交**：Tier 2 评测任务须与 Base/Near 迁移距离正交（这是 R3-2 防过拟合的关键——不能在演进见过的题上判能力）。
- **双向门控**（本仓 E1 口径）：迁移侧增益 ≥ X(10pp)、源侧回退 ≤ Y(10pp)、双侧都过者误差/开销增幅 ≤ cap(25%)；阈值 prereg 先锁、阶段 B 前不启用。
- **本仓红线嵌入**：Tier 2 结论**不进 verdict、不翻三值、不自封 L3/L5**；verdict 恒 `GAP_INCONCLUSIVE / l3=false / absolute=false`，终裁权归用户。三角色旁证（Analyst/Synthesizer/Critic）environment-free，不作能力裁定。
- **诚实边界**：DiD 在任务相似时仍可能假阳性；资产 gated 未取、benchmark 未实跑前，本口径为**设计冻结 ≠ 有效**。

---

## ④ 决议状态与诚实边界

| 项 | 状态 |
|---|---|
| ① 域名准入 | github.com/raw.githubusercontent.com 建议加入（待裁定）；huggingface.co 暂不启用（gated+token+条款）；证据 SHA 留痕 |
| ② 算力预算 | 框架 + 量级就位，三个必裁数待用户给定；未编造精确数字 |
| ③ Tier 2 口径 | DiD + 四分支 + 单调 + 正交 + 双向门控 + 红线嵌入，设计冻结完成 |
| 阶段 B 启动 | ❌ 未启动（域名/预算/资产三项未齐） |

- 本轮零实验、零能力数字、零门禁编译、零出域承诺；gated 资产未下载、token 未使用、外部条款未代接受。
- 三值仍 `GAP_INCONCLUSIVE / false / false`，冻结五件套零漂移，六字段固定，终裁权在用户。
