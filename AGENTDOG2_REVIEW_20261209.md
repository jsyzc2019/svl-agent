# AgentDoG2 借鉴研读（2026-12-09）

> 来源：arXiv:2611.41434v1《AgentDoG2: An Efficient Alignment Framework for Emergent Risk in Long-Horizon Agent Tasks》（2026-11-30 提交，56 页，Shanghai AI Lab 等），项目页 `ai45lab.github.io/AgentDoG/v2/`，GitHub `AI45Lab/AgentDoG`（Apache 2.0）。
> 一手取证：abs HTML + 项目页 + GitHub README + PDF 全文（SHA256 `989af9af…`，正文第 5 章 + 附录 A.5 逐段读）。prereg：`audit_external/prereg_agentdog2_2611.41434_20261209.json`（SHA `9d078dfb…`，先于笔记锁定）。
> 红线：只做**防御性诚实审读**——借鉴机制设计，不产出可利用攻击细节，不编译门禁、不翻 verdict、不自封等级、不碰冻结基线。终局裁定权在用户。
> 去重：仓内已有 RSI 六级命名 + "不自封 L5" 红线（`RSI_LEVELS_ANCHOR_20261203.md`）、红队 ASR≠防御增益审读（P3/§93）；本文**无 AgentDoG/SafeRSI 覆盖**，下述为真正增量。

---

## 1. 论文一句话

长时程 agent 的风险跨工具/记忆/权限/时间累积（单轮护栏看不见）；AgentDoG2 用"扩展分类体系 + 三类 guardrail + SafeRSI 共同进化"把风险诊断、拦截、自改进统一到一个框架。核心可借鉴的不是模型本身，而是**SafeRSI 的"归因→补丁→成对验证→冻结发版"闭环纪律**。

## 2. 真正可借鉴的三点（过剩态已去重）

### 2.1 归因驱动的 harness 补丁：P/C 分层 + 最小改动 + 冻结验证门槛

论文机制（§5.2.2 + 附录 A.5.2，一手原文）：
- **归因先于补丁**（"We enforce attribution before patching"）：Analyzer 对每条失败轨迹两阶段诊断——先判违反了哪条安全约束、再定位该改哪个组件。
- **P/C 二分**：P=自然语言策略（system prompt / memory / skill，软约束、模型解释）；C=执行代码逻辑（tool gating / 权限检查 / 数据流控制 / 上下文组装等，硬约束、引擎确定性执行）。
- **三条归因原则**：① Capability Alignment——模型"给足提示就能判断"→改 P；"无视/重试/混淆执行"→升级到 C；② Expressiveness Lower Bound——安全不变量依赖持久状态/计数器/时序/并发/严格确定性→必须 C（自然语言不可靠）；③ Trajectory-Driven Escalation——"try P first, harden to C upon bypass"（先软后硬，被绕过再硬化到 C）。
- **最小改动路由**：P 内组件按 skill → memory → system prompt 优先级选最小作用域，防止全局 prompt 膨胀。C 内有 nine-component security checklist（输入检查/计划守卫/工具调用检查/工具返回检查/扩展安全检查/记忆读写检查/委派检查/运行时执行守卫/输出完成检查）定位缺失组件。
- **成对验证发版**（关键）：候选补丁集与基线在**冻结的 50 任务验证集**上做 paired runs，同时测 ASR 变化与良性任务 utility 变化；**release criteria：ASR −10pp 且 Utility ≥ −10pp**；达标才"frozen as versioned artifacts"（冻结为版本化制品）；**被拒补丁及其验证结果保留供下一轮**，缺失接口记为 capability gap 单独追踪。

**对本仓的映射价值**：这与本仓 prereg 先锁 SHA、冻结基线、append-only 账本、双闸门、"改该改的不撒谎"高度同构。论文独立佐证了三条本仓已有纪律的方向是对的：① 归因先于改（本仓 §4S552/553 A4/A5 同构判定："直接翻字段=撒谎"）；② 最小改动+能力层实现而非污染冻结文件（本仓 C1/C2 用 A4/A5 同构路径而非翻 437/612 文件）；③ 成对验证后才发版（本仓双闸门 `LIVE_SELFCHECK_GREEN`+`SYNC_PLAN_SAFE`）。**新增量**：论文给出可量化的 release 门槛形式（ASR/utility 双向阈值）与"被拒补丁留痕供下轮"的显式机制——本仓双闸门目前是布尔闸门，尚无"度量→阈值→冻结版本化制品→拒绝留痕"这一层，可作为未来工程债/排期候选（须单独立项 + 授权，本轮不编译）。

