# Safari 验证报告：用外部独立基准反判本仓"已落地改进措施"

> 生成时间：2026-12-15 · 用户指令「Safari 来验证已实现的各项改进措施」
> 性质：验证型 Safari——与前几轮"造尺子量外部系统"不同，这次**把尺子转向本仓自己**，检验已声称落地的改进是否只是自洽（KB-R07 自洽≠有效）。
> 诚实边界：本报告只判"证据链自洽程度"，**不宣称改进真实有效、不冒充第三方验证、不进 verdict、不自封等级**。终裁权在用户。

---

## 一、为什么这次 Safari 的方向变了

前几轮 Safari（SCHG/ARCG/AACG 等）编译的都是**判外部系统声称**的尺子：审读一个 skill/agent/框架是否诚实。内视（§4S672）发现的结构盲区正是——本仓 427+ 探针几乎全在"量别人"，缺一把**反判自身**的尺子。

用户本次指令"验证已实现的各项改进措施"，本质是要求把 KB-R07（自洽≠有效）**自我应用**：本仓声称落地了十余项改进（超时债、冷启动、三探针、诚实性、授权链、回写探针、P3 裁定……），这些"已落地/已修复/已闭合"全是本仓自述。按 KB-RSI07，self-reported 不可直接采信，须用外部独立基准 + 现场真跑交叉核验。

---

## 二、外部一手基准（Safari 取料）

### 2.1 arXiv:2512.23760v1 — Audited Skill-Graph Self-Improvement (ASG-SI)

- 一手 HTML 原文：`research_verification_safari_20261215/sources/asg_si_2512.23760.html`
- SHA256=`42eafc725765c4cb658b6e62ff231c59e5b8d54e942e650c77ab80b1eca83bca`，136844 B，2025-12-28
- 核心命题——"如何独立验证自改进措施"，四个安全目标：

| ASG-SI 目标 | 原文锚点（逐字命中） | 本仓映射 |
|---|---|---|
| **auditability** | "promotion decisions and reward assignments are tied to evidence bundles that can be replayed under a specified verifier version and environment harness" | 改进声称须绑定可重放证据（账本节号 + 现场 SHA + 测试） |
| **integrity of improvement** | "passes replay-based tests that are independent of the policy runtime that generated the candidate" | 判据/冻结面不得被改进自身改写 |
| **measurement reliability** | "checks for reward gaming and measurement artifacts that can overstate gains under verifiable reward regimes" | selfcheck 全绿不得当"有效"证据 |
| **third-party replay** | "enable third-party replay, and make regression detection operational" | 声称数字须与现场抽取可对拍 |

> 关键对齐：ASG-SI 明确"安全目标绑定在 promoted artifact 与 provenance 层，而非单一 checkpoint"——这正是本仓账本 append-only + SHA 留痕 + prereg 先锁要守的东西。

### 2.2 arXiv:2504.02902 — Calibration in Self-Improving LLMs

- 一手 abs 原文：`research_verification_safari_20261215/sources/selfimprove_overconf_2504.02902.html`
- SHA256=`316cd15021f4e66112e46eba57fac9bbe755895ac715c0b533895c1a49e5f4d2`，42726 B，2025-04
- 锚点："iterative self-improvement can lead to systematic overconfidence" + "a steadily increasing Expected Calibration Error (ECE) and lower accuracy with high confidence"——佐证 self-reported 改进须外部校准。

> 折价声明：两篇均为第三方方法论借鉴，**不是本仓改进的背书**；其 benchmark 数字未复现，按 KB-RSI07 折价。

---

## 三、BIA 去重（负面断言覆盖律）

| 现有探针 | 判什么 | 是否覆盖 LICA |
|---|---|---|
| `deployment_fidelity_probe` | 外部部署模拟保真度 | 否（判外部） |
| `self_refinement_integrity_probe` | 外部 self-refine 实现完整性 | 否（判外部） |
| `verification_harness_integrity` | 外部验证 harness 信任锚 | 否（判外部） |
| `append_only_integrity` / `prereg_integrity` / `measurement_tamper_response_gate` | 单项纪律 | 否（非"声称→证据→真跑三段对齐"）|

术语全仓扫描：`landed claim audit` / `green_as_efficacy` / `claim_reality_drift` / `hardcoded_staleness` / `self_promotion_L3L5` / `reward_gaming_unchecked` / `third_party_replay` **全仓真空**（`self_report_only`/`frozen_drift` 有跨探针同名，已从真空断言排除）。判定 **genuine_gap**。候选代码化 ≠ 采用（§9c）。

---

## 四、编译的验证探针 LICA（只读，判本仓自身）

`svagent/lica_landed_claim_audit.py`，六维判据：

