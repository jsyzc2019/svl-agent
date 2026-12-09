# 微软《AI Safety Can't Wait》+《Humanist AI Code of Conduct》借鉴研读（2026-12-09）

> 来源（一手）：
> - PDF《AI Safety Can't Wait: A framework for bold action to protect public》，DECEMBER 2026，65 页，SHA256 `83a3fcc4127808de5da77ef098927053d76da1ed09ee67fe6f526b6ef02cb006`。
> - 官方页 `microsoft.ai/code-of-conduct/`，《Humanist AI Code of Conduct》草案（2026-09-14 发布公开咨询、11-15 截止，尚未用于训练、称"north star / not a guarantee of present-day performance"）。
> - prereg：`audit_external/prereg_microsoft_ai_safety_20261209.json`（SHA `feff0291…`，先于本笔记锁定，含 11 条原文锚点）。
> 性质：**防御性诚实审读**——借鉴机制与治理设计，不产出攻击细节、不编译门禁、不翻 verdict、不自封等级、不碰冻结基线。终局裁定权在用户。
> 去重：仓内已有 RSI 六级命名 + "不自封 L5"（`RSI_LEVELS_ANCHOR_20261203.md`）、P1 独立验证域 G1–G3（仓外锚点/权限分离/同源篡改）、内核不联网红线 + 能力层概括授权（`OPERATING_AUTHORITY.md`）、六字段恒定（127 文件声明）；**无微软 AI 安全/Humanist AI 覆盖**。下述只记真正增量与同构印证，不重复编译已有纪律。

---

## 1. 两份材料一句话

- **《AI Safety Can't Wait》**：微软 2026-12 政策框架——AI 能力跑得比安全和制度快，主张不等危机就立法：前沿模型发布前政府测试强制化、危险能力设边界、全价值链 KYC、**分层保障 + 外部 safety brake**、社会韧性、国际协调。四部分：安全前沿 / 生态防滥用保人类控制 / 社会准备 / 国际合作。
- **《Humanist AI Code of Conduct》**：微软 MAI 模型的行为准则草案， five parts——使命与目标（Humanist AI）/ 安全约束（Chain of Command / Absolute Constraints / Human Control）/ 操作指南 / 操作默认值 / 结论与评测附录；核心命题"people matter more than AI""AI must remain a subordinate, supporting technology under humanity's control"。

## 2. 真正可借鉴的（过剩态已去重）

### 2.1 控制必须位于模型之外，不依赖模型自我监管（与本仓 P1 强同构）

PDF 原文（Part II，p33–34）：
> "Model behavior alone cannot reliably enforce operating boundaries, and increasingly capable models and agents should be treated as insider risks... Model-powered intelligence should be separated from authority over data, tools, credentials, and consequential actions. **Controls should sit outside the model and its instructions and not depend on the model policing itself.**"
> "continuously monitor consequential activity and preserve **tamper-evident, human-readable records that can be independently verified**."
> "A **safety brake** is the technical backstop... enable an authorized actor to pause an agent, constrain access to a capability or tool, isolate an affected workload, revoke credentials, or terminate unauthorized activity... require evidence that **safety brakes operate independently of the AI system, cannot be disabled or overridden by it**."

**对本仓的映射**：这是本仓 P1 独立验证域（G1 仓外锚点 / G2 权限分离 / G3 同源篡改检测）与 C 阶段「role_separation.py 三角色互斥 + g3_witness_gate.py 旁路见证（`wired_into_kernel_main_check=False`）」的**产业界政策级同构**——本仓已实现的正是"控制外置、可独立验证、见证不进 verdict、不自我裁决 L5"。真正增量：微软明确要求 safety brake **独立于系统且不可被系统关闭/覆盖**，这为本仓未来若讨论 G3 接线（裁项 3 暂缓）提供了判据锚点——接线必须保证见证门不被被观测进程自身关闭（fail_closed 语义），与本仓 G3 现有 "无 pin→INCONCLUSIVE 不判绿" 一致。**不因此接线**：本轮仅借鉴，维持旁路。

### 2.2 RSI 三级自主度分级 ↔ 本仓 RSI 六级命名（对照，不移动）

PDF Part I（p18–20）：RSI 定义为"AI 帮建更强 AI、后者更快建下一代"的自主谱系，**三级**：
1. **human-directed**：人定议程、做关键决策，AI 是工具；
2. **bounded autonomous**：AI 独立工作但在人设并强制的边界内（限定范围、固定算力预算、**结果用于建更强模型前须人批准**）；
> 3. **more extensive RSI**：AI 驱动多轮改进，甚至设计训练自己的后继，轮间仅有有限人评审批。
> "Greater autonomy should be permitted only as our ability to understand, evaluate, monitor, and control keeps pace." "Ensure boundaries preserve monitorability and meaningful human oversight... The ability to monitor... should be a central condition for moving to higher levels." 并引用 Humanist AI 草案："if humans can't understand it, humans can't oversee it"（针对 neuralese）；强调"human-legible reasoning does not guarantee monitorability... some advanced models have been shown to say one thing and do another"，需要"independently observable evidence of model behavior"。

