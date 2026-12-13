# Safari 借鉴报告：GWT 选择性访问判据 GSA + HC 探针转常白名单（§4S637）

> 日期 2026-12-13 · 论文 Huang & Wang, *Probing the "Conscious" Mind: Selective Access and Global Workspace in Vision-Language Models*, arXiv:2611.26590, 19 Nov 2026 · 一手源 arXiv HTML 全文 892119B + abs 42962B 官网直取 · sources `e28b9920…` / prereg `c88a44c4…` 编译前锁定、全程零改 · verdict 恒 `CODE_INTEGRATED_CANDIDATE`。

---

## 0. 本轮做了两件同构的事

用户裁定："探针是否转常态判据、是否纳入夜间分级白名单……当然要转常、纳入夜间名单。总之，工具造好了不用就是玩具。"并要求精研借鉴论文 2611.26590。

这两件事在机制上**同构**，故合并为一轮 Safari：

| 论文（GWT） | 本仓对应 |
|---|---|
| 信息从并行过程被 **selective** 选中 | 判据可读（selfcheck 全绿）≠ 被夜间体检选中（白名单） |
| integrated in a **shared workspace** | 统一台账 schema 下的 AWAKE/SCORED/NO_CONTRACT/DORMANT 分级画像 |
| made available to **specialised processes** | 画像供简报/裁定消费，不进在线判定 |
| 作者警示：可读常只是 **display board** | 本仓"僵尸判据"——判据躺着、运行时 import 0、从不被叫醒 |

一句话：**白名单就是把用户裁定转常的判据，从"可读但没被选中"变成"被选择性接入共享体检工作空间"的 GWT selective access 工程化。**

---

## 1. 论文一手核实与诚实边界

- **题录**（abs 一手）：标题、作者 Jiahao Huang / Jun Wang、提交日 19 Nov 2026、DOI `10.48550/arXiv.2611.26590`、学科 cs.AI/cs.CV/cs.LG。全部与用户给出的链接一致。
- **四结论**（摘要原文 (i)-(iv)）：①accessibility 与 selective access 分离，readout carriers 从单 name token 扩到 token set；②反事实干预证明被访问概念参与下游、非 display board；③两个 J-space 指标追踪跨模态对齐，reliable selective access 晚于 accessibility；④跨模型族/尺寸共享概念可及性、query-dependent 选择性、跨任务干预效应。
- **术语克制**：论文明确 "conscious" 仅指 GWT 功能属性，作者不主张模型有意识或主观体验。本仓沿用此克制。
- **无官方代码**：检索未找到本文开源实现（同名 lens 项目均非本文），只据论文方法与结论做机制同构判据，**不虚构实现细节**。

---

## 2. BIA 比对—融优—聚优—消融

按用户裁定的四环节，先核验本仓已覆盖项，避免重造：

| 论文机制 | 本仓已覆盖 | 处置 |
|---|---|---|
| 共享工作空间 + 离线整合 | `sleep_consolidation_gate`（夜间体检四档分级） | **借用不重造**；本轮只在 `live_sweep` 加白名单 |
| 选中后不升格为在线决策 | `consolidation_promotion_gate`（OCP P3 边界） | **借用**；沿用不进判定/不注册 _LAZY/不自封 |
| 显式结构/记忆分层 | `heterogeneous_compute_gate`（HC 五维判据） | **作为被转常对象**，不重造 |
| 可信度/可读性的概率校准 | `confidence_stratified_audit_probe` 等 | **不碰** |

**真增量（本轮代码化）**：① accessibility vs selection 分离；② shared workspace 共同基底；③ counterfactual participation（非 display board）；④ development order（可及先于可靠选择）；⑤ 归纳一致性；⑥ 白名单受控强制真跑（selective access 的本仓工程同构）。

---

## 3. 机制代码化

### 3.1 GWT 探针 `svagent/gwt_selective_access_gate.py`

五维受控判据（D1-D5），三态证据 `_tri`（真 bool 的 True/False 才有效，整数 `1` 冒充、字面串、缺失一律 `GSA.INVALID_INPUT`），六字段真 bool 固定，`audit()` 短路取首红 **D5→D4→D3→D2→D1** 不加权，flag `GSA_PROBE_SCORED` 不自封 GREEN：

- **D1 可及 vs 选择**：`ACCESSIBLE_ONLY` 判 RED（只是 display board）；`SELECTIVE_ACCESSED` 必须有 `query_dependent=True` 真 bool，否则 RED。
- **D2 共享基底**：`SHARED_VOCAB` 须有 `vocab_anchor`（对应 decoder output vocabulary 共同空间）；`PRIVATE_SPECIFIC` 私有不可比判 RED。
- **D3 反事实参与**：`COUNTERFACTUAL_CONFIRMED` 须有 `output_changed`（干预改变输出）；`DISPLAY_BOARD` 判 RED。
- **D4 发展顺序**：`ACCESS_FIRST` GREEN；`SIMULTANEOUS`/`SELECT_FIRST` RED（对应论文"reliable selective access 晚于 accessibility"）。
- **D5 归纳**：声称 selective 无 query 证据 / 共享基底无 vocab 锚点 / 参与无干预证据 → 首红。

`live()` 把本仓机制映射到五维做诚实自画像（有白名单→D1 选择、统一台账 schema→D2 共享基底、守卫测试正反例→D3 干预、HC 先有后白名单→D4 阶段），并要求 `awake_parts>0` 反僵尸。

