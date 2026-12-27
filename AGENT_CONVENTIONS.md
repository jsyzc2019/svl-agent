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
| **7 推送** | `tools/sync_via_api.py`（`main:215`，`--dry-run:223`） | `status.py --sop push` | **是否推按约定自主决定（§9i：攒 2∽3 批/重大即时，不必逐次裁定）**；先 dry-run 看 plan；双闸门全绿才推；禁 force；token 仅内存不打印不入仓；推后 blob SHA 对拍 + HEAD 独立回源 |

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

## 9e. 自组织：沉淀必须可自我审视命名（2026-12-10，自组织第一步）

> 把 TNG 探针（术语命名空间门控）自己讲的"分歧术语未映射共享框架就横比→不可比"反用到本仓自身沉淀。

- **纪律**：自学习（§9d 召回/增量/知识卡）之后，定期用 `python3.11 tools/knowledge_namespace_audit.py` 审计沉淀命名空间，检出**代号硬冲突**（同代号指不同探针→引用指代歧义）与**锚点别名**（同义异写→可比性幻觉），产出候选清单供人工裁定。
- **入口**：`tools/knowledge_namespace_audit.py`（`--codes` 只看代号 / `--anchors` 只看锚点 / 默认全量），纯只读仅 stdout；守卫 `tests/test_knowledge_namespace_audit_20261210.py`（18 项）。
- **判据纪律（负面断言覆盖律）**：① 真机制代号 `CRG — Xxx` 参与冲突检测；阶段编号 `P0-4`/`P4-5` 是编号前缀非代号，**必须排除**；② 代号冲突危害如实声明为**引用指代歧义**——实测 `--recall CRG` 命中 0（recall 用 name/summary 不依赖 code），**不夸大**成召回歧义；③ summary 高相似（Jaccard≥0.5）实测多为同来源模板噪声（BCG/VOG/CWL 同开头不同机制），**只统计不判冗余**；④ 一源多探针**可能正交，只标注不判冗余**；⑤ 无锚点卡属显式文本事实，**不臆造补锚点**。
- **边界**：只产出候选清单 + 证据路径（`file:line`），**不自动合并/改名/删除探针**，终裁权在用户；不碰冻结面/三值/六字段、不注册 `_LAZY`、纯离线、不自封等级。
- **诚实边界**：这是**自组织第一步**（命名可审视），不等于已实现自组织完整闭环；沉淀自动分层、冲突自动消解、事件驱动自循环仍未做。

## 9f. 自进化：自动运行 + 元原则凝炼（2026-12-10，用户"光审视不够，要自动化运行基础上凝炼更基础泛化东西"）

- **纪律**：知识不能只躺在仓库里——把自循环**自动化运行**，并从沉淀中**凝炼基础泛化元原则**。每轮结束用 `python3.11 tools/knowledge_cycle.py --auto` 一键跑完五步（增量入库 → 命名空间审计 KNA → 元原则凝炼 distill → gaps 真空 → 元原则反哺预检 PPF，见 §9g）；需要落盘时 `--auto --apply`（仅写 `knowledge_index.json` + `knowledge_principles.json` 派生产物）。
- **凝炼口径**：`tools/knowledge_distill.py` 从探针**显式文本**按"每探针是否命中"统计治理纪律词频（非出现次数、避免单探针刷频），收敛成元原则谱（覆盖率≥30% 为核心基础纪律）。词表**预设、双重来源**（治理层红线锚定 + 探针高频显式纪律）；**归纳不是理解**、不臆造、未命中不等于不存在（负面断言覆盖律）。守卫 `tests/test_knowledge_distill_auto_20261210.py`（15 项）。
- **诚实边界**：这是**自进化第一步**（自动运行 + 词频凝炼），不等于已实现自进化完整闭环；凝炼出的元原则是**可复用知识，不是新判据、不进 verdict、不编译门禁、不翻三值/六字段**；词表预设可能漏覆盖，未做无监督语义归纳。
- **边界**：`--auto` 默认只读、不联网、不 spawn、不碰冻结面/三值、不注册 `_LAZY`、不自封等级；终裁权在用户。

## 9g. 自进化：元原则反哺预检（2026-12-10，用户"让凝炼出的 8 条元原则反过来活起来"）