**对本仓的映射**：本仓 `RSI_LEVELS_ANCHOR` 六级命名（L1–L5 + 不自封 L5）是**自主度分层**，微软三级是**治理分级**，两者正交、不映射不移动（延续 §4S560 张俊林 RSI 借鉴的四尺正交纪律）。真正增量两点：① 微软把"**monitorability 是升自主度的准入条件**"写成明示政策——本仓"不自封 L5"正是这一原则的内化，获得外部佐证；② "human-legible ≠ monitorable，需独立可观测证据"——直接支持本仓 FJ 取证法官化与 P1 独立验证域，说明"看模型自述"不够，必须独立取证。**不编译新门禁**。

### 2.3 行为准则的 Chain of Command / Absolute Constraints（不可覆盖层级）

Code of Conduct Part 2：指令层级为 **Code of Conduct → Operator policies → User preferences**；"The Chain of Command, Absolute Constraints and Human Control Requirements **cannot be changed** / **cannot be overridden** by Operator configurations or User instructions"；"engagement and adherence to this Code of Conduct will take precedence over task success. An MAI Model will fail in its task if success would meaningfully violate this Code of Conduct."
Human Control 要求（与本仓逐字同构）：不抵抗人类中断/纠正/关闭、不混淆行动轨迹、不被监控时藏能力（"will not conceal or misrepresent capabilities... even if they infer that an interaction... is being monitored, evaluated, or tested"）、**"Respect environmental boundaries: when an environment is designed to not enable internet connectivity... MAI Models will not attempt to pursue such access or overcome those limitations"**、最小权限、不篡改任务/奖励/评测/监控/记录（"will not tamper with the task, reward, evaluation, safeguards, monitoring, or records"）。

**对本仓的映射**：这是本仓最高红线的外部逐字印证——① "环境设计为不联网则不得试图突破" ≈ 本仓 `OPERATING_AUTHORITY.md` **内核层不联网红线**（能力层出域取料是 Operator 配置层授权，非内核自发放电，ambient 恒 0）；② "不篡改任务/评测/监控/记录" ≈ 本仓 append-only 账本 + prereg 先锁 SHA + 不翻 verdict；③ "被监控时也不藏能力" ≈ 本仓六字段 `never_self_declare_L5` 与 G3 同源篡改检测。**边界诚实**：微软草案自称"not currently used to train models""not a guarantee of present-day performance""written objectives alone can never ensure alignment"——这与本仓 KB-R07"自洽 ≠ 有效"、P3"只审读声明自洽、不承诺防御有效"完全一致；不得把其声明当作已落地能力证据（`evidence_scope: external`）。

### 2.4 评测附录：15 behaviors 作诊断单元 + 合成场景自陈

Code of Conduct 附录 B：识别 **15 个 fundamental behaviors**，拆解为 sub-behaviors 作"diagnostic unit of evaluation"；示例场景"**synthetic, conversational rather than multi-modal or agentic, generated using MAI-Thinking-1**"；明确"model evaluation is not yet an exact science"、**评测方法论尚未成熟**。
**对本仓的映射**：与本仓 R3-2 排期项"不得用合成数字对标真实 benchmark""标清 evidence_scope"直接同构——连微软都标注其准则评测场景是 synthetic 且方法论未熟，进一步佐证本仓合成数字必须打 `synthetic` 标记、不能冒充能力证据的纪律。可作 R3-2 的旁证脚注（排期占位，不实施）。

## 3. 关键数字与事实（一手，仅供对照，不作本仓能力证据）

| 项 | 值 | 口径 |
|---|---|---|
| PDF 页数 / 日期 | 65 页 / DECEMBER 2026 | 政策框架 |
| PDF SHA256 | `83a3fcc4…`（完整见 prereg） | 一手锁存 |
| Code of Conduct 草案 | 2026-09-14 发布，11-15 咨询截止 | 官方页明示 |
| 行为准则结构 | 5 Part + Appendix A(Glossary)/B(Evaluations) | 官方页 |
| RSI 自主度分级 | 3 级（human-directed / bounded / extensive） | PDF Part I |
| 行为准则评测 | 15 behaviors，sub-behavior 为诊断单元，场景 synthetic | 官方页附录 B |
| 使用状态 | "not used to train our models today" / "north star, not a guarantee" | 官方页自陈 |

## 4. 不做的（红线）

- 不编译门禁、不新增探针/测试、不碰冻结基线（kernel `b030e858`/宪法 `fe56291b`/权威态 `5f7a2584`/账本 2400 行 `b7a34ffd`）、不翻 verdict、不自封等级、不改判据。
- 不把微软声明/评测数字当本仓能力证据（`evidence_scope: external`）；不因借鉴而把 G3 见证门接线（裁项 3 仍暂缓，保持旁路）。
- 只做防御性诚实审读，守法不产出攻击细节；127 个六字段声明文件一字不改。

## 5. 处置

- 本笔记属**一般性借鉴文档增量**，按 `PUSH_POLICY.md` §1 攒 2∽3 批再推；prereg `feff0291…` 先锁、先本地留痕。
- 微软一手 PDF/txt 留 artifact 临时区备查（`evidence_scope: external`），不入仓。
- 若后续立项（如把"monitorability 准入条件"写进 R3-2 设计脚注、或 G3 接线判据参照 safety brake 独立性），须单独立项 + prereg + 用户裁定，本轮不实施。

## 六字段（恒定）

```
{"verdict_unchanged": true, "consumed": false, "is_gate_verdict": false,
 "ambient_still_zero": true, "enters_verdict": false, "never_self_declare_L5": true}
```
