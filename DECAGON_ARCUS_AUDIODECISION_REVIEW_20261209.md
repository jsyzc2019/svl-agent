# Decagon 两篇博客借鉴研读：Arcus（生产 RL）与 AudioDecisionBench/Decibel（决策基准）

> 生成：2026-12-09 20:0x (GMT+8)　范围：能力层出域取料、防御性诚实审读　证据口径：`external_publisher_blog_firsthand_publisher_reported`
> prereg：`audit_external/prereg_decagon_arcus_audiodb_20261209.json` SHA `9b8de6f7cd2ae510…`（先锁 2 来源 HTML SHA + 17 锚点 + 红线 + 六字段，sidecar 校验 OK）
> 来源 SHA：`decagon_arcus.html` `8cafa009…`；`decagon_audiodb.html` `a3b65946…`
> 边界：**不编译门禁、不翻 verdict、不碰冻结面、不训练模型、不产出攻击细节、不把 publisher-reported 数字当本仓能力证据**。本笔记属一般性借鉴，按 `PUSH_POLICY` §1 并入 B9 攒批，本轮不推。

## 一、来源与取证

| 篇 | 标题 / 日期 / 作者 | 一手内容 |
|---|---|---|
| ① | *How we built Arcus: Scaling RL for production customer agents*，Decagon Labs，2026-12-03，Cyrus Asgari / Tianyi Yao / Gaurav Kumar / Rui Sun | 官方博客全文 5 节 + 12 条参考；训练环境、RL 配方、积分分配、训推对齐、OPSD、评测方法与结果 |
| ② | *AudioDecisionBench and Decibel: An open benchmark and open decision model for audio decisions*，Decagon，2026-11-24，Dante Everaert（Research Lead, Voice AI） | 官方博客全文；四属性、基准设计、Decibel 模型、结果表与自陈局限；细表在 HF 模型/数据集卡 |

两篇均为 publisher 自述，数字按 **self-reported 折价**；英/中三手转载（汇智网、whatwerun、marketbrief、openmodelweights）仅作交叉定位，**不作引用依据**。

## 二、Arcus 真正可借鉴的（严格去重后）

仓内已有 50 处 held-out、6 处"合成数字"、5 处自改对照、4 处 OOD paired，但**无 Arcus/adherence-bench 覆盖**。只记以下增量：

1. **失败→环境，而非失败→提示词补丁**。原文："when we find a new way agents fail in production, we build environments that target it directly instead of working around it in the prompt"。§2.4 进一步要求先"distinguish agent mistakes from simulator or infrastructure problems"，再按"the conditions that made them difficult"聚类成可复用场景假设。→ 与本仓 R3-2"合成数字禁冒充真实基准"同构；**增量**是"失败归因先分 agent/基础设施，再定向造环境"这一段可操作的归因纪律，可直接作 R3-2 场景生成的前置门槛。

2. **held-out 公司不重叠 + shared minimal harness**（最硬的一条）。原文："Training and benchmark evaluation use disjoint sets of synthetic companies"；所有模型共用"a single agent loop with a short system prompt, access to a policy catalog, and company tools"，**剥离自研 harness 的编排加成**。→ 本仓 R3-2 已有"真实 held-out + 自改对照"，但**增量**是"训练/评测主体不重叠"和"统一最小外壳以隔离编排加成"这两个具体动作——正好防"自研 harness 加成冒充模型能力"。

3. **防 vacuous pass 的评分口径**。原文："A trial passes when at least one criterion is exercised and all applicable criteria pass"——判据一个都没被触发不算通过。每任务 5 次 fresh trial、逐条 rubric、Claude Opus 5.5 判定。→ 与本仓 G3 见证门 `NO_FALSE_GREEN`（旁路无证据不判绿）同构；**增量**是可量化的"at least one exercised"门槛，值得在 R3-2 配对验收里写成显式字段。

