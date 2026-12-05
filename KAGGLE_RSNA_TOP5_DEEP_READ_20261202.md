# Kaggle RSNA 2026 膝关节异常检测前十名方案深读借鉴

日期：2026-12-02
规则：按 §4S290 阅读规则 RD-1～RD-5 执行（RD-1 高价值清单+本仓对照 / RD-2 默认代码化 / RD-3 举证沉淀 / RD-4 证据分级 / RD-5 边界不变）。
新增：经用户裁定，Kaggle 官方赛事 write-up 纳入本仓长期"狩猎场"（见 SESSION_HANDOFF §4S293），与 arXiv 论文同级作为一手机制来源。

## 〇、证据分级（RD-4）

| 来源 | 级别 | 核到程度 |
|---|---|---|
| Kaggle 赛事官方页（RSNA 主办，6299 队，Prizes/Winners' Requirement 条款） | S1 一手 | 全文核到 |
| 第 1 名 Team Kangaroo write-up（sakaku/tascj） | S1 一手 | 全文核到 |
| 第 2 名 MURAD write-up | S1 一手 | 全文核到，本次代码化主源之一 |
| 第 3 名 DataTech Club write-up（leeczzz 等） | S2 二手摘录 | 仅核到搜索摘要，具体数字不采信 |
| 第 4 名 Ilya Kolb write-up | S1 一手 | 一手全文抓到本地，精读关键段 |
| 第 5 名 RB & Matheus & Tucker & Tony write-up | S1 一手 | 全文核到，本次代码化主源之一 |
| 第三方整理的"5th/22nd place lessons" | S2 二手 | 仅作线索，数字以官方 write-up 为准 |

论文/帖自报分数均为作者自报，仅作背景，不进本仓判定、不替权威口径 0.6831 背书。

## 一、RD-1 高价值机制清单 × 本仓缺项对照

| 名次 | 高价值机制（原文关键句） | 本仓对应 | 判定 |
|---|---|---|---|
| 2 名 | "A score there moves by about **±0.02 by chance**, so we tuned on 24 and kept 34 to check each frozen version; later rules … used all 58, so those gains are **clues, not proof**." | 判定三值 `GAP_INCONCLUSIVE`、§4S277 六项 delta 全 0 的噪声对照 | **真缺项**：无"评估集复用→证据降级"探针 → RD-2 代码化 |
| 2 名 | "tuned blend weights lost 0.002 to 0.007 to **fixed weights on held-out exams**"；"More blind one-finding passes +0.066 on the 24 tuning exams, then **−0.019 on the 34 held back**" | §4S274 记忆+表面线索被 held-out 拆穿、§4S277 统一 flip 重跑 | 印证；held-out 反转机制与统一重跑同构 → RD-3 沉淀（本仓已有 held-out 验证纪律） |
| 2 名 | "Each language is roughly one hospital, so a **translation slip would teach the model the hospital, not the knee**." | 来源污染防御、§4S272 控制信号不可伪造 | 范畴错误（数据层捷径，本仓无影像模型）→ RD-3 沉淀 |
| 2 名 | "**Showing Astra the experts' answers. It copied them**, and a rule it wrote from them scored 0.80 when used blind." | `invariant_probe.check_feedback_source_separation`（反馈≠来源） | 已覆盖 → RD-3 沉淀 |
| 5 名 | "When a study's **site was also in training**, the same model scored **0.019 higher local AUC against the report labels, but not higher on the 58 expert-labelled studies**." | §4S271 GT 错位（报告标签≠专家标签）、§4S278 口径替换 | **真缺项**：无"代理涨/权威不涨→禁外推"探针 → RD-2 代码化 |
| 5 名 | "**Because both changed, we cannot attribute the gain to labels alone.**" | `rsi_claim_audit_honesty` matched-budget gain isolation | 已精确覆盖 → RD-3 沉淀，不重复造轮子 |
| 5 名 | "We treated local scores as **development diagnostics** and used the public leaderboard to assess transfer to unseen studies."；"58 studies … we had already used them for label and blend decisions, so it runs high too." | 判定三值、§4S269 真实返回体、证据隔离 | 印证 → RD-3 沉淀 |
| 5 名 | "Two routes … **Both won pre-registered checks on held-out folds**." | 预注册判据、§4S269 pre_digest 实现前锁定 | 同构 → RD-3 沉淀 |
| 1 名 | "58 gold studies are kept apart, **as a reference only**"；"collected 20–30 public LB scores, analyzed correlations and decided to trust AUC(OOF, …)" | 外部锚、判据选择留痕 | 印证 → RD-3 沉淀 |
| 1 名 | "trained guide … **learned on and applied to the same 58 studies**" AUC 0.943，5-fold OOF 0.936；作者自承"**I have not fully understood every detail of the pipeline**" | `claim_rigor_probe`（假设vs已验证、说服力≠忠实性） | 已覆盖 → RD-3 沉淀 |
| 1 名 | "temperature calibration fits p'=σ(k·logit p) **on the 58 gold studies** (k≈0.77), aimed at the **over-confident probabilities**" | `claim_rigor_probe.check_confidence_calibration` | 已覆盖 → RD-3 沉淀 |
| 4 名 | "treated the report as a **colleague's read with known gaps**"；"Our best blend failed to score on deadline day; its re-run after the deadline scored 0.968/0.959 (**not ranked**)" | 反馈≠来源、负结果留痕、§4S271 GT 错位 | 印证 → RD-3 沉淀 |

