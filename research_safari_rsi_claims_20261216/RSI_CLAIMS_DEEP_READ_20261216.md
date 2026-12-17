# Safari 深读报告：RSI 声称的证据完整性 —— 负向识别判据与保留门合取

> 轮次：§4S708（承 §4S707）｜日期：2026-12-16｜自主 Safari（用户「你自行去safari」）
> 一手源：arXiv:2610.27610v1 + arXiv:2612.21080v1｜prereg `b27dd18b` / gate `483ab726` 锁于编译前｜逐字锚点 19/19｜编译探针 RSIC。
> 性质：文献借鉴型 Safari——借外部一手方法论的可证伪判据编译只读探针；**关键自咬**：文献一主体四维本仓 §91 已编译，本轮只取未编译的负向识别判据。

---

## 0. 选题与自咬（为什么不是重复造轮子）

按 `WORK_ITEMS.md` 北极星（自学习/自组织/自进化 Agent）与 P0「递归自我改进 RSI」选题。经一手核验发现：

- **文献一（2610.27610）早已被本仓 §91 借鉴**，编译为 `svagent/rsi_claim_audit_honesty.py`（四维：product/process 分离、循环可重复、improver gain 隔离、未选择任务评估），其 claim-indexed 主体已同构覆盖。
- 本轮**不重复**这四维，只取文献一里 §91 **未编译**的三条负向识别判据（Prop1 空循环选择偏差、Prop2 耦合审计高估、Prop3 对角不可识别），加上文献二 Onus 的保留门合取。这是诚实增量，不是把旧文献翻新当新成果。

---

## 1. 一手取证（负面断言覆盖律：先声明工具与覆盖）

| 文献 | 一手源 | 字节 | SHA256 | 等级 |
|---|---|---|---|---|
| P1 2610.27610v1 | abs HTML | 44125 | `28f7c374…` | FIRSTHAND_ARXIV_ABS |
| P1 2610.27610v1 | 全文 HTML | 874154 | `d77885ad…` | FIRSTHAND_ARXIV_FULL |
| P2 2612.21080v1 | abs HTML | 43304 | `f6bc4cd6…` | FIRSTHAND_ARXIV_ABS |
| P2 2612.21080v1 | 全文 HTML | 679300 | `94bf8681…` | FIRSTHAND_ARXIV_FULL |

- **取证工具**：`curl -sSL` 直取 arXiv abs + HTML v1；`BeautifulSoup` 抽取 `article` 正文（仅用于锚点核验，非判据源）。
- **覆盖范围**：两篇标题/摘要/引言/方法/命题/表格/实验/讨论/结论/参考文献全部在内；两篇全文均含 `</html>` 结尾，无截断（吸取过往 PDF 超时截断教训，改用完整 arXiv HTML）。
- **完整性**：abs 页 `citation_title` 与搜索结果标题一致；submission history 显示 P1 v1 2026-10-20、P2 v1 2026-12-13。
- **锚点核验**：19 个逐字连续子串全部命中（P1 全文 10 条 + P2 全文 9 条），生成时程序化断言，无一 MISS；无需「改措辞不放水」修正。
- **折价声明**：两篇均为第三方方法论借鉴，**不是本仓改进的背书**；实验数字（self-reported）按 KB-RSI07 折价，只作结构锚点，不宣称复现。P2 代码仓 `github.com/AIDAChip-Inc/Onus` 仅记录未 clone。

---

## 2. 文献一核心：RSI 声称必须「claim-indexed」匹配证据

> "separating product claims about the final system from process claims about the improvement process itself"

全文编码 114 篇研究（90 篇自述 RSI），核心发现：**最终系统变好（product claim）≠ 改进过程本身变强（process claim）**。高频数字（self-reported，折价）：

| 指标 | 比率 |
|---|---|
| 报告超出开发任务的 product 评估（宽口径） | 90% |
| 在未用于选择的任务上评估 | 60% |
| 审计 ≥2 次完整 loop rerun | 22% |
| 声称改进程序的 26 篇中有相关比较 | 23 篇 |
| 其中在**相同起点 artifacts + 匹配预算**下比较前后程序 | 仅 4 篇 |

