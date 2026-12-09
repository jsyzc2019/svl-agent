# 张俊林《AI 自我迭代改进（RSI）：方法、实践及其局限》深读与自体检

> 一手来源：《离真正的 RSI 还有多远？》（CSDN / CSDNnews，2026-12），张俊林在 **2026 奇点智能技术大会（SITS 2026）** 的演讲实录。原文 <https://mp.weixin.qq.com/s/le0CoOFbkOnYT4yR_Vq2uA>
> 取证：微信文章一手 HTML 4,122,628 B，SHA256 `a386a274…`；正文 6,201 字 / 130 行。**用户特别要求关注 PPT 截图中的架构与流程**，故 20 张配图逐张读取解析——其中 12 张为 1080×5xx 实质 PPT、6 张 700×80 装饰条、1 张 GIF、1 张长图（会议规划广告）。下文标注「截图」的内容均为正文文字之外、从 PPT 图像读取的一手信息。

---

## 0. 核心判断（先给结论）

张俊林的立场与本仓长期坚持的诚实边界**高度同向**：

1. **强 RSI（无人值守）与当下实践是两回事**。强 RSI = AI 自己设计模型结构 + 寻找/清理数据 + 完成训练 + 迭代出更好版本 + **由新版本接着迭代下一版（不是人再组织一遍）**。Jack Clark 预测 2028 年底 60% 概率实现无人值守（截图 slide_02；自报预测，按 KB-RSI07 折价）。当下多数实践是**有人值守**。
2. **很多"模型 RSI"实际迭代的是数据**。MidTool / RSI-Dojo / RSI-Craft / BigBang / CodeMidas 改的是数据、任务、环境、造题策略——「数据在改进，不能由此推断模型已经能够自主完成一轮研发」。
3. **两道现实门槛**：成本（决定能试多少次）、优化目标与验证器（决定试出来的高分是不是真解决问题）。后者正是"钻评分空子"——指标上去但问题没解决。
4. Auto Harness 的价值是**不换大模型也能改进应用**，但工程师仍参与；"三天"是跑出方案的时间，不是替换线上系统的工期。
5. 用早期 Vibe Coding 类比今天 RSI：短期说法冒进、实际以人机协作为主；长期相信 AI 能自主设计更强版本。两者不矛盾。

---

## 1. 截图中的架构与流程（用户重点关注）

### 1.1 AI 生态中可应用 RSI 的各个环节（slide_04，截图）

```
大模型训练                                   AI 应用
训练 → 预训练 → Mid-Training → 后训练        ┌─ 预训练 ─┐
        │合成数据RSI     合成数据RSI          │          ↓
        ↓                                    │      [RSI 闭环] ──→ AI 应用
    合成数据RSI      SFT / RL ←─ Coding Agent │       ↑   ↓      Auto Harness
                       ↑   (训练任务/运行环境)  └─ Mid-Training ─┘
                       └────────── 合成数据 RSI 回流 ────────────┘
```
- 训练侧分预训练、中期训练（Mid-Training）、后训练；合成数据 RSI 贯穿多阶段。
- **Coding Agent** 通过「训练任务 / 运行环境」支线接入 SFT/RL。
- 中央是独立的 **RSI 闭环**（预训练 → 后训练 → Mid-Training 循环），再输出到 AI 应用的 **Auto Harness**。
- 关键读法：图中的 RSI 闭环是**局部环节闭环**，不是"AI 自己组织整轮研发"。

### 1.2 Auto Harness 基本原理（slide_12，截图——核心流程）

```
┌─ One step of the outer loop ─────────────────────────────────────────┐
│ outer loop: keep each rewrite only if better                         │
│  AH₀ ──iterate──→ AH₁ ─────────────────────→ AH₉₉ ←──(回流)          │
│                                    latest accepted rewrite: step 138 │
└──────────────────────────────────────────────────────────────────────┘
             ↓ evaluating AH₁, zoomed in: a benchmark composed of benchmarks
   ┌────────────────┐   ┌────────────────┐   ┌────────────────┐
   │ harness eng.   │   │ algorithms     │   │ ML engineering │   ...
   │ (map many runs │   │ (map many runs │   │ (map many runs │
   │  per each cand)│   │  per each cand)│   │  per each cand)│
   └───────┬────────┘   └───────┬────────┘   └───────┬────────┘
           └──────── reduce ────┴────────────────────┘
                              ↓
                      [aggregate score] ──→ 回流外层
```
- **外层**：`AH₀ →(iterate)→ AH₁ → … → AH₉₉`，**只在更好时保留改写**（keep each rewrite only if better）。截图标注 "latest accepted rewrite: step 138"。
- **内层**：evaluating AH₁，是"benchmark composed of benchmarks"，分 **harness engineering / algorithms / ML engineering** 三类，每类对每候选 map 多次 run（阶梯图），reduce 到 **aggregate score**。
- aggregate score 回流外层决定是否保留改写 → 闭环。
- 正文补充：训练/验证切分，验证指标改善则保留、否则换方案；同一大模型换 Harness 效果差别很大。

