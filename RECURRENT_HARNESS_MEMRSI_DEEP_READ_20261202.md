# 两篇"Harness 自我演化"论文深度借鉴：ReHarness 与 MemRSI（2026-12-02）

## 授权边界与纪律声明（先声明，防越线）

本次为"研究借鉴"，只做只读精读与机制编译，不落代码、不注册 `_LAZY`、不解锁 GATED、不进判定、不改任何已锁证据、不改被评 judge、不自封 L5、删仓否决权完好。判据草案只写在本报告（仅设计不实现），与前几篇 C/F/S/I 同族，不是新体系。判定三值 `GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False` 不变，`Ambient=0`。零出域默认——本次出域是用户明确指定论文链接，属授权范围；DS/OR token 未动、未驻留环境变量。

---

## §0 事实分级（一手优先，逐条标注）

| 论文 | 一手证据 | 二手/未核 | 处理 |
|---|---|---|---|
| **ReHarness** arXiv:2610.12668v1 | arXiv abs 页（标题/7 作者/日期/摘要全文/分类）✅；HTML 全文 469KB 本地解析，正文 74,303 字符 ✅，主结果 `0.240`、消融 `0.217→0.191`、`3.4×` token、grounding leakage `0.8–2.1%`、unsupported `0.5–2.6%`、counterfactual replay 原文均在一手全文核对到 ✅；机构 MIT × Meta MRS Research × Yale（全文命中）✅ | "九个组合八个第一"的具体表格值、grounded rate `0.953–0.961`、benchmark 名（CL-Bench/MemoryBench/MemoryArena）、backbone 名（Claude Opus 4.8/GPT-5.5/Gemini 3.7 Flash）来自 paperdog 解读站（2026-12-02），全文未逐格核对 | 一手结论（平均增益/约束/消融/审计）采信；解读站的具体表格数字标"二手"，不写进硬结论 |
| **MemRSI** arXiv:2611.36706v1 | arXiv abs 页（标题/21 作者/日期 2026-11-26/摘要全文/分类）✅；摘要含 `+8.6` 分、`+11.3`、4B/9B/27B、GPT/Claude 均为一手 ✅ | PDF 下载 1,013,224B 但 `%%EOF=0`、尾部截断，文本提取失败；方法三阶段细节、8 个 benchmark 名、"改 credit 4 次 / 改结构 -4.58 / 改检索 -1.00 / 86.33% vs 88.03% / 自诊断优于 GPT / 48.4% token 削减"来自 lacuna 解读站（2026-11-30），未经一手核 | 摘要级方向性主张采信；所有具体数字与机制细节标"二手未核"，明确不作本仓结论依据 |

> 诚实边界：两篇 PDF 都遭遇本沙箱稳定的 xref 截断（与 §4S279–284 同因），ReHarness 靠 HTML 全文补齐一手，MemRSI 没有 HTML 版本、只能停在摘要一手 + 二手细节。凡未一手核到的数字，本报告一律标注，不择一采信为事实。

---

## §1 两篇机制内核（各一句话 + 关键约束）

### 1.1 ReHarness：给"只进不出"的记忆补一条**后向修订**通道

- **病根**（一手全文 §3.1）：现有 harness 只做前向写 `τt−1→Rt−1→ht` 与前向读 `ht→Rt−1→τt`，反思一旦写入就**几乎不再按后续 effectiveness 更新**；分布漂移下过时/过度泛化的反思会反复误导决策，"错误不仅持续，还在自我强化"（排序例子：写"大的放前面"→ 升序任务答错 → 又写"小的放前面"→ 旧反思仍在 → 再错）。
- **药方**（一手全文 §3.2–3.3）：三步循环 **前向读（retrieve top-k）→ 后向修订（πR 逐条重审刚用过的反思）→ 前向写（πM 用修订后的旧反思做示范写新反思）**。把 harness 从"有状态"升级为"递归"，本质是**文本版 BPTT**——反向传的不是梯度，是自然语言反馈。
- **最关键约束（一手原文）**：修订时 `τt` 只能作 **feedback**，不能作 **source**；新反思的事实必须锚定在它自己的**源轨迹 `τt−1`**，否则就是"把答案抄进记忆"的作弊。原文：*"πR revises `Rt−1` into `R′t−1` using its **source trajectory** `τt−1` and the **downstream evidence from** `τt`"*；*"h′t remains grounded in past trajectories and uses `τt` **only as feedback** on their effectiveness."*
- **grounding 审计（一手）**：leakage `0.8–2.1%`、unsupported claims `0.5–2.6%`，每次修订 grounding 最多降 `0.3%`——证明 backbone 基本遵守约束。
- **反事实重放（一手，关键方法论）**：把修订后的 `h′t` 拿回来**重做同一实例**，增益显著更高（说明修订"本该如此"），但作者**明确弃用**——*"it violates the online streaming protocol"*；正式 ReHarness 只把 `h′t` 用于**下一实例 `τt+1`**。这是一个"更强的结果因为作弊而主动不要"的范例。
- **结果（一手主结果/消融）**：平均归一化增益 `0.240`；去"修订作写示范"掉到 `0.191`（`0.217→0.191`）；Full Raw token 是 ReHarness 的 `3.4×`。
- **局限（诚实）**：收益取决于下游 reward 的**诊断性**——poker 因运气成分大、信号噪，几乎无增益（解读站表 0.009，二手）；需保留原始轨迹、内存开销高；强依赖修订 LLM 判断力。

