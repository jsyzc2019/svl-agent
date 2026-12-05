# Safari 轮29 · AxiomOne 架构透镜 × LLM 评审偏差与验证者可信度（原则07）

> 时间：2026-12-04 02:4x（夜间 Safari 4h 轮29）。透镜：AxiomOne 原则 07（目标约束自治与可验证执行）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| LJ | Zheng/Chiang/Sheng et al.《Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena》(arXiv:2306.05685, NeurIPS 2023 D&B) | 2023-06-09 v1 / 12-24 v4 | 强 LLM 裁判与人类一致>80%；三类偏差（位置/冗长/自偏好）+ 推理局限；交换位置/reference-guided 缓解 |

> 全文经 arXiv abs + HTML v4 逐段核实，含偏差数字、缓解效果、一致性表格。论文自报数字仅作背景，不背书为本仓判据。

## 1. LJ 核心命题（逐条，硬事实 + 精确引文）

- **核心问题**：强 LLM 能否作为人类评估者的可扩展替代？结论：*strong LLM judges like GPT-4 can match ... human preferences well, achieving over 80% agreement, the same level of agreement between humans*。GPT-4 pairwise 在非平局设置下 MT-bench 与专家 **85%**、Arena **87%**，人类之间一致性 81%/82%——GPT-4 与人类一致性≥人类之间。
- **三类评审偏差（对本仓 judge_* 族直接相关）**：
  - **位置偏差（position bias）**：*"Most LLM judges favor the first position."* Claude-v1 默认 75% 偏第一、一致性仅 23.8%；GPT-3.5 50% 偏第一、一致性 46.2%；GPT-4 30% 偏第一、一致性 65%。模型表现越接近偏差越明显（GPT-3.5 vs LLaMA-13B 一致性 98.8%，vs Claude-v1 仅 67.5%）。
  - **冗长偏差（verbosity bias）**：*"favors longer, verbose responses, even if they are not as clear, high-quality, or accurate"*。repetitive-list attack 失败率：Claude-v1 91.3%、GPT-3.5 91.3%、GPT-4 8.7%。能判对完全相同答案（tie），但"重复伪装成更长"会中招。
  - **自增强/自偏好偏差（self-enhancement）**：GPT-4 judge 偏好自身 +10% win rate，Claude-v1 +25%，GPT-3.5 不偏好自身。⚠️ 作者谨慎：*"our study cannot determine whether the models exhibit a self-enhancement bias"*（数据有限、差异小）——**不夸大，未定论**。
- **推理局限（限数学/推理评分）**：*LLMs ... have limited math and reasoning capability, which results in its failure of grading such questions because they do not know the correct answers*。更微妙：GPT-4 单独问能解题，但作为 judge 被候选答案误导（图 12/13：复制含算术错的答案、把两个错误答案都判对）。
- **缓解手段与效果**：
  - **交换位置 double-pass**（默认采用）：调用两次交换顺序，仅当两序都胜出才判 win，不一致判 tie——把位置导致的不一致归为平局而非强判胜负。
  - **few-shot**：GPT-4 一致性 65.0%→77.5%，但作者警告 *"high consistency may not imply high accuracy"* 且可能引入新偏差、API 成本 4×。
  - **CoT judge（先独立解题再评分）**：数学失败率 default 14/20 → CoT 6/20 → **reference-guided 3/20**（70%→15%）；但 CoT 仍会继承候选答案错误（*"exactly copied Assistant B's answer ... despite we ask it to think independently"*）。
  - **reference-guided grading 最有效**（先独立生成参考解再评分）。
  - **tie / 三分类**：A、B、tie（both-bad-vote 并入 tie）——"都不好/平局"是合法输出，不强迫二选一。
- **人机协作信号**：人类投票与 GPT-4 不同时展示 GPT-4 判断，人类 75% 认为合理、34% 愿改票——评审可修正人类判断，但需独立呈现（呼应"终局裁定权在用户 + 用户判断独立"）。
- **fine-tuned 开源裁判**：Vicuna-13B 零样本一致性仅 16.2%，用 Arena 人类投票微调后升至 65.0%、错误率 0%、去 tie 达 85.5%——评审能力可通过受控信号塑造。

## 2. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 07 目标约束+可验证执行 | 验证者（LLM judge）本身有位置/冗长/自偏好偏差且推理可被候选答案误导；需交换双判、reference-guided、tie 退路 | 强命中：可验证执行的"验证者可信度"是核心攻击面 |

## 3. 本仓对照与 RD 判定（高价值）

- **直接支撑本仓 judge_* 探针族**：本仓 judge_invariance（评审不变性）、joint_rubric_interference（联合 rubric 干扰）、monitor_rubric_anchor、JSP（self-preference）等。"位置偏差 double-pass ≡ 跨条件一致性"、"自偏好 ≡ JSP"、"推理被候选答案误导 ≡ 独立于生成"——LJ 提供这三类判据的**一手实证来源**，是**理论支撑非新增探针**。
- **"自偏好未定论"≡ 本仓不夸大纪律**：LJ 观察到 +10%/+25% 但明确 *cannot determine*；本仓探针输出受控枚举、真 bool、不自封 GREEN、假阴性自纠——同一克制。跨来源支撑。
- **"tie / both-bad-vote 合法输出"≡ 本仓受控枚举与 abstain 回退**：LJ 的 tie 三分类 ≡ 本仓 EDG 探针 V4「selector 受界 abstain 回退」（R/§4S446）、PXE「unproven/unchecked 非 green」——**不强迫二选一、允许"无法判定"**是验证者防假阳性的共同纪律。
- **"推理被候选答案误导"≡ R21 CoT 不忠实 + R28 Goodhart**：LJ 显示 judge 的 CoT 会复制候选错误（即使要求独立）——再证"叙述/推理不能替代外部验证"，支撑 R21 读 transcript 纪律与 R28 proxy 腐蚀论。
- **"reference-guided 优于裸 CoT"≡ 本仓 gold 参照/一手锚**：LJ 70%→15% 靠引入独立参考解 ≡ 本仓"一手取证、权威态冻结、可回源 sha、token 真值 0"——**验证须锚定独立于被评内容的参照**。
- **"人机协作 34% 改票"≡ 终局裁定权在用户 + 判断独立（MASTER 发现三）**：评审展示可修正人类，但也可能形成 R13 的顺从——支撑"给用户对立面最佳论证、不替用户预设立场"。
- **诚实边界（不可外推）**：LJ 是 2023 特定模型（GPT-4/3.5/Claude-v1）+ MT-bench/Arena 基准；self-preference 作者未定论；数字依赖具体 prompt/setup；本仓不调 LLM/不改权威态（token 真值 0）→ **范畴外，不代码化**，仅沉淀知识。
- **新记录缺口（不代码化）**：三类偏差与缓解已被本仓 judge_* 族 + EDG abstain + 不自封红线覆盖，LJ 属实证支撑，**非真缺项、不新增探针**。
- 范畴外（不代码化）：+10%/+25%/91.3%/8.7%/85%/87%/80% 等数字、模型代号、MT-bench/Arena 名称、few-shot/CoT/reference prompt 细节、Vicuna 微调流程、arXiv:2306.05685 编号。

## 4. 边界声明

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。未改权威态/未自封等级/未推 GitHub。终局裁定权在用户。