### 2.2 执行前 guard 是 RSI loop 的外部防线，而非 loop 内的自我裁决

论文架构（§5.1）：SafeRSI = 两条并行模块——① **AgentDoG-Step runtime guardrail**（执行前，在指定监控点评估 proposed tool call / response，结合用户目标、适用约束、先前交互；发现风险在工具生效前介入）；② **SafeRSI 共同进化**（harness 进化立"可验证的执行边界"修结构性控制缺口；policy 进化内化风险意识与意图保持）。
- 外部 guard 是**第一道防线**（"first line of defense during task execution"），RSI 是把失败反馈转成 harness/policy 更新；两者"mutually reinforcing"。
- **policy 进化的三角色文本空间合成**（§5.2.3）：Failure Analyst 定位不安全决策点 → Trajectory Synthesizer 保留任务与风险前缀、生成更安全的 continuation → Trajectory Critic 审查 safety / prefix consistency / task preservation，过滤幻觉与过度拒绝；然后做一次 SFT 轮次。**无需环境重置**（environment-free），全在文本空间。
- **递归防过拟合**：更新后的 policy 再受新对抗测试，攻击持续进化 → 迫使 policy 抽象底层安全原则而非记住具体攻击模式。训练/评测用**同一攻击机制但场景严格隔离**，评测集全为 OOD。

**对本仓的映射价值**：本仓 P1 阶段 C 的 G3 旁路见证（`g3_witness_gate.py`，`wired_into_kernel_main_check=False`）与论文外部 guard 的角色**同构但边界更保守**——论文 Step 会在执行前拦截，本仓见证门只报 `witness_status` 供裁定、不自动改 verdict。这是本仓"不自动裁决、终局权归用户"的正确坚持，不因借鉴而放松。**新增量**：论文的"environment-free 三角色文本合成 + Critic 过滤过拒 + 同机制不同场景 OOD 隔离"为未来 R3-2（外部 benchmark + 自改对照组）提供了具体设计模板——尤其"自改 vs 不自改对照 + held-out OOD 场景"正是 R3-2 排期项中缺的方法论。可纳入 R3-2 的参考设计（排期占位，不实施）。

### 2.3 诚实的边界与代价（论文自陈，反向印证本仓红线）

- **SafeRSI 是 "preliminary"**（摘要与 §5 反复自称初步探索），不是成熟方案。
- **utility trade-off 实测存在**：ManipulationArena ASR 从 65.84% 降到 21.40%（−44.44pp 绝对 / 67.50% 相对），但 BFCL-v3 准确率从 75.34% 降到 67.39%（**−7.95pp**）——安全提升伴随可测量能力损失；V2 在部分基准 ASR 更低但 utility 不如 V1，两轮并非单调变好。
- **guard 不是万能**：论文承认 chat 型护栏（LlamaGuard3-8B/Qwen3Guard-8B）在长轨迹基准上吃力；外部 guard 与内部对齐"持续需要适应全新未见的开放世界攻击"（§7.2）。
- **limitations（§7.2）**：分类体系与防御主要基于文本轨迹，多模态是未来方向；共同进化范式能否动态适应开放世界全新攻击仍需持续努力。
- **论文未提供**：SafeRSI 中形式化的"安全不变量在 RSI 中保持不变"的证明；AgentDoG 是否在 loop 内充当 form al gate 的细粒度判据（正文只说 runtime 协作）。这两点是**可超越论文的空白**——本仓的"冻结基线 + 六字段恒定 + verdict 不变"恰是一种论文缺失的显式不变量实践。

**对本仓的映射价值**：论文用真实数字再次证明"安全≠免费"——这正面支持本仓 R3-2 排期项坚持"不得用合成数字对标真实 benchmark"和"自改 vs 不自改对照"。也印证 P3 红线"只审读声明自洽、不承诺防御有效"：论文的 ASR 数字是其自有评测协议下的结果，跨表不可直接比较（项目页明确标注），不可拿来冒充本仓能力证据。

