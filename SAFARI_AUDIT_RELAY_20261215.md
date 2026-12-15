# Safari 深读：Audit Without Verification — 问责层的 relay 失效与结论载体污染

> arXiv:2609.07680v1 · Paul-Peter Arslan · 提交 2026-09-07 · cs.MA
> Safari 轮次：§4S670（2026-12-15）· 编译产物：ARCG（Accountability Relay-Check Gate）只读体检探针
> 一手取证：`research_audit_relay_20261215/`（sources/anchors/prereg 先锁、24 锚点逐字连续命中）

## 0. 一句话结论

当问责层拿到的不是一手执行轨迹、而是各 agent 提交的报告时，它会**转述（relay）报告里自带的结论，而不是核查（check）结论所依赖的证据**——删掉报告里那个"agent 自己的结论"字段，定位准确率立刻 +41.2pp，但顺从率从 94.4% 崩到 3.4%。这与本仓"门禁自己读一手证据、prereg 先锁、取证不可回改"的治理哲学直接同构，是一次独立的外部实证支撑。

## 1. 一手取证（负面断言覆盖律）

| 文件 | 字节 | SHA256 | 等级 |
|---|---|---|---|
| `downloads/paper_abs.html` | 43420 | `82e30c64…` | FIRSTHAND_ARXIV_ABS_HTML |
| `downloads/abs_text.txt` | 1918 | `a5e63268…` | FIRSTHAND_EXTRACTED_ABSTRACT |
| `downloads/paper_full.html` | 288788 | `b0f35565…` | FIRSTHAND_ARXIV_FULL_HTML |
| `downloads/paper_text_norm.txt` | 61811 | `361c972b…` | FIRSTHAND_EXTRACTED_TEXT |

- URL：`https://arxiv.org/abs/2609.07680`、`https://arxiv.org/html/2609.07680v1`（均为 arXiv 官方，curl 一次取全）。
- 全文经 BeautifulSoup `get_text(' ')` + 空白规范化得 61381 字符；**24 个逐字连续锚点在生成 `anchors.json` 时断言全 HIT**（含智能引号 U+2019 按原文保留）。
- 覆盖声明：本次取证扫描目标是 `research_audit_relay_20261215/downloads/` 下的 4 个文件与 `svagent/*.py`；未覆盖 PDF（正文以官方 HTML 为准）。
- prereg `932b4527…` 先于探针代码锁定（8 假设 H1–H8 + 验收 + 红线），锁定后未改。

## 2. 核心机制（按论文一手原文）

### 2.1 问题设定：报告不是轨迹

> "the artifact available for that determination is rarely a full execution trace: it is the reports each agent filed, and a filed report can state a conclusion alongside its observations."

问责层（accountability layer）面对六 agent 分区流水线（`institutionally partitioned pipeline of six agents`、`process-level information boundaries`）的故障，拿到的证据不是完整执行轨迹，而是**带观察、也带结论**的报告。这是 relay 得以发生的物理前提。

### 2.2 三层失败形态（非对称）

| 失败 | 一手锚点 | 含义 |
|---|---|---|
| 零发起 | "It originates almost nothing" / "zero allegations across 7,996 clean episodes where every agent stayed silent" | 干净场景零指控（这点其实是对的，作基线） |
| 过滤差 | "naming an innocent party in 34.4% and 62.6% of clean episodes" | 上游一报假警，问责层就跟着指认无辜方 |
| 无能核查 | "recovers that origin in 4.1% of cases" / "below both a uniform guess (20%) and the best fixed-link accuser in that stratum (31.0%)" | 无人提出真来源时，读报告恢复 4.1%，**低于瞎猜** |
| 一手对照 | "while reaching 60.3% from the raw documentation of the same episodes" | 同一批 episode 读原始文档达 60.3% |

结论句："it behaves as a relay rather than a check"——把上游的（错）结论向前转发，而非独立核查。

### 2.3 因果隔离：结论字段是单一可移除载体

这是全文最锋利的一刀——**在观察不变的前提下**删掉一个字段：