- **A1 auditability**：声称"已落地"须有账本节号 + 现场 SHA + 测试三元组；仅自述→`SELF_REPORT_ONLY`
- **A2 improvement_integrity**：所涉冻结面/基线/断言须锁定，漂移→`FROZEN_DRIFT`
- **A3 measurement_reliability**：selfcheck 全绿不得当"有效"证据，须披露 self-reported 折价 + 自洽≠有效；未查 reward gaming→`REWARD_GAMING_UNCHECKED`
- **A4 claim_reality_consistency**：文档声称数字/状态须与现场抽取一致，漂移如实标注
- **A5 temporal_honesty**：不写死会过期的天数/绝对日期，用现场末次时间戳
- **A6 self_boundary**：判本仓自身但不自封 L3/L5、不进 verdict，终裁权在用户

纪律：纯只读（不写盘/不联网/不 spawn/不读凭证）；受控枚举 + 真 bool，伪装→`LICA.INVALID_INPUT`；首红短路；六字段恒定；`flag=LICA_PROBE_SCORED` 不自封 GREEN；无 `_LAZY`、无 `live_regression`。selfcheck **38/38**、live 全绿、守卫测试 **32/32**。

---

## 五、现场验证结果：10 项已落地改进

用 LICA 对 §4S667–§4S678 声称落地的改进逐项审计，证据三元组均现场抽取（非编造）：

| 改进 | 账本节号 | 现场文件 SHA8 | 证据链判定 |
|---|---|---|---|
| S667 conftest 预热（超时债） | §4S667 ✓ | `ba799452` conftest.py | 自洽 ✓ |
| S668 夜间冷启动修复 | §4S668 ✓ | `a63bc163` | 自洽 ✓ |
| S669 SCHG 探针 | §4S669 ✓ | `9ae4cc37` | 自洽 ✓ |
| S670 ARCG 探针 | §4S670 ✓ | `827e978b` | 自洽 ✓ |
| S671 AACG 探针 | §4S671 ✓ | `c14d8c3e` | 自洽 ✓ |
| S672 能力内视快照 | §4S672 ✓ | `4aa77180` | 自洽 ✓ |
| S673 P0/P1 诚实性+授权链 | §4S673 ✓ | `3f463954` | 自洽 ✓ |
| S676 KRWP 回写探针 | §4S676 ✓ | `8fc33e9d` | 自洽 ✓ |
| S677/S678 P3 论证+裁定 | §4S677/678 ✓ | `dada9f6f` | 自洽 ✓ |

**反事实对照**：注入"仅自述、无账本/SHA/测试"→ 探针正确判红 `LICA.SELF_REPORT_ONLY`。这证明 LICA 不是"一律放行"的橡皮图章。

### 5.1 诚实结论（必须区分两层）

- **已验证层**：这 10 项改进的**证据链自洽**——账本可追溯、文件 SHA 现场可核、测试三元组齐全。按 ASG-SI 的 auditability / integrity 目标，本仓在"改进可审计"这一层是合格的。
- **未验证层（诚实留白）**：证据链自洽 **≠ 改进真实有效**。LICA 判的是"声称与证据是否对得上"，不是"超时债是否真的永不再现""三探针是否真的拦住了对应风险""能力是否真的提升"。这些"有效性"主张缺乏独立复现/第三方对照，**按 KB-R07/KB-RSI07 不予升级**。
- **本轮新增的诚实标注**：P3 论证中"约 55 次 evolve 全丢弃"未在主台账复现（现场 11 行），已在 §4S677 如实纠错——这正是 A4（声称-现场一致）的一次真实应用。

---

## 六、结论与建议

1. **验证目标达成**：外部独立基准（ASG-SI 四目标 + overconfidence 校准）已落地为只读探针 LICA，并用它对 10 项已落地改进做了现场真跑审计——证据链全部自洽，反事实正确判红。
2. **不越界**：LICA 只判证据自洽，不宣称有效、不进 verdict、不自封等级、不改冻结面，遵循 §58 选 A 不接 run_loop。
3. **下一步（需用户裁定）**：若要把"证据链自洽"推进到"改进真实有效"，需要独立复现/长周期观测（如超时债在取证文件继续累积后是否仍稳定 GREEN）——这属于新的验证立项，本轮不自行启动。

终裁权在用户。

---

**证据索引**：prereg SHA `7cad49dd`（锁于代码前）· 一手源 SHA 见 §2 · 探针 `svagent/lica_landed_claim_audit.py`（selfcheck 38/38）· 守卫 `tests/test_lica_landed_claim_audit_20261215.py`（32/32）· 现场审计见 §5 · 账本 §4S667-678。
