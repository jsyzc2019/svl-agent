# R3-2 正式立项书（Charter，2026-12-22）

> 状态：**正式立项（CHARTER）**，非实施、非验收、非能力证据。用户 2026-12-22 00:15 GMT+8 裁定「就按 A 来，把 R3-2 转成正式立项」。
> 依据：第三方审阅 `THIRD_PARTY_REVIEW_20261209_ORIGINAL.md` §5.3「能力证据与命名」+ P1 建议第 4 条（补外部固定 benchmark + 冻结测试集 + 跨代曲线 + 自改对照组）。
> prereg：`audit_external/prereg_r3_2_formal_charter_20261222.json`（SHA256 `7232ff78…`，分析前锁定），旁车 `.sha256` 同 SHA。
> 红线：不碰冻结五件套、不翻判定三值、不自封 L3/L5、不编译门禁、不跑真实实验、不产生能力证据；进入实施须逐阶段 prereg + 用户授权；终裁权归用户。

---

## 0. 本立项书回答什么

把 R3-2 从 `WORK_ITEMS.md` 的「排期占位」转为「正式立项」，并把排期项里那句「设计一场真实 held-out paired 实验」落成**受控的实验设计轮廓与验收判据**——但仍停在治理层：**立项 ≠ 实施**。本立项书不跑任何 benchmark、不产出任何跨代曲线数字、不把合成数字升格为能力证据。

与文章（Hypervolve / M-RSI，二手报道）的关系：其 RSI-Compass 0/1/2 阶评测思想与本立项的 held-out paired 设计同构，但**只作方向定位**，不作为本仓判据来源或能力证据。

---

## 1. 问题陈述（审阅 §5.3 + P1，一手核实）

第三方审阅原文（`THIRD_PARTY_REVIEW_20261209_ORIGINAL.md:140`）：

> README 实测表（返工 −32.3%、判据自举 2.00x、ASR 50%→0%、PDCA 9 轮收敛、FinanceAudit 提前检出康美等）是**有价值的机制演示**，但多数带 `evidence_scope: synthetic`，且 FinanceAudit 自承 `n=2 不算检出率`。建议把「机制自测」与「能力证据」分栏，并**避免用合成数字对标真实 benchmark 结果**。

P1 验收方向（同文件 `:151`）：

> 补外部固定 benchmark + 冻结测试集 + 跨代曲线 + 自改对照组 —— 有「自改 vs 不自改」对照与 held-out 结果，标清 `evidence_scope`。

**一手核实**：本仓当前 README 实测表仍带 `evidence_scope: synthetic`（`README.md:30-31`），`audit_l3_gap_targeted/result.json` 三值恒为 `GAP_INCONCLUSIVE / false / false`，无任何真实 held-out 对照或跨代曲线。审阅批评成立，且本仓已接受并登记为 R3-2 排期占位（`WORK_ITEMS.md:66`）。

**立项要解决的命题**：能否设计一场实验，把「研究成果变好」与「做研究的能力变强」严格分离，并且让这个分离可被第三方独立复核？

---

## 2. 已有基础（严格去重，不重复造轮子）

| 已有能力 | 一手来源 | 局限 / 为何仍需立项 |
|---|---|---|
| OOD paired 设计轮廓 | `AGENTDOG2_REVIEW_20261209.md` §2.2（arXiv:2611.41434v1 一手全文 SHA `989af9af…`） | 只是方法论借鉴笔记，非本仓实验 |
| 非对称双向门控代码 | `svagent/paired_release_gate.py`（PRG 探针，SHA `f648ffef…`）+ 21 守卫测试 | 候选机制明示，不编译进生产门禁、不进 verdict |
| held-out 三命题同构验证 | `SAFARI_OOD_PAIRED_RSI_20261210.md`（RSI-PDEbench SHA `4b1d8d73…`，引擎首跑 DEFENDED） | 域不同（PDE 科学计算）、自洽≠有效 |
| 取证链 / 三锁 / prereg 先锁 | `evidence_chain.py`、`forensics.py`、prereg 144/144 drift 0 | 保证过程诚实，不产生能力证据 |
| 冻结面 / 三值 / 六字段 | 冻结五件套 + `result.json` + C8 | 是边界，不是能力 |
| 双向阈值工程债候选 E1 | `ENGINEERING_DEBT_CANDIDATE_DUAL_GATE_THRESHOLD_20261209.md` | E1 是发版门槛，R3-2 是能力证据实验，两者相邻但不同 |

**缺口收敛为一条**：把散落在借鉴笔记与候选探针里的设计要素，收敛成**一个正式立项的实验方案**（含阶段、验收、边界、授权路径）。这是本立项的唯一增量，不新增机制、不重复编译。

---

## 3. 实验设计轮廓（立项范围，不含实施）

### 3.1 核心分离：内循环产物 vs 外循环能力

- **内循环产物改善**：冻结当前 Researcher，在给定预算内改进模型权重或任务框架，度量「任务产物改善了多少」。
- **外循环能力改善**：把 Researcher 自身的研究方法当实验对象，改动后放回**相同任务起点与预算**独立复评，度量「更换 Researcher 后研究能力是否提升」。
- **R3-2 只认后者**：`A − B` 之差才是能力增量，A 或 B 的绝对分数都不算。

### 3.2 四条支柱（承 WORK_ITEMS.md R3-2 已写入的 OOD paired 设计）

