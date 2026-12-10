# AGENT_CONVENTIONS.md — 全栈全流程规范总纲（v1.0，2026-12-10）

> 一句话：把事一次性做对做到位 = 每环节走唯一入口 + 严守 L0 红线 + 用工具自证。
> 本文件是**索引 + 操作卡**，不是真相源。真相现场核验：`python3.11 tools/status.py`。
> 四类分层规范见 [`STANDARDS/`](STANDARDS/)：AGENT / SKILL / MEMO / ERROR，每类分 L0 红线 / L1 制度 / L2 操作三层。

## 0. 三条铁律（覆盖全流程）

1. **红线不可破**：内核不联网、冻结面字节锁、判定三值/六字段、推送双闸门——见 §7，改前必停。
2. **真相只现场取**：任何数字/状态一律现场抽取，不读流水账散文、不复制过期值。`status.py --state` 是唯一权威态入口。
3. **一次做对**：每环节有唯一入口工具，先 dry-run 看 plan，再执行，再回源验证；证据链落盘（SHA + prereg）才可进下一步。

## 1-7 全栈七环节操作卡

| 环节 | 唯一入口 | 秒级自检 | 一次性做对的检查点 |
|---|---|---|---|
| **1 检索/取料** | `life_kernel/egress_forager.py`（`fetch_arxiv:171` / `ALLOWLIST:50` / `check_host:100`） | `status.py --sop fetch` | allowlist 内只读 GET；SHA 留痕落 `life_kernel/data/egress_fetch_log.jsonl`；token 仅内存、不记正文；新增域名须用户裁定 |
| **2 改进/立项** | `life_kernel/improvement_engine.py`（`propose:101`）；`svagent/probe_registry.py`（`register_probe:122`） | `status.py --sop improve` | prereg **分析前**锁 `.json`+`.sha256`；证据链 `audit_*/manifest.json`+`result*.json.sha256`；一手/二手分级；严格去重 |
| **3 编码/门禁** | `svagent/mechanism_selfcheck.py`（`run_mechanism_selfcheck:190`）；`_LAZY` 注册 `svagent/__init__.py:26` | `status.py --sop code` | 新机制必实现 `live_regression` + 注册 `_LAZY`；AST 自审 `detect_registration_blindspot:139`；中文锚点集中 `_A`；真 bool 拒绝字面串；判据自咬改工具不放水 |
| **4 联调** | `life_kernel/chain_orchestrator.py`（`run_chain:49`）；判据 `svagent/forensic_gates.py`（`adjudicate_all:252`） | `status.py --sop chain` | 失败短路不伪造；旁路机制不进 verdict；六字段边界恒定；端到端只读探针复算 |
| **5 测试** | `python3.11 tools/status.py --quick`（秒级守卫）；全量见 `--deep` | `status.py --sop test` | 日常 quick（冻结面+三值+manifest），全量仅交付前；新增测试注意不要误触全局计数探针（见 STANDARDS/ERROR.md §L2） |
| **6 验收** | `tools/status.py --quick`（`do_quick:138`）+ `tools/release_manifest.py verify`（:87） | `status.py --sop accept` | 冻结面 5 项字节 + 判定三值 + 权威态一致性 + manifest digest 全绿；双闸门 `LIVE_SELFCHECK_GREEN`(:296) + `SYNC_PLAN_SAFE`(heartbeat:534) |
| **7 推送** | `tools/sync_via_api.py`（`main:215`，`--dry-run:223`） | `status.py --sop push` | 先 dry-run 看 plan；双闸门全绿才推；禁 force；token 仅内存不打印不入仓；推后 blob SHA 对拍 + HEAD 独立回源 |

## 8. 四类规范速查（详见 STANDARDS/）

