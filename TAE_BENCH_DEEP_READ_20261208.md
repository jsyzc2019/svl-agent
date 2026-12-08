# TAE-Bench 精研与借鉴（一手取证版）

> 日期：2026-12-08　触发：用户「请精研并借鉴：论文 https://arxiv.org/abs/2611.38972；代码 https://github.com/SeerRay-Lab/TAE-Bench；数据集 https://huggingface.co/datasets/SeerRay-Lab/TAE-Bench」
> 纪律：一手优先、不编造、严格去重（先查本仓已有再谈新增）、不把未证实当已证实；只读台账/文档；六字段边界固定；不进判定、不放宽门禁、不自封 L5；终局裁定权在用户。

---

## 0. 一句话结论

**三链接互证、一手可查，与上一轮那篇"查无此文"的论文形成鲜明对照**：论文 arXiv:2611.38972 真实存在（2026-11-28 提交，34 作者，cs.AI），GitHub 仓库 Apache-2.0 开源、README 明确回链该论文，构成完整证据闭环。其核心创新 **evidence graph（claim + executable check 配对，把不同工具路径映射到共同证据条件）+ EIR（成功运行中有效调用占比）** 与本仓 `evidence_acquisition_probe`（只看观察覆盖）、`efficiency_penalty_ordering`（只看惩罚排序）**不重叠**——真缺口在"操作级证据归因 + 同答案不同路径 + 群级工具偏好"。给出三个只读诊断建议，均未落地。

---

## 1. 一手取证闭环（这次没有落差）

| 链接 | 一手来源 | 核实结果 |
|---|---|---|
| 论文 | arXiv abs + HTML 全文 | 标题《Beyond Task Success: A Tool-Use Agent Efficiency Benchmark》，2026-11-28 v1，34 作者（Yu Liu 等），cs.AI，DOI 10.48550/arXiv.2611.38972（pending），无录用声明（**是预印本，不是已录用**） |
| 代码 | GitHub API + README 全文 | `SeerRay-Lab/TAE-Bench`，README 首行回链该论文、项目页、Leaderboard、HF 数据集，Apache-2.0，证据闭环 |
| 数据集 | HF 页（WebFetch 失败）+ API（网络抖动 3 次空） | **未能一手取到 HF 页内容**；但 README 逐字说明任务包/工具权重在 HF、需申请访问、CC BY 4.0（自产部分），此为准 |

> 诚实标注：HF 数据集页两路（网页 + API）在本环境均未取到，**不编造其内容**；对其的描述全部来自 GitHub README 的一手转述，已标明来源。

---

## 2. 论文核心机制（逐字一手，非概括）

### 2.1 问题：只看"任务成功"丢掉了"如何获得证据"

> "Their answers receive the same success score, yet the interactions consume different amounts of work and may obtain different evidence."
> "Final correctness establishes whether the requested outcome was achieved, but leaves much of this process unexplained."

作者目标明说不是堆难度："Our goal is not to maximize task difficulty, but to understand whether agents can complete meaningful tasks both correctly and efficiently."

### 2.2 Evidence graph：claim + check 配对，容纳替代路径

- 每个任务由 `K_h` 个**独立人工解题者**端到端求解，合并候选证据："K_h human solvers independently work through it end to end without consulting one another's initial trajectories."
- 候选池 `P_τ = ⋃ Cand(H_τ^(j))`，再人工"trace candidates to sources, merge equivalent claims, split compound facts"。
- 规模：**11,846 节点、25,738 条支持关系**。
- 图定义逐字：`G_τ = (V_τ, E_τ, {χ_v})`，`E_τ = {(u,v): u ∈ Pa_τ(v)}`。
- **每个节点 = 一个人工审核的 claim φ_v + 一个可执行 acceptance check χ_v**："Each node v∈V_τ represents a claim φ_v reviewed by humans... It has an executable acceptance check χ_v."
- 匹配函数 `M_{t,v} = χ_v(a_t, o_t, s_t; h_{t-1}) ∈ {0,1}`。
- 关键设计：**节点 check 不要求父节点先匹配**（"Node checks do not require parents to be matched first"），因此允许不同推导/工具替换覆盖不同节点子集。
- 作者自限（必须照录）："Its matches are operational judgments: they do not establish that an agent understood or causally used an observation, and a finite graph can omit useful exploration." → 审计者须"examine both useful calls that receive no credit and unrelated calls that receive credit"。

### 2.3 四类调用标签与 EIR

- 四个标签：`Effective` / `Redundant` / `Repeat` / `Error`（README + Figure 2）。
- Eligible call 三条件："execute successfully, are non-duplicate, and exclude submission."
- Effective 判定：`I^(0)` = 按序首次满足未匹配 evidence condition 的 eligible calls；`I* = I^(0) ∪ Anc_{D_H}(I^(0))`（准备性调用需有实际使用链到达，**"creation alone is insufficient"**）；"Each call counts once, even with multiple node matches."
- **EIR 公式**：`η_mτ = U_mτ / T_mτ`，`EIR(m) = (1/|S_m^EIR|) Σ η_mτ`，仅在"successful, fully labeled runs with T_mτ>0"上计算。
- 作者自限："Full EIR need not imply minimal calls." / "high EIR does not imply few calls, and high C/T does not establish tool concurrency."
- 与 accuracy 分离："accuracy does not determine the effective interaction rate (EIR)"；"Accuracy, evidence attribution, and resource use describe different aspects of execution."

