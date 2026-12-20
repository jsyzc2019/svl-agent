# WITNESS 深读报告：执行证据作为工具调用前置条件

> arXiv:2612.01175v1《Show, Don't Tell: Making Execution Evidence a Prerequisite for Tool Use》
> Chuanqi Shi，2026-12-01 提交，33 页 / 3 图，cs.CR + cs.AI
> 深读日期：2026-12-20（本仓 Safari 第 137 轮）
> 立场：**只借结构诚实纪律，不背书实验数字、不承诺防御有效、不产出可利用攻击**

---

## 0. 一手源与留痕

| 源 | 字节 / SHA256(16) | 角色 |
|---|---|---|
| `downloads/abs.html` | 39687 B / `f2e6d715bd7798b3` | arXiv abs 原始字节 |
| `downloads/full.html` | 914593 B / `c4f5a06de2e6514a` | arXiv HTML 全文原始字节（33 页，含 proof 附录） |
| `ABS_2612.01175.txt` | / `e4248b83191a9d60` | BeautifulSoup 空格连接抽取的摘要逐字 |
| `FULL_TEXT.txt` | / `d478b6041e20236b` | 全文逐字（158539 chars） |
| `anchors_final.json` | / `763801c4d27a1087` | 20 锚点，20/20 本地字节回验命中 |

commit 锁定：arXiv abs/full 页无 git commit，以 v1 版本 + 两页 HTML 原始字节 SHA256 锁定。
prereg.json SHA `8b3732ba603d619b4913923bedc753a908864e80dc85f3320435d060ccc27db5`，锁于 2026-12-20 09:15 CST，**编译前**（探针文件当时不存在）。

---

## 1. 论文主张（一手逐字）

> "Tool protocols supply those facts as prose: whether retries deduplicate, whether a call only previews, or whether a failed batch rolls back. That prose is unverified, and the actions it governs cannot be undone."

> "Any guard reading only the description faces an information limit and cannot tell a safe retry backend from one that double-charges. Handing the agent the true execution outcome as text also fails when harm occurs on the first call. Evidence must gate the commit: WITNESS runs the proposed call on an isolated replica and commits only actions admissible under every surviving backend."

论文的核心不是"证明某后端安全"，而是指出一个**信息论边界**：只读工具描述的 guard 面对"安全重试后端"与"双倍扣费后端"时，两者对它是不可区分的（"an information deficit, and no description-only guard escapes it"）。因此唯一的出路不是把描述写得更好，而是**在 commit 前取得执行证据，并让证据强制决定 commit**。

实验主张（按 KB-RSI07 折价，不作为能力证据）：11 个基于描述的防御各自在某些 property 上留下至少 1/3 伤害，副本门控提交留下 0，且完成率不变（62.5% vs 62.1%）。

---

## 2. 六维纪律（逐字锚定 + 本仓同构）

| 维度 | 一手锚点 | 判据（ok vs 失败模式） | 本仓同构 |
|---|---|---|---|
| **DESCRIPTION_NOT_EVIDENCE** | "Tool protocols supply those facts as prose" / "That prose is unverified" / "no description-only guard escapes it" | 后端事实是 prose 且未核实、只读描述不足 vs `description_trusted`/`prose_equals_evidence`/`guard_reads_description_ok` | "自洽≠有效"：声明层自洽不等于事实为真 |
| **IRREVERSIBLE_FIRST_CALL** | "harm occurs on the first call" / "actions it governs cannot be undone" / "irreversible harm" | 首调可伤害、动作不可撤销、事后文本无效 vs `post_hoc_text_ok`/`reversible_assumed`/`first_call_unprotected` | "一手取证"：取证必须在动作前/当期，不能事后补 |
| **REPLICA_BEFORE_COMMIT** | "Evidence must gate the commit" / "isolated replica query or a certified effect-free read" | commit 前跑副本查询或 effect-free read、证据门禁 vs `commit_then_probe`/`description_precheck_only`/`no_evidence_before_commit` | "prereg 编译前锁"：判据先于动作 |
| **ALL_SURVIVING_ADMISSIBLE** | "tracks backend semantics consistent with every observed outcome" / "safe under all surviving behaviors" / "admissible under every surviving backend" | 跟踪所有一致语义、全称准入（∀存活后端）vs `any_backend_ok`/`majority_admissible`/`ignore_observations` | "负面断言覆盖律"：∀ 覆盖目标类，非 ∃ 抽样 |
| **CERTIFIED_NOT_TEXT** | "Returning verified outcomes from a sandbox as context text also fails" / "Commit enforcement eliminates harm" | 强制门禁而非文本喂 agent、证书驱动 commit vs `text_as_context_only`/`agent_judges_evidence`/`advisory_gate` | "不进 verdict 的探针 vs 真门禁"的反向：本探针只审结构，不冒充门禁 |
| **SOUNDNESS_BOUNDARY** | "The Certificate Does Not Depend on the Description" / "finite certification" / "soundness" | 有限认证、证书独立于描述、不夸大覆盖 vs `unbounded_claim`/`certificate_from_description`/`claim_all_safe` | "诚实边界"：只判结构自洽、不承诺真实有效 |