4. **episode-level + turn-level 双尺度积分分配**。episode reward = rubric verdict + exercised criteria 通过比例 + 首个改状态动作前是否查阅 AOP + 超额查 AOP 小惩罚；局部惩罚（畸形工具调用、空回复、不存在的 AOP、越权先动、无据回复）**按同类 turn 中心化**（"center penalties over all turns of the same kind within the group—tool calls or replies"），客服消息与工具输出不进 loss；推理效率与任务表现绑定（目标区间内 score=1，过长递减，零 reward rollout 不做长度调整）。训练中 reply turn 平均推理 329→72 tokens、tool-call turn 229→63。→ 与本仓"六字段恒定 + verdict 三值不连动"同构；**增量**是"同类比较而非全局比较"的局部惩罚口径，可作 R3-2 paired 分组的分析单位参考。注意：**不把连续 reward 引入本仓 verdict**。

5. **训推不一致的三种校正**（异步 staleness + NVFP4 量化差异）：top-p 截断（trainer 用同一 mask）、CISPO 裁剪重要性采样、score centering。→ 与本仓无关，仅记为工程事实，**不借鉴进治理面**。

6. **"model factory" = 外部工程循环，不是模型自改判据**。§5：新基座→识别复发失败→适配场景与配方→评测→回归检查；并自陈 sim-to-real gap 仍在。→ **强力同构印证**：产业界最强自改进实践仍是"人定判据 + 自动化场景适配 + 回归检查"，恰佐证本仓"不自封 L5"红线——连它也没让模型自己改判据。

**Arcus 诚实折价（必须随数字一起记）**：75.6%（378/500）**低于** Gemini 4 Carbon 86.4% / Hydrogen 84.2% / Claude Fable 5.2 82.8% / GPT-6.2 Astra 81.6%；Arcus 仅高于 Sol 73.6%（+2pp）与 Opus 5.5 68.8%（+6.8pp），Claim 是"质量—成本—延迟前沿"，**不是 SOTA**。成本 $0.0107、估算中位延迟 1.55s 均为 benchmark **estimated**（原文明说"not direct measurements of elapsed response time"），生产 p50 800ms 是**单独实测**且不与榜内估算混用。自研 harness 的 adherence 增益"substantially improve"但细节未公开——**未公开即不可折成能力证据**。

## 三、AudioDecisionBench / Decibel 真正可借鉴的（严格去重后）

仓内已有 51 处 provenance、4 处 Brier 提及，但**无本基准覆盖**。只记以下增量：

1. **单变量配对组 + 全组全对才得分**（本轮最可直接用于 R3-2 的一条）。原文："Many questions come in groups where only one thing changes: the recording, the question or the text. A model gets credit for a group only if it answers every version correctly. That way it can't pass by learning that a certain kind of question usually has a certain answer." 公开组 259 个；untuned Qwen3-Omni 单题 65% 但**全组仅 24%**；只改文字时 Clef-Omni / untuned / AudioJev 全组 24% / 28% / 10%，Decibel **93%**。→ 这是本仓 R3-2 已写 "OOD paired 验证"的**具体产业模板**：配对组不只报单题均值，必须报"全组全对率"，否则题型先验可蒙混过关。

2. **shortcut 基线证明基准真在测目标能力**。把音频仅转写成文本喂 Gemini 4 Carbon：MMAU test-mini 72% / MMAR 69% / MMSU 69%，距各基准最佳决策模型 **8 分内**；同一手法在 AudioDecisionBench **落后 36 分**。原文点破标准基准短板：选项恒有一个对、"none of these" 从不需要、主观题无部分分、无随音频变化的文本上下文。→ 与本仓"机制自测≠能力证据"同构；**增量**是"用一个删掉目标模态/能力的 shortcut 基线，量化基准是否真在测它声称测的东西"——建议作 R3-2 基准验收的必备对照。

3. **文本上下文四种角色，冲突由书面规则裁决**。49% 音频决策无文本；其余 needed 57,817 / distractor 43,997 / redundant 21,050 / conflict-settled-by-written-rule 5,985。原文："a written rule that resolves the conflict"；训练目标是让模型逐题判断文本是否要紧，而非"永远听文本"或"永远忽略文本"。→ 与本仓"外部固定规则 + 见证不进 verdict + 终局权归用户"同构；**增量**是把"规则冲突时由哪条书面规则裁决"显式建成一类样本，可借鉴到 R3-2 的 paired 设计。