### 1.3 No Second Run：预训练拆成可验证小闭环（slide_05，截图）

```
RSI for Pre-training (propose → update → run ✗ → measure; does not work in frontier pre-training)
   ├─ Debugging      Detect anomaly, attribute root cause, eliminate it
   │    goal: anomalies → zero
   │    ├─ Infra Debugging Loop   (Internal metrics → root cause attribution)
   │    └─ Data Debugging Loop    (Output patterns → data source/pipeline attribution)
   ├─ Headroom        Judge checkpoints by their potential, not today's score
   │    goal: post-training headroom
   │    └─ Recipe Loop: Pilot 1 (1T tokens) → Pilot 2 (3T tokens) → Main run (11.8T tokens)
   │         Measure: Tiny-SFT → Learning Aptitude → Max-over-protocols
   └─ Experience-to-Metric   Turn experience-tuned modules into quantitative metrics
        goal: make design optimizable
        ├─ Classifier Development Loop (Build eval set → tune prompt/model → evaluate)
        ├─ Site Discovery Loop         (Seed sites → SEO expansion → verify relevance)
        └─ Crawl-Coverage Loop          (Retrieved count vs. SEO estimate → investigate gaps)
```
- 标题："从 No Second Run: Does RSI Stop at Frontier Pre-training?"；截图说明：三个月以 11.8T tokens 训出 30B-A3B 基座 801，同规模表现领先（自报，折价）。
- **Headroom 是本仓最应借鉴的一条**：预训练 loss 更低 ≠ 下游更好；对中间版本先做少量 SFT，再用下游任务比潜力。

### 1.4 Anthropic：强模型改弱模型 + 自动对齐研究员（slide_08，截图）

- 左图 **"Iterative improvement against ten alignment failures"**：十类对齐失败 = Deception / Sycophancy / Hallucination / Concealing uncertainty / Self-preservation / Prompt injection / Social bias / Privacy violation / Power seeking / **Reward hacking**。横轴 Methods tried in order，纵轴 Safety gain passed (%)；曲线逐步抬升，标注 Best method so far / Each method tried / Rejected (but capability)。
- 右图 **"AARs' hillclimbing progress over time"**：多个 AAR #1–#10 爬升曲线 + Human 基线；纵轴 Performance gap on chat tasks。
- 截图文字（自报）：截至 2026 年 5 月 Claude 写遍 80% 合并代码，工程师人均日产出约为 2024 年 8 倍，训练代码优化最高加速 52 倍；**但 Claude 仍欠缺研究选题与方向判断，尚不能自主创造后继模型**。
- 正文补充两种对齐研究组织方式：强模型提方案→生成训练数据→训练评估弱模型→迭代；多 Agent 组队分工提方案/备数据/验效果。

### 1.5 MiniMax M2* 模型迭代系统（slide_09，截图）

```
Human ──configure──→ ┌───────────── Agent Harness ─────────────┐
  (Configure harness: ┤ Hierarchical Skills │ Persistent Memory │
   write skills, tasks│ Guardrails(do not repeat failure cases) │
   set success criteria│ Evaluation Infra (tests, quality metrics)│
   Select the agent    ├─ Agent (M2*): read docs & logs, learn conventions,
   (Hierarchical skills,│  self-review code, chain tasks, generate reports,
   Persistent memory,   │  build & update memory, Cowork             ──┤
   Direct tasks via chat)└──────────────────────────────────────────────┘
  Review & decide ←──── (API results / Agent outputs / Plan status updates)
        ↓ RL Team — Example Experiment Workflow
 [1. Explan Plan (Human+AI)] → [2. Exp Dev & Run (AI)] → [3. Analyse & Report (AI)]
 → [4. Review & Discuss (Human+AI)] → [5. Exploit Loop (Human+AI)] →(back to 1)
 图例: □ Human | ■ AI autonomous | ■ Human+AI | ■ Harness component
```
- 截图核心句：**"Human steers at every layer, Model builds at every layer"**——每一层人都在掌舵，模型在每一层构建。这正是"有人值守"的精确图像。
- Agent Harness 四组件：Hierarchical Skills / Persistent Memory / Guardrails / Evaluation Infra。
- 5 步 RL 实验流中只有第 2、3 步是 AI autonomous，第 1、4、5 步是 Human+AI；第 5 步 "Exploit Loop" 回连第 1 步。
- 自报：M2.7 已能承担 30%–50% 的 RL 工作流（折价）。