- **纪律**：凝炼出的元原则不能只躺在 `knowledge_principles.json` 里当结论——要让它**反哺**沉淀。每轮 `--auto` 第五步调 `tools/principle_preflight.py`（PPF）：对接 `--sync` 检出的新增/变更探针做覆盖画像（无增量则全量基线），输出"每个探针显式命中哪些核心元原则"的画像 + `principle_coverage` 元反馈。
- **单一词表源（零漂移）**：PPF 直接 `import knowledge_distill` 复用 `PRINCIPLES` 词表与 `SCAN_CHARS`，core 取自 `knowledge_principles.json:core_principles`；**绝不另造词表**（锚点 miss 教训：判据须自洽于凝炼一手源）。守卫 `tests/test_principle_preflight_20261210.py`（17 项）。
- **判据纪律（覆盖画像 ≠ 合规体检）**：8 条是全仓凝炼的基础纪律谱，**本就不要求单个探针全部声明**——能力研究探针（如 `ai_text_detect`）不含治理词是语义正确的。输出的是中性画像，**不打分、不排名优劣、不出"违规候选"**；"未命中"仅表示显式文本未出现该原则词，**≠ 违反纪律**（负面断言覆盖律：声明工具=预设正则扫前 4000 字、覆盖范围=显式文本，未覆盖的原则查不到）。
- **元反馈闭环**：`principle_coverage` 标出"最少被显式体现"的原则（`rarely_exemplified`）——候选过度泛化凝炼条目或少数探针专承载，可回头修正凝炼词表/期望，形成"凝炼 → 预检 → 再凝炼"闭环。本次实测 8 条覆盖均 >25%、`rarely` 全 False，如实报"无发现"不为凑发现放水阈值。
- **边界**：PPF 纯只读、不写任何文件、不联网、不 spawn、不碰冻结面/三值、不注册 `_LAZY`；预检结果**不进 verdict、不编译门禁、不翻三值/六字段、不自封等级**；只输出画像供审视、不自动修补探针；终裁权在用户。

## 9h. 已覆盖/部分覆盖项的增量处理：比对→融优→聚优→消融（2026-12-11，用户建议长期遵守）

> 用户裁定原文："现行真缺项处理方法很好，但对已覆盖或部分覆盖项建议优化处理方法，增加比对融优聚优消融环节，供你参考。"

- **问题**：§9c 严格去重把"真缺项→机制代码化、已覆盖/同构→直接排除"，后者是正确的防冗余纪律，但把"命中"当终点，丢掉三类增量：①部分覆盖中未覆盖维度（融优）②多源指向同机制的聚合机会（聚优）③"声称已覆盖"是否真覆盖的证伪（消融）。
- **纪律**：对判为"已覆盖/部分覆盖/同构"的借鉴项，**不得一句"已覆盖不重造"就结束**（真缺项流程 §9c-§9g 保持不变，用户明确其"很好"）——须展开四环节可证伪画像：
  - **比对**：逐维差分 `fully_covered / partial_covered / structural_gap`；全覆盖却有缺口、部分覆盖藏缺口均 red（衔接 lineage_guard R2/R3 + 负面断言覆盖律）；
  - **融优**：未覆盖维度吸收为 **candidate support**（须落锚点、不改冻结面）；全覆盖却融、改冻结、无锚点、有缺口不融均 red/flag（衔接 §9c 机制代码化≠落盘采用）；
  - **聚优**：多源同机制择 `meta_principle / keep_separate / lineage_discount`；同源称独立、正交强并、聚优产物进 verdict 均 red（衔接 KB-STRUCT02/§9e/§9f + mechanism P1"汇聚优于独裁"与 commentary §936"汇聚不是处处最优"）；
  - **消融**：融优/聚优产物须证伪——`degrades / neutral / inconclusive`，唯一变量、临时副本、如实记录；称有效无消融、非临时副本、中性称有效均 red（衔接 §103/104/105 消融先例 + KB-R07 自洽≠有效）。
- **入口**：候选探针 `svagent/borrow_integration_gate.py`（BIA）；守卫 `tests/test_borrow_integration_gate_20261211.py`（38 项）；真实示范 `audit_borrow_integrate_20261211/demo_bia.py`（darwin 已排除四项 3 partial/1 fully）；方法论 `BORROW_INTEGRATION_METHODOLOGY_20261211.md`；证据链 `audit_borrow_integrate_20261211/`（sources/prereg 编译前锁/result，指纹见证据链自身）。
- **边界**：这是**元层面流程改进**，不推翻既有去重判定、不改既有探针；候选探针代码化≠落盘采用（§9c），不进 verdict/门禁/判据、不翻三值六字段、不注册 `_LAZY`、不联网不 spawn、不自封等级；融优只增 candidate support、聚优产物是可复用知识非判据、消融只在临时副本；selfcheck 全绿只证守卫在场≠流程已被生产采用（KB-R07）。
- **诚实边界**：四环节是受控枚举编译的离散判据，属解释性离散化；真实示范为诊断性（现行"直接排除"方向正确，partial 项漏掉的是可审视画像而非误判）。终裁权在用户。