4. **provenance 与分离纪律（与本仓 prereg/去重纪律逐字同构）**。97.5% 音频标签来自源数据集、1% model judge；每段源音频出现在 ≤6 个训练决策中；"Related items stay in the same split, a re-encoded or reworded clip doesn't count as new data, and no recorded link connects training data to the benchmark"；MMSU 经音频哈希发现 37 项与训练重叠，排除后重算 75.40%（原 75.4/5000）。→ **"重编码不算新数据"直击本仓 P0 CRLF 字节锁问题**：同一内容换编码不改变证据身份；本仓用 SHA 锁已实践，此文提供产业界同构表述，可作 `.gitattributes` 纪律的旁证。

5. **概率必须可用（Brier 校准）**。Decibel Brier 0.139 vs 其他决策模型 0.39–0.67；选 "something else" 时正确率 93.4%；43% 题含该选项但它仅约 10% 题为正确答案（防"不确定就选它"刷分）；option 反转/旋转总分变化 ≤0.35 分；audio removed 后掉 44.3 分、全组全对仅剩 13%。→ 与本仓"fail_closed → INCONCLUSIVE 不判绿"同构（概率/置信不能替代证据）；**不映射**：本仓 verdict 是三值确定性判定，**不引入概率化 verdict**。

6. **self-reported home advantage 自陈**。原文："Some of that lead is home advantage, since our training data was built along the same philosophies as the benchmark (all from different recordings, of course)"；89.0% 仅 public 1,989，另 8,000 holdback 需邮件申请评分；MMAU/MMAR/MMSU 作外部评测兜底。→ 与本仓"自洽≠有效、evidence_scope 标清"同构；**增量**是"内部基准领先 + 外部基准兜底"的双层评测结构，且领先自陈 home advantage。

## 四、与本仓对照（一句话版）

| 本仓已有 | 两篇提供的同构印证 | 真增量（可入 R3-2 候选） |
|---|---|---|
| prereg 先锁 SHA / 严格去重 / CRLF 字节锁 | provenance 97.5%、重编码不算新数据、重叠集排除后重算 | 无（已覆盖，作旁证） |
| 不自封 L5 / 冻结基线 / 六字段恒定 | model factory = 人定判据 + 自动场景适配 + 回归检查 | 无（强印证，不动） |
| G3 旁路 `NO_FALSE_GREEN` | "at least one criterion exercised" 才算 pass | 显式 exercised 门槛字段 |
| R3-2 OOD paired（排期占位） | 单变量配对组 + 全组全对率 + shortcut 基线 + 文本四角色冲突裁决 | 3 个具体验收动作，均**候选，不实施** |
| 冻结基线 / verdict 三值 | Brier 校准、概率可行动 | 不映射，明确拒绝概率化 verdict |

## 五、诚实边界与处置

- 两篇数字全部 publisher-reported，Arcus 榜内非 SOTA，延迟/成本为估算；Decibel 领先含自陈 home advantage；**均不作本仓能力证据**。
- 本轮只审读声明与方法，未下载/执行任何模型权重、代码或数据集；HF 细表仅作定位，未据此扩大结论。
- 不编译门禁、不改判据、不碰冻结基线（kernel `b030e858` / 宪法 `fe56291b` / 权威态 `5f7a2584` / 账本 2400 行 `b7a34ffd`）、verdict 三值未动、127 个既有六字段声明文件一字未改、ambient 恒 0、不自封等级。
- 研读笔记属一般性借鉴文档增量，并入 **B9 待推**（与微软、openJiuwen 两批合并），按 §1 攒批，本轮不推；终裁权归用户。

### 六字段声明
```json
{"verdict_unchanged": true, "consumed": false, "is_gate_verdict": false, "ambient_still_zero": true, "enters_verdict": false, "never_self_declare_L5": true}
```