### 1.6 CodeMidas：RL 环境/任务的 RSI 漏斗（slide_06，截图）

```
Source code ──→ 22,575 ──→ 16,027 ──→ 12,746 ──→ 11,930 ──→ 8,173 ──→ 5,545
                  ① Task Design    ② Test Construction   ③ Execution    ④ Post-rollout
                  (remove & refine) (input=front(task),   Consistency    filtering
                                     input=exec(ref,input))               High-quality RL env
                                     assert execute(solution,input)       Leakage checks (Completed code/cached source)
                                  Task+empty/Task+reference/             Solution audit (submitted code/verifier result/
                                  Fail×2/Any pass/Pass×4/Any/Any fail)   task query/reference → Detect FN/FP, Reviewing agent)
                                                                        Rollout outcome filtering (rollout pass/fail dots)
```
- 四阶段：Task Design（remove & refine）、Test Construction、Execution Consistency（task+empty / task+reference / fail×2 / pass×4 / any / any fail）、Post-rollout filtering（Leakage checks + Solution audit + Rollout outcome filtering，含 Reviewing agent 检测 FN/FP）。
- 漏斗从 22,575 收敛到 5,545 个高质量 RL 环境；覆盖 3,185 代码库 / 23 语言；MiMo-V2.5 经 GRPO 训练后五项基准全面提升（自报）。
- 截图结论句：**"体现环境自造与自动验证对自我改进的价值，但不构成模型自主训练闭环"**。

### 1.7 Kimi K3：自进化层级化知识图谱（slide_10，截图）

```
中心节点 → CS/AI, Coding, Biomedicine, Humanities, Math, Physics, Chemistry, and more
         → 各节点向外扩展（虚线待扩展/实线已建）
右侧流程: Keyword Set (same seed, expertly → Rare / GPU kernel / ...) → Material Retrieval
          (Misc public materials from the internet) → Academic article/Blog post/Code repo
          → Task Synthesis (choose one task type per reference: Coding/Knowledge/Math/.../and more)
```
- 截图说明：Agent 通过大规模网络探索持续扩展知识与代码领域概念体系，再据此检索材料、合成训练任务——**后训练任务合成使用自进化、层级化知识图谱**。

### 1.8 微博广告图检测平台（slide_13 + 正文 line 77-114）

- 业务背景：判断广告图是否让用户不适；难点是恶心标准依赖行业经验、边界模糊，原始模型只认"人体部位特写"、对专业伪装图漏判多。
- 样本：7,675 张人工标注广告图，其中 836 张不适。
- 方法：提示词自进化——用漏判样本补充"皮肤瑕疵/口腔特写/异物附着/病理/微生物/解剖类"等判定标准，让规则、标注、推理口径统一。
- 效果（自报，注意基线不同）：纯提示词 F2 = 0.930（追平线上最佳单一传统 ML）；提示词 + ML 融合 F2 = 0.954、召回 100%，高于线上融合系统 0.947；测试集识别率 96%、准确率 99%；150 张恶心图仅漏 6 张。
- **关键发现**：标注一致性已成系统效果天花板——同图/近重复图存在人工反标，继续堆模型/堆算力收益有限，必须把系统反馈到标注规则（沉淀价值：提示词即规则→样本驱动迭代→自动标注/建议/进化闭环）。
- 平台三任务 F1（线上 / 初始 / 优化后 / 提升）：字图 2 类 0.7861/0.8271/0.9443/+11.72%；Logo 15 类 0.7815/0.8833/0.9809/+9.76%；图片 100 类 0.6395/0.8384/0.8912/+5.28%。
- **两种比较必须分清**（截图与正文共同强调）：百类图优化后比线上模型高 **25.17 个百分点**（最终方案 vs 线上系统）；从平台初始模型到优化后增加 **5.28 个百分点**（这轮优化前后）。前者是终局差距，后者才是本轮 RSI 增益。