### 2.4 实证发现（数字逐字）

| 发现 | 一手数字 |
|---|---|
| 规模 | 27 模型 × 191 任务 = **5,157 runs**；148 routine + 43 strategy |
| 同公司工具组合更相似 | JS 距离：同公司 30 对 **0.379** vs 跨公司 321 对 **0.446**（作者限："Pairs can cover different tasks, and shared providers or adapters may contribute"） |
| 同答案不同路径 | Figure 1：GPT-6.1 Sol 3 步中 2 步带新证据 vs DeepSeek 15 步中 2 步；Astra/Kimi-K3.1-Pro 同解 28/43，均值 26.2 vs 62.4 calls，EIR 52.4% vs 33.9% |
| 家族内配对 | Gemini-4-Argon vs Gemini-3.8-Flash：105 共享成功，16.43 vs 35.95 calls，EIR +28.91 点 |
| 高性能≠统一 batching | "Stronger variants often compress unmatched intermediate work without adopting one batching strategy."；32-receipt 审计四模型全成功但 14/50/73/85 calls |
| rounds 预测 tokens 强于 calls | "Generation rounds predict recorded tokens more closely than call counts" |
| 构造成本 | 约 **USD 12,000** |

作者反复声明这些是**描述性而非因果**："These pairs are selected and their task sets overlap, so these comparisons are descriptive rather than independent tests"；"These selected runs do not establish a general causal mechanism or an optimal route."

---

## 3. 严格去重：本仓已有什么（避免重复造轮子）

先 grep 本仓 `svagent/` 再决定借鉴，发现四个近邻：

| 本仓已有探针 | 管什么 | 与 TAE-Bench 的差异 |
|---|---|---|
| `evidence_acquisition_probe.py`（arXiv:2612.02456） | 到达正确来源 + 所需视图检查 + 观察覆盖 | 管"看没看到"，**不管**"调用是否贡献证据 / 同答案不同路径" |
| `efficiency_penalty_ordering.py`（MiniMax-M4） | 联合 token+turn 惩罚 + 组相对基线 + 正负序保持 | 管"效率惩罚排序"，**不管**"证据归因标签" |
| `plan_step_conflation_probe.py` | 计划步与执行步混淆 | 近但非"调用级证据匹配" |
| `equal_budget_band.py` | 等预算带 | 近但非"EIR 只在成功 run 上算"的条件化 |

另有 `evidence_chain.py` / `evidence_quality_audit.py` / `call_site_integrity.py` 等，均非 claim-check 配对 + 操作级 actual-use 链。**结论：TAE-Bench 的"操作级证据归因"确属缺口，不是重复。**

---

## 4. 三个可裁定项（未落地）

> 按纪律先 prereg 锁 SHA 再裁定；三条均 `is_gate_verdict=False`、不进判定、不自封 GREEN、终裁权在用户。

### 建议 A · `evidence_attribution_probe`（操作级证据归因，核心借鉴）
把 TAE-Bench 的四标签 + 两阶段 Effective 判定移植成只读体检：输入一组"调用轨迹 + 人工 claim-check 集"，输出每标签计数与 EIR；强制实现三条纪律：① eligible 三条件（成功/非重复/非提交）；② 准备性调用须有到达 I⁽⁰⁾ 的**实际使用链**才记 Effective（"creation alone is insufficient"）；③ 单次调用多匹配只计一次。可借本仓现有 heartbeat 轨迹做自审样本，检验"本仓 21 本台账的写入调用中，多少是有效证据、多少是 Repeat/Redundant"。

### 建议 B · `same_answer_different_path_probe`（同答案不同路径分离）
借 TAE-Bench "accuracy 不决定 EIR"：对本仓多次 heartbeat/自评中 verdict 相同的轮次，比较其证据获取路径长度与有效步占比，诊断是否存在"同一结论、不同证据质量却被同等采信"。与 `verdict_rationale_gap_probe`（结论对但 rationale 丢）不同——本项管"结论对且 rationale 在，但证据路径质量悬殊"。

### 建议 C · `operational_judgment_disclosure_probe`（操作性判断披露）
把 TAE-Bench 的自限直接制度化：任何"证据归因/覆盖率"类输出必须同时声明"这是操作性判断、非因果理解、有限图可漏掉有用探索"，并双查"漏记的有用调用"与"误记的无关调用"。防止本仓把 EIR 类指标当成 L5 自证。

---

## 5. 边界声明（本轮零改动）

- 六字段边界固定：`{verdict_unchanged:True, consumed:False, is_gate_verdict:False, ambient_still_zero:True, enters_verdict:False, never_self_declare_L5:True}`。
- 判定三值 `GAP_INCONCLUSIVE` / `l3=false` / `absolute=false` 未动；宪法锁 `fe56291b`、权威态 `5f7a2584`、冻结前 2400 行 `b7a34ffd95bb` 均未动。
- 论文是**预印本**不是录用；HF 页未取到已如实标注；三条建议未落地、不进判定、不放宽门禁、不自封 L5。
- 一手可复核：arXiv abs/HTML 全文、GitHub README 全文（含指标/协议/局限的原始引句）、GitHub 结果表。
- 终局裁定权在用户。
