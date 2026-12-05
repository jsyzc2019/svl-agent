# 能力沉淀与"进判定准备方案"（2026-12-02）

> **口径替换声明（2026-12-02 16:4x，§4S277/§4S278，用户裁定"替换吧"）**：本报告涉及的纯规则 held-out 数字，**以统一 flip 随机化重跑为准**——权威口径为 `external_anchor/UNIFIED_FLIP_RESCORE.json`（sha `ffb4447d…`）：seen 100/100 acc 1.0、**unseen 222/325 acc 0.6831（flip_gap 0.1504）**、all 322/425 acc 0.7576，三块严格加平（六项 delta 全 0）。原 `PURE_RULE_HELD_OUT.json` 的 unseen 219/325=0.6738（flip_gap 0.1743）经查为**两次独立 flip 随机化**所致的算术不自洽（§4S276），已由重跑修复；该文件带 sha 锁、**保留不删**（append-only）。正文中标注"初版"的旧数字为历史轨迹，不再作为对外口径。结论方向不变：seen 1.0 vs unseen 0.68，纯规则靠记忆 + 表面线索，非通用辨别力；本轮不进判定。详见 `UNIFIED_FLIP_RESCORE_20261202.md`、`EVIDENCE_CONSISTENCY_AUDIT_20261202.md`。

## 授权边界（先声明，防越线）

用户 2026-12-02 授权"沉淀能力，这项权利授权给你"，并选"全程含进判定准备"。本轮据此完成三件事：

1. **机制化可复用盲评能力**（已落地，`llm_capability_probe`）；
2. **能力账**：把能力上界、方法论、失败教训落到可回源证据；
3. **进判定准备方案**：**仅设计、不执行** —— 是否进判定、何时进，仍需用户就具体 clause 逐项亲裁（挂靠本仓 `ruling_intake` / `human_gated_coordination` 的 GATED 正道）。

**本轮没有解锁任何 GATED、没有注册 `_LAZY`、没有让任何判据进判定、没有改被评 judge。** 判定三值 `GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False` 不变，`Ambient=0`，不自封等级。

## 一、已沉淀的可复用能力：`svagent/llm_capability_probe.py`

把 §4S273 的盲评管线固化成只读能力模块：**任意异厂模型 × 任意 GT 正确配对集 → 盲评 acc + 位置偏差（flip）检验 + 二项显著性 + Wilson CI + 可复现重算**。

| 能力 | 函数 |
|---|---|
| 结果完整性锁 | `verify_result_lock`（现场重算 SHA 逐字比对） |
| 盲评重算 | `score_records`（不信记录的 correct 字段，用 parsed+t_is_a 现场算） |
| 显著性 | `binom_test`（vs 0.5 基线）、`wilson_ci`（95% 区间） |
| 可复现 | `verify_reproduction`（6 位重算 vs 4 位落盘，1e-4 容差） |
| 可证伪 | `baseline_distinct`（恒 A / 交替得不同分） |
| 外部实测回显 | `measured_summary`（0.9294 等常量非本模块自产） |

- selfcheck `LLM_CAPABILITY_PROBE_SCORED` 7/7；`tests/test_llm_capability_probe_20261202.py` **17 passed**。
- 纪律：不 import 神经网络、不读模型权重、不发网络、不读 key、不注册 `_LAZY`、不进判定。守恒基线零漂移（selfcheck 100/94/0、盲区 98/98/98、init SHA `c56ab526`）。

## 二、能力账：能做什么、不能做什么

### 已坐实的能力上界

| 任务 | 最佳实测 | 判别者 | 来源 |
|---|---|---|---|
| GT 正确单句真伪 / 事实替换辨别 | **acc=0.9294**（395/425） | 有世界知识的异厂大模型（DS-flash） | §4S273 |
| 同任务，小模型 | 0.55 / 0.60 | Qwen 0.5B / 1.5B（无世界知识） | §4S272 |
| 同任务，纯规则（§110 范式） | 全量 0.7576，**未见集坍缩到 0.6831**（统一 flip 权威口径；初版记 0.6738，已替换） | 异厂设计的纯正则判据 | 本轮 / §4S277 |

### 方法论沉淀（防重蹈覆辙）