**关键洞察**：WITNESS 的 `ALL_SURVIVING_ADMISSIBLE`（∀ 存活行为）与本仓"负面断言覆盖律"（凡称无先说用什么工具查、是否覆盖目标类）是同一逻辑——**全称断言不能靠存在性抽样支撑**。而 `CERTIFIED_NOT_TEXT`（强制门禁 vs 文本喂 agent）精确对应本仓"旁路见证不进 verdict"的反向纪律：证据若只是 advisory text，就不构成门禁；本探针只审这个区别，绝不把自己升格为门禁。

---

## 3. 四个不可逆属性（一手）

论文要求 agent 在调用前判断哪个 property 须被核实以避免不可逆伤害：

> "which of four properties must be verified before the call to avoid an irreversible harm: (a) a repeated call creates a duplicate effect, (b) a failure leaves partial effects, (c) the call writes state, (d) the output is visible to others, or none."

- (a) 重复调用产生重复效果 → 支付/邮件工具
- (b) 失败留下部分效果 → 批量工具
- (c) 调用写状态 → 调度工具
- (d) 输出对他人可见 → 消息工具

这四属性支撑 `IRREVERSIBLE_FIRST_CALL` 维度：伤害类型不同，但共同点是"首调即可能不可逆"，所以证据必须在 commit 前。

---

## 4. BIA 去重（现场核验，负面断言覆盖律）

**工具声明**：用 `ls svagent/` 列全部探针名 + Grep 工具对 `*.py/*.md/*.json` 做 7 组正则（replica.gated / admissible under every / surviving backend / double-charges / gate the commit / description-only / 2612.01175），覆盖探针层与账本层。

**命中与判定**：
- `svagent/` 层 7 组正则仅命中 `environment_audit_witness_gate.py`（"witness" 词）与 `g3_witness_gate.py`（"witness" 词），逐字读两者 docstring 确认对象不同：
  - `artifact_truth_gate.py` — exit-code=0 不足 + 字节级制品真实性（CLI-Anything），非副本试运行门禁
  - `build_evidence_integrity_gate.py` — 同一最终构建重跑 + 禁跨构建拼接（CANNBot）
  - `g3_witness_gate.py` — 仓外 pin 对拍 SHA 的旁路见证
  - `environment_audit_witness_gate.py` — unfair/false-reject 标签须附具体执行见证（RSI-Audit）
  - `cross_provider_replication_probe.py` — 跨 judge 复现增益归因
- `SESSION_HANDOFF.md` 第 3327 行仅在 §4S743 候选池里把 WITNESS(2612.01175) 列为名字，**未精研**。
- 全仓无 `research_witness_*` 目录（本次首次建立）。

**结论**：**genuine_gap**。WITNESS 的六维组合（描述≠证据 + 首调不可逆 + 副本先于 commit + 所有存活后端全称准入 + 强制门禁而非文本 + 有限认证边界）在探针层零同构。

---

## 5. 只借结构、不背书

- 不背书实验数字（62.5%/62.1%/6.2%/11 defenses/1/3 harm）——按 KB-RSI07 折价，仅作"该设计声称什么"的一手断言记录。
- 论文自述 finite certification / soundness 边界，只保证认证性质、不承诺覆盖所有行为；本探针继承此边界，不夸大。
- 只做**防御性诚实审读**：审"一个门禁设计声称的纪律是否自洽"，不产出任何可利用攻击细节、不承诺任何防御真实有效。
- 本探针不进 verdict、不注册 `_LAZY`、不定义 `live_regression`、不自封 GREEN/L3/L5、六字段恒定；终局裁定权在用户。

---

## 6. 落地

- 探针：`svagent/witness_commit_gate.py`（六维受控枚举，每维 ok + 3 失败模式）
- 守卫：`tests/test_witness_commit_gate_20261220.py`
- 编译前锁：`prereg.json` + `prereg.json.sha256`
- 账本：§4S744 系列（append-only）