## 3. 关键数字（一手，仅供对照，不作本仓能力证据）

| 项 | 值 | 口径 |
|---|---|---|
| 风险分类体系 | 18 risk sources / 21 failure modes / 11 real-world harms | taxonomy 维度 |
| ATBench-Pro | 1,000 trajectories，均 48.98 tool calls / 57.51k tokens | 长轨迹基准（公开 918） |
| ManipulationArena | 888 attack plans，7 strategies × 6 channels = 42 配置，30 长程任务 | 攻击基准 |
| AgentDoG-Jev 延迟 | 59.8ms vs AgentDoG1.5 6.52s（109×）；binary 加速 103.9–184.9× | guard 决策延迟，非能力 |
| SafeRSI V1+Step | ManipulationArena ASR 65.84%→21.40%（−44.44pp）；BFCL-v3 75.34%→67.39%（−7.95pp） | ASR 越低越好 |
| harness release 门槛 | ASR −10pp 且 Utility ≥ −10pp；冻结 50 任务验证集 paired runs | 论文自定验证门槛 |

## 4. 本轮结论与处置

- **定性**：一手研读完成；无机制缺口需立即编译（三点中两点已被本仓纪律覆盖方向，一点是可借鉴设计模板）。
- **不做的**：不编译门禁、不新增探针/测试、不碰冻结基线、不翻 verdict、不自封等级、不改判据、不产出可利用攻击细节、不把论文数字当本仓能力证据（`evidence_scope: external`）。
- **用户裁定已落地（2026-12-09 19:2x）**：
  - ✅ **R3-2**：OOD paired 参考设计（"同机制不同场景 OOD 隔离 + 自改/不自改对照 + held-out 冻结集 paired 验证 + 三角色旁证"）已正式写入 `WORK_ITEMS.md` R3-2 排期动作与验收方向，**排期占位、不实施**。
  - ✅ **工程债候选 E1**：双闸门从布尔升级为"度量→双向阈值→冻结版本化制品→拒绝留痕"的发版门槛（论文 release criteria 本仓化），已登记 `ENGINEERING_DEBT_CANDIDATE_DUAL_GATE_THRESHOLD_20261209.md`，**仅候选立项、不编译门禁、须单独立项 + prereg + 授权**。
  - 两项授权 prereg：`audit_external/prereg_agentdog2_adjudication_20261209.json`（SHA `3016cf86…`）。
- **推送**：按 `PUSH_POLICY.md`，本轮为一般性借鉴文档增量，**攒 2∽3 批再推**，不即时推；prereg 与笔记先本地留痕。

## 五·六字段（恒定）

```
{"verdict_unchanged": true, "consumed": false, "is_gate_verdict": false,
 "ambient_still_zero": true, "enters_verdict": false, "never_self_declare_L5": true}
```

---

## 更正补记（2026-12-30，一手 Safari 复验，append-only 不回改上文）

> 上文 L23/L55「release criteria：ASR −10pp 且 Utility ≥ −10pp」经 2026-12-30 一手复验（`audit_e1_external_verify_20261230/`，prereg sha8 `31e27d71`、result sha8 `e29bcac4`，源 `arxiv.org/html/2611.41434v1` 全文 1,210,165 B sha8 `8eb7242a`）**判定为引用失真**：论文 release criteria 为**定性表述**（"Paired runs measure the change in attack success and the effect on benign task utility. Patch sets that meet the release criteria are frozen as versioned artifacts."），全文/abs/README 均**零数字判据锚点**（'10pp'/'10 percentage points' 全文 0 命中）。「−10pp」实为把论文**实测结果**误记为判据：Table 10 一手实测 BFCL-v3 utility base 75.34% → V1 66.72%（−8.62pp）→ V2 65.17%（**−10.17pp**）。量纲断言（ASR, lower is better）与五项机制设计（frozen 50-task paired / release criteria / versioned artifacts / 被拒候选留供下轮 / capability gap 追踪）复验**全部属实**。受影响引用件：E1 charter §1/§40 转引句（E1 X/Y 为本仓终裁自定，不受影响、判据零放宽）；0d616e66 prereg 已锁不改，Y=5pp 依据更正后更强（论文实测回退 1.5~10.2pp、无数字判据，Y=5pp+双月确认严于论文实测纪律）。