## 9i. 是否推送 GitHub 由约定决定、不必逐次裁定（2026-12-13，用户裁定「是否推送由约定决定，本仓工程规范应有记录」）

> 用户概括授权（见 `PUSH_POLICY.md` §4/§6 自 B18 起每批记账）："是否推送按约定不必裁定"。本节把该授权固化为长期工程规范，纠正 §4S640–644 报告/账本中"是否推送 GitHub 由用户裁定、本轮不推"的错误表述。

- **触发归约定**：是否推送 GitHub **由 `PUSH_POLICY.md` 的攒批规则自主决定**——一般性借鉴/零散变化攒 **2∽3 批即推一次**、不无限拖延（最长 3 批必推），重大变化即时推。落第 2 还是第 3 批由维护 Agent 按"不拖延 + 批次完整"自主判断，**不必逐次交用户裁定**。
- **"终裁权在用户"的边界澄清**：终局裁定权在用户，指的是**治理层变更**——改宪法/三锁/权威态/kernel/判据/冻结基准、翻 verdict/自封等级、放宽推送纪律或凭证边界、新增 allowlist 域名。它**不等于**"每次具体推送都要用户点头"；用户已把"按约定择时推送"这一**能力层操作**概括授权给维护 Agent（与 `OPERATING_AUTHORITY.md` §2 一致）。
- **禁止的漂移**：报告/账本**不得**写"是否推送 GitHub 由用户裁定、本轮不推"来把已授权的自主攒批推倒退回逐次裁定（§4S640–644 曾出现此表述，以本节为准纠正）；攒批到期的应依约定执行推送并如实记账。
- **不变的技术纪律**（本节只改"触发时机由谁决定"，不改下列任何一条）：推送前双闸门 `LIVE_SELFCHECK_GREEN` + `SYNC_PLAN_SAFE`（dry-run 先看 plan）、禁 force、token 仅内存不打印不入仓、manifest build+verify 自洽、台账 append-only 排除、冻结基线不动、六字段边界固定、推后 blob SHA 对拍 + HEAD 独立回源。
- **自检入口**：`status.py --sop push`；判定"是否到推送窗口"现场看 `PUSH_POLICY.md` §4/§6 记账末批与自上次推送后累积的借鉴批次数，不凭报告散文里的"由用户裁定"字样。
- **边界**：纯治理层记录，不碰冻结面、不翻 verdict、不改判定三值/六字段、不自封等级；终局裁定权仍在用户（对治理层变更）。

## 9j. 外部思想落地为「消融→接线→上线」三段式（2026-12-26，§4S813 综合立项沉淀）

> 来源：两篇文章（`Beating Neural Nets with Code` 的 HL 纯代码策略/极简标量盲选/reflex 缓存/谱系；`做训练其实是做数据，做数据其实是做 Infra` 的四层评测含轨迹质量层/轮间交接/三合取替换/破坏性重构/真 RSI 三标准）。纪律对齐 §9h 比对→融优→聚优→消融，并把消融结果真正接到生产链路。

- **消融**：凡称借鉴机制有效，须在临时副本跑唯一变量消融（`degrades / neutral / inconclusive`）；消融结论键须独立命名（如 `ablation_verdict`），**禁止与治理六字段 `verdict` 同名展开冲突**；消融探针的判分口径须区分「明确拒绝」与「未评估」，不得用单一布尔混同。样本库须含「缓存命中但底层失效」等假阳性反例，否则盲选可由字典序侥幸胜出。
- **接线**：机制不得停在孤立脚本——须接入既有真实运行入口（心跳评判前移、治理事件流、验收只读姿态），并遵守事实确定性 `ts`（夜归属日）+ 内容寻址幂等，禁止墙钟 `ts` 造成重复落账；不新增窗口/配额/allowlist/动作枚举，不改冻结面。
- **上线**：全量 pytest + manifest verify + 双闸门推送 + 推后独立回源；`accept()` 只读姿态核验须如实标 `NOT_YET_OBSERVED`（未观测≠不存在，也不冒充已生效），且禁止任何消融结论键混入生产台账。
- **AST 优先于字面串**：负面断言扫描能力禁令时用 AST 级属性/导入检查，避免 `"environ"` 误伤 `"environment_long_horizon"` 一类业务字面量（负面断言覆盖律）。
- **诚实边界**：HL/Infra 机制消融是**机制判别力实证**，非真实任务能力增益；`meta_level_gain` 未做真实同起点匹配预算跨夜消融前，不得宣称真 RSI 已成立。终裁权在用户。

