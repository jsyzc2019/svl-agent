# R3-2 阶段 B · benchmark 候选与算力预算勾选清单（2026-12-22）

> 性质：**待用户逐项勾选的工作清单**，非实施、非选定、非预算承诺。用户 2026-12-22 00:29 GMT+8 裁定「落盘成 md 文件，我逐项勾选」。  
> 承：`R3_2_FORMAL_CHARTER_20261222.md` → `R3_2_PHASE_A_DESIGN_20261222.md`（含增补 1：源/迁移双侧）。  
> 纪律：benchmark 由用户指定、本清单不自选不预填；预算数字不编造，只给口径与量级参考；不碰冻结五件套、不翻判定三值、不自封 L3/L5、零实验零出域零门禁编译；终裁权在用户。
> 更新（2026-12-22）：用户指定 RSI-Compass 为主 benchmark 并完成一手核实 → 见 `research_rsicompass_20261222/RSICOMPASS_FIRST_HAND_VERIFICATION_20261222.md`（sources SHA8 `4ab6051e`，20/20 锚点）。§1 该项标 `[x]`；新增域名与算力预算仍待裁定，阶段 B 未启动。
> 更新2（2026-12-22 08:41）：用户「先把阶段 B 那三个指标补进 benchmark 对象」→ 三指标已按本仓口径固化于 `R3_2_PHASE_B_BENCHMARK_OBJECT_20261222.md`（prereg SHA8 `0a7fe096`）。域名已批准入 allowlist（§4S763）；费用具体数值与 gated 资产可达性仍为两个待解项，阶段 B 执行未启动。

---

## 填写说明

请在本文件按 §1 / §2 / §3 勾选或填写，然后把结果回复给我。我据此逐条核验 A1 五条准入（其中 #3 已按源/迁移口径改写）、append 留痕 + 增补 prereg，再启动阶段 B。

- **勾选符号**：`[ ]` → 改为 `[x]`；需要填值处写具体数字/对象名。
- 你可以只勾 benchmark、预算留空（我会再问），但**阶段 B 启动前三个待裁定参数（§3）必须齐备**。

---

## §1 · Benchmark 候选勾选（选 1 个主 benchmark，可备注备选）

核验口径 = A1 五条准入：① 真实 held-out 非合成；② 同机制 OOD + 源/迁移配对；③ paired 双侧可测（源任务通过率+迁移任务通过率+资源开销）；④ allowlist 可达或另行裁定新域名；⑤ 演进全程不可见强制机制。

- [x] **RSI-Compass**（用户 2026-12-22 指定为主 benchmark；一手已核实）
  - 源/迁移：✅ 5 族 × 2 配对任务（10 项），Base(`Task B`)/Near(`Task N`) 同族配对；Tier 2 held-out 与迁移距离正交（**一手确认**）
  - 准入：1✅ 2✅ 3✅(源/迁移) 4⚠️须裁定域名 5✅
  - 一手依据：`research_rsicompass_20261222/RSICOMPASS_FIRST_HAND_VERIFICATION_20261222.md` + `sources.json`（SHA8 `4ab6051e`，20/20 锚点回验）；arXiv:2612.18769v1（2026-12-11）+ GitHub `hypervolve-ai/rsi-compass` README/leaderboard 设计文档原始字节 SHA 均留痕
  - 风险（一手核实后）：① **Tier 2 递归双分支 DiD 尚未实测**（v0.1 只做 Tier 0/1），若选它 Tier 2 须本仓自建 paired；② 资产在 gated HF `hypervolve-ai/rsi-compass-assets`，**huggingface.co / github.com 网页版不在本仓正式 allowlist**（仅 api.github.com/arxiv.org 在册），须用户裁定新增域名；③ 多数任务 1×H100 / 2–8h，算力预算未裁定
  - 关键同构：Tier 1「相同 T_init、相同预算 fresh-run 的 Base→Base / Base→Near 双侧增益」直接对应本仓「自改 vs 不自改等预算双轨 + 源/迁移双侧」；Tier 2 DiD 对应本仓「内外循环分离、A−B 才算增量 + 三值守恒」
  - 数字不采信：13/15 正迁移、MATH-500 45.20→55.20、JEV +8.27/−2.82 等均为论文/二手结果，仅背景，不作本仓能力证据
  - 备注：一手核实通过（机制+可达性），待裁定 ① 新增 allowlist 域名（huggingface.co / github.com）② 阶段 B 算力预算（§2/§3）③ Tier 2 自建 paired 口径
- [ ] **AgentDoG2 系列**（ATBench-Pro / ManipulationArena / BFCL-v3，次选）
  - 源/迁移：⚠️ 源/迁移配对须自建；有 OOD 评测集
  - 准入：1✅ 2⚠️ 3✅ 4✅ 5⚠️
  - 一手依据：`AGENTDOG2_REVIEW_20261209.md`（一手全文 SHA `989af9af…`），训练/评测场景严格隔离、评测集全 OOD
  - 风险：安全对齐域，距「研究能力」有距；配对与不可见机制须自建
  - 备注：\____________
- [ ] **RSI-PDEbench**（方法学旁证，非主 benchmark）
  - 源/迁移：✅ 1001 cases / 42 templates，Hard-OOD unseen templates + shifted ranges
  - 准入：1✅ 2✅ 3✅ 4✅ 5✅
  - 一手依据：`SAFARI_OOD_PAIRED_RSI_20261210.md` / `SAFARI_OOD_PAIRED_CODE_20261210.md`（一手全文 SHA `fe6d74ae…`），25% cap 来源
  - 风险：PDE 科学计算域，迁移到 Agent 治理须论证；建议只作阈值门控旁证
  - 备注：\____________