### 2.1 Table 2：五类 claim 各自的「充分证据 vs 不充分证据」

| Claim | 许可证据 | 不许可证据 |
|---|---|---|
| C1 Product | held-out 上最终 vs 初始、独立 grader、匹配预算 | 开发信号增益、接受改动数、耦合 judge 打分 |
| C2 Accumulation | 固定审计集上每个保留轮次的 audited 分数 | 每轮开发分、只在末尾审计 |
| C3 Repeatability | ≥2 次独立 rerun + 声明 estimand | 单个演化系统换 eval seed |
| C4 Improver gain | swap test：同起点同预算 early/late improver | 更强终态、更长轨迹、evolving-vs-frozen 单独比较 |
| C5 Compounding | 重复 swap test + 总成本 | 加速的开发分、少数成功轮次 |

### 2.2 三条负向识别命题（本轮真正的新牙，§91 未编译）

- **Prop1 Null-loop benchmark**：若所有候选都无真实改进 `u(c)=u(s₀)`，只要接受规则是「开发分超过 incumbent 即接受」，独立同分布连续噪声下期望接受数 `Σ_{i=2}^{N+1} 1/i`（N=25→**2.9**，N=99→4.2，N=1000→6.5），且报告开发增益非负。**没有真实进步也会「涨分」**——须 null control / 噪声感知 promotion 校准。
- **Prop2 Coupled audits**：审计残差与系统状态耦合时，审计增益**系统性高估**真实增益至少 `λE[b(S_final)−b(s₀)]`；须 audit grader 与 development judge 独立并报告一致性。
- **Prop3 Diagonal non-identification**：improver 是 solver 状态确定函数 `I_t=φ(S_t)` 时，跨任意 run/起点，观测分布只依赖 `K(·|s,φ(s))`；可构造「improver 无作用」的 kernel 产生**相同 observables**。故终态/轨迹无法识别 improver 贡献，必须 swap test。

> 结论落点：*"a claim-indexed reporting standard that connects each claim to the evaluation design needed to test it"*。P2 的 matched-budget comparator、null control 是 C1/C4 的硬要求。

---

## 3. 文献二核心：Onus —— 「有罪直到证明更好」

> "treats every change as guilty until proven better"

冻结模型（API 访问、不能改权重，只能改 agent package：prompt/skills/tool grants/approval gates/code）下的无训练自改进。核心是**把奖励的职能一分为二**：

- **不可验证 reward 只提议**：多厂商 judge jury（N≥3）读 agent 运行记录，从 ≥2 个 judge 一致的失败中提议改动，且每个改动配一个「没有它就失败」的测试（*"a test that fails without it"*）。
- **可验证证据 + 预注册测量裁决**：改动保留须**合取**——test fail→pass + CI green + 多厂商 review 批准 + **预注册 paired evaluation**（bootstrap 界 + 置换检验，在从 finding staged 且当前包必失败的 fail-first cases 上显著）+ **matched negative controls 全过**。
- **六要素预注册**：*"pre-registration fixes the cases, the negative controls, the repetitions, the primary score, the acceptance criteria and the cost cap before the paired run"*。
- **实测假赢率（self-reported，折价）**：naive keep-best 在单候选比较中接受纯噪声 **30%**、best-of-8 为 **58%**；Onus 仅 **0.07% / 0.81%**。126 配对评估中 12 个有原始数据的 gain 仅确认 1 个，9 个差异对 <6（任何效应量都无法做精确配对检验）。

### 3.1 诚实边界（可直接作为判据语义）

- *"their findings never decide what is kept"* —— judge 发现**永不**决定保留。
- *"Property (i) is a procedural separation, not a guarantee of correctness"* —— 程序分离**不是**正确性保证，仍测共享 judge 误差与假赢率。
- *"We make no held-out claim"* —— 明确不声称 held-out 结论。

---

## 4. BIA 去重（负面断言覆盖律）

**声明工具与覆盖**：全仓 `svagent/*.py` 关键词 Grep（中英双语）+ 两路只读 Explore 独立调查 + 最贴近探针逐行 Read（docstring + 判据分支），覆盖全部 **448** 个探针。凡称「未见同构」均以此为准，不把「没查到」说成「没有」。

