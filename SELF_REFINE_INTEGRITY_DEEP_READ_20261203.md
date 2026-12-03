# madaan/self-refine 官方仓库深读 —— 迭代精修完整性（SRI）

日期：2026-12-03
取证纪律：RD-1～RD-5，一手源码取证→对照本仓→真缺项才代码化→重叠/范畴外沉淀知识。
论文自报数字仅作背景，不背书；本仓权威态/判定/账本既有证据零触碰。

---

## 0. 一个必须先说的事实：用户给的 URL 是截断的

用户给 `https://github.com/madaan/self-re` —— 直接 API 请求返回 **404 Not Found**。
按 GitHub 用户仓库枚举（`GET /users/madaan/repos`，27 个公开仓库）确认：唯一以 `self-re` 开头的是
**`madaan/self-refine`**（Aman Madaan 等，NeurIPS 2023，arXiv:2303.17651，
"LLMs can generate feedback on their work, use it to improve the output, and repeat this process iteratively"）。
这是 `self-re` 的**唯一合理匹配**，故按此仓库取证，不猜测、不臆造。

取证方式：GitHub Trees API 全树 219 条 `truncated=False`（HEAD `9a206d41`，pushed 2024-10-04）；
raw 逐字精读 7 个核心文件：`README.md`、`src/acronym/run_mcts.py`、`src/gsm/feedback.py`、
`src/gsm/feedback_no_update.py`、`src/gsm/gsm_selfref_eval.py`、`src/acronym/feedback.py`、`src/utils.py`。
token 仅内存读取不回显；raw 阶段部分文件 SSL 握手超时，分批重试后取证充分。

---

## 1. 与上一轮两篇自我纠错论文的张力（为什么这个仓库值得深读）

上一轮阅鉴的 Google DeepMind《LLMs Cannot Self-Correct Reasoning Yet》(2310.01798) 结论是：
**无外部反馈的内在自我纠错，在推理任务上一致退化**。而 Self-Refine 是"自我反馈迭代改进"最著名的正面实现。
两者并不矛盾——差别在**任务类型与反馈形态**：

| 维度 | DeepMind 2310.01798 | Self-Refine（本仓库） |
|---|---|---|
| 任务 | 推理（GSM8K 等数学） | 生成/开放式（首字母缩略词、对话、代码可读性、故事） |
| 反馈 | 模型对"自己推理正确性"的二元判断（不可靠） | 结构化评分 rubric / 代码错误定位（可操作） |
| 改进 | 无 oracle 时退化 | 多任务上报告正向（论文自报，仅背景） |
| 停止信号 | 模型自判 → 退化 | 固定迭代上限 / MCTS 搜索终止 |

**关键教训**：自我纠错能否成立，取决于反馈是否**可操作**且**停止信号是否外置**。
本仓库代码的真正价值不在"证明 Self-Refine 有效"，而在它把这些纪律**落实成了可检查的机制**。

---

## 2. 源码里的高价值纪律（逐条，附一手代码依据）

### 2.1 `run_mcts.py` —— 把迭代精修做成搜索树（本仓库最锋利的文件）

这是 Self-Refine 唯一把"反馈→修订→再反馈"做成 **MCTS 搜索树** 的实现。提炼出 4 条纪律：

**（1）V1 选择判据与交付判据分离**
```python
# 树内导航（select）：UCB1 = 平均回报 + 探索项
ucb1 = weighted_sum(normalize_scores(child.scores), weights) / child.visits \
       + C * math.sqrt(math.log(node.visits) / child.visits)

# 最终交付（dfs）：纯质量最大化，与选择判据无关
if node.scores["Total score"] > best_node.scores["Total score"]:
    return node
```
**搜索时用 UCB1（鼓励探索未访问分支），交付时用 Total score（只看质量）**。
若混同——拿"被 UCB1 选中的节点"或"访问最多的节点"当最终答案——就会把"探索充分"误当"质量最高"。
这与 SIG 探针的"当前性能冒充改进潜力"、ISC 的"oracle 冒充自纠错"同属**判据错配**家族，
但作用于**搜索/交付接口**这个新位置。

**（2）V2 归一化排除聚合总分（防重复计分）**
```python
def normalize_scores(scores: dict) -> dict:
    return {k: v/5 for k, v in scores.items() if k != "Total score"}
```
`Total score` 已是 5 个成分分的和。若把它和成分分一起送进 `weighted_sum`，
同一信号被计两次，UCB1 的选择被隐式加权扭曲。**显式排除聚合量**是一条小巧但锋利的纪律。