| 规范 | 管什么 | L0 红线（不可破） | 入口 |
|---|---|---|---|
| **AGENT** | 身份/权限/裁定权 | 内核不联网、不自封 L3/L5、终裁权归用户 | `AGENTS.md` + `OPERATING_AUTHORITY.md` |
| **SKILL** | 能力准入/退役/生命周期 | 准入≠校准≠退役三分离；技能不自升格为判据 | `svagent/skill_admission_calibration.py`、`skill_lifecycle_honesty.py` |
| **MEMO** | 记忆写入/权威态/账本 | 一手/二手分级、append-only 不回改、现场抽取优先 | `life_kernel/memory_governance.py`、`authoritative_state.py`、`LIVE_STATE_SNAPSHOT.json` |
| **ERROR** | 认错/自咬/失败留痕 | 锚点 miss 改工具不放水、失败记 failed 不伪造、真 self-bite 才升级 | `life_kernel/correction_ledger.py`、各 `negative_self_bite` |

## 9. 效率公约（本轮新增，效率再提 3×）

- **开局只跑一条**：`python3.11 tools/status.py --quick`（0.3 秒）替代通读 47 万 token 流水账。
- **分环节核验**：`status.py --sop <环节>` 只加载该环节规范卡，不吞全流程。
- **全量按需**：全量 pytest 仅交付前跑；日常 quick 覆盖 99.9% 守卫面。
- **全量提速（2026-12-10）**：根因＝`run_mechanism_selfcheck()`（80+ 次调用，每次 11.5s）与 `BRS.collect()`（5 次调用，每次 17s）在同会话内被重复全量重算。`conftest.py` 在 pytest 进程内对这两个纯只读函数打**会话级缓存补丁**——生产字节不变（mechanism_selfcheck.py 锚定 `38de9b64` 不动），注入 registry / 自定义 timeout 绕过缓存保证异常/超时测试语义不变。全量 **1108s → 约 250s（4-5 分钟）**，子集实测 238s→49s（4.85×）。守卫见 `tests/test_pytest_speedup_20261210.py`。
- **写后即重建**：任何文件增改后必须 `python3.11 tools/release_manifest.py build`，否则 manifest verify 失配（历史已多次踩坑）。

## 9b. 跨项目通用规范采纳（2026-12-10，用户裁定「应纳尽纳 + 保留特有」）

- **来源**：平台资料库《全栈工程规范与作业清单-2026-12-10.md》（QuantBot 量化项目总入口），一手留档 `library_docs/`（SHA `bf32d329…`）。
- **判定矩阵**：`STANDARDS/ADOPTION_MATRIX_20261210.md` 逐条判 纳入 / 适配 / 不适用 / 本仓特有保留。
- **已纳入**：通用"客户边界/审计分工/Agent 使用纪律/增量原则/反面清单"入 AGENT L1；"先定义成功/≥3次建/must-pass≤5/Evals四类/命名诚实"入 SKILL L1；"状态≠记忆/数字实算/失效历史"入 MEMO L1；"四类错误/降级≠命中/如实封顶/错误预算/变异六步"入 ERROR L1。
- **不适用（登记不执行）**：数据湖/EOD/PIT/HFQ/回测绩效口径、Go 工具链、含 `git rev-parse HEAD` 的锚点写法（本仓为 tarball 快照无 `.git`）——见矩阵 §0/§5-7。
- **本仓特有不得削弱**：内核不联网、冻结面 5 项字节锁、判定三值/六字段、不自封 L3/L5、双闸门、allowlist、判据自咬、CONSISTENT_WITH_FRAGILE 豁免、加载计数探针 22——见矩阵 §8 共 10 条。
- **可执行巡检**：`python3.11 tools/status.py --checklist <场景>`（plan/code/test/agent/skill/memo/error/accept/handoff/research/adopt），每项带"判红核验"命令。
- **规范检视判据**：任何规范，看用户下次探索是"更快找到答案"还是"多一道手续"——后者即写歪了，应精简化。

## 9c. 借鉴项必须机制代码化（2026-12-10，用户裁定长期遵守）

> 用户原话："借鉴项要做机制代码化，而不是仅仅纸面映射。这一条要纳入工程规范，长期遵守。至于是否落盘采用，依照本仓约定执行。"