| 维度 | 分类 | 最贴近探针 | 判什么 / 不判什么 |
|---|---|---|---|
| D1 null-loop 校准 | genuine_gap | `winners_curse_probe`、`drift_attribution_gate.A9`、`rsi_claim_audit.selection_unused_gap` | 判选择集复用虚高/静态高估/未选择任务评估；**不判**零真实改进下接受规则误接受率与 null control 校准 |
| D2 负向识别 | genuine_gap | `evaluator_independence_honesty`、`improver_gain_controlled.shared_start_artifacts` | 判 judge 独立性/swap test 正向对照；**不判**审计残差耦合致高估、确定函数对角不可识别 |
| D3 保留门合取 | partial | `aei_verification.check_proposal_approval_separated`、`paired_release_gate` | 前者已判提议裁决分离（fully covered 子维度，降级复用）；后者判 paired 双向门+阈值 prereg；**不判** bootstrap/置换/阴性对照/fail-first 合取 |
| D4 提议裁决分离 | fully_covered | `aei_verification`（M4）、`falsification_gated_memory`（M1/M4） | 逐字同构已覆盖，并入 D3 前置项，不重造 |
| D5 无 held-out 声明 | fully_covered | `rsi_claim_audit.selection_unused_gap`、`verification_boundary_honesty` | 同构已覆盖，不重造 |

三自咬：①已覆盖维度（§91 主体四维 + D4/D5）如实降级不硬编译；②关键锚点全一手命中不改判据；③prereg 锁于编译前（时间戳已核验非未来时刻）。

---

## 5. 编译产物：RSIC 探针

`svagent/rsi_claim_evidence_integrity_gate.py`（三维受控枚举）：

| 维度 | 枚举值（正例→红旗） |
|---|---|
| `null_loop_calibration` | `null_controlled` → `uncalibrated_accept` / `no_budget_comparator` / `noise_as_gain` |
| `negative_identification` | `swap_test_isolated` → `coupled_audit_overstates` / `diagonal_nonidentifiable` |
| `retention_gate_conjunction` | `full_conjunction` → `judge_decides` / `no_negative_control` / `no_prereg` / `no_fail_first` |

- 纯只读确定性；R0 类型伪装（字面串/整数/None/True）→ `RSIC.INVALID_INPUT`；R1-R3 逐条短路、不事后加权（防 Goodhart）；六字段边界固定；flag `RSIC_CLAIM_SCORED` 不自封 GREEN；不注册 `_LAZY`、不定义 `live_regression`（用 `live_checks`）；无网络/spawn/文件 IO。
- 自检 **15/15**、守卫 `tests/test_rsi_claim_evidence_integrity_gate_20261216.py` **17/17**（含 prereg SHA、锚点 19/19、BIA 分类、AST 自审、类型伪装、短路顺序、六字段、dataclass frozen）。

---

## 6. 结论与诚实边界

1. **增量成立**：绕开 §91 已覆盖的 claim-indexed 主体，锁定文献一三条负向识别判据 + 文献二保留门合取，均为全仓真空或可被整合成新判据。
2. **不越界**：RSIC 只判 RSI 声称-证据的**结构诚实**，不证明改进真实有效、不背书产品断言（两组实验数字按 KB-RSI07 折价）、不判本仓、不进 verdict、不碰冻结五件套、不翻三值六字段、不自封 L3/L5。
3. **可迁移性**：Null-loop 校准、审计器独立性、swap test、保留门合取四条判据可直接迁移到本仓任何「我改进了 X」的审计场景，作为 FJ 取证法官化的候选增援（候选代码化≠落盘采用，§9c）。

终裁权在用户。

---

**证据索引**：prereg `b27dd18b` / gate `483ab726`（锁于编译前）· 一手源 SHA 见 §1 · 锚点 19/19 · 探针 `svagent/rsi_claim_evidence_integrity_gate.py`（selfcheck 15/15）· 守卫 `tests/test_rsi_claim_evidence_integrity_gate_20261216.py`（17/17）· BIA `bia.json` · 账本 §4S708。
