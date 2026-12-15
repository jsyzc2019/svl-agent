# Colombo 深度精研与借鉴报告

> 论文：*Colombo: A Frontier-to-Frontier Autoresearch System for Oracle-Based Optimization*（arXiv:2611.23080v2，Haihan Zhang / Wendao Wu / Chenheng Zhang / Chunyuan Zheng / Yanyi Li / Cong Fang / Haoxuan Li / Zhouchen Lin；v1 2026-11-17，v2 2026-11-28；abs 另见 v3 2026-12-14）
> 代码：[github.com/Colombo-frontier/Colombo_Code](https://github.com/Colombo-frontier/Colombo_Code)（Apache 2.0，仓库约 142MB）
> 借鉴日期：2026-12-15　|　分析版本锁定 **v2**（用户指定；v3 存在但不混入）

---

## 1. 一句话结论

Colombo 把「研究前沿」形式化为一条**复杂度夹逼区间** `L_s(ε,δ;θ) ≤ N*_s(ε,δ;θ) ≤ U_s`：算法改进压低上界 `U`、难例构造抬高下界 `L`，两侧相遇即最优率。驱动它的是两个互补机制——**Self-Organization**（未解缺口→自适应研究纲领）与 **Adversarial Co-Ascent**（算法↔难例互搏）。对本仓真正可借鉴、且尚属真空的，是这条**"双边夹逼→matching 才称最优→bracket 单调收紧"的可证伪判据**；已编译为候选探针 `svagent/complexity_bracket_gate.py`。

---

## 2. 一手取证链（一手/二手分级）

| 证据 | SHA256(前8) | 级别 | 说明 |
|---|---|---|---|
| arXiv abs 页 | `52adf13a` | L0 一手 | 摘要、作者、提交历史、v3 提示 |
| arXiv HTML 全文 | `f079d01a` | L0 一手 | 断点续传完整取得（1.24MB） |
| 论文净化全文 | `3948f9bb` | L0 派生 | WebFetch 转写，逐字锚点以此为准 |
| GitHub README 原文 | `477d9039` | L0 一手 | 代码仓库一手（raw） |
| README 净化版 | `4560bf8b` | L0 派生 | WebFetch 转写 |

**诚实记录**：
- 论文 PDF（7.8MB）经多次断点续传仍因网络超时未完整取得，**残件已删除**，不作为逐字源；逐字分析采用 HTML 原文 + abs + 净化文本三方对拍。
- 代码仓库约 142MB（含 445 setting 的 Atlas 数据），浅克隆与 Git tree API 均因网络超时未完整取回。**代码执行细节留白、不臆造**；机制判定以 README（一手）为准。
- 无二手来源入证据。

---

## 3. 逐字锚点核验（先锁 prereg，后分析）

- **prereg 先锁**：主 prereg `1afa9b81`（19:47:00）、gate prereg `cc12b2e9`（19:49:30），均早于锚点核验与探针编译。
- **锚点 miss 自咬**：prereg 中 C1/C3/C4 的 verbatim 与日期格式按一手真实写法修正（abs 源 + 去 markdown 斜体标记），prereg 不回改，另以 `anchors_final.json`（SHA `8962ad42`）记录修正后锚点。这是取证措辞修正、**非放水、非改判据**。
- 两次把 gate prereg 时间误写到未来（19:56），按真实时钟 19:49:30 修正重算 SHA——如实记录。

**核验结果**：逐字锚点 **10/10**、数字 **8/8**、三自咬 S1/S2/S3 全绿、反例注入判红（非橡皮图章）。

十个一手锚点覆盖：self-organizing AI researcher、前沿=可达保证与不可避免极限的缺口、Self-Organization 缺口→纲领、Adversarial Co-Ascent 互搏、独立评审+Lean 认证、Long-Term Memory 跨 setting、50+ setting、Autopoietic 是**愿景**、"selected candidates alone do not establish either claim"（诚实口径）、README "not a guarantee that a new run will reproduce them"。

---

## 4. 核心机制解读

### 4.1 Complexity Bracket —— 可证伪的研究前沿

论文把每个 setting 冻结为一个 Setting Profile `𝒫_s=(𝖲_s, ℬ_s, ℰ_s)`（规格、边界、证据），其核心是夹逼：

```
L_s(ε,δ;θ) ≤ N*_s(ε,δ;θ) ≤ U_s(ε,δ;θ)
```

三条硬纪律（一手原文）：
- **上界**须覆盖 *whole model class*，**下界**须覆盖 *every admissible algorithm*；"tests against selected candidates alone do not establish either claim"。
- **matching** 才 optimal；差在声明的对数因子内才 near-optimal。
- bracket **单调收紧**：`ℬ_s^(t+1)(η) ⊆ ℬ_s^(t)(η)` 于已证域 `D+`；未认证（provisional）发现保留在 Scientific Memory，**不自动进入 supported bracket**。

### 4.2 Self-Organization —— 三层 inquiry

- **Field 层**：Sensorium 识别 setting、映射边界、定位缺口（Complexity Atlas，445 settings）。
- **Programme 层**：Brain 提出候选率与技术路线、分派子问题、按 reviewed evidence 修订计划（CONTINUE/PAUSE/STEER）。
- **Problem 层**：Cells 调查具体声称、构造、反例、实验。
- 关键：**部分进展与失败尝试同样改变下一次分派**；前沿既是组织依据，又被结果修订。

### 4.3 Adversarial Co-Ascent —— 算法↔难例互搏

- 算法方向：找方法以更少资源解掉候选难例族 `ℋ`。
- 难例方向：找实例暴露候选算法 `A` 的局限。
- 把整族解到低于其下界 → 暴露可利用结构；对算法保证的反例 → 暴露信息使用局限。二者互相供给下一轮精化。

### 4.4 支撑机制与诚实口径

- **独立评审**：LLM reviewers 不参与原始论证，检查正确性、scope、假设一致性、依赖闭合、参数覆盖、潜在反例。
- **Lean 形式化认证**：kernel checking + semantic alignment（形式陈述对齐原声称的假设/量词/参数域/结论）；**自然语言评审 ≠ 形式化证明**，两者 evidentiary status 不同。
- **Scientific Memory**：四库（sources / theorems / algorithm families / hard families），保留 failed attempts、partial results、methodological lessons 及其局限状态。
- **人类审批门**：无论 autonomous / scope-guided 模式，Setting Profile 进入 Brain 前都有 human approval gate。

---

## 5. BIA 严格去重与机制代码化

按 §9h 四环节逐维比对 430 个既有探针：

| Colombo 维度 | BIA 判定 | 依据 |
|---|---|---|
| Self-Organization 证据驱动重规划 | `partially_covered_existing` | `policy_harness_coevo_gate`（ΔV>0 闭环）已覆盖闭环侧面，但缺 bracket 缺口驱动 |
| Adversarial Co-Ascent 双向互搏 | `partially_covered_existing` | `bidirectional_calibration_guard`（双侧）、`policy_harness_coevo_gate`（协同进化）覆盖双向侧面，缺 algorithm↔hardness 逼近平界 |
| Provisional 门控 / evidence-status | `fully_covered_existing` | `borrow_integration_gate`、`goal_provenance_honesty`、KB-R07 已覆盖，不重造 |
| **Complexity Bracket 双边夹逼→optimal** | **`genuine_gap`** | "every admissible algorithm"/"full model class"/"bracket 单调收紧" 组合全仓零命中 |

**机制代码化**（§9c）：编译候选探针 `svagent/complexity_bracket_gate.py`（COMBO）：

- **B1 双边夹逼完整性**：upper+lower 两侧同 regime、覆盖 full class/all algos；单侧/异 regime/selected-candidates-only → flag。
- **B2 matching 判 optimal 的克制**：optimal 仅当 exact；near-optimal 仅当声明对数因子内；未闭合称 optimal、未声明对数因子称 near-optimal → flag。
- **B3 bracket 单调收紧不回退**：新 bracket ⊆ 旧 bracket；provisional 写入、widen 回退 → flag。

- R0–R5 优先级短路、语义枚举、字面串/整数伪装 → flag；六字段固定；flag `COMBO_BRACKET_SCORED` 不自封 GREEN。
- **selfcheck 9/9 判对**（8 反例 + 1 正例），守卫测试 `tests/test_complexity_bracket_gate_20261215.py` **31 项全绿**（含不注册 `_LAZY`、不定义 `live_regression`、AST 静态查无网络/spawn、BIA 真空不复发）。
- **盲区 98/98/98 不变**（上一轮盲区自咬教训已内化：不留定义了却从未被跑到的死入口）。

守卫测试曾暴露三处失败，均查明为**测试断言错误**（把六字段"固定"误作"全 True"——实则 consumed/is_gate_verdict/enters_verdict 恒 False；把合法 bool `True` 误列入伪装反例），修正断言后全绿，**未改探针判据、未放水**。

---

## 6. 诚实边界（不可越过）

1. 论文 **50+ settings / 56 works / optimal rates 均为作者自报**，按 KB-RSI07 折价；README 明示 "reported research outcomes, rather than a guarantee that a new run will reproduce them"。
2. **Autopoietic Science 是愿景**（原文 "the vision of a scientific process whose validated advances continually renew…"），非已证明结论；不可据此宣称本仓或该系统已实现自创生科学。
3. 自然语言独立评审 ≠ Lean 形式化证明；两者证据地位不同。
4. 本探针**只判声明结构诚实**，不证明 Colombo 系统真实有效、不证明本仓能力真实提升（KB-R07 自洽≠有效、KB-META01 存在≠有效）。
5. 代码执行细节因大仓/网络留白、未臆造；分析锁 v2，v3 存在但不混入。
6. **不碰冻结五件套、不翻三值六字段、不自封 L3/L5、不进 verdict/门禁**；候选探针不注册 `_LAZY`；终裁权在用户。

---

## 7. 与本仓北极星的关联

Colombo 的 Self-Organization（缺口驱动重规划）、Adversarial Co-Ascent（对抗互搏）、Scientific Memory（经验跨 setting 复用）与本仓"自学习→自进化→自组织"北极星高度同构；本仓已有 `policy_harness_coevo_gate`、`feedback_compounding_probe`、`borrow_integration_gate` 等覆盖多侧。本次真正补上的一环是**"研究前沿推进的可证伪 bracket 纪律"**——它把"我们改进了/匹配了/最优了"的声称，编译成会拦的动作，防止单侧外推与未闭合夸称。这与本仓"判定不可自封、证据链、自洽≠有效"的治理哲学一致。

---

*证据目录：`research_colombo_20261215/`（prereg / gate_prereg / anchors_final / result / downloads）。候选探针代码化 ≠ 落盘采用（§9c）；是否采用由用户终裁。*