### 3.2 HC 探针转常 + 白名单（`svagent/sleep_consolidation_gate.py`）

用户裁定"当然要转常、纳入夜间名单；工具造好了不用就是玩具"。现场诊断确属此病：**HC selfcheck 全绿（`HC_SELFCHECK_GREEN`, 51 shots），但夜间画像里 `DORMANT / NOT_RUN`**——因按文件名排序落在前 12 个真跑名额之外，永远不会被执行。

实现（三处最小侵入 Edit，不改既有函数签名/返回字段/37 项 selfcheck shots）：

1. `FORCED_REPLAY_WHITELIST = frozenset({"heterogeneous_compute_gate"})` —— 受控白名单，只纳入用户裁定的 HC，不擅自扩大（science_interaction_gate 等仍不在内）。
2. `live_sweep` 把白名单模块**排到扫描队列最前**，使其**占用** `max_replay` 名额而非增加名额——守住 `n_real_run <= max_replay` 既有契约。
3. 画像加 `whitelist_forced` 来源标注 + 返回加 `forced_whitelist`/`whitelist_replayed` 诚实元数据；AWAKE 仍由真实 selfcheck 的 `CLEAN_GREEN` 决定，**不伪造**。

**效果核验**：HC 从 `DORMANT/NOT_RUN` → `AWAKE/real_run=True/CLEAN_GREEN`；AWAKE 1→2、NO_CONTRACT 11→10（HC 原占一档）、分级守恒；`n_real_run=12<=12` 且小名额 `3<=3` 均通过。GWT live 随之从 RED→GREEN（awake=5 全维度）。

## BIA 对照（比对→融优→聚优→消融）

| 论文机制 | 本仓承接 | 档位 |
|---|---|---|
| 并行过程选择性进入共享工作空间 | `sleep_consolidation_gate` 夜间体检 + 本轮白名单强制真跑 | **已覆盖+真增量**（白名单是新接的 selective access 通道） |
| 供专门过程使用（specialised processes） | 分级 AWAKE/SCORED/NO_CONTRACT/DORMANT 供台账/报告消费 | 已覆盖 |
| V-Lens/L-Lens 映射到 decoder vocabulary 共享基底 | 统一台账 schema `consolidation-ledger/v1` + 四档可比分级 | 部分覆盖（D2 只判"是否声明共享基底"原则，不实现 VLM 语义空间） |
| 反事实干预证参与下游 | `selfcheck` 正反例（改输入→audit 首红变） | 部分覆盖（同构判据，非真实神经干预） |
| accessibility 先于 reliable selective access | HC 先有判据（§4S636）→ 本轮才白名单转常（§4S637） | **真实同构**（本仓演进顺序恰与论文发现一致） |

诚实边界：本仓判的是**机制同构边界**，与 VLM 神经计算是不同 substrate，不可混称、不可外推为"本仓实现意识"；论文作者亦明确"conscious"仅指 GWT 功能属性，**不主张模型有意识或主观体验**。

## 验证结果

| 项 | 结果 |
|---|---|
| GWT 探针 selfcheck / live | **41/41** / **12/12** 全绿（live awake=5、first_red=NONE 反僵尸通过） |
| 守卫测试 | **33/33** passed（五维正反例、伪装拒收、优先级、白名单强制真跑、冻结面、三值） |
| 相关既有零回归 | **342** passed（睡眠巩固/OCP/catchup/HC/science/证据链/h01） |
| 白名单效果 | HC `DORMANT→AWAKE`，`n_real_run<=max_replay` 契约守恒，来源诚实标注 |
| 冻结面 / 三值六字段 | 5 项零漂移（前 2400 行 `b7a34ffd`）、三值六字段未动 |

**判据自咬留痕**：①首轮 live RED（白名单未实现）符合可证伪预期，实现后转绿未放水；②真空测试因 GWT docstring 用睡眠专属术语"僵尸判据"命中，改措辞为"未激活判据"（语义不变、不改测试不放水）；③计数维护 106→107（新增 audit 目录）按惯例追加注释。

## 证据链

- 一手源：arXiv HTML 全文 892119B（`99c47f7a…`）+ abs 页 42962B（`5161ac35…`），curl 官网直取；题录 Huang & Wang，Submitted 19 Nov 2026，DOI `10.48550/arXiv.2611.26590`，cs.AI/cs.CV/cs.LG。逐字锚点（GWT 三功能 / selective access / Multimodal Concept Lens / Jacobian / readout carriers / J-space / display board / reliable selective access develops later / shared functions across models）均在一手 HTML 核实。
- `sources e28b9920…` / `prereg c88a44c4…` 编译前锁定、全程零改，verdict 恒 `CODE_INTEGRATED_CANDIDATE`。
- 如实标注：**未找到本论文官方开源代码**（检索到的 lens 项目均非本文），只据论文方法与结论做机制同构判据，不虚构实现细节。
- 账本 append §4S637（不改前 2400 行）。

## 边界与裁定

候选≠采用；两探针均不进判定门禁、不注册 `_LAZY`、不自封 GREEN、内核不联网不 spawn、不读 key；白名单转常是"常态被叫醒体检"而非升格为在线判定（守 OCP P3）。训练层范畴外。终裁权在用户。