### §9k 真实驱动判据（§4S815 补则，承接 §9j）

- **反自封**：输出侧 `clean` 布尔、自报 `meta_level_gain=1` 一律不得驱动 M1；M1 的 `meta_level_gain` 必须由通过内容寻址核验的真实跨夜成对改进者证据（`control_digest` + P1–P5 + 正 held-out 差分）派生，且真实证据不足时如实落 `INSUFFICIENT_META_EVIDENCE`。
- **可独立核验**：真实心跳记录与 `RSI_META_CONTRACT` 事件须同步落 `initial_policy_sha256`、`improver_v1_sha256`、`improver_v2_sha256`、`budget_json`、`night_key`、`improver_heldout_delta`、`feedback_origin` 与配对证据，使只读台账可逐条复核 P1–P5；M2 底线哈希不可自改、M3 仅接受真实长程反馈。
- **分级退役**：合法演进替换已锁源码锚点时，按 `anchor_scope.json` 把涉改旧行移入 `defect_evidence_locked_ids`，不回改已锁 `prereg.json` 与 `anchors.json`、不回改历史审计证据；负面断言扫描用 AST 级精确检查。

## 10. 裁定权

终局裁定权始终在用户。本文件与 `AGENTS.md`、`OPERATING_AUTHORITY.md`、`PUSH_POLICY.md` 并列治理层；冲突时更晚的用户裁定优先。本规范全部为**能力层/治理层**，不碰冻结面、不翻 verdict、不改判定三值/六字段。"是否推送 GitHub"这一具体操作依 §9i 由约定自主决定，不属于 §10 需逐次裁定的治理层变更。

### §9l 自进化优先与闭环纪律（§4S816 补则，承接 §9j/§9k）

- **原则**：一切阻碍或迟滞自进化能力提升的**技术性约束**经一手证据确认后优先修正；但**不解除** §1 红线与 `OPERATING_AUTHORITY.md` §3（防止自封/失控/不可验证的护栏即可持续迭代的前提）。主张解除者须给出更安全的等价替代并经用户裁定。
- **闭环**：真实动作 → 真实观测 → 失败模式（确定性、附证据引用）→ 候选（规则族 + 外部模型建议）→ 确定性验证 → 真实判优（dev 选优、全量真实配对严格正差分、held-out 与 dev 零退化）→ 证据化采纳（`adoption_basis` 十字段）→ 经验回流 → 连续落空即落回滚提案。
- **不变量**：外部模型输出不进判定链；生产判据零放宽；无证据不得采纳；采纳须零退化零反例失败；采纳对象是改进者规则本身（元层），不放宽任何既有硬判据。
- **判据修正纪律**：已锁判据在真实数据上不可达时，须显式新锁 v2（不回改 v1）、说明自咬原因、方向为收紧、原判据结果继续落账对照；禁止事后调阈值以求采纳。
- **诚实标注**：真实标签单侧、样本量受限、通道不可用等事实必须随采纳事件落账（如 `label_balance`），不得只记成功项。

### §9m 保留-积累-再判纪律（§4S818 补则，承接 §9l）

- **裁定落账**：用户对机制状态作出的保留/回滚/升级裁定，一律以 append-only 事件落治理台账（含裁定原文、对象标识、当时真实表现基线、触发条件），不靠口头记忆；Agent 侧硬约束（不得自动回滚等）随事件字段固化并可由守卫核验。
- **到期必再判**：保留裁定必须配"到期判定"机制（阈值在分析前锁定、逐项 met 状态落账）；未到期如实列出缺项，到期自动执行一次完整判定 —— 判据不得为凑结果而改。
- **读数如实**：保留不等于认可，当前表现读数逐次落账、随样本增长而变，不粉饰、不冻结叙事。
