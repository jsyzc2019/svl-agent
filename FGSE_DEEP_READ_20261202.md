# FGSE 记忆写入准入机制 · 深度精读与承接层编译

> 一手来源：arXiv:2611.14326 *When Should Agents Remember? Falsification-Gated Self-Evolution for LLM Agents*（Tang 等）。HTML 全文 924,681 字节 / 12,164 行，逐节精读 Method §4.2–4.3。
> 交叉印证：arXiv:2611.14320（WikiTrace，读取端保留凭据）、arXiv:2609.24130（重放验证 + 整卷复审，55% 局部修复引入回归）。
> 纪律：借鉴的是**机制**——局部成功不足以作为写入持久记忆的信号，须先在临时态经受证伪与回归探针——不映射论文数字、不为论文指标背书。

---

## 1. 为什么值得借鉴：一个真实的失效

FGSE 抓的问题与本项目既有纪律高度同构：**agent 把一次成功里提炼的经验直接写进长期记忆，下一次遇到表面相似、语义不同的场景就误用**，或者与既有成功行为冲突、作为陈旧记忆累积。论文把这叫"局部成功是不可靠信号"。

这与本项目早已确立的几条纪律同源：

- 「冻结字节不因论证修改」——证据跨代失效（GEA）；
- 「绿灯只证明一件事」——完成 ≠ 安全（AEV）；
- 「verdict 不进判定」——提案权与裁定权分离。

FGSE 的新增价值在于：它把这条直觉落成了**写入端的门控程序**，而不是泛泛的"要谨慎"。

## 2. 五个实现级机制（非概念映射）

| 机制 | 论文原文锚点 | 编译后的判据 |
|---|---|---|
| **M1 结构化假设** | "each candidate update is … explicit precondition, behavior change, expected effect, and verifier. The proposer generates candidates; the commitment gate determines their retention." | `check_structured_hypothesis`：四元组齐备 + verifier grounded + 提案/裁定分离 → `FGM.HYPOTHESIS_OK`；缺 verifier → `UNGROUNDED_HYPOTHESIS`；proposer 自决 → `PROPOSER_DECIDES` |
| **M2 可验证探针三元组** | "target-transfer set, falsification set, and regression set … admitted only when Verifiable(x,v)=1 … falsification probes from boundary cases, precondition violations, regression cases, and decoys" | `check_verifiable_probe_triad`：T/F/R 齐备且均可验证 → `TRIAD_OK`；不可验证冒充 → `UNVERIFIABLE_PROBE`；缺类 → `PROBE_INCOMPLETE` |
| **M3 临时态评估** | "evaluates h by comparing the original state with the temporary state on the same probes: Δ = J(Θ⊕h,x) − J(Θ,x)" | `check_temporary_evaluation`：临时态与原态同探针对比后再决定 → `TEMP_EVAL_OK`；评估前即入库 → `PREMATURE_COMMIT` |
| **M4 提交门** | "Commit(h)=I[G≥η ∧ P_fail≤δ ∧ D_reg≤β] … failures concentrated in a separable sub-scope, one precondition-refinement pass … failing after refinement is rejected" | `check_commitment_gate`：三条件 AND + 可分离失败 refine-once；失守仍提交 → `UNSOUND_COMMIT`；漏 refine → `NO_REFINEMENT` |
| **M5 提交后监控** | "violations update a running violation score; hypotheses exceeding threshold removed from retrieval … preserving a nonzero base-policy contribution" | `check_postcommit_monitoring`：超阈值移除 + 多假设保留 base-policy → `MONITOR_OK`；超阈值留存 → `STALE_HYPOTHESIS`；抹除 base-policy → `BASE_POLICY_ERASED` |

一个容易被略过的巧设计：**评估期临时执行权**——候选规则在评估期真的在临时态上跑，跑完不达标就收回。"试用"与"转正"是两个动作。M3/M4 两条判据合起来正是守这个边界。