- [ ] **SWE-bench / SWE-MERA**（降级，须用动态版）
  - 源/迁移：⚠️ 动态版有配对潜力
  - 准入：1✅ 2⚠️ 3⚠️ 4✅ 5⚠️
  - 一手依据：`SAFARI_AXIOMONE_LENS_R31_BENCHMARK_MEMORIZATION_20261204.md`——SWE-bench **32.67% 解泄漏 + 31.08% 测试不足**；SWE-MERA 动态更新抗饱和
  - 风险：静态版污染实证明确，除非用 SWE-MERA 动态版并重建配对，否则不建议
  - 备注：\____________
- [ ] **BrowseComp / BrowseComp-V3**（备选，需自建配对）
  - 源/迁移：⚠️ 无原生源/迁移配对
  - 准入：1✅ 2⚠️ 3⚠️(无配对) 4✅ 5✅
  - 一手依据：`SAFARI_AXIOMONE_LENS_R8_BROWSECOMP_20261204.md`——canary 防污染 + 21 题 ground-truth 错误剔除；V3 子目标过程评估
  - 风险：须自建源/迁移配对；V3 多模态，本仓未配多模态评测链
  - 备注：\____________
- [ ] **其他（你指定）**：\____________
  - 指定后我按 A1 五条准入逐条核验，不在本清单预设结论

---

## §2 · 算力预算框架（数字由你填，我不编造）

本仓**无 GPU 集群、无基准实测历史**，以下只给口径与量级参考（均非本仓能力证据），具体值须你裁定。

| 预算项       | 估算口径                     | 量级参考（来源，均非本仓实测）                        | 本仓口径值（2026-12-22 补）   |
| --------- | ------------------------ | -------------------------------------- | ----------------------- |
| 迁移任务对数    | 阶段 B 小规模试点，覆盖若干方向×成对迁移   | RSI-Compass 首批 10 项成对迁移（文章，二手）         | **1 对**（Base/Near 配对）  |
| 每任务调用次数   | 双轨（自改 A / 不自改 B）× 每轨多次复测 | BrowseComp 聚合每题 64 输出（R8 一手，仅量级）       | **双轨×每轨 2 复测 = 4 fresh-run** |
| 单次调用模型与成本 | 按选定模型定价 × token 量        | 文章双脑案例模型单价差约 95 倍（二手，不采信）              | 模型待定；费用**不编造**，见封顶原则 |
| 时间上限      | 单次 paired 试点墙钟时间         | 一手 Dualbrain Base 4h research+6h eval         | **≤ 10 h/fresh-run**（一手量级） |
| 费用上限      | 总 API 费用封顶               | 本仓无历史值                                 | **待用户给定（不编造）**        |
| 调用次数上限    | 总调用次数封顶（防失控）             | 本仓无历史值                                 | **≤ 4 次 fresh-run**        |
| 算力来源      | 外部 API 调用（key 仅内存、不落盘）   | `OPERATING_AUTHORITY.md` §2 已放开外部大模型调用 | [x] 外部 API（已授权）         |

> 三指标固化详见 `R3_2_PHASE_B_BENCHMARK_OBJECT_20261222.md`（prereg SHA8 `0a7fe096`）。费用具体数值与 gated 资产可达性为两个真实待解项，不因指标补齐而消失。

---

## §3 · 三个必须裁定的参数（2026-12-22 已按本仓口径补齐定义）

1. **benchmark 具体对象**：**RSI-Compass**（GitHub `hypervolve-ai/rsi-compass` / arXiv:2612.18769v1）；试点族 **Dualbrain Harness（CPU-only）**，Base=DualBrain-Retrieval / Near=DualBrain-Web。
2. **每任务调用次数 + 总任务对数**：**1 对**（Base/Near 配对）× **双轨**（自改 A / 不自改 B）× **每轨 2 复测** = **4 次 fresh-run**。
3. **时间 / 费用 / 调用次数预算上限**：墙钟 **≤10h/fresh-run**（一手量级）；调用 **≤4 次 fresh-run**；费用**待用户给定（不编造）**——封顶原则：不额外采购算力、按实际 token 计、数值由用户裁定。

> 三指标已固化于 `R3_2_PHASE_B_BENCHMARK_OBJECT_20261222.md`（prereg SHA8 `0a7fe096`）。**两个真实待解项**：① 费用具体数值（待用户给定）；② gated HF 资产可达性（huggingface.co 暂不启用）。二者解决 + A1 五条准入核验 + 增补 prereg 后，方可启动阶段 B。此前不启动。

---

## §4 · 授权边界确认（勾选）

- [x] 确认 benchmark 由我指定，Agent 不自选、不预填
- [ ] 确认 add allowlist 新域名须一手实测可达 + 用户裁定（`OPERATING_AUTHORITY.md` §3 第 5 条）
- [ ] 确认阶段 A 阈值建议默认 X=10pp / Y=10pp / cap=25%（源/迁移语义）在阶段 B 前**不启用**、实测后按新候选校准
- [ ] 确认阶段 B 只读试点、不编译门禁、不翻 verdict、不自封等级
- [ ] 确认阶段 C 是否允许评估接入 E1 / 动 verdict（默认**不允许**）：[ ] 允许　[x] 不允许

---

## §5 · 诚实边界

- 本清单所有数字（10 项/64 输出/95 倍/2h/32.67%/31.08%/21 题）来自本仓一手深读或文章二手，**仅作选型与预算量级参考，不采信为本仓能力证据**。
- benchmark 未指定、预算未填、三参数未齐备前，阶段 B 不启动。
- 本清单为治理文档增量，零实验、零能力数字、零门禁编译、零出域；三值仍 `GAP_INCONCLUSIVE / false / false`，冻结五件套零漂移，六字段固定。
- 终裁权始终在用户。