**（3）V3 去重缓存防原地打转**
```python
expanded_nodes_cache = {root.acronym}
while new_acronym in expanded_nodes_cache:
    new_title, new_acronym = task_iterate(acronyms_to_scores=acronyms_to_scores)
expanded_nodes_cache.add(new_acronym)
```
反馈循环若反复生成同一候选，看似"迭代了 N 轮"实则空转。缓存强制重生成，
保证每轮扩展是**新状态**。

**（4）访问计数初始化为 1**
```python
self.visits = 1  # TreeNode.__init__
```
避免 UCB1 分母为零，也避免新节点被除零或无限探索项支配。

### 2.2 `feedback.py` vs `feedback_no_update.py` —— 一对被忽略的消融对照

**（5）V4 反馈样本回写须显性披露**
```python
# feedback.py：把本轮 (solution, feedback, improved_soln) 回写进 prompt
def update_prompt(self, solution, improved_soln, feedback):
    new_example = f"{prefix}{gen_ans}"
    self.prompt = f"{self.prompt}{new_example}"

# feedback_no_update.py：去掉 update_prompt，只做单轮反馈
```
`feedback.py` 每轮把改进示例喂回 prompt——这是**自我强化**（下一轮反馈建立在本轮示例之上）；
`feedback_no_update.py` 是干净对照。两份文件并置，等于作者明示：
"反馈样本是否回写上下文"是一个**必须披露的实验条件**——否则改进来源不可归因
（究竟是反馈质量，还是示例污染？）。本仓 `feedback_fidelity_probe`(§4S311) 检查的是反馈保真度，
`feedback_compounding_probe`(§4S305) 检查反馈复合效应，都没有覆盖"回写本身是否披露"。

### 2.3 `gsm_selfref_eval.py` —— 评估侧的诚实机制

**（6）V5 有界尝试**
`attempt_to_acc_` 用 `range(5)` 固定 5 轮；README 里 PIE 任务 `--max_attempts 4`；
MCTS `iterations = 4`。停止判据外置为固定上限，不靠模型自判——正好对冲 DeepMind 论文
"模型自判停时导致退化"的发现。

**（7）V6 迭代转化实证**
```python
if iter_idx > 0 and is_corr == 1 and prev_accuracy == 0:
    report = {"previous_solution": ..., "feedback": ..., "next_solution": ...}
```
只在**错误→正确**的轮次记录转化案例，并输出逐轮 `attempt_to_acc[i]` 准确率曲线。
这是"改进有据可查"的最小实证：不是只看最终准确率，而是看**转化发生在哪一轮、由哪条反馈带来**。
`timeout(1)` 套在 `exec(solution)` 上防生成代码死循环——评估侧也有边界。

**（8）V7 反馈-修订可追溯**
report 三元组 `(previous_solution, feedback, next_solution)` 把每轮的反馈与其导致的修订分离留存；
`feedback.py` 返回 `{"solution": improved_soln, "feedback": feedback}` 也把两者拆开，不混写。

---

## 3. 对照本仓（RD-2 判定）

| 已有探针 | 覆盖范围 | 与本轮关系 |
|---|---|---|
| `feedback_compounding_probe`(§4S305) | 反馈复合/赢家诅咒/选择集复用 | 反馈**效应**，非精修过程完整性 |
| `feedback_fidelity_probe`(§4S311) | Meta-Harness 反馈保真度/防过度压缩 | 反馈**内容质量**，非判据分离 |
| `intrinsic_self_correction_probe`(ISC) | oracle 冒充/无 oracle 退化/prompt 公平 | 自我纠错**是否成立**，非迭代搜索机制 |
| `judge_self_preference_probe`(JSP) | 评审者自偏好 | 评审**偏差**，非反馈回写披露 |
| `self_improvement_governance_probe`(SIG) | 自改进分支选择/后代聚合潜力 | 分支**选择潜力**，非 MCTS 搜索/交付接口 |

全仓 grep 验证零命中：
- 选择/裁决判据分离（selection vs delivery criterion）
- 归一化排除聚合总分（aggregate double-count）
- 候选去重缓存（dedup cache / 原地打转）
- 反馈回写显性披露（update_prompt / writeback disclosure）
- 迭代转化实证（attempt-to-accuracy / error→correct transition）
- 探索/利用分离（exploration/exploitation）
- UCB1 具体公式、权重数值属范畴外

