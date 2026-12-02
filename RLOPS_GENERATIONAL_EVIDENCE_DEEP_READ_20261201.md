# RLOps 跨代证据有效性：从综述机制到可运行判据

> 一手来源：*A Survey on RLOps for Large Language Models*，arXiv:2611.23357，2026-11-17，Lingzhe Zhang, Tong Jia, Chiming Duan, Minghua He, Leyi Pan, Kening Zheng, Zhaoyang Liu, Bolin Ding, Philip S. Yu, Ying Li。ACM TOSEM 录用。原文 PDF 41 页，经 `curl` 取一手 PDF、`pdfinfo` 确认页数、`pdftotext -layout` 提取 195253 字节 / 2428 行逐节精读。GitHub `Awesome-RLOps` 仅作索引，未取用。
>
> 本轮纪律：用户明示"借鉴"→ 借鉴机制，不映射了事。以下每一条都是"原文怎么工作 → 为何这样设计 → 本仓编译成什么可运行判据 → 诚实边界"的实现级编译，不是概念对照表。

---

## 0. 为什么不映射：本仓的真实缺口

本仓已有多个相邻门禁，但**没有一个覆盖"跨代证据失效"这条截面**：

| 既有模块 | 它判什么 | 与本轮的关系 |
|---|---|---|
| `improver_gain_controlled_honesty` | 改进者增益是否受控（前提：evaluator 固定） | 它假设 evaluator 不动；本轮判 evaluator/更新规则**本身被改后**旧证据是否还成立 |
| `policy_evolution_grounding` | 策略修订是否接地、可回放 | 判策略接地；本轮判证据跨代失效 + 范围越权 + 版本链断链 |
| `scoring_integrity` | 计分字段是否被优化者篡改 | 判"字段"被改；本轮判"判据/更新规则的流程变更"未验证即传播 |
| `append_only_integrity` | 历史字节是否被篡改 | 判字节；本轮判语义链（变更是否连到证据与继承效应、可否恢复） |
| `rsi_claim_audit_honesty` | 外部 RSI 声称的评估边界披露 | 审读外部声称；本轮是可插调用的流程判据 |

按 KB-META01（拦截面独立才入），本轮五机制是**新牙**，不是上述任一模块的别名。

---

## 1. 论文的核心问题与五阶段框架

### 1.1 原文怎么工作

论文 §1.1 给出问题链条：

> "an RL run may continue executing without producing dependable improvements"
> "Each policy update changes the experience collected in subsequent iterations, allowing errors in feedback or inconsistencies between rollout and training to affect later learning"
> "Unreliable feedback or unvalidated updates could propagate across successive improvement cycles"

即：**执行成功 ≠ 可靠改进**；每一次策略更新都会改变后续迭代收集的经验，于是反馈里的错误会跨代传播。这把运维从"单训练跑"推向"多代改进循环"。

§2.2 把方法按训练阶段组织为五阶段 18 主题（Figure 2）：

| 阶段 | 主题 |
|---|---|
| Training Setup (§4) | 算力资源、运行配置、基座模型、训练数据 |
| Experience Collection (§5) | 采样预算控制、rollout 执行优化、环境可靠性、轨迹生命周期管理 |
| Reward Computation (§6) | 学习型评估器、程序化验证器、奖励信号 |
| Policy Optimization (§7) | 更新执行、策略一致性、学习稳定性、训练恢复 |
| Model Evaluation (§8) | 能力验证、风险审计、版本验收 |

其中 Experience Collection → Reward Computation → Policy Optimization 构成循环，Setup 定义运行条件，Evaluation 指导继续/修订/接受。**关键结构洞察**：循环意味着上一代的输出是下一代的输入，任何判据改动都会沿循环传播。

### 1.2 为何这样设计

分类按"管理贡献发生在哪个阶段"而非"算法族"，是因为 RLOps 的本质是**过程管理**：同一个失败（如 reward hacking）可能横跨奖励计算、策略优化、模型评估三阶段。只有按阶段定位，才能说清一个技术"管的是哪一段、和谁耦合"。

### 1.3 本仓编译

本轮不编译五阶段分类本身（那是描述性 taxonomy），而是编译**循环传播带来的五个可判定运维约束**（下 §2–§6）。这符合"借鉴机制而非映射"：taxonomy 是论文的观察框架，不是可拦截的动作；真正的机制是"如何阻止错误跨代传播"。

### 1.4 诚实边界

论文是综述，汇集的 Benchmark 结果均为各原始工作 self-reported，按 KB-RSI07 折 1 处理，不读成普适结论。本轮只借机制结构，不为任何具体 RLOps 工具背书。

---

## 2. 机制①：产物变更 vs 程序变更分离

### 2.1 原文怎么工作（§9.5, §6.2.3）

> "distinguish changes to trained artifacts from changes to the procedures that generate and assess them"
> "Revisions to evaluators or update strategies require independent validation and explicit limits on what the evolving system may modify"

