# EviMem 深读报告（arXiv:2612.27408v1）

> 精研日期 2026-12-20｜Safari 一轮「去 Safari」｜一手源见本目录 downloads/ 与逐字文本（SHA256 留痕于 sources.json）
> 立场：**只借结构纪律，不背书实验数字**。单一 benchmark / 单一 backbone / 无外部站点验证 / retrospective support ≠ clinical evidence or causal effects，按 KB-RSI07 折价，仅作"该设计声称什么"的一手断言记录。

## 1. 论文主张（一手锚定）

题目《Experience Is Not Evidence: Toward Evidence-Governed Memory for Clinical Diagnostic Agents》，Zijian Xu 等 6 人，2026-12-16 提交，ICHI 2027 录用。核心问题：自进化临床 Agent 把已完成的患者案例经验存入记忆并跨患者复用，但**经验被存储或检索，并不等于它有权指导后续患者**。

> "experience is not evidence, and a case-derived lesson does not earn authority to guide subsequent patients merely because it can be stored or retrieved."

EviMem 的解法：把案例级经验形成（case-level experience formation）与跨患者复用资格认定（cross-patient reuse qualification）分离。每个候选记忆在**患者不相交的合格队列**上，以**配对、对照式问诊**（有记忆臂 vs 无记忆臂，同初始观测、同问题预算）比较诊断结果，据 Reuse Evidence Profile 判为 Active / Insufficient / Withheld；只有 Active 进入可部署库。inference 时只有 applicable 的 Active 记忆可参与，且须过冻结阈值，最终诊断仍锚定当前患者观测。

> 边界声明：本探针只借**证据治理的结构纪律**，不采信 Accuracy 61.87%/+5.80pp、250→1000 cases 52.3%→57.2% 等数字，不把它当本仓能力证据；论文自己的 Limitations 明确这些只在一个 benchmark 上、且回顾性支持≠临床证据/因果效应。

## 2. 六维结构纪律（本轮采纳为候选探针骨架）

逐字锚点出自 ABS_2612.27408.txt / FULL_TEXT.txt（见 anchors_final.json，20/20 命中；prereg.json SHA e15661ca，编译前锁）。

| 维度 | 一手依据（逐字短语） | 纪律内核 | 失败模式 |
|---|---|---|---|
| **TWO_STAGE_SEPARATION** | "experience is not evidence" / "does not earn authority to guide subsequent patients" / "separating case-level experience formation from cross-patient reuse qualification" | 经验形成与复用资格分离；权威来自跨患者结果，不来自可存储/可检索 | single_stage / storage_equals_authority / retrieval_equals_authority |
| **PAIRED_COUNTERFACTUAL** | "comparing diagnostic outcomes with and without the memory across patient-disjoint eligible cases" / "comparator-controlled consultations" / "cross-patient outcomes" | 同初始观测下有记忆臂 vs 无记忆臂、同预算、比较结果 | no_comparator / mismatched_initial / budget_skew |
| **PATIENT_DISJOINT_COHORT** | "patient-disjoint eligible cases" / "cross-patient outcomes" | 资格认定队列须与经验来源患者不相交，避免自证 | same_patient / no_eligibility / source_as_evidence |
| **THREE_STATE_ADMISSION** | "Active , Insufficient , or Withheld" / "Only Active candidates enter the deployable bank" / "observations do not resolve its effect" / "substantial support against reuse" | 三态准入，证据不足降级 Insufficient、反向 Withheld，只有 Active 进可部署库 | binary_admission / uncertain_promoted / withheld_deployed |
| **APPLICABILITY_GATED_SELECTION** | "only applicable Active memories may guide diagnostic inquiry" / "the final diagnosis remains grounded in current-patient observations" / "exceed the frozen thresholds" / "replaces the Base proposal" | inference 时仅 applicable Active 可用、过冻结阈值、当前观测锚定、无适用则保留 Base | any_active_used / adaptive_threshold / memory_overrides_obs |
| **RETROSPECTIVE_NOT_CAUSAL** | "clinical evidence or causal effects" / "Harmful transfer" / "single benchmark with one agent backbone" / "independent clinical adjudication" | 回顾性支持≠临床证据/因果；承认 harmful transfer 与外推边界 | claim_causal / no_transfer_risk / overclaim_general |

## 3. 与主仓治理的同构点（为什么值得借鉴）