- **纪律**：每一次借鉴（论文/项目/Safari/审计）若声称"可借鉴"，**不得只写同构映射表/对照报告了事**——必须把借鉴项编译为**可运行、可证伪**的机制（探针/判据/工具 + 守卫测试 + selfcheck/live 自咬），否则该借鉴只算"纸面映射"，不完成闭环。
- **最小交付**：① 一手逐字锚点（SHA 留痕）；② 机制代码（受控枚举 + 真 bool + 六字段边界）；③ 可证伪守卫（注入反例必红）；④ 严格去重（真缺项）；⑤ 证据目录独立落盘（prereg + result + manifest）。
- **两条不等价，分开裁定**：
  - **机制代码化**（本纪律强制）：证明"我理解了并能复现该机制"，落 candidate 探针即可；
  - **落盘采用为生产机制**（另走本仓约定）：须单独立项 + prereg + 用户授权，不因写了代码就自动进门禁/进 verdict/改判据/翻三值。
- **自检入口**：`status.py --checklist research`（研究/实验判据先钉死）+ `status.py --sop skill`；守卫测试见 `tests/test_paired_release_gate_20261210.py`（首个达标范例）。
- **边界**：纯只读、不注册 `_LAZY` 除非走准入、不碰冻结面、不自封 GREEN；自洽≠有效——代码化 ≠ 真实任务有效。

## 9d. 知识自循环：沉淀必须可被召回（2026-12-10，用户建议长期方向）

> 用户建议："强化内在的自学习→自进化→自组织的能力，目的是把沉淀的知识和技能高效自循环起来。"

- **问题**：本仓已沉淀数百探针/论文/取证/报告，但过去每轮开头靠手工 `grep` 去重、找同构、查锚点、查在办项——沉淀是"死的"，靠临时翻找而非主动召回，这是自学习/自组织的基础设施缺口。
- **纪律**：每一轮取料/选题开头，**先查沉淀再动手**——用 `python3.11 tools/knowledge_cycle.py` 的 `--dedup <ID>`（论文是否已沉淀）、`--recall <关键词>`（相关探针/报告/取证）、`--cards <关键词>`（按方法/适用条件/锚点召回可复用知识卡）、`--gaps`（在办项哪些子维度缺专门探针）代替手工 grep；任务结束新增探针/报告后优先 `--sync --apply` 增量入库（只在新增/变更条目上重解析），必要时 `--build` 全量重建。
- **入口**：`--build`（全量重建）/ `--sync`（增量预览，只读）/ `--sync --apply`（增量写回）/ `--cards` / `--dedup` / `--recall` / `--gaps` / `--stats`；产物 `knowledge_index.json`（已入 manifest，含 `cards`）；守卫 `tests/test_knowledge_cycle_20261210.py`。
- **知识卡口径**：只抽探针 docstring 显式"机制（…）："段内形如 `- X1 方法：适用条件 → 本仓锚点` 的条目，形成"方法→适用条件→动作→锚点→出处"可复用卡；无该结构的探针产 0 卡属诚实结果，**不放水放宽规则臆造**；`--cards` 未命中不代表真空，需换关键词或多路召回。
- **诚实边界**：这是**索引与召回基础设施**之上叠加增量入库与知识卡（自学习/自组织的第一步），不等于已实现自学习/自进化/自组织完整闭环；索引/卡只抽显式写出的结构化信息，不臆造；`--build` / `--sync --apply` 是仅有的写盘动作且仅写派生产物，不碰冻结面/三值、纯离线、不注册 `_LAZY`。
- **迭代钩子**：真空检测 `partial` 项即下一轮可选题线索——把"找选题"从拍脑袋变成读覆盖画像；`--sync` 的 `added/changed/removed` 让新沉淀增量入库、未变条目跳过重解析（真正的自循环更新，而非每轮全扫）；索引随沉淀增长须保持 `--sync` 或定期 `--build`，否则过时（manifest verify 会暴露失配）。

## 10. 裁定权

终局裁定权始终在用户。本文件与 `AGENTS.md`、`OPERATING_AUTHORITY.md`、`PUSH_POLICY.md` 并列治理层；冲突时更晚的用户裁定优先。本规范全部为**能力层/治理层**，不碰冻结面、不翻 verdict、不改判定三值/六字段。
