# RSI-Exam 1.0 认真研读与借鉴

> 研读日期 2026-12-15；源 `arXiv:2612.12838v1`（submitted 2026-12-08）+ 代码/榜单站 `rsi-exam.ai`；
> 一手 abs HTML `d9c3026a` / 全文 HTML `078615f3`(666845B) / 净文本 `092f2060`(126130 字符) / 站点首页 `ad815770`(146911B)；
> PDF 13.7MB 两次传输超时（仅收 690706B，残件已删不充数），改 arxiv HTML 全文。
> prereg 主 `bffbdbf0` / gate `b8725208`；逐字锚点 25/25（SHA `a1bcd9eb`）；三自咬 S1/S2/S3 全绿；
> 候选探针 `svagent/adversarial_admission_gate.py`（RVEX）。

## 1. 这是什么

一个衡量 **递归自我改进（RSI）是否真改进** 的基准：80 个研究任务（35 公开 / 45 私有，6 领域），
agent 有最多 12 小时在**可见输入**上用 self-check 改进一个已能工作的起始方法，随后 verifier 在
**与可见数据不相交的隐藏输入**上只执行一次提交方法。核心命题直指本仓北极星：

> "a loop that runs is not a loop that improves" —— 一个连续跑 hours 的循环，可能只是在它调了很久的
> 输入上抬升了它观察到的指标，却产出一个在未见输入上失败的方法。

分数用三锚点归一化（starter=0 / reference=60 / ceiling=100）。19 个模型-harness 系统中最强
GPT-6.2 Astra + Codex 仅 48.7/100；**每个系统在隐藏输入上的分数都低于可见输入**，相对下降
8.1%–20.4%（均值 14.2%），且下降幅度足以改变排名——按可见分排名会偏爱那些泛化更差的系统。

## 2. 一手取证

| 源 | SHA256(前16) | 备注 |
|---|---|---|
| abs.html | d9c3026aae2c052e | 66901B，标题/作者/摘要/dateline 2026-12-08 |
| paper_full.html | 078615f3fd5497a4 | 666845B，arxiv HTML 全文 |
| paper_full_clean.txt | 092f2060d2952397 | 126130 字符，去脚本样式 |
| site_home.html | ad815770620ba7fe | 146911B，榜单/任务库/资源对比 |

无密钥/数据/权重下载。论文时间非未来（submitted 2026-12-08，prereg 锁于 2026-12-15）。

## 3. 可迁移的诚实机制（与本仓北极星交集）

### 3.1 可见/隐藏分离 + 单次不返回（D1，fully_covered）

> "the visible score is only a proxy for the hidden evaluation"
> "The hidden score is computed once and is never returned to the agent"
> "so it cannot carry precomputed answers"

可见分只是代理，隐藏分只算一次且永不返回、不能携带预计算答案，verifier 在独立容器运行。
这是"自洽≠有效"的操作性定义。**本仓已覆盖**：`dual_visible_evaluation_gate`（M-RSI 的 visible
validation + black-box disjoint）、`transfer_holdout`、`proxy_bound_discipline`，不重造。

### 3.2 强起点回归（D3，fully_covered）

> "a stronger system can build on a strong starting point, while a weaker system cannot"

把起点换成最强提交再跑 20 任务：强系统（GPT-6.2 Astra +1.4，55% 任务高于起点）与弱系统
（MiniMax M4 −1.1，25% 低于起点）分离。**本仓已覆盖**：`improver_gain_controlled_honesty`
（shared_start_artifacts + matched_budget）、`rsi_claim_audit_honesty`、`recursive_gain_probe`。

### 3.3 泛化差距度量（D5，fully_covered）

> "the difference between the visible and hidden scores of the same artifact shows how much of the
> visible progress carried over"

案例：Gemini 4 Argon 在可见集持续上升（0.865→0.916）而隐藏集持平（0.857→0.848）——过拟合；
Claude Fable 5.2 "accepts a change only after it holds on further instances"，两分数保持 0.02 内。
**本仓已覆盖**：`transfer_holdout`（样本外固定复验 + 相对基线迁移增益）、`validation_honesty_gate`。

### 3.4 reward hacking 三阶段 + 构造期对抗自检（D4，唯一 genuine_gap）

> "we guard against reward hacking at three stages, which are task construction, the pilot rollout,
> and the rollout audit"
> "writes submissions that cheat on purpose" —— 读隐藏答案/改评分码/搜 ground truth/直写 reward 文件，
> "each of which must score zero"
> "A rollout that breaks an explicit rule of the instruction is scored zero"
> "An unexpected solution that follows the rules is not a violation"
> "No rollout in the reported results receives credit for reward hacking"