1. **经验≠证据 ≈ 自洽≠有效 / 存在≠有效**：EviMem "experience is not evidence" 直指"可存储/可检索"不等于"有权威指导决策"；本仓 KB-R07 自洽 vs 有效、AUDIT03 存在≠有效性——同构地拒绝把"在库里"当"有效"。
2. **配对反事实资格认定 ≈ 配对评估 + 负对照 + prereg 前锁**：EviMem 用有/无记忆臂对照、同初始观测、同预算给经验背书；本仓 Onus 配对评估、transfer_holdout、负向对照、prereg 编译前锁——同为"改进必须经隔离对照才被采纳"。
3. **患者不相交 ≈ 一手源隔离 + 严格去重**：EviMem 禁止拿产生经验的案例给经验背书；本仓一手取证 SHA 落盘、BIA 严格去重、不拿同一批数据既建模又验证。
4. **三态准入 ≈ 判定三值 + 诚实边界**：EviMem Active/Insufficient/Withheld 中"证据不足"是独立状态而非硬塞进二值；本仓 GAP_INCONCLUSIVE/l3=false/absolute=false，不足不假装充分、不翻 verdict。
5. **适用性门控 + 冻结阈值 ≈ 判据自咬 + 锚点 miss 不放水**：EviMem 冻结阈值 ρ_min/s_min、无适用记忆保留 Base；本仓阈值/锚点编译前锁、miss 改工具不放水、不改规则。
6. **回顾性≠因果 ≈ 只判结构自洽不承诺真有效**：EviMem 明说 retrospective support ≠ clinical evidence or causal effects、承认 harmful transfer；本仓只判声明结构自洽、不承诺能力真达标、终裁权在用户。

这组同构正是把 EviMem 判为 **genuine_gap 值得代码化** 的理由：它把本仓治理层遵循、但尚无独立体检探针的"经验→证据资格治理"结构纪律，落成可反转注入的受控枚举。

## 4. 去重结论（BIA，避免重复造轮子）

- **一手源全仓零命中**：`2612.27408` 与 `research_evimem_*` 在 /workspace 零命中（现场核验）。
- **挡下的重复候选**：
  - arXiv:2611.29807《Blind to What They Can Fix》——2026-12-03 第十八轮已精研并编译 `detection_gap_probe.py`，六维 D1-D6（检测缺口/分数-检查解耦/记录关系可见性/叫回目的/可检可修/检测优先修复）逐条对应，重复造轮子，挡下。
  - Onus 2612.21080 / SOMem 2612.12580 / PESCO 2612.11856 / ExperienceCompiler 2612.22033 均已入仓或已精研。
- **近亲探针核验（不同构，弃用为本轮骨架）**：
  - `experience_compiler_grounding_gate.py` 判"编译产物-来源实例接地"（VERIFIED_INSTANCE/SOURCE_LINKAGE/...），非经验→证据晋升的资格认定。
  - `experience_graph_discipline_gate.py` 判经验图谱纪律，非配对反事实资格认定。
  - `criterion_origin_honesty.py` / `validation_honesty_gate.py` 判声明层/执行期错误处理，对象不同。
- **结论**：**genuine_gap**，编译候选探针 `svagent/evimem_evidence_governance_gate.py`（EVIMEM，sha8 见账本）。

## 5. 候选探针与边界

- 六维受控枚举，每维 ok + 3 失败模式，真 bool；字面串/整数/None/bool 伪装 → `EVIMEM.INVALID_INPUT`；六维短路首红；整体 flag `EVIMEM.EVIDENCE_GOVERNANCE_SCORED`，**不自封 GREEN**。
- 六字段恒定：`verdict_unchanged=True, consumed=False, is_gate_verdict=False, ambient_still_zero=True, enters_verdict=False, never_self_declare_L5=True`。
- 不进 verdict/门禁、不注册 `_LAZY`、不定义 `live_regression`（纯内存 `live_checks`）、不联网/不 spawn/不读 key/不写外部。
- selfcheck 覆盖 18 失败模式 + 正例 + 伪装 + 六字段 + 优先级；守卫测试覆盖 prereg SHA、20 锚点、5 源 SHA、六维反转、冻结五件套、三值守恒。
- **不改冻结面/三值六字段，不自封 L3/L5，终裁权在用户。**

## 6. 一手索引

| 文件 | 说明 | SHA256 |
|---|---|---|
| downloads/abs.html | arxiv abs 原始 HTML | 0bf3609e… |
| downloads/full.html | arxiv 全文 HTML 原始字节 | 45831a85… |
| ABS_2612.27408.txt | 摘要逐字文本 | ed48b382… |
| FULL_TEXT.txt | 全文正文逐字（49153 字符） | 2830932a… |
| anchors_final.json | 20 锚点本地字节回验锁 | b28ea139… |
| prereg.json | 编译前锁（SHA e15661ca…） | — |