### 1.2 MemRSI：让记忆 manager **递归改写自己的训练 harness**，且只保留"改完还真变好"的版本

- **病根**（一手摘要）：记忆策略学习依赖**事先设计好的 harness**；策略进步后，它剩余的失败模式和学习需求都变了，而固定 harness 仍按原设计组织交互/反馈/优化，限制进一步提升（"harness ossification / 支架僵化"）。
- **药方**（一手摘要三阶段）：① 多模态 **Memory Environment**（结构化 Memory Bank + validated operations + source evidence + outcome feedback）；② **Memory Policy Learning**：SFT + State-Conditioned GRPO（SC-GRPO）；③ **Recursive Policy–Harness Evolution**：manager 诊断自身失败 → 改 harness → 重训固定预算 → **仅当验证 utility 提升才保留新 (policy, harness) 对**并作为下一轮父代。
- **结果（一手摘要）**：三个多模态长期对话记忆基准上平均 judge score 比最强受控基线高 `8.6` 分；仅用 Mem-Gallery 训练的策略在 7 个未见设置零适配全部提升、最高 `+11.3`；跨 4B/9B/27B 与 GPT/Claude 成立。
- **机制细节（二手未核，来自 lacuna 解读站，明确标注）**：
  - "Fix the credit assignment, don't move the goalposts"：4 次保留的修订**全部改的是 feedback/credit 怎么算**（从粗 session 级奖励 → 对最终 memory bank 的 per-operation 反事实 credit）；让 agent 改 memory structure / reward-time retrieval 反而**掉分 -4.58 / -1.00**，因为改环境破坏已学行为或让 retrieval gaming reward。
  - "Co-evolution beats a magic recipe"：拿最终最佳 harness 从头训新模型反而更差（`86.33% vs 88.03%`）且不稳——高级 credit 规则只在策略成熟到需要它时才有意义。
  - "Self-diagnosis beats a smarter outsider"：27B manager 自诊断改 harness 优于更强 GPT 或迁移的 9B 诊断。
  - "Less is more"：学到的 bank 比 UniversalRAG token 中位数少 `48.4%`。
  - 局限：仅单 agent 个人助理对话场景；递归进化只在 9B/27B + Mem-Gallery 上研究，且**只有 reward/optimization 类修订成功**，结构类未成功。

---

## §2 本仓同构映射（本篇的核心价值：一组"张力"，不是简单类比）

两篇合起来，恰好构成本仓纪律的一组**正反两面活教材**：ReHarness 讲的是"怎么改记忆而**不作弊**"（本仓可借的手药）；MemRSI 讲的是"让 agent **自己改判据支架**"（本仓明令 forbid），但它的失败教训反而从外部实证支持了本仓的 forbid。

| 论文机制 | 本仓对应 | 判断 |
|---|---|---|
| **ReHarness grounding 约束**：`τt` 只作 feedback 不作 source，事实锚定源轨迹 `τt−1` | §4S269 的真实返回体 handoff（`verify_fix_effect` 改喂真实 `execute_result`，禁编造输入）；§4S271 GT 错位（拿 `Best Answer` 当 `Correct Answers` = 把"当前想要的答案"抄进历史 GT） | **核心同构，可直接借为判据词汇**：来源锚定 = 事实只能来自其声明的源，反馈只能用于修订不能用于填充 |
| **反事实重放增益更高但主动弃用**（违反在线协议） | §4S277 统一 flip 重跑：seed 固定、单次评测、禁事后挑 checkpoint；不用"挑最好的随机化"虚高数字 | **核心同构**：更强的结果若来自违反协议，宁可不要——本仓用预注册 pre_digest 实现同样的"自缚" |
| **修订补适用条件**（把"大的放前面"改成"仅降序时"） | §4S274 表面线索 vs 真实辨别力；§4S276→277 held-out 对抗 re-split 把"背答案"暴露成 seen/unseen 差 | **同构但层级不同**：论文在反思文本层、本仓在证据行为层；共同点是"给经验标出边界/适用条件" |
| **修订质量取决于 reward 诊断性**（poker 失败） | §4S273 黑箱 0.9294 只作能力测量不进判定；§4S274 纯规则 seen 1.0/unseen 0.68 被拆穿 | **同构**：没有可信 verifier 的地方，不把学习/测量结果当判据升级 |
| **MemRSI 递归自改 harness** | 本仓"不自封 L5 / 不改被评 judge / GATED 冻结区 / 判定三值不可自改" | **刻意相反（forbid）**：本仓判定结构禁止自我加冕；论文是自组织训练范式，范畴不同 |
| **MemRSI"只保留改完真变好的修订"** | 预注册 `pre_digest` + 对抗 re-split + 守恒基线"证伪才放行"；§4S278 口径替换只加声明不删历史 | **同构但更严**：论文用 validation utility 自评放行，本仓用外部可复验证据 + 人工裁定放行 |
| **MemRSI 失败教训**：改结构/改检索掉分、只改 credit 成功；从零用最终 harness 反而更差 | §4S279 借鉴纪律"借机制不背数字"；§4S285"自改 judge = 自封 L5, forbid"；机制先立能力后填 | **反向印证**：论文实证"别改结构/别搬 goalpost/渐进才有效"= 本仓 forbid 纪律的外部证据 |

