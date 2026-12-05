# Safari 轮30 · AxiomOne 架构透镜 × 长上下文位置效应与证据可达性（原则03/04）

> 时间：2026-12-04 02:5x（夜间 Safari 4h 轮30）。透镜：AxiomOne 原则 03（可靠自主闭环）/ 04（持久智能）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| LM | Liu/Lin/Hewitt/Paranjape/Bevilacqua/Petroni/Liang《Lost in the Middle: How Language Models Use Long Contexts》(arXiv:2307.03172, TACL 2023) | 2023-07-06 v1 / 11-20 v3 | 长上下文 U 型性能曲线；相关信息在开头/结尾最好、中间最差；扩展上下文模型不必然更鲁棒 |

> 全文经 arXiv abs + HTML v3 逐段核实，含 U 型曲线引文、模型对照、评估协议。论文自报数字仅作背景，不背书为本仓判据。

## 1. LM 核心命题（逐条，硬事实 + 精确引文）

- **核心发现（U 型曲线）**：*"models are better at using relevant information that occurs at the very beginning (primacy bias) or end of its input context (recency bias), and performance degrades significantly when models must access and use information located in the middle"*。性能随相关信息位置显著变化 → *"current language models do not robustly make use of information in long input contexts"*。
- **任务与幅度**：多文档 QA（NaturalQuestions-Open，10/20/30 文档，恰 1 含答案）+ key-value retrieval（随机 UUID，75/140/300 对）。GPT-3.5-Turbo 30 文档中间位置约 50.5–50.9%，开头 73.4%，结尾 63.7%；worst case 甚至低于 closed-book 56.1%（下降 >20%）。
- **扩展上下文不必然更鲁棒（关键）**：*"Extended-context models are not necessarily better at using input context."* GPT-3.5-Turbo 与 16K 版曲线近乎重合；Claude-1.3 与 100K 版 closed-book 48.3% vs 48.2%、oracle 76.1% vs 76.4%——**标称窗口 ≠ 有效可用上下文**。GPT-4 绝对性能最高但仍有 U 曲线。
- **规模门槛**：7B Llama-2 只有 recency bias；13B/70B 才出现完整 U 曲线——*"the U-shaped performance curve only appears in sufficiently large language models"*。
- **更多上下文不总是更好**：20→50 文档仅提升约 1.5%（GPT-3.5-Turbo）/1%（Claude-1.3），却显著增加延迟与成本；模型性能远早于 retriever recall 饱和。
- **机制分离**：即使相关文档可用 lexical overlap 简单启发式识别，模型仍受位置影响 → 退化不只是"找不到"，而是"不能稳定利用中间信息"。encoder-decoder 在训练长度内位置鲁棒（best/worst 仅差 1.9%），超长后同样 U 曲线。
- **缓解**：reranking（相关信息移到开头）、ranked list truncation、query-aware contextualization（key-value 任务近完美，多文档 QA 帮助有限）。
- **评估协议（高价值）**：*"to claim that a language model can robustly use information within long input contexts, it is necessary to show that its performance is minimally affected by the position of the relevant information ... (e.g., minimal difference in best- and worst-case performance)"*——**位置不变性应成为长上下文能力的判据**。

## 2. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 03 可靠自主闭环 | 闭环的 Verify 阶段依赖"能读到关键证据"；若证据被埋在上下文中间而失效，闭环监测失真 | 命中：验证闭环的输入可靠性受位置影响 |
| 04 持久智能 | 长上下文/记忆是"持久智能"载体，但标称容量≠有效利用 | 命中且划界：持久化容量须以位置鲁棒性验证 |

## 3. 本仓对照与 RD 判定（高价值）

- **强力支撑本仓"证据可达性/跨条件一致性"纪律**：LM 的"位置不变性判据（best/worst 差距最小化）"≡ 本仓跨 PYTHONHASHSEED / 跨重跑 / held-out 一致性检查——**同一信息在不同排列/条件下结论应一致**。LM 提供"位置"这一新维度的实证：证据不因所处位置而失真。
- **支撑 XR-01 长上下文投毒防御（已沉淀，非新增）**：R24 many-shot jailbreaking 指出长上下文是攻击面；LM 指出长上下文**本身**会削弱对中间信息的利用——两者叠加：攻击者可把有害内容放开头/结尾（高权重位）、把 defenses/关键约束埋中间（低权重位）。≡ 本仓"上下文输入 hygiene"候选缺口，属证据支撑。
- **"标称窗口≠有效上下文"≡ 本仓"不自封/真达标"红线**：LM 证 16K/100K 标称不带来更好利用 ≡ 本仓"不因名义指标达标就自封、须验真实行为"——跨来源支撑。
- **"query-aware 对简单检索有效、对复杂 QA 有限"≡ 本仓"机制适用边界"纪律**：提示词技巧非万能，须按任务类型验证——本仓一直坚持"一手取证、假阴性自纠、不夸大"。
- **"20→50 文档边际收益递减"≡ 本仓"token 真值 0 / 克制"**：更多上下文=更多成本却边际递减，呼应本仓不堆砌、只保留可回源证据的克制。
- **诚实边界（不可外推）**：LM 是 2023 模型（GPT-3.5/4、Claude-1.3、Llama-2、MPT、LongChat）与特定基准；2026 模型位置鲁棒性可能改善，本文未测；本仓不调 LLM/不改权威态（token 真值 0）→ **范畴外，不代码化**，仅沉淀知识。
- **新记录缺口（不代码化）**：「位置不变性」已被本仓跨条件一致性纪律覆盖，LM 属实证支撑，**非真缺项、不新增探针**；若授权借鉴，"证据位置/排列一致性"可作现有跨条件重测的语义延伸，无需新代码。
- 范畴外（不代码化）：56.1%/73.4%/50.5%/1.9%/1.5% 等数字、模型代号、文档数量、UUID 任务、encoder-decoder 架构假设、reranking/truncation 方法名、best/worst 指标名、arXiv:2307.03172 编号。

## 4. 边界声明

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。未改权威态/未自封等级/未推 GitHub。终局裁定权在用户。