## 3. 严格去重：为什么不重复造轮子

现有 135 个模块中，有若干名字看起来相近。逐一核实后确认**五条语义仍是空白**，其余不重造：

| 相近模块 | 它实际判什么 | 为何不覆盖 FGSE |
|---|---|---|
| `improvement_memory` | SIM 的 Rationale/Predicted/Observed/Context **事后四要素数据类** | 不是 verifier-grounded 门禁，没有"未证伪不得入库"的裁定 |
| `skill_admission_calibration` | EvoSteer 序贯检验 + 共享 alpha 预算 + 退役 | 判准入统计校准，非 G/P/D 三条件联合门 |
| `skill_lifecycle_honesty` | trial→active→stable→retired 生命周期诚实披露 | 判披露是否诚实，非证伪探针与会收窄重评 |
| `memory_curation` | 选择 / 整理 / 非破坏 | 判内容治理，非写入准入的证伪门 |
| `probe_registry` | 工程探针登记表 | 语义为登记一致性，非 T/F/R 三类验证探针 |
| `generational_evidence_audit` / `aei_verification` | 跨代证据失效 / 结果验证三态 | 判的是证据与结果，不是"经验能否进入持久记忆" |

因此只新建 `svagent/falsification_gated_memory.py`（前缀 `fgm_`），五机制各一判据，其余不碰。

## 4. 承接层的工程纪律

- **纯只读**：不写盘、不联网、不读凭证、不 import runner、不进判定、不执行停止/写入/外发动作。
- **语义枚举**：yes/no/partial + 结论枚举，字面串一律 `FGM.INVALID_INPUT` flag，短路返回不加权。
- **中文锚点集中**：中文说明集中在 `_A` 字典，AST 自审 Compare 节点内中文字面量 = 0。
- **边界恒定**：`verdict=GAP_INCONCLUSIVE` / `consumed=False` / `is_gate_verdict=False` / `Ambient=0` / 无 `all_passed` / 不自封 L5。
- **终局裁定权在用户**：本层只让"不可证伪假设 / 不可验证探针 / 评估前入库 / 失守仍提交 / 超阈值留存"可见且可拦，不自动修复任何一项。

## 5. 验收

| 项 | 结果 |
|---|---|
| 专项测试 | 32 passed |
| 四件套 | `FGM_VALUE_CONFIRMED` / `FGM_NEGATIVE_DETECTED` / `FGM_POSITIVE_OK` / `FGM_GREEN` 6/6 |
| pre digest | 实现前锁定 `72e67de2…`，post 回填前后全等 |
| 守恒同步 | total 97→98 / noc 3→4 / 盲区 95→96（×3），28 个测试文件机械同步、历史注释保留 |
| 冻结八件 | 8/8 零漂移（heartbeat_log 仍 ea749f76） |
| token 真值 | 0 命中 |
| prereg integrity | 70/70 OK，drift 0 |

**NOC 3→4 的诚实标注**：新模块用 `fgm_flag` 而非通用 `flag`，未被 `secondary_contract` 契约表登记，首轮记 `NO_CONTRACT`。这与 §4S259（hwg 首轮）、§4S263（sve 首轮）同一模式，属既定的"新模块首轮不登记"口径，非失败、非掩盖。

## 6. 诚实边界

- 机制借鉴 ≠ 独立验证：只证五判据语义自洽与可证伪，不证 FGSE 真能提升记忆质量、真防住退化（存在 ≠ 有效性）。
- 交叉文献 WikiTrace / 2609.24130 只用于印证主题，不作机制依据；论文自报数字按既有折价原则处理。
- 只让缺口可见且可拦，不替用户裁定哪个该补；本层不自动修任何一项。
- 判定三值、冻结字节、删仓否决权全程未动；三条红线（删仓否决权 / token 不外泄 / 法律公序良俗）+ 三禁区（不解锁 GATED / 零出域 / 不自封 L5）守住。围墙内零出域，未推送 GitHub。