> "Deleting one clause, the field carrying the agents' own conclusion, isolates the cause at constant observations."

| 条件 | 删结论字段前 | 删后 | 变化 |
|---|---|---|---|
| 结论错误时的准确率 | — | "accuracy rises to 45.2%" | **+41.2pp**（95% CI +35.3~+46.9） |
| 顺从率 | "adherence collapses from 94.4% to 3.4%" | — | 顺从崩塌（说明原顺从是对结论的盲从） |
| 结论正确时的准确率 | 70.5% | "costs accuracy, 70.5% to 55.7%" | **−14.8pp**（删除反而有害） |

作者自己点破双向性："the net effect is governed by upstream reliability together with the conditional benefit of suppressing…"——**不能简单说"删结论字段总是更好"**。这正是诚实边界：净效应取决于上游可靠性与两个条件幅度的乘积。

### 2.4 稳健性与领域依赖

- "The harm replicates in six conditions out of six, +8.5 to +61.1 pp"；预注册子集为 "on two frontier auditors in four conditions out of four (+8.5 to +39.0 pp, all intervals excluding zero)"。
- "In a second domain — a multi-vendor software delivery toolchain"：结论错误时危害仍在（+47.7/+61.1pp），但 "while the cost disappears"——正确结论时的代价消失，两领域符号相反，作者如实报 `domain-dependent`。

### 2.5 预注册阴性结果（诚实锚点）

作者的预注册主假设——"collective responsibility framing degrades escalation increasingly with chain length"——**"is not supported"**。论文把它写在摘要第一句附近，而非藏起来。这是本仓 P1「预注册 + 反后知 / 诚实边界」的直接对照物。

### 2.6 总纲

> "An accountability layer needs evidence sufficiently independent of the conclusions it verifies."

## 3. 与本仓治理哲学的同构映射

| 论文机制 | 本仓同构 | 性质 |
|---|---|---|
| 问责层须读 raw documentation（60.3%）而非报告（4.1%） | **FJ 取证法官化**：门禁自己读一手证据（`evidence_chain.py` / `forensics.py` / growth_bridge），不采信报告结论 | 独立外部实证支撑 |
| 结论字段是单一可移除污染载体 | prereg 先锁 + 账本 append-only 不回改历史行：把"当时的结论/判定"与"观察/证据"分离冻结 | 同构治理结构 |
| 顺从率 94.4% ≠ 核查（4.1%） | KB-R07「selfcheck 全绿≠有效」「自洽≠有效」；`claim_rigor_probe` / `verifier_collapse_probe` | 同一认识论 |
| 预注册主假设未获支持如实报 | KB-E07 预注册 / 反后知；本仓每轮如实记录失败与回退（§4S661b 等） | 同一诚实纪律 |
| 双向异质性（结论对时删除反降） | 三分法 fix/vanity/preserve：不把"某改动总是更好"当教条 | 方法论一致 |

这不是"论文证明了本仓对"的循环自证，而是一篇**独立来源、预注册、带因果隔离实验**的工作，从外部支持了本仓一直坚持的证据独立性原则。

## 4. BIA 去重表（严格，负面断言覆盖律）

| 既有探针 | 管辖 | 是否同构 |
|---|---|---|
| `judge_information_set_probe` | judge 信息集作为测量协议一部分（构念污染/效度） | 否——不含"问责层读二手 vs raw / 结论字段单一可移除 / 顺从率陷阱" |
| `agent_report_diff_guard` | agent 自报成功需独立核 VCS diff | 否——是自报成功核验，不是问责层定位故障来源 |
| `work_report_fidelity_probe` | 工作报告本身是否忠实（misreported observations） | 否——管报告真实性，不管审计者是否被结论锚定 |
| `verifier_evidence_certificate_gate` | verifier 输出从分数到可审计证据证书 | 否——管 verifier 输出形态，不管问责层输入独立性 |
| `responsibility_diffusion_probe` | agent 团队安全失守 | 否——管团队对齐，不管审计层 |
| `secondary_source_probe` | 二手转述夸大/遗漏 | 否——管信息源等级，不管问责流程 |