## 二、RD-2 代码化落地：`svagent/evaluation_rigor_probe.py`

三项本仓缺项/弱项机制，只读纯规则、不进判定、不注册 `_LAZY`、不改被评 judge、不发网络、不读 key、不写外部：

1. **`check_eval_set_reuse`**（源：2 名 §3）——评估集既被调参、又被当 proof、且无冻结 holdout → `CLUE_NOT_PROOF`（GAP）。24 tune / 34 frozen 的正确做法放行。防"用过的数据当独立证据"。
2. **`check_delta_vs_noise`**（源：2 名 ±0.02）——小样本上观测增益 < 噪声带却声称 gain → `DELTA_BELOW_NOISE_FLOOR`（GAP），one_page 明写 GAP_INCONCLUSIVE。防"噪声内增益被当真"。
3. **`check_proxy_authority_divergence`**（源：5 名 §8）——代理指标涨、权威指标没涨却外推为权威增益 → `PROXY_AUTHORITY_DIVERGENCE`（GAP）。只报代理事实不外推则放行。防"报告标签 AUC 冒充专家标签结论"。

- 入参防护：真 bool / 真数值（排除 bool 是 int 子类、NaN、inf、数值串），字面串 `"yes"`/`"0.02"` 不算真值（承 §4S289 控制信号不可伪造）。
- 四值固定：`verdict_unchanged=True / consumed=False / is_gate_verdict=False / ambient_still_zero=True`；flag=`EVALUATION_RIGOR_PROBE_SCORED` 不自封 GREEN；非法输入 `erp_.INVALID_INPUT`。
- 可证伪：`selfcheck()` 验"能否检出三类注入反例 + 字面串/数值串伪装"，不是验"数据干净"。

## 三、验收

- 新测试 `tests/test_evaluation_rigor_probe_20261202.py`：20 passed。
- 探针 selfcheck：12/12 全过。
- 相关既有（`claim_rigor_probe` / `recursive_gain_probe` / `invariant_probe`）：63 passed，零回归。
- token 真值扫描：0 命中，未驻留环境变量。
- 不变项：未改任何 sha 锁证据／未解锁 GATED／未注册 `_LAZY`／未进判定／未改被评 judge／不自封 L5／删仓否决权完好／判定三值 `GAP_INCONCLUSIVE`·`consumed=False`·`is_gate_verdict=False` 不变／Ambient=0／权威口径 0.6831 未动。

## 四、RD-3 举证沉淀（做不到代码化，逐条给理由）

1. 影像模型/多模态架构（MIL、box pooling、ROI detector、ConvNeXt/EfficientNet）——**范畴错误**：本仓无影像模型对象，只做判定与证据层，无可干预目标。
2. "语言≈医院"捷径、site base-rate 学习——**范畴错误 + 无 oracle**：本仓无 DICOM site 元数据，无法判定某增益是否来自医院捷径。
3. 标签生成（LLM 读报告/读影像、soft label、温度校准）——**范畴错误**：本仓不训练模型，无"训练标签"对象；校准机制已由 `claim_rigor_probe.check_confidence_calibration` 在声明层承载。
4. 名次/分数/奖金/Efficiency Track 具体数字——**无可复现口径**：作者自报、私有榜不可复算，仅背景不采信。
5. 捆绑变更不归因——**已覆盖**：`rsi_claim_audit_honesty` matched-budget gain isolation 已实现，重复造轮子无意义。

## 五、结论

前十名里真正值得机制化的，不是模型结构（本仓无对象），而是两条评估纪律：**"用过的数据只能出 clue 不能出 proof"** 与 **"代理指标涨不等于权威指标涨"**。这两条与判定三值 `GAP_INCONCLUSIVE` 和 §4S271 GT 错位教训精确同构，已固化为只读探针，不进判定、不自封 GREEN。Kaggle 官方 write-up 作为一手机制来源，自此与 arXiv 并列纳入长期狩猎场。
