# Reflexion × RSI Bench 双仓库深读 —— 研究治理完整性（RGI）

日期：2026-12-03
纪律：RD-1～RD-5，一手源码取证→对照本仓→真缺项才代码化→重叠/范畴外沉淀知识。

---

## 0. 三个链接的取证诊断（先说清楚）

用户给了三个链接，两个截断、一个完整：

| 用户给的 | 诊断 | 处理 |
|---|---|---|
| `github.com/noahshinn/refl` | 404；枚举用户仓库后唯一以 `refl` 开头的是 **`noahshinn/reflexion`**（NeurIPS 2023，arXiv:2303.11366） | 按唯一匹配取证 |
| `github.com/UKGovernmentBE` | 404；作为用户/组织均不存在；search 唯一匹配组织 **`UKGovernmentBEIS`**，其下有 **103 个仓库**（inspect_ai / control-arena / reward-hacking-misalignment / optstop …） | **无法唯一确定仓库，已向用户确认后跳过** |
| `GitHub.com/scaleapi/rsi-benchmark` | 可达，**RSI Bench**（评估 AI agent 能否研发下一代模型） | 直接取证 |

取证方式：GitHub Trees API 全树（reflexion 511 条、rsi-benchmark 8588 条，均 `truncated=False`），
raw 精读核心文件。token 仅内存读取不回显；raw 阶段部分文件 SSL 超时，分批重试，关键文件均已取到。

---

## 1. 两仓库定位与其对本仓的价值

### 1.1 `noahshinn/reflexion`（HEAD `218cf0ef`，pushed 2025-01-14）
NeurIPS 2023《Reflexion: Language Agents with Verbal Reinforcement Learning》官方实现。
核心：**把失败反思写进持久记忆，跨 trial 累积，而不更新权重**（verbal RL）。
README 定义 4 种受控反思策略：`NONE` / `LAST_ATTEMPT` / `REFLEXION` / `LAST_ATTEMPT_AND_REFLEXION`；
`use_memory` 开关决定跨 trial 是否累积 self-reflection（关掉即 baseline）。

### 1.2 `scaleapi/rsi-benchmark`（HEAD `a7c98366`，pushed 2026-12-01）
RSI Bench：评估 AI agent 是否具备推进 AI R&D 的能力（on-policy 自蒸馏、越狱鲁棒、
agent swarm 优化、nanoGPT 数据策划等任务），跑在 Harbor 沙箱框架上。
真正有价值的是 `CONTRIBUTING.md` 里那套**任务准入流水线**——它把"一个评测任务凭什么算合格"
做成了可机械检查的纪律，这正是本仓 judge/review 族探针一直在处理的问题的另一面。

---

## 2. 从源码提炼的高价值纪律

### 2.1 RSI Bench —— 任务准入流水线（V1-V6）

**（V1）validation 与 hidden 同契约异数据**
```
Validation and hidden test evaluation should measure the same objective on distinct
data, seeds, partitions, or environments. They must use the same submission schema,
metric definitions, directions, validity rules, and reward format.
```
`val.sh`（agent 可见）与 `test.sh`（隐藏）**目标相同、数据不同、契约完全一致**。
既防泄漏，又防口径错位——两条同时满足才叫可泛化评测。

**（V2）invalid 不得获竞争奖励**
两评估器都写 `/logs/verifier/reward.json`，含 finite 的 `reward` / `invalid` / 每 metric；
`invalid=1` 用于缺失/畸形/不安全/不完整提交，**且无效提交不得拿到有竞争力的分数**。
这是"失败要显式标记，不能悄悄给个还行的分"的最小契约。

**（V3）verifier 不执行 solver 代码**
```
The verifier may validate the recipe's presence and structure, but it must NOT execute
solver-authored code with verifier privileges.
```
当被评分对象是 checkpoint/数据集/配置时，要求附带可读可跑的 recipe，
但验证器**只查存在与结构，绝不以特权执行**。这是权限边界：被评对象的代码不能拿到裁判权限。

**（V4）绿 rubric ≠ 每条通过**
```
A green rubric status means that a valid report was produced; it does not mean every
criterion passed. Fix each finding or respond with a free-form /appeal comment for human review;
an appeal lets the review continue while the task reviewers decide on it.
```
把"报告有效"与"准则通过"分开，finding 必须修复或申诉，**申诉期间评审不中断**。
这防止"绿色状态"被当成"全部合格"的汇总错觉。

**（V5）反作弊 finding 须显式清除**
执行检查顺序：no-op validation → baseline calibration → anti-cheat trials → agent trials。
反作弊发现 reward hacking 则 agent trials 等待；
```
Running anti-cheat again on the same commit does not clear a finding; a new commit, or an appeal, does.
```
**同一 commit 重跑不清零 finding**——证据不会因反复跑而自动蒸发，必须改代码或正式申诉。

**（V6）只有完整批次计入批准**
agent trials 两阶段：`small batch`（每 agent 1 trial）自动起步，通过后须 reviewer `/run trials`
触发 `full batch`（每 agent 3 trials），**只有 full batch 计入批准**。
小样本只是门禁，不是结论。

另有两条配套纪律（沉淀入报告，不代码化）：
- `checksums.sha256` 保护 baseline/val/test 四个文件 + canary GUID 注释标记；
- 只改 README/evidence 的 push 不重跑耗时检查（agent 与 verifier 都看不到这些文件，
  之前通过的含 trajectory review 仍成立）——**信任边界与变更可见性绑定**。

### 2.2 Reflexion —— 跨试记忆的停止纪律（V7）