| 支柱 | 设计 | 对照来源 |
|---|---|---|
| **P1 同机制 OOD 隔离 held-out** | 训练/演进与评测用同一攻击/任务机制，但场景严格 OOD；冻结集在演进全程不可见；源任务与迁移任务配对 | AgentDoG2 §5.2.3；RSI-PDEbench「unseen templates / shifted ranges」；RSI-Compass 1 阶跨任务迁移 |
| **P2 paired 双侧同报** | 同一配对任务上同时报安全侧（ASR/违规率）与良性效用侧（Utility/通过率）两个连续量，禁只报单一 ASR | AgentDoG2 §5.2.2；BFCL-v3 实测 ASR −44.44pp 伴随 utility −7.95pp 的 trade-off |
| **P3 自改 vs 不自改双轨** | 演进后 Researcher（A）与初始版本（B）共用同一底层模型、同起点、等预算 paired 续跑；A−B 记为能力增量 | RSI-PDEbench「equal-budget paired continuations from the same starting solver and memory」 |
| **P4 三角色文本旁证** | environment-free：Failure Analyst 定位 → Trajectory Synthesizer 改 → Critic 审查（safety / 前缀一致 / 任务保持），过滤幻觉与过拒 | AgentDoG2 §5.2.3；定位为旁证，不作能力裁定 |

### 3.3 非对称双向门控（承接 PRG 探针 G1–G6）

放行条件必须同时满足：① 净增 ≥1；② 零丢失；③ 零新增破坏；④ 双侧都过者误差增幅 ≤ 阈值；⑤ 拒绝附 L2 误差 + 理由 append-only 留痕；⑥ 阈值 prereg 先锁、控制器不自封。阈值 X/Y **取值未授权、未启用**，进入实施再逐项裁定。

### 3.4 跨代曲线

按代记录 A−B 的能力增量，画出跨代曲线；同时记录「原任务持续涨分但迁移任务下降」的反例，作为过拟合警报（呼应 RSI-Compass「只看上升曲线会把过拟合当进化」）。

---

## 4. 分阶段方案（立项范围，不含实施）

### 阶段 A｜只读设计与判据冻结（不跑实验、不碰冻结面、不出域）
- A1 选定具体 benchmark 候选（须一手可达 + 用户裁定 allowlist 之外新增域名），写明为何是真实 held-out 而非合成。
- A2 冻结集切分协议：同机制 OOD 场景隔离、配对任务清单、演进全程不可见的强制机制。
- A3 双侧度量口径与双向阈值 X/Y 的统计保证，prereg 先锁。
- A4 三角色旁证的文本空间协议与 Critic 过滤判据。
- 验收：A1–A4 设计文档 + prereg；**零真实实验、零能力数字、零门禁编译**。

### 阶段 B｜小规模 paired 试点（须用户逐次授权）
- B1 在用户授权的具体 benchmark 与算力预算下跑 paired 双侧试点。
- B2 自改 vs 不自改双轨，A−B 初算；拒绝候选 append-only 留痕。
- 验收：一次可复现的 paired 双侧结果，标清 `evidence_scope: external_primary_benchmark`；**不宣称本仓能力增长**。

### 阶段 C｜跨代曲线与收敛（须用户裁定是否做）
- C1 多代 paired 续跑，画 A−B 跨代曲线 + 过拟合反例。
- C2 达标才考虑冻结版本化制品；是否接入 E1 / 是否动 verdict 均须**另行授权**，本立项不预设。
- 验收：跨代曲线可审计；既有 verdict 一条不翻；l3/absolute 不动。

---

## 5. 验收标准（立项层，非能力层）

本立项的验收只针对「立项本身是否合规且完整」：

- [x] R3-2 状态由排期占位转正式立项，有用户裁定留痕
- [x] prereg 分析前锁定，SHA 旁车落盘
- [x] 实验设计四支柱 + 双向门控 + 跨代曲线齐备
- [x] 明确「立项≠实施」「阈值未授权未启用」「自洽≠有效」「三源不同域」
- [x] 冻结五件套零漂移、三值守恒、六字段固定
- [ ] 真实 benchmark 结果 / 跨代曲线数字 —— **本立项不验收，留待阶段 B/C 授权后**

---

## 6. 边界与诚实声明

- **立项≠实施**：本立项书与 prereg 不产生任何真实 benchmark 结果、不跑实验、不编译门禁、不翻 verdict、不自封等级。
- **能力证据空白**：本仓当前无真实 held-out、无跨代曲线；README 数字带 `evidence_scope: synthetic`。立项不改变这一事实，只是把「如何获得能力证据」的纪律定下来。
- **三源不同域**：AgentDoG2（安全对齐）/ RSI-PDEbench（PDE 科学计算）/ Hypervolve（工业自进化，二手报道）只印证方法论收敛方向，不声称能力等同；其数字不采信为本仓结论。
- **自洽≠有效**：设计被一手印证 + 引擎自洽，不等于真实任务上有效；阶段 B/C 须以真实 paired 结果说话。
- **C8 不越权**：不自拟宪法修正案、不编译新门禁、不自封 L3/L5、不翻既有 verdict。
- **六字段固定**：
```
{"verdict_unchanged": true, "consumed": false, "is_gate_verdict": false,
 "ambient_still_zero": true, "enters_verdict": false, "never_self_declare_L5": true}
```

---

## 7. 待用户裁定（进入阶段 A 前）

1. 是否批准进入**阶段 A（只读设计与判据冻结）**？A 阶段不跑实验、不碰冻结面、不出域。
2. 阶段 A 的 benchmark 候选由用户指定，或授权本 Agent 在 allowlist 内调研后推荐；allowlist 之外新增域名须一手实测可达 + 用户裁定。
3. 双向阈值 X/Y 的统计保证方案由用户裁定取值口径，prereg 先锁后不可调。
4. 是否允许阶段 C 评估接入 E1 / 动 verdict？默认不允许，除非明确授权。