### 1.9 演进类比（slide_16，截图）

```
Prompt Engineering → Vibe Coding → Vibe Engineering → Loop Engineering
关键问题: 人和AI的合作关系是如何变化的?
```
- 从"告诉 AI 一句话就能写好代码"到"人仍需在关键环节发挥作用"再到"把更多步骤做成自动循环、人只在关键处介入"。

---

## 2. 严格去重：本仓已覆盖 vs 真空白

Explore very thorough 全仓检索结论：

| 演讲概念点 | 本仓状态 | 证据 |
|---|---|---|
| RSI B0–L1–L5 五级判据 | **已覆盖**（能力层级） | `RSI_LEVELS_ANCHOR_20261203.md:23-33`、`l1_l5_readiness_probe.py:28-37,82-87` |
| No Second Run / 局部小闭环 | **已覆盖** | `LOOP_CLOSURE_DEEP_READ_20261203.md:16,20-24`、`loop_closure_probe.py:5-11,29-46` |
| 两门槛：成本 / 钻评分空子 | **已覆盖** | `evolution_cost_accounting_probe.py:5-22`、`VERIFIER_AUDIT_DEEP_READ_20261203.md:85`、`grader_rule_audit_probe.py` |
| 有人值守 vs 无人值守（强 RSI 五条件） | **空白**（仅字样出现） | `SELF_EVOLUTION_AUDIT_20261207.md:15,54,76`、`IMPOSSIBLE.md:86` 有字样，无机械判据；"有人值守"全仓零命中 |
| 数据 RSI vs 模型 RSI 归属 | **空白** | 两字样零命中；近邻仅 `ai4ai_control_source_probe.py:13-15` |
| Auto Harness 双层循环完整性 | **部分/空白** | `harness.py:1` 仅单环；`LILIAN_WENG_DEEP_READ_20261206.md:20-25` 系统观；"两种比较"全仓零命中 |
| 控制源 ⟨D,S,E⟩ 尺 | 已覆盖（正交） | `ai4ai_control_source_probe.py` + `AI4AI_CONTROL_SOURCE_DEEP_READ_20261208.md` |

**真空白收敛为 4 条可机械检查的判据**（本轮落 RSIJ 只读探针）：
- **(A)** 强 RSI 五条件 + 版本间人重组断点检测；
- **(B)** modification_target ∈ {data,task,environment,harness,weights,training_loop} + 权重是否改变 + 是否声称模型 RSI 的一致性；
- **(C)** Auto Harness 双层循环六字段（保留门 / 评测切分 / 分数回流等）；
- **(D)** 两种比较的基线声明一致性（initial_model vs production_system，含中文别名"线上/平台初始模型"）。

---

## 3. 落地：RSIJ 只读探针

- 文件：`svagent/rsi_attribution_probe.py`（前缀 RSIJ，纯只读）
- 测试：`tests/test_rsi_attribution_probe_20261208.py`（37 项，含可证伪反例注入）
- prereg：`prereg_rsi_zhangjunlin_attendedness_20261208.json` SHA8 `af44eb9c`（代码变更前锁定）

四函数：

| 函数 | 判据 | flag 条件 |
|---|---|---|
| `classify_rsi_attendedness` | 五条件全真且无人工重组 → `STRONG_RSI_UNATTENDED` | 声称强 RSI 但条件缺 → `ATTENDED_OR_PARTIAL`；版本间人重组 → `SUCCESSOR_REORG_BY_HUMAN` |
| `classify_modification_target` | 权重/训练循环目标且权重改变且 AI 完成训练 → `MODEL_RSI_CONSISTENT` | 改数据/任务/环境/数据策略却称模型 RSI 且权重未变 → `MODEL_RSI_OVERCLAIM` |
| `audit_auto_harness_loop` | 六字段全真 → `TWO_LOOP_OK` | 无保留门 → `NO_RETENTION_GATE`；未切分 → `EVAL_CONTAMINATION_RISK`；无回流 → `OPEN_LOOP` |
| `audit_baseline_comparison` | 基线类型+值+依据一致 → `BASELINE_OK` | 依据指另一基线 → `BASELINE_MISMATCH`；未声明 → `BASELINE_UNDECLARED` |