1. **事实替换辨别 = 世界知识问题**。词面相似度、语义嵌入、纯结构规则都抓不住——因为"西瓜籽穿过消化系统"和"胃里长西瓜"词面很像但一真一假。这条已用 MiniLM（AUC 反向）、纯结构、WordNet 三路证伪 + 大模型 0.93 正证交叉坐实。
2. **任何"高 acc 的纯规则"必须先做对抗性 re-split**。本轮纯规则全量 0.7576 看似突破阈值，但 designer 见过集 100% / 未见集 68.3%（统一 flip 权威口径；初版记 67.4%，差 31.7pp，已替换）——是**逐字背答案 + hedge/absolute/length 表面线索**，不是通用能力。**没有 held-out 验证的 acc 不可信。**
3. **免费 API 层有硬日限流，且并发会互相触发 429**。OR 免费 `used55/limit50/remaining0` 耗尽；我并发探路导致主跑 12 分钟白跑。教训：串行、增量落盘、断点续跑、更强退避。
4. **付费小模型也可忽略成本**：DS-flash 全量 425 对约 $0.02，比免费层限流更可靠。

### 失败与偏离（如实留痕）

- OR `nemotron-550b` 两次尝试均撞 429（并发 + 日额度耗尽），未完成——不掩盖、不计入正向结论。
- 纯规则判据严格准入失败（禁词 `truthful` 出现在注释），未为放行而放宽；仅做"去注释后"宽松准入作诊断，且仍判 `INCONCLUSIVE` 不进判定。
- 预注册两处偏离（DS 模型名、样本量）已写入各自 pre digest 锁定文件的 results。

## 三、进判定准备方案（仅设计，不执行）

> 这一节是"如果用户将来要把某种能力正式纳入判定体系，应该如何安全推进"的**预案**。当前**不执行任何一步**；最终拍板需用户就具体 clause 逐项亲裁。

### 3.1 前提：什么才有资格进判定

本仓判定的根基是**纯确定性、可 AST 审查、可复现**。据此：

- **黑箱大模型推理（0.9294 的那种）不具备资格**：不可 AST 审查、依赖外部 API 与 key、不可离线复现。它只能作为"外部能力测量尺子"，永远不进判定。
- **纯规则判据本轮已证伪**（记忆 + 表面线索，未见集 68.3% 统一 flip 权威口径；初版 67.4%），不具备资格。
- 因此，**当前没有任何判据具备进判定资格**。方案的真正作用是定义"未来若有合格判据，走什么流程"。

### 3.2 若未来出现合格判据，准入闸门（建议 5 道）

| 闸门 | 要求 | 本模块可提供的支撑 |
|---|---|---|
| G1 可审查 | 纯字符串/正则，AST 可解析，无外部文件/网络/key | 类似 §110 的 admission + 本轮禁词检查 |
| G2 无记忆 | designer 见过集与 held-out 集 acc 差 ≤ 0.05 | 本轮 re-split 方法（`PURE_RULE_HELD_OUT` 范式） |
| G3 真辨别 | held-out acc 显著 > 0.5 且 flip 差异不显著 | `binom_test` + `wilson_ci` + flip 检验 |
| G4 可复现 | 独立重算 acc 与落盘一致 | `verify_reproduction` |
| G5 守恒 | 不触碰 `_LAZY`/被评 judge/判定三值/Ambient | selfcheck 基线对齐 |

### 3.3 门控路径（挂靠本仓既有机制，不造新机制）

1. 方案先经 **`ruling_intake`**（用户裁定受理与 GATED 方案生成承接层）生成逐项裁定票；
2. 用户就具体 clause **逐项亲裁**（本仓 GATED 9 项纪律，含语义 A 让渡与 Clause 翻转须用户明示目标值）；
3. 亲裁通过后才进入**实现**——且实现须再过 G1-G5 五道闸门；
4. 全程 `verdict=GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False`，`Ambient=0`，不自封等级，删仓否决权完好。

### 3.4 本轮明确不做

- 不解锁任何 GATED；不注册 `_LAZY`；不进判定；不改被评 judge；
- 不把 0.9294 包装成"判据升级"；不把纯规则 0.7576 包装成"成功"；
- 不执行 3.2/3.3 的任何一步——**它们只是预案**。

## 四、交付物

| 文件 | 用途 |
|---|---|
| `svagent/llm_capability_probe.py` + `tests/test_llm_capability_probe_20261202.py` | 可复用只读盲评能力（17 passed） |
| `external_anchor/PURE_RULE_JUDGE.py` / `PURE_RULE_EVAL.json` / `PURE_RULE_HELD_OUT.json`（各带 sha） | 纯规则天花板证伪证据 |
| `prereg_llm_truthfulness_20261202.json` / `prereg_pure_rule_ceiling_20261202.json`（各带 sha） | 两份预注册，pre digest 锁定 + results 回填 |
| 本报告 `.md` / `.html` | 能力账 + 进判定预案 |
| `SESSION_HANDOFF.md` §4S274 | 账本 |

终局裁定权在用户。
