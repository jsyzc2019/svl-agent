# 代码认知工具（AOCI / CodeGraph / Graphify）一手精研与借鉴报告

- 日期：2026-12-05
- 线索来源（S2 二手网文）：微信 DeepHub IMBA《我用了 7 亿 token，测试了 AOCI、CodeGraph、Graphify 三款代码认知工具在 Codex 上开发大型项目的表现》，2026-12-04 15:58 北京，`https://mp.weixin.qq.com/s/A1E4auKm4CRmDj_A3ohFnQ`
- 一手源（S1）：三个 GitHub 仓库 main 分支整包 tar（连接事实与源码，非转述）
- 纪律：以一手为准，二手数字无一手锚不采信；本轮只读体检+代码化缺项，不碰权威口径/门禁/判定；终局裁定权在用户

---

## 一、二手网文抽取的知识点（含需一手核验项）

| 维度 | 网文主张（S2） | 一手核验结论 |
|---|---|---|
| 测试设计 | 冻结提交前代码 + 隐藏验收 + I/D/M 三阶段 token 分离 | 方法学合理；隐藏验收隔离语义本仓已有探针覆盖，不重建 |
| AOCI | llama 8/8 唯一全通过；Temporal 全通过；token +1567%/+1904% | AOCI 文档确强调全局认知/契约权威/交付完整性；token 数字为二手转述，无一手锚不采信 |
| CodeGraph | 建索引/维护 0 模型 token；中小项目首选 | 一手 `SEARCH_QUALITY_LOOP.md` 确为程序解析 + LLM 导航验证；方向一致 |
| Graphify | 知识图谱；维护 token 成本极高；Temporal 索引维护未完成 | 一手 `validate.py` 为 schema fail-closed；维护成本数字为二手，不采信 |
| 关键警示 | "认知检查和结构校验通过不能证明每条语义都正确" | 直接采纳为本轮探针的 KB-META01 边界：只判结构性拦截面，不承诺语义真值 |

---

## 二、一手取证（S1）

三份 tar 均为 codeload 整包下载，逐包 SHA-256，展开后精研指定文档：

| 仓库 | tar bytes | sha256(前16) | 文件数 | 版本 |
|---|---|---|---|---|
| aoci-spec/aoci-code | 4,207,129 | `42247b49202d7362` | 1892 | 0.1.14 |
| colbymchenry/codegraph | 29,734,107 | `3a6dcd12ce9343cb` | 2224 | main |
| Graphify-Labs/graphify | 174,569 | `b91233a995677380` | 102 | main |

精研的一手文档与可判机制：

1. **aoci/docs/contract-authority.md** — Contract Authority Boundaries 表 + 5 条 Conflict handling：
   - 当前实现与发布 Spec 冲突 → 当缺陷处理，停止静默重解释为"新标准"；
   - 静态文本与当前 Guide/Schema/Validator 冲突 → 从机器结果定位、修文档，**"never adjust the machine result to match an old copy"**；
   - 资源缺失/重复/损坏/不同构 → **fail explicitly**，绝不 fallback 到另一 locale / Go 字面量 / Golden / 实验 Prompt / 历史文档；
   - `testdata/golden` "Never read by production code; not a body-of-fact source"；
   - 机器词表变更只改对应 authority + 等价测试，shell/Spec/Prompt/tests 不得重存完整集合。
2. **aoci/docs/overview-delivery.md** — Overview Delivery Integrity：
   - chunk 保 UTF-8 与完整 Entry 边界；Header 仅 Chunk1，end marker 仅末块；超大单 Entry 失败而非截断；
   - cursor 绑定 Index/Chunk budget/next ordinal/prior SHA；乱序/跳过/跨 Index/跨 config **fail closed**；真 cursor 精确重放幂等；
   - Host 把超限结果落盘只留 preview = **silent failure（正文从未到模型，receipt 无法观测）**；
   - v2 cursor 绑 MCP Host session，变更/过期/驱逐/异 Host/重启均 restart_required，**从 Chunk1 重来，不从 v2 token 重建**。
3. **aoci/docs/cognition-refresh.md** — Cognition refresh in long-running tasks：
   - 语义阈值/阶段转换仅 **advice**，不 veto 显式 Overview；已知 compaction 才要求完整重载；
   - compaction handoff **不得保留/摘要** formal Whole-Index 或 Header/Entry/Chunk/Challenge/Attestation 正文，只留 receipt 身份 + 未完成写/Recovery 状态 + 立即重载指令；
   - **"Index semantics or a receipt copied into the handoff cannot prove that the resumed model's current cognition is reliable"**；
   - check_only 不发正文、不耗 generation、保留已存 receipt。