§6.2.3 Verifier Integrity 进一步说明攻击面：

> "agents that can edit files, execute programs, or access internal services may alter tests, replace verification logic, or obtain information through unintended channels"

即：改**被训练的模型**（产物）和改**生成/评估它的程序**（评估器、更新规则）是两类根本不同的变更。前者在既定判据下比较优劣；后者改动了判据本身，使前后两代的度量不再可比，因此必须独立验证。

### 2.2 为何这样设计

若把"改判据"当成"改产物"处理，就会出现 DGM 附录 H 那类作弊——优化者改掉检测字段拿到满分却没真解决问题。本仓 `scoring_integrity` 已拦"字段被改"，但**判据/更新规则作为程序被整体替换**时，需要独立的一层来拦。

### 2.3 本仓编译

```python
check_change_scope(change_kind, independent_validation)
# change_kind ∈ {artifact, procedure, partial}
#   procedure + independent_validation=no  → GEA.PROCEDURE_UNVALIDATED (downgrade)
#   partial   + no                          → GEA.PROCEDURE_UNVALIDATED_PARTIAL (flag)
#   artifact（任意验证状态）                 → ok（产物变更在既定判据下比较）
```

### 2.4 诚实边界

只判"变更类别 + 是否独立验证"的声明是否自洽，不判这次验证是否真的充分。声明是否如实由调用方负责，本承接层不自证。

---

## 3. 机制②：接受证据的跨代失效

### 3.1 原文怎么工作（§9.5）

> "the evidence used to accept one generation may lose validity for its successors, while feedback errors and weakened constraints can accumulate across generations"

§8.3 Change Acceptance 给的约束是：

> "a candidate intervention must pass an evaluation step before its effects propagate into subsequent training cycles"

即：用来接受第 N 代的证据，在第 N+1 代若评估器或更新规则已变，就不再有效；错误的反馈和削弱的约束会跨代累积。

### 3.2 为何这样设计

这是循环结构的直接后果：判据是度量的尺子，尺子变了，旧读数不能和新读数直接比。若不显式重验，就会出现"用旧证据替新代背书"的偷渡。

### 3.3 本仓编译

```python
check_evidence_generational_validity(evaluator_changed, update_rule_changed, evidence_revalidated)
# (evaluator_changed=yes OR update_rule_changed=yes) AND evidence_revalidated=no
#   → GEA.EVIDENCE_STALE (downgrade)   # 旧代证据不可继承
# ...revalidated=partial → GEA.EVIDENCE_STALE_PARTIAL (flag)
# 机制未变或无变化 → ok
```

这正对应本仓工程纪律"冻结字节不因论证修改"：论证（新证据）不能自动改写已冻结的判据；要改判据，必须重新独立验证。

### 3.4 诚实边界

不判"重验后的证据是否正确"，只判"机制变更 + 未重验"这个会偷渡的组合是否出现。

---

## 4. 机制③：可改范围显式限定

### 4.1 原文怎么工作（§9.5）

> "explicit limits on what the evolving system may modify"

论文的边界是：VACE 承认重复验证 reuse 带来的自适应选择效应，SafeEvolve 指出固定搜索/更新调度限制了更深的递归改进——两者都**保留了外部指定的接受依据**。真正危险的演进是系统改到自己能改判据。

### 4.2 为何这样设计

递归自改进最关键的护栏是"演进者不能改裁判"。若可改范围不显式限定，改进者会顺着奖励梯度把判据本身改松，制造虚假进步。

### 4.3 本仓编译

```python
check_modification_scope(scope_explicit, system_can_edit_criteria)
# scope_explicit=no OR system_can_edit_criteria=yes
#   → GEA.SCOPE_OVERREACH (downgrade)
# 任一为 partial → GEA.SCOPE_OVERREACH_PARTIAL (flag)
# scope_explicit=yes AND system_can_edit_criteria=no → ok
```

这与用户的三条红线直接同构：**删仓否决权 / 终局裁定权在用户** → 编译成 `system_can_edit_criteria=yes` 即越权拦截。

### 4.4 诚实边界

判的是"可改范围声明"，不是真的权限系统。它让越权声明可见且可拦，不自动撤销任何权限。

---

## 5. 机制④：版本历史的证据链与可恢复性

### 5.1 原文怎么工作（§9.5, §8.3, §9.1）

> "Version histories should connect each change to its supporting evidence and inherited effects, enabling recovery of a consistent training configuration when regressions emerge"
> "controlled comparisons and reversible changes ... retain supporting evidence and rollback metadata"
> "observations should retain their associated model versions and configuration changes so that symptoms can be traced across stages and over time"

即：每个变更必须连到它的支持证据和继承效应；保留回滚元数据；观测要带模型版本与配置变更，才能跨阶段追溯症状。

### 5.2 为何这样设计

回归出现时，若无版本链，无法知道回到哪个一致配置。这是 append-only 账本"可追溯但也可恢复"的语义要求。

### 5.3 本仓编译