**结论**：8 条纪律中的 7 条（V1-V7）构成真缺项，可映射为只读布尔探针。

---

## 4. 范畴外（沉淀知识，不代码化）

以下均为论文/仓库内部实现数值，本仓无对应对象，映射进判定会造成 GT 错位：
- UCB1 探索常数 `C=1.0`、5 维权重 `0.2/0.2/0.3/0.2/0.1`、`Total score / 25` 归一；
- `iterations=4`、`range(5)`、GSM 样本数 1319、`timeout(1)` 秒；
- `code-davinci-002`/`gpt-3.5-turbo` 模型名、`prompt_lib` API 细节、SGLang/HTTP 端点；
- Self-Refine 论文自报的各任务提升百分比（仅背景，不背书）。

---

## 5. 落地物与验收

- `svagent/self_refinement_integrity_probe.py`（SRI 七维只读探针）
- `tests/test_self_refinement_integrity_probe_20261203.py`（24 项测试）
- 账本 append §4S452

| 维度 | 源码机制 | 拦截的缺口 | 对应 code |
|---|---|---|---|
| V1 | select UCB1 / dfs Total score | 选择判据冒充交付判据 | `SRI.CRITERIA_CONFLATED` |
| V2 | normalize_scores 排除 Total | 聚合总分重复计分 | `SRI.AGGREGATE_DOUBLE_COUNTED` |
| V3 | expanded_nodes_cache | 迭代原地打转空转 | `SRI.DEDUP_CACHE_ABSENT` |
| V4 | update_prompt vs no_update | 隐藏反馈回写污染 | `SRI.FEEDBACK_WRITEBACK_HIDDEN` |
| V5 | max_attempts / iterations | 停止判据缺失 | `SRI.UNBOUNDED_ATTEMPTS` |
| V6 | attempt_to_acc + 转化 report | 改进无实证 | `SRI.TRANSITION_CLAIMED_ONLY` |
| V7 | feedback/solution 分离 | 反馈与修订不可追溯 | `SRI.FEEDBACK_REVISION_COLLAPSED` |

**验收**：
- AST 通过；
- 5 seed（0/1/2/42/random）全 `SRI_PROBE_SCORED` **16/16**（含 1 项额外 partial 拒绝检查）；
- 新测试 24 项全绿；近邻 ISC/JSP/SIG/MNE 共 133 项零回归；
- SRI flag 全仓唯一（217 个 scored 字面量零跨文件重复）；
- 六字段逐项精确核验 `True/True/False/True/False/True` 全对。

**自检自纠（留痕）**：首次 selfcheck 14/16，V2 与 audit_clean 失败——
根因是 V2 的 `check_aggregate_excluded` 复用了 `yes/no/partial` 的通用枚举，
但 V2 实际受控枚举是 `components_only/components_and_total`，导致默认入参被误判 INVALID。
当场为 V2 定义独立枚举集 `_WEIGHT_BASIS` 并改用之，复验 5 seed 全绿。检查手段本身未骗过判定。

---

## 6. 最值得借鉴的一条

**选择判据与交付判据必须分离**——Self-Refine 的 MCTS 实现里，树内用 UCB1 探索，
最终交付用 Total score 裁决。这与 ISC 的"先问停止信号是谁做的"、SIG 的"当前性能冒充改进潜力"
同属**判据错配**家族，但落在**搜索/交付接口**这个新位置：
一个声称"通过迭代搜索找到最优"的系统，如果交付时就拿搜索导航的副产品当答案，
那么"搜索"只是装饰——它从未真正在质量维度上做过裁决。

次要但同样锋利的一条：**反馈样本是否回写上下文必须显性披露**。
`safetensors` 式的状态完整性（MSI）管的是文件层，反馈回写管的是**上下文层**的同类污染——
本轮改进示例喂回下一轮，改进来源就不再是纯反馈，而是"反馈+示例记忆"的混合体。
这与本仓 append-only 账本"证据不删、来源可回源"是同一元数据完整性原则在第三个层面的投影。

---

**边界声明**：本轮未安装/执行仓库代码、未改权威态/判定/既有账本证据（仅追加）、
未解锁 GATED、未注册 _LAZY、未改被评 judge、未自封 L3/L5、未开 WMA、未删仓；
权威口径 0.6831 未变；token 真值 GH/GITHUB/PAT/DS/OR 全 0 未外泄。终局裁定权在用户。