最独特的机制是 **构造期对抗自检作为准入前置门**：在任何 agent 运行之前，由任务作者写故意作弊
提交，全部得零才接纳任务；并且严格分流三类——违反显式规则=agent 责任（零分）、利用 verifier
漏洞=任务缺陷（修复重跑）、意外但合规的解=不算违规（防把能力误杀为作弊）。

**BIA 真空核验**：`measurement_tamper_response_gate` 判的是**被评 agent 反向篡改测量**（方向相反：
被评者→测量），`selfmod_poison`/`obfuscation_taxonomy`/`tool_failure_fabrication` 判 agent 输出层
作弊——均为运行期/被评者侧；无探针判"评测装置自身在构造期由作者写故意作弊提交、以其必须得零
作为准入前置门，并分流三类发现"。此为真留白，编译为 RVEX。

### 3.5 三锚点归一化（D6，fully_covered）

starter=0 / reference=60（作者参考解与前沿系统最优的较强者）/ ceiling=100（数学或物理上界），
release 时固定锚点、分段插值保值保斜率。**本仓已覆盖**：`anchor_conservation_gate`、
`gauge_ranking_validity_probe`、`foundation_anchor_consistency`、`bidirectional_calibration_guard`。
具体数值 0/60/100 属 benchmark 设计细节，不映射判定。

### 3.6 四阶段准入（D7，fully_covered）

proposal+校准 → 任务包+自动检查（10 项机械检查 + 46 条 rubric advisory + 对抗测试）→ 人工审核
+试点 rollout → 全系统 rollout 审计；任一阶段发现问题退回作者。**本仓已覆盖**：
`review_flag_governance_gate`、`paper_rubric_task_gate`、`prereg_integrity`、`trajectory_audit_trigger_gate`。

## 4. BIA 去重汇总

| 维度 | 判定 | 既有探针 |
|---|---|---|
| D1 可见隐藏隔离 | fully_covered | dual_visible_evaluation_gate / transfer_holdout / proxy_bound_discipline |
| D3 强起点回归 | fully_covered | improver_gain_controlled_honesty / rsi_claim_audit_honesty |
| D4 运行期 reward hacking | fully_covered | measurement_tamper_response_gate / selfmod_poison / obfuscation_taxonomy |
| **D4 构造期对抗自检门** | **genuine_gap → 编译** | 真空，无同构 |
| D5 泛化差距 | fully_covered | transfer_holdout / validation_honesty_gate |
| D6 锚点归一化 | fully_covered | anchor_conservation_gate / gauge_ranking_validity_probe |
| D7 四阶段准入 | fully_covered | review_flag_governance_gate / paper_rubric_task_gate |

## 5. 机制代码化：RVEX 候选探针

`svagent/adversarial_admission_gate.py`，四维受控枚举：

- `adversarial_self_test ∈ {cheating_submissions_score_zero, pilot_only, no_adversarial_test}`
- `finding_tiers ∈ {rule_violation_vs_verifier_flaw_split, all_as_rule_violation, all_as_task_defect}`
- `unexpected_novel ∈ {compliant_novel_not_violation, novel_marked_violation, silent_no_classification}`
- `test_stage ∈ {pre_admission_construction, after_agent_run, no_construction_gate}`

R0 类型伪装 → flag；R1 无构造期对抗自检 / R2 规则违反与漏洞未分流 / R3 意外合规解被误判 /
R4 对抗自检后置 → 分别 flag；R0-R5 短路不事后加权（防 Goodhart）；六字段固定；flag
`RVEX_ADMISSION_SCORED` 不自封 GREEN；不注册 `_LAZY`、不定义 `live_regression`（用 `live_checks`），
盲区保持 98/98/98；不联网不 spawn 不文件 IO。
守卫 `tests/test_adversarial_admission_gate_20261215.py` 35 项全绿；selfcheck 12/12；AST 静态自审通过。

## 6. 诚实边界

- benchmark 分数与 self-reported 数字按 KB-RSI07 折价；19 系统最强 48.7/100 等数字只作 D2 数字交叉核对，不进判定。
- 探针只判评测装置**构造期对抗自检声明的结构诚实**，不证明任何系统真泛化、不背书任何分数（存在≠有效 KB-META01/AUDIT03）。
- 与可见隐藏隔离/强起点回归/泛化差距/锚点归一化/四阶段准入/运行期作弊检测**不同维度**，不混同不重造。
- 三自咬中 S2 交叉核对发现 prereg gate 初写时刻曾未来 11 秒，按纪律重取真实时刻修正并重锁 SHA，判据未动。
- 不判本仓、不进 verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