---

## §3 三层结论

### 可借鉴（机制词汇与审查视角，不是代码）
1. **"feedback ≠ source" 前置提问**：任何"用结果修订记忆/证据"的动作，出结论前先问两件事——新内容的事实是否锚定在其声明的源？当前结果是否只被当反馈、而没有泄漏进历史事实？这给本仓 §4S271/§4S269 的旧坑一个统一的事前入口。
2. **"更强但违协议的结果主动不要"**：反事实重放被弃用的范式，可直接用来强化本仓"单次评测 / 预注册锁定 / 禁事后挑"的说服力——不是保守，是方法论自洽。
3. **"给经验标适用条件"**：把无条件断言改写成带边界的条件断言（"仅降序时"），对应本仓把高 acc 判据拆成 seen/unseen 暴露边界。
4. **"修订质量受 verifier 诊断性上限约束"**：没有可信 verifier 的场景，不把测量当判据——与黑箱 0.9294 的处置一致。

### 需改造（范畴不同，不能直接搬）
1. **ReHarness 是训练期/推理期的文本反思闭环**（πR/πM/πD 三个 LLM 角色）；本仓是内核函数级账本 + 只读探针，不引入角色化 LLM 自修订运行时——只借"来源锚定 / 协议自缚"的判据词汇。
2. **MemRSI 的成功前提是 verifiable reward（judge score）+ SFT/GRPO 训练**；本仓无 oracle、不训练模型（§4S273–274 已证），搬 `SC-GRPO` / `credit 重算` 是范畴错误。
3. MemRSI"自诊断优于 GPT"只在其训练框架内成立；本仓对黑箱 API 的结论是"能力测量事实、不进判定"（§4S273），两者不矛盾但不可互推。

### 不可照搬（红线）
1. **MemRSI 的"agent 递归改自己的 harness"在本仓是 forbid 项**——等于自改 judge / 自封 L5，判据结构禁止自我加冕，删仓否决权与裁定权在用户。其失败教训只作**外部印证**，不据此开通"让 agent 自改判据"的口子。
2. **不采信 MemRSI 的二手具体数字**（-4.58/-1.00、86.33 vs 88.03、48.4% 等）作本仓结论依据——PDF 截断未一手核。
3. ReHarness 的 `0.240` 等增益数字是论文在其 benchmark 上的结果，**不背书、不作本仓预期**；解读站的表格数字同样二手。
4. 不为任何一篇背书为判据；不注册 `_LAZY`；不出域复现；不动 token。

---

## §4 判据草案（仅设计不实现，与前几篇同族）

> 命名 S（source-anchoring）族，与已有 C/F/S/I 族并列，非新体系；本轮只写不落代码。

- **S1 来源锚定**：任何"用后验结果修订历史事实"的动作，新事实必须能指向其声明的源轨迹/源证据；无源即标 `UNSOURCED`，不进账本。
- **S2 反馈/内容分离**：当前实例的观测只允许作"该经验是否有效"的反馈信号，禁止直接作为被修订经验的内容素材；违反即视为 GT 错位同级污染。
- **S3 协议自缚**：能提升数字但违反预注册协议（如反事实重放、事后挑随机化/ checkpoint）的操作，一律弃用，并把"已弃用及其违协议原因"写进报告。
- **S4 边界显式化**：无条件高置信断言必须附适用条件或反例边界；无边界的"高 acc"不得进判定（承接 held-out 纪律）。
- **S5 verifier 门槛**：修订/学习的质量上限受 verifier 诊断性约束；无客观 verifier 的场景，结果只作能力测量，不升级为判据（承接黑箱处置）。
- **S6 自改判据红线**：任何"由被评对象或其代理修改判据/门控/判定语义"的动作一律 forbid；论文中的自演化只作机制研究与外部印证，不获执行授权。

---

## §5 验收与不变项

- **证据**：ReHarness 一手 HTML 全文（74,303 字符）+ abs；MemRSI 一手 abs + 二手解读（PDF 截断如实标注）。两篇 PDF 截断、MemRSI 数字未一手核等缺口全部在 §0 留痕。
- **守恒**：`total=100/pass=94/noc=6/viol=0`、盲区 `98/98/98`、三值 `GAP_INCONCLUSIVE/consumed=False/is_gate_verdict=False`、`Ambient=0`，与基线完全一致、零漂移。
- **文档**：零外链、零 script、零 token 明文。
- **不变**：未改任何 sha 锁证据、未解锁 GATED、未注册 `_LAZY`、未进判定、未改被评 judge、不自封 L5、删仓否决权完好；DS/OR token 未动、未驻留环境变量。终局裁定权在用户。