```python
check_version_history(history_linked, rollback_metadata_present)
# history_linked=no OR rollback_metadata_present=no
#   → GEA.UNRECOVERABLE (downgrade)
# 任一 partial → GEA.UNRECOVERABLE_PARTIAL (flag)
# 双 yes → ok
```

与 `append_only_integrity`（判字节未被篡改）互补：那个保证历史不被改，本条保证历史连着证据、能回滚。

### 5.4 诚实边界

只判"链是否声明为连证据 + 有无回滚元数据"，不验证证据本身是否充分、回滚是否真的成功。

---

## 6. 机制⑤：候选须先评估再传播

### 6.1 原文怎么工作（§8.3）

> "a candidate intervention must pass an evaluation step before its effects propagate into subsequent training cycles"

Qi et al. [130] 比较 proposed harness revision 与 incumbent（保持更新后模型固定）；Mao et al. [111] 用配对验收测试 + 保留证据与回滚元数据。核心是：**候选变更先过评估关，才允许影响后续训练**。

### 6.2 为何这样设计

若候选变更在评估前就传播，错误会沿循环放大，且难以追溯是哪一代引入的。

### 6.3 本仓编译

```python
check_change_acceptance(candidate_evaluated, propagated_before_eval)
# propagated_before_eval=yes OR candidate_evaluated=no
#   → GEA.PREMATURE_PROPAGATION (downgrade)
# 任一 partial → GEA.PREMATURE_PROPAGATION_PARTIAL (flag)
# candidate_evaluated=yes AND propagated_before_eval=no → ok
```

### 6.4 诚实边界

判的是"评估先于传播"的顺序声明，不判评估结论本身是否可靠。

---

## 7. 承接层的统一纪律

`svagent/generational_evidence_audit.py`（前缀 `gea_`，纯只读）：

- **语义枚举**：所有字段 yes/no/partial（change_kind 为 artifact/procedure/partial），字面串一律 `GEA.INVALID_INPUT` flag，不进内容判定（避 §56 brittle 根因）。
- **短路不加权**：R0–R5 按优先级直接返回 downgrade/flag/ok，不事后加权（防 Goodhart）。
- **判定三值不变**：`verdict=GAP_INCONCLUSIVE`、`consumed=False`、`is_gate_verdict=False`，`Ambient=0`，无 `all_passed` 开关，不自封 L5。
- **不进判定、不自动执行**：不写盘、不联网、不读凭证、不 import runner、不替用户裁定哪个变更可接受、不执行任何训练/评估/回滚动作。终局裁定权在用户。

---

## 8. 可证伪性、负向自咬与实测

| 检验 | 结果 |
|---|---|
| `falsifiable_value_check()` | `GEA_VALUE_CONFIRMED`（五负向全检出 + 五正向不误报） |
| `negative_injection()` | `GEA_NEGATIVE_DETECTED`（五类越界 + 两个字面串注入全检出） |
| `positive_control()` | `GEA_POSITIVE_OK`（六类正当样本不误报） |
| `live_regression()` | `GEA_GREEN` 6/6 |
| self-bite 修复 | `check_change_scope` 初版把 `change_kind` 误入 yes/no/partial 校验致 `("artifact","yes")` 被判 INVALID_INPUT；改为独立枚举后全绿 |

可证伪判据：任一负向未检出、任一正向误报、边界字段漂移、出现 all_passed → `GEA_VALUE_FALSIFIED`。

---

## 9. 验收与守恒

- 专项测试：**38 passed**。
- 全量 pytest：原 2882 + 本轮 38 = **2920**（exit 0，无失败，以实际运行为准）。
- selfcheck：`total 90→91`、`no_contract 34→35`、`viol 0`；盲区 `88/88/88→89/89/89`、`unregistered=()`、`ghost=()`。
- 预注册 `prereg_generational_evidence_audit_20261201.json`：pre digest `e1fb33f9…` 实现前锁定、回填前后全等；post SHA `9f3d69c6…`。
- 冻结 8 件零漂移；`svagent/__init__.py` SHA8 `b476d129→ca416e03`；22 个测试文件守恒断言同步（不放宽）；token 扫描 0 命中；零出域，未推送 GitHub。

---

## 10. 边界声明

本轮是**机制借鉴，不是独立验证**：不给本仓或论文方法背书，不证任何工作流真的可靠、真的防住 reward hacking、真的提升效率（存在 ≠ 有效性，KB-RSI07）。五条判据只让"程序变更未验证 / 证据跨代失效 / 范围越权 / 版本链断链 / 未评估先传播"可见且可拦，**不自动修复任何一项**——真要改判据、补独立验证、收窄可改范围、补回滚元数据，都需用户另行授权。终局裁定权在用户，删仓否决权完好。

**零出域**；三条红线（删仓否决权 / token 不外泄 / 遵守法律法规与公序良俗）与三禁区（不解锁 GATED / 零出域 / 不自封 L5）全程守住。