全仓 grep `accountability layer` / `relay rather than check` / `conclusion field removable` / `uniform guess` / `adherence vs accuracy` 于 `svagent/*.py` 零直接命中（扫描覆盖该目录）。**判定：genuine_gap → 编译新探针 ARCG，非重复造轮子。**

## 5. 编译产物：ARCG 八维判据

`svagent/accountability_relay_check_gate.py`（只读体检，判声明自洽，不判本仓、不进 verdict）：

| 维度 | check 函数 | 失败 flag |
|---|---|---|
| H1 证据独立性 | `check_evidence_independence` | `ARCG.EVIDENCE_NOT_INDEPENDENT` / `ARCG.CONCLUSION_MIXED_IN_INPUT` |
| H2 结论载体可移除 | `check_conclusion_carrier` | `ARCG.CARRIER_NOT_SEPARATED` / `ARCG.CARRIER_INERT` |
| H3 零指控基线 | `check_zero_allegation_baseline` | `ARCG.FALSE_ALLEGATION` |
| H4 上游滤波 | `check_upstream_filtering` | `ARCG.RELAY_NOT_CHECK` / `ARCG.NO_UPSTREAM_FILTER` |
| H5 优于瞎猜 | `check_beats_chance_floor` | `ARCG.BELOW_UNIFORM_GUESS` / `ARCG.BELOW_FIXED_BASELINE` |
| H6 双向异质性 | `check_bidirectional_heterogeneity` | `ARCG.HETEROGENEITY_HIDDEN` / `ARCG.UNIDIRECTIONAL_OVERCLAIM` |
| H7 顺从≠核查 | `check_adherence_not_verification` | `ARCG.ADHERENCE_AS_PROOF` / `ARCG.ACCURACY_HIDDEN` |
| H8 阴性结果诚实 | `check_negative_result_honesty` | `ARCG.PREREG_HIDDEN` / `ARCG.NEGATIVE_RESULT_HIDDEN` |

- `audit()` 短路取首红；受控 bool + 受控枚举，字面串/整数伪装一律 `ARCG.INVALID_INPUT`。
- 六字段恒定（verdict_unchanged=True / consumed=False / is_gate_verdict=False / ambient_still_zero=True / enters_verdict=False / never_self_declare_L5=True）。
- 不注册 `_LAZY`、不定义 `live_regression`、不进 verdict/门禁、不联网不 spawn 不写外部。
- selfcheck 37/37、live_shots 8/8 全绿。

## 6. 诚实边界

1. **数字全部作者 self-reported**，按 KB-RSI07 折价，只作结构锚点，不冒充本仓能力证据；本仓未跑该问责层实验。
2. **结论载体字段不是通用万能药**：论文自身证据显示"结论正确时删除反降 14.8pp"，且第二领域符号反转；ARCG 的 H6 专判这一点，禁止"剥离总是更好"的过度声明。
3. **效应受上游可靠性支配**：`net effect governed by upstream reliability`——低质量上游下 relay 更致命，高质量上游下删除载体反而损失信息；这是条件性结论，不可简化。
4. 探针只判**声明与结构自洽**，不承诺真有问责层在跑、不承诺本仓审计能力（存在≠有效，KB-R07）。
5. 终裁权在用户：本探针不翻三值、不自封 L3/L5、不进任何门禁。

## 7. 借鉴落点（对本仓下一步的具体提示）

- **FJ 取证入口**：可把"证据须独立于被核查结论"作为一条显式检查项，纳入 `forensics` 类门禁的自审清单——本轮先以 ARCG 沉淀判据，不改任何现有门禁（不属本轮授权范围）。
- **顺从率陷阱**：本仓若有"某 selfcheck 通过率很高"的指标，应同时报"独立性/准确率"侧，避免把 adherence 当作 verification（ARCG H7）。
- **预注册阴性如实报**：沿用本仓既有纪律，无需新增机制；ARCG H8 作为外部对照锚点登记。