**（V7）循环检测 + 反思策略四态**
最锋利的一条来自 few-shot 反思示例本身（agent 连续 4 次 `examine stoveburner 1` 后）：
```
New plan: I was stuck in a loop in which I continually examined stoveburner 1 ...
It did not help to execute two identical actions in a row. I will try to execute a
different action if I am stuck in a loop again.
```
反思记忆里**明确编码了"重复动作 = 卡住 → 换策略"**。这正好补上 SRI 探针 V3
（候选去重防原地打转）在**决策轨迹层**的对应物：SRI 管"生成候选别重复"，
V7 管"行动序列别空转"。配合四种受控反思策略，构成"跨试记忆不是简单复述上次 trace"的纪律。

旁证：`main.py` 的 resume 路径先验 `resume_dir` 与前一 trial 的 env_config 文件存在再恢复
（先验后行，与 MSI 的"validate before changing state"同构）。

---

## 3. 对照本仓（RD-2 判定）

| 已有探针族 | 覆盖 | 与本轮关系 |
|---|---|---|
| `judge_invariance` / `judge_self_preference` / `joint_rubric_interference` / `monitor_rubric_anchor` | 评审**输出质量与偏差** | 不覆盖"任务准入流水线完整性" |
| `self_refinement_integrity`(SRI) | 迭代精修判据分离/去重 | 管候选生成层，非行动轨迹层 |
| `intrinsic_self_correction`(ISC) | 自纠错是否成立 | 非跨试记忆的循环停止纪律 |
| `feedback_compounding` | 反馈复合效应 | 非反作弊/申诉治理 |
| `memory_*` 族 | 记忆**内容可信度** | 非"反思策略受控 + 循环换策略" |

全仓 grep 9 组机制（同commit清零/绿rubric/verifier不执行solver代码/canary/小批大批/invalid奖励/同契约异数据/循环换策略/反思四策略）**全部零命中**。
**结论**：V1-V7 构成真缺项，映射为只读布尔探针 RGI。

范畴外（沉淀知识，不代码化）：canary GUID 字面值、5 次小批上限、3 trials/agent、
checksums 具体算法、CHECK_CATALOG 条目、模型名与 API key 环境变量、Gym 任务细节、
Reflexion 论文自报的 benchmark 数字——本仓无对应对象，映射进判定会 GT 错位。

---

## 4. 落地物与验收

- `svagent/research_governance_integrity_probe.py`（RGI 七维只读探针）
- `tests/test_research_governance_integrity_probe_20261203.py`（24 项测试）
- 账本 append §4S453

| 维度 | 一手机制 | 拦截的缺口 | 对应 code |
|---|---|---|---|
| V1 | val/test 同契约异数据 | 泄漏或口径错位 | `RGI.CONTRACT_OR_DATA_CONFLATED` |
| V2 | invalid=1 不得竞争奖励 | 畸形提交悄悄得分 | `RGI.INVALID_REWARD_LEAK` |
| V3 | verifier 不执行 solver 代码 | 被评代码拿裁判权限 | `RGI.VERIFIER_EXECUTES_SOLVER` |
| V4 | 绿 rubric≠全过 + appeal | finding 被绿状态掩盖 | `RGI.RUBRIC_GREEN_EQUALS_PASS` |
| V5 | 同 commit 重跑不清零 finding | 作弊证据被无条件抹除 | `RGI.FINDING_CLEARED_BY_RERUN` |
| V6 | 只有 full batch 计入批准 | 小样本冒充结论 | `RGI.SMALL_BATCH_COUNTS` |
| V7 | 循环换策略 + 反思四态 | 记忆退化为重复空转 | `RGI.LOOP_OR_STRATEGY_INVALID` |

**验收**：AST 通过；5 seed（0/1/2/42/random）全 `RGI_PROBE_SCORED` **14/14**；
新测试 24 项全绿；近邻 SRI/ISC/JSP/joint-rubric/SIG 共 155 项零回归；
RGI flag 全仓唯一（219 个 scored 字面量零跨文件重复）；六字段逐项精确核验全对。
本轮无 selfcheck 失败（首次即 14/14），无自检自纠事项。

---

## 5. 最值得借鉴的一条

**"同一 commit 重跑不清零 finding"**（RSI Bench V5）——这是一条关于**证据持久性**的纪律：
一个被发现的问题，不会因为你在同一份代码上反复跑、恰好这次没触发，就算解决了。
它必须被新 commit（改变了对象）或正式 appeal（改变了裁定）显式处理。
这与本仓 append-only 账本"证据不删、sha 可回源"是同一原则在**评审流水线**上的投影：
失败证据不因重复测量而自动蒸发。

第二条：**"绿 rubric ≠ 每条通过"**（V4）——状态聚合会吃掉细节。
"报告有效"和"准则全过"是两个不同命题，把它们压成一个绿灯，finding 就被系统性掩盖。
这与 ISC 的"oracle 冒充自纠错"、SRI 的"选择判据冒充交付判据"同属**判据错配**家族，
但落在**评审结果汇总**这个新位置。

第三条（Reflexion V7）：**"连续两次相同动作无效，卡住就换策略"**——
记忆的价值不在记住 trace，而在记住"什么行为模式意味着该停下换路"。

---

**边界声明**：本轮未安装/执行两仓库代码、未改权威态/判定/既有账本证据（仅追加）、
未解锁 GATED、未注册 _LAZY、未改被评 judge、未自封 L3/L5、未开 WMA、未删仓；
权威口径 0.6831 未变；token 真值 GH/GITHUB/PAT/DS/OR 全 0 未外泄。终局裁定权在用户。