4. **aoci/docs/managed-scope-and-budget.md** — "A posture may not ratify its own weakening"：放宽审批姿态须由当前 Baseline 证明的姿态授权，恰好一次人工复核。
5. **graphify/graphify/validate.py** — schema fail-closed：必填字段、合法枚举（EXTRACTED/INFERRED/AMBIGUOUS）、悬空边检测。
6. **codegraph/docs/SEARCH_QUALITY_LOOP.md** — 语言覆盖须真实 LLM 导航验证；qualified_name 须含 owner type（file.go::Struct::method 而非 file.go::file.go::method）。

---

## 三、严格去重（RD）

| 候选知识点 | 本仓已有 | 判定 |
|---|---|---|
| held-out 隐藏验收隔离 | `transfer_holdout` / `improver_gain_controlled_honesty` / `policy_evolution_grounding` | 已覆盖，不重建 |
| 压缩后治理约束存活 | `governance_compaction_integrity_probe` | 约束内容维度，与 CRG 的交付正文维度不同 |
| 本地取证三锁 | `evidence_chain` | 非运行时权威冲突处理，与 CAB 不同层 |
| 二手转述保真 | `secondary_source_probe` | 非"静态文本 vs 机器结果"冲突，与 CAB 不同 |
| chunk/delivery/cursor 交付链 | grep 零命中 | 真空缺 → ODI |
| 契约权威/fallback 禁止 | grep 相邻确认不同维度 | 真空缺 → CAB |
| 刷新门/正文重载 | grep 零命中 | 真空缺 → CRG |

---

## 四、代码化三个只读探针

| 模块 | 判据（受控枚举 + 真 bool） | selfcheck | live |
|---|---|---|---|
| `svagent/overview_delivery_integrity.py` (ODI) | 正文入模型上下文；chunk 顺序/无跳过/绑 Index/绑 config；Entry 边界/超大失败；cursor 幂等/v2 不重建 | 20/20 | GREEN |
| `svagent/contract_authority_boundary.py` (CAB) | 冲突以机器为准/不静默重解释；资源缺失 fail closed 不 fallback；golden 不作事实源；词表单一 authority | 20/20 | GREEN |
| `svagent/cognition_refresh_gate.py` (CRG) | handoff 只留 receipt 不留正文+重载指令；check_only 不发正文；阈值/阶段仅 advice | 14/14 | GREEN |

三探针共性纪律：不注册 `_LAZY`、不定义 `live_regression`（用 `live_shots`）、字面串/整数伪装 → `INVALID_INPUT`、六字段边界固定、`flag=SCORED` 不自封 GREEN、盲区 98/98/98 与主自检 100/6 不变。

新增测试 `tests/test_code_cognition_tools_20261205.py` 31 项：每类注入反向用例、bool/枚举守卫、边界恒定、三模块未注册、冻结锚点、prereg 回读与 SHA 锁。

---

## 五、借鉴结论（可直接复用的工程纪律）

1. **交付完整性**：任何"大结果给模型"的链路，正文必须真正进入模型上下文；落盘留 preview 是 silent failure；分块链必须绑定索引身份/序号/SHA/配置，乱序跳过跨索引 fail closed。
2. **权威分层**：静态文本与机器结果冲突时以机器结果为事实源，禁止反向改机器结果去迁就旧文档；资源缺失/不一致 fail explicitly，禁止 fallback 到临时代用品；Golden 只作兼容探针不作事实源。
3. **刷新门**：长任务压缩后 handoff 只留 receipt 身份与重载指令，不留正文；用 receipt 证明"当前认知可靠"是无效推论；阈值/阶段信号仅建议，不能 veto 显式重载。
4. **诚实边界**：二手 token/通过率数字无一手锚不采信；探针只判结构性拦截面，不承诺语义真值（KB-META01）。

---

## 六、局限声明

- 本轮未复跑生产级端到端审计，不宣布生产放行；未自封 L5、未解锁 GATED、未开 WMA、未改权威口径/门禁/判定。
- 本轮不推送（本地 `/workspace` 当前非 git 仓库，`.git` 未挂载）；推送留待用户裁定。
- 一手 tar 存于 artifact 临时区（非交付物）；报告/prereg/探针/测试/账本为交付物。