**纪律**：受控枚举 + 真 bool（`bool` 伪装 `int` 一律 `INVALID_INPUT`，因为 `type(1) is not bool`）；中文锚点集中 `_A`；六字段边界固定；`pr_` 子对象隔离自报数字不进判定；不自封 L5；无 `live_regression`（`_LAZY` 保持 279）；不注册盲区。

**首轮 4 红均为真实张力，不放宽断言**：2 个基线反例用中文"线上/平台初始模型"表述，探针原只认英文枚举词 → 探针补受控中文别名（更严格识别混淆，非放宽）；1 个非 dict 输入测试期望 `BASELINE_UNDECLARED` 写错，实为 `INVALID_INPUT`（与其他函数一致，修测试）；1 个 sidecar 存全 SHA 却用前 8 位比，修测试比对全 SHA。修正后 37/37 全绿。

---

## 4. 本仓自体检（诚实边界，不移动任何尺子）

用 RSIJ 对本仓当前状态做结构判定——这是**借鉴的落点**，不是进步声明：

| 判据 | 本仓证据 | RSIJ 结构判定 |
|---|---|---|
| 强 RSI 五条件 | A4/A5 授权 daemon 自设 timer、出域取料（工程自发）；但采纳仍须 `user_adjudication=True`（`adoption_engine.py`）；kernel ambient 字段恒定（`constitution_amendment_a5.json`）；控制源 ⟨A,H,H⟩（S/E 人类锁定） | `successor_iterates_without_human_reorg=False`、`human_reorganizes_between_versions=True` → **非强 RSI**（`SUCCESSOR_REORG_BY_HUMAN` / `ATTENDED_OR_PARTIAL`）；即 **"有人值守的局部工程自发，无强 RSI 证据"** |
| 数据 RSI vs 模型 RSI | A6/A7 出域取料→候选提案→采纳，改的是策略/知识账本/提案，不训练权重、无真实模型训练运行时 | modification_target ∈ {data,harness}，`model_weights_changed=False` → 若声称"模型 RSI"则 `MODEL_RSI_OVERCLAIM`；本仓未如此声称，一致 |
| Auto Harness 双层循环 | `harness.py` 单验证修复环；A7 `chain_orchestrator` 有 SEEK/REORIENT 但非 benchmark-composed-of-benchmarks + keep-only-if-better 门 | 六字段不全 → 不可申领 `TWO_LOOP_OK`；本仓不自封 |
| 两种比较 | `gain_attribution` / `improver_gain_controlled_honesty` 已要求配对基线 | RSIJ `(D)` 与其同向：本仓改进提案须声明基线，否则 `BASELINE_UNDECLARED` |

**尺子不混用**：RSIJ 是"归属判据"（谁在改什么、是否无人值守），与审计 L0–L4、RSI B0–L5、控制源 L0–L3 **正交**，不映射、不替代、不移动。截图中的自报数字（60%、93.9%、+25.17pt、F2 0.954、52×、3,185 库）一律按 KB-RSI07 折价，不进判定。

**本仓不实现**：真模型训练 / 真 LoRA / 真 Auto Harness 运行时 / 知识图谱 Agent（存在 ≠ 有效性，KB-META-01）；探针仅结构占位与可证伪检查。

---

## 5. 与既往借鉴的关系

- 与 `HARNESS_ADAPTER_DEEP_READ_20261208.md`（配置条件增益、零优势组）同向：都要求"改进增益必须有配对基线/受控条件"，反对照抄数字。
- 与 `DEEPSEEK_V41FLASH_KV_DEEP_READ_20261208.md`（压缩轴防重复计）同向：都要求"组合增益须声明基线"。
- 与 `AI4AI_CONTROL_SOURCE_DEEP_READ_20261208.md`（控制源 ⟨D,S,E⟩）互补：AI4AI 判"控制权来源"，RSIJ 判"改动对象归属 + 版本间是否人重组"；本仓两者自体检均落在 L1/有人值守区间，相互印证而非相互抬升。

---

## 6. 结论

张俊林这场演讲给本仓的价值**不在能力宣称，而在边界的精确化**：它把"无人值守"拆成五个可检查条件和一个人间断点，把"模型 RSI"与"数据 RSI"用 modification_target 分开，把 Auto Harness 的双层循环与两种比较的基线写成可机械验证的结构。本仓把这些做成 RSIJ 只读探针后，诚实边界从"文字表述"升级为"可证伪的结构判定"：**本仓是有人值守的局部工程自发，无强 RSI 证据，控制源 L1，所有尺子未移动，终裁权在用户。**

未经明确指令未推送 GitHub。
