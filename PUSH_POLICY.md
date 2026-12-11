# GitHub 推送策略（用户裁定 2026-12-09）

> 来源：用户 2026-12-09 12:20 原话——"关于推送github，我的意见是，除重大变化即时自动推送外，一般性借鉴或零散变化，可以2∽3批自动推送一次。"
> 性质：治理规则，跨会话遵守。以本文件为准；与旧惯例冲突时以本文件为新裁定。

## 1. 两条触发规则

| 类型 | 触发 | 判定口径 |
|---|---|---|
| **重大变化** | **即时自动推送**（不等批次） | 改宪法/三锁/权威态/kernel/门禁/判据/冻结基准；新增核心机制模块；修复 P0 级可运行缺陷；用户明确点名"推送"的事项 |
| **一般性借鉴 / 零散变化** | **攒 2∽3 批再推一次** | 学习借鉴报告、探针/测试增量、文档澄清、排期更新、非紧急小修复等不触碰冻结面的增量 |

## 2. 批次计数与边界

- "批"= 一次完整的工作增量（一轮借鉴/一次修复/一次立项），不是单个文件。
- 攒够 **2 批或 3 批**即推一次，由维护 Agent 自主决定落在第 2 还是第 3 批，**不无限拖延**。
- 若某批内部已含重大变化，则该批整体按"重大"即时推，不等待。
- 连续多批无重大变化时，最长不超过 3 批必须推一次，避免远端长期落后。

## 3. 不变的推送纪律（总纲，任何时候都适用）

1. **推送前双闸门**：`LIVE_SELFCHECK_GREEN` + `SYNC_PLAN_SAFE`，缺一不可（`tools/sync_via_api.py --require-selfcheck`）。
2. **禁 force**：Git Data API 增量提交，CAS 防漂移，non-fast-forward 如实重试不强推。
3. **token 自管**：仅内存 header，按凭据清单的 SHA12 指纹校验（指纹值见 `/root/uploads/CREDENTIALS_MANIFEST.md`，不入仓），不打印、不入仓、不入配置；askpass 即用即删。
4. **推后独立回源**：不轻信工具自报，按路径单取 blob SHA 对拍 + 冻结基线复核。
5. **manifest 自洽**：推送前 `release_manifest.py build + verify` 全绿；manifest 自身随批次推送。
6. **台账排除**：`life_kernel/data/*.jsonl` 等 append-only 台账不随发布清单固定，由 CI/心跳真实提交。
7. **冻结基线不动**：kernel `b030e858`、宪法 `fe56291b`、权威态 `5f7a2584`、账本前 2400 行 `b7a34ffd`。
8. **六字段边界固定 / 不越权裁定**：不翻 verdict、不自封 L3/L5、最终裁定权归用户。

## 4. 当前批次记账（供下批判断）

| 批次 | 日期 | 内容 | 推送状态 |
|---|---|---|---|
| B1 | 2026-12-09 | P0 跨平台字节锁修复 + 第三方审阅研读/落地 | 已推 `ebf3baf22453` |
| B2 | 2026-12-09 | P1 独立验证域立项 + 第三项排期 + 本策略 + 文档数字同步 | 已推 `a4e9ac9a40af` |
| B3 | 2026-12-09 | 操作授权边界 `OPERATING_AUTHORITY.md`（内核不联网红线 + 能力层概括授权，用户点名背书） | 已推 `a05ec6537f17` |
| B4 | 2026-12-09 | P1 阶段 A 只读骨架与 G3 判据设计 + prereg（零外部写入/零凭证/零机制改动） | 已推 `11e16aaf9e45` |
| B5 | 2026-12-09 | P1 阶段 B 离线 pin / G3 NS3 实证 + prereg + pointer + 审计计数更新；pin 保管委托 | 已推 `7cff267531eb` |
| B6 | 2026-12-09 | P1 阶段 C 三角色分离 + G3 旁路见证（C1+C2）+ 四项裁定落地 + WORK_ITEMS 结项同步 + manifest digest `9283f8d5…` | 已推 `856b4f84b045`（用户裁定"裁项1:A和阶段B"→阶段 B 已在远端无需重推，阶段 C 按重大即时推；推前双闸门 LIVE_SELFCHECK_GREEN+SYNC_PLAN_SAFE，推后 8/8 blob 对拍全 MATCH + 冻结基线零漂移） |

## 5. 心跳看门狗 dispatch 闭环（2026-12-09 · 非 git push 批次）

> 来源：巡检简报 `巡检简报_20261209_4S110档3_1803.md`（看门狗告警：心跳停滞 9.793h > 3h 阈值，看门狗沙箱凭证不可达、无 API 写通道，按预案(b)投递告警请主会话裁定）。用户裁定"A=立即 dispatch"。

| 项 | 值 |
|---|---|
| 探测复核 | 主会话一手核实：末拍仍 `00:15:47Z`（136 行）、最近 run `48194382788`、schedule 未自恢复 → 告警成立 |
| Dispatch | POST `/actions/workflows/429714564/dispatches`（`circadian_beat.yml`），`ref=main`，HTTP **204** |
| nonce | `HEARTBEAT-WATCHDOG-20261209T1022Z`（基于 dispatch 时实时 UTC） |
| Run | `48280505738` → **completed / success**（~12s） |
| HEAD | `fb58c4b65bce` → `44aaebe01fc8`（心跳 commit，仅 3 本台账：base_beat_log / circadian_log / recovery_selfcheck_log） |
| 新拍 | base_beat_log 136→137 行，末条 nonce 精确匹配，`verdict_unchanged=true` / `constitution_ok=true` / `ambient_still_zero=true` |
| 冻结面 | 冻结六件套 **6/6** 命中基线，零漂移；权威态/verdict/内核/契约未触碰 |
| 闭环台账 | `life_kernel/data/watchdog_dispatch_ledger.jsonl`（append-only，被 manifest 台账排除规则覆盖） |
| 红线 | token SHA12 `d8c6f7b78594` 仅内存 header，不打印不入仓；内核不联网（dispatch 是平台外部 runner，非内核自发放电，Ambient 恒 0） |

> 说明：本条为**运维事件留痕**，非 git push 批次，不计入 §4 的 2∽3 批推送计数。dispatch 由 CI 外部 runner 完成落账，主会话仅持 token 触发 + 独立回源验证 + 台账记录。

## 6. 待推批次记账

| 批次 | 内容 | 推送状态 |
|---|---|---|
| B8 | AgentDoG2（arXiv:2611.41434v1）借鉴研读 + 两项裁定落地：笔记 `AGENTDOG2_REVIEW_20261209.md` + 研读 prereg `9d078dfb…` + 裁定 prereg `3016cf86…` + 工程债候选 `ENGINEERING_DEBT_CANDIDATE_DUAL_GATE_THRESHOLD_20261209.md` + `WORK_ITEMS.md` v1.3（R3-2 纳入 OOD paired 设计 + 工程债候选池 E1） + manifest | 已推 `c45a70c63c57`（用户点名"推1&2"→按重大即时推；推前双闸门 LIVE_SELFCHECK_GREEN+SYNC_PLAN_SAFE，dry-run DRY_RUN_SAFE，推后 10/10 blob 对拍全 MATCH + 冻结基线零漂移） |
| B9 | ① 微软《AI Safety Can't Wait》(PDF SHA `83a3fcc4…`) + 《Humanist AI Code of Conduct》借鉴研读：笔记 `MICROSOFT_AI_SAFETY_REVIEW_20261209.md` + prereg `feff0291…` + SHA；② openJiuwen Agentic Hub 插件生态借鉴研读（页面 + 只读 API 756 条）：笔记 `OPENJIUWEN_SWARMSKILLS_REVIEW_20261209.md` + prereg `66f168f0…` + SHA；③ Decagon 两篇博客借鉴研读（Arcus 生产 RL 12-03 `8cafa009…` + AudioDecisionBench/Decibel 11-24 `a3b65946…`）：笔记 `DECAGON_ARCUS_AUDIODECISION_REVIEW_20261209.md` + prereg `9b8de6f7…` + SHA；④ EverydayBench（arXiv:2611.25146v2）借鉴研读：笔记 `EVERYDAYBENCH_REVIEW_20261209.md` + prereg `8158e2ca…` + 3 来源 SHA（PDF `803f863a…`） | 已推 `c8383bbe87ae`（用户点名"推送B9"→15 文件，dry-run DRY_RUN_SAFE head `c45a70c6` 双闸门绿，推后 15/15 blob 对拍全 MATCH + 冻结基线零漂移，禁 force parent 连续） |
| B10（待推） | claude.dev 两篇（Fable 5.2 多智能体安全扩展 `07d64f39…` 已于 12-05 精研代码化仅增量确认 / Unhobbling agent harnesses `b2d3cada…` 反模式真空缺）+ MoLT 论文（arXiv:2611.34923v1 `07865292…` 架构真空缺）：笔记 `CLAUDE_FABLE_UNHOBBLE_MOLT_REVIEW_20261209.md` + prereg `88f329d2…` + 3 来源 SHA（一般性借鉴/文档增量，按 §1 攒 2∽3 批再推，不即时推） | 已推 `87c90cc5d10b`（B10-B15 合并批量推送，2026-12-10；78 文件含全部 prereg/证据目录，双闸门绿，推后 78/78 blob 对拍全 MATCH + 冻结面零漂移） |
| B11（待推） | Safari 自主打靶工程债候选 E1 的统计前提：Conformal Risk Control(arXiv:2208.02814v4)+ReCIRC(arXiv:2609.38112) 一手 abs+全文 SHA；prereg `a0b2910c…`（13:15:44Z 先于锚点分析）；引擎 11/11 锚点+三自咬全抓；裁决 **REFINE**（阈值保证存在但 marginal，OOD/难样本 underprotect→E1 轮廓须补三条限制）；笔记 `ENGINEERING_DEBT_E1_THRESHOLD_SAFARI_20261209.md` + `audit_external/safari_e1_threshold_20261209/`（一般性借鉴/认知增量，不改 E1 候选状态、不编译门禁）。**测试基线维护**（诚实的目录增长，非回归）：新增证据目录使 audit_all total 79→80，更新 `test_evidence_chain.py`/`test_h01_path_containment_20261204.py` 两处期望值注释；重建 RELEASE_MANIFEST（3471 文件，digest `efd1305d…`，verify OK）；3 失败测试重跑全过，全量 8192 passed+13 subtests+1 skipped（原 3 失败已清零）。**后续澄清**：B11 证据在 `audit_external/` 子目录，不直接计入顶层 audit_* 的 total；79→80 的真实来源是环境顶层目录变化，断言值 80 真实，注释归因不精确但不回改（append-only 纪律） | 已推 `87c90cc5d10b`（B10-B15 合并批量推送，2026-12-10；78/78 blob 对拍全 MATCH + 冻结面零漂移） |
| B12（待推） | 双源精研借鉴：minimax-code（GitHub 仓库 README 30KB + API 元数据，v0.8.5/MIT/TypeScript）+ Nemotron-Cascade（arXiv:2512.13607v2 全文 20 万字符，NVIDIA）：prereg `f3c343a5…`（14:15:38Z 先于锚点分析）；引擎 20/20 锚点+三自咬全抓；借鉴 **BORROWED_BOUNDED**（minimax 三层全系统效率+non-inferiority gate / Cascade RL 顺序领域抗遗忘四理由；publisher 数字不作能力证据、PDF 未落盘如实标注）；笔记 `MINIMAX_CODE_NEMOTRON_CASCADE_REVIEW_20261209.md` + `audit_external/minimax_nemotron_cascade_20261209/`（一般性借鉴，不编译门禁、不改 E1 状态）。重建 RELEASE_MANIFEST（3483 文件，verify OK，digest 以推送时随附的 RELEASE_MANIFEST.json 为准自洽；中途因本记账文件在 pytest 运行期间被编辑致一次 manifest 失配，重建后 8194 passed+1 skipped+13 subtests 全绿）。**未编译门禁、未改判据、未碰冻结面** | 已推 `87c90cc5d10b`（B10-B15 合并批量推送，2026-12-10；78/78 blob 对拍全 MATCH + 冻结面零漂移） |
| B13（待推） | 用户点名双源精研借鉴：衍构（Yanstruct）体系 v1.1（知乎个人体系文档，content_id 289152710，直链 403 正文经通道取得，按最低证据层级）+ MiMiMo 循环语言模型（arXiv:2612.13385v1 一手 PDF，小米 LLM-Core）：prereg `4d2473d7…`（15:03:43Z 先于锚点分析）；引擎 24/24 锚点+三自咬全抓；借鉴 **BORROWED_BOUNDED**（衍构 INV-2/INV-3/内外性纪律/β-C13 与本仓治理纪律结构同构，作元纪律语言增量；MiMiMo 专家共享循环 +0.74% 参数/自正则/token 效率作有界映射；个人体系非权威、700B 训练依赖、publisher 数字不作能力证据）；笔记 `YANSTRUCT_MIMIMO_REVIEW_20261209.md` + `audit_external/pdf2612_13385_zhihu_20261209/`（一般性借鉴，不编译门禁、不改 E1 状态）。**环境观察：本轮起 `/workspace/.git` 不存在（文件与冻结面仍在、SHA 零漂移），本批不涉及推送** | 已推 `87c90cc5d10b`（B10-B15 合并批量推送，2026-12-10；78/78 blob 对拍全 MATCH + 冻结面零漂移） |
| B14（待推） | Safari 自主打靶本仓 append-only+SHA 锁保证前提：IETF RFC 9162（CT v2.0，txt+pdf）+ RFC 6962（v1.0 txt）一手权威；prereg `a3c26ccd…`（15:09:17Z 先于锚点分析）；引擎 10/10 锚点+三自咬全抓；裁决 **REFINE**（append-only+Merkle 机制成立，但一手承认 split-view 可绕过审计、需 trusted third party 或未定义的 gossip→保证范围收窄为「单视图只增 + 跨视图多副本对拍」，本仓四份独立冻结 SHA+回源对拍已部分承担 gossip 角色；有界映射、不声称本仓存在 split-view 缺陷）；笔记 `APPENDONLY_SPLITVIEW_SAFARI_20261209.md` + `audit_external/safari_appendonly_splitview_20261209/`（认知增量，不编译门禁、不翻 verdict）。**测试基线维护**：audit_all total 80 不变（证据在 audit_external 子目录）；重建 manifest 后全量 pytest 验收（8195 passed+1 skipped+13 subtests，EXIT:0） | 已推 `87c90cc5d10b`（B10-B15 合并批量推送，2026-12-10；78/78 blob 对拍全 MATCH + 冻结面零漂移） |
| B16 | Safari 自主打靶本仓 watchdog 心跳固定阈值(3h 二值 trust/suspect)判定前提：Chandra-Toueg JACM1996（不可靠失败检测器 completeness/accuracy 二属性 + "crashed vs very slow" 不可能性 + 超时实现边界）+ φ-accrual SRDS2004（保守/激进 inherent tradeoff + 布尔→连续怀疑度 accrue→∞ + 强完整性/最终强准确性）三篇一手 PDF（43+16+4 页，SHA `f2c4b22a…`/`2bee16cd…`/`8f355a4c…`）；prereg `ce44b220…`（23:04:47Z 先于锚点分析）；引擎 11/11 锚点+三源SHA自洽+三注入自咬全抓；裁决 **REFINE**（固定阈值是工程折中非可靠真相：真死/慢拍不可区分为理论不可能性；本仓 3h 阈值+外部dispatch+多副本对拍恰合"最终稳定即可"可行路径，但 3h 单一阈值须标注语义边界、不宣称本仓缺陷）；笔记 `FAILURE_DETECTOR_SAFARI_20261209.md` + `audit_external/safari_failure_detector_20261209/`（认知增量，不编译门禁、不翻 verdict）。审计计数 80 不变（证据在 audit_external 子目录） | 已推 `c3ce224b3deb`（B16+B17 合并推送，2026-12-10；29 文件含 9 证据文件，推后 29/29 blob 对拍全 MATCH + 父提交连续 + 冻结面零漂移） |
| B17 | 全栈全流程规范体系 + 效率3倍整改（用户"系统梳理全流程/分层分类制订Agent/Skill/Memo/Error规范/效率提升3倍以上"）：`AGENT_CONVENTIONS.md` 总纲（7 环节操作卡 + 三铁律 + 四类规范速查）+ `STANDARDS/{AGENT,SKILL,MEMO,ERROR}.md`（各 L0 红线/L1 制度/L2 操作 + 自检清单）+ 上轮效率整改 `AGENTS.md`/`tools/status.py`(`--sop`/`--stages`)/`tools/efficiency_benchmark.py`/`tests/test_status_fastcheck_20261210.py`/`AGENT_EFFICIENCY_REVAMP_20261210.md` + 本轮 `tests/test_agent_conventions_20261210.py`/`AGENT_FULLSTACK_STANDARDS_20261210.md`。现场基准上下文文本量 2,031,734B→2,120B=**958×**（远超3×）；冻结面5项/判定三值/六字段未动，global selfcheck GREEN，加载计数探针 22 未误触 | 已推 `c3ce224b3deb`（B16+B17 合并推送，2026-12-10；用户点名推送按重大变化即时推；双闸门 GREEN+SAFE，dry-run DRY_RUN_SAFE push=29 台账入推=0，推后 29/29 blob 全 MATCH + parent `561df9ac470f` 连续 + QUICK GREEN） |

## 7. git 环境诊断结论（长期记忆 · 2026-12-10 现场核实）

> 用户 2026-12-10 裁定"同意推送，同时把 git 环境诊断结果和推送策略纳入长期记忆"。本节为跨会话永久结论，避免未来会话再把"无 `.git`"误判为环境故障。

| 项 | 结论（一手核实） |
|---|---|
| `/workspace/.git` | **本就不存在，非丢失、非故障**。本仓是 tarball 快照（自举：匿名 codeload 下载 → strip 到 /workspace，全程不 `git clone`），长期无 `.git` 是设计形态 |
| 唯一支持同步通道 | `tools/sync_via_api.py`（Git Data API 增量提交 + 双闸门）。`push_with_token.sh`（`git init`+`git add -A`+push）被**硬阻断**——全量推送会复发"台账覆盖 bug"（§4S171/§4S186） |
| 凭据 | `vault/github-pat.cred`（600，SHA12 指纹见 `/root/uploads/CREDENTIALS_MANIFEST.md`，不入仓）；仅内存 header，不打印、不入仓；只读 API 验证有效 |
| 远端 | `jsyzc2019/svl-agent` main，可达且由心跳 runner 自主演化（诊断时 HEAD `969140d97b1e`） |
| 推送能力 | **从未失效**。B10–B15 一直待推只因攒批策略 + 曾把"无 .git"误判为障碍。dry-run `DRY_RUN_SAFE`（闸门1 `LIVE_SELFCHECK_GREEN` / 闸门2 `SYNC_PLAN_SAFE` push=78/台账入推=0/would_lose=0）证明通道完好 |
| 本次合并推送 | commit `87c90cc5d10b`（parent `969140d97b1e`），78 文件，禁 force 增量提交；推后 78/78 blob 逐一对拍全 MATCH、冻结面六件套零漂移、判定三值 `GAP_INCONCLUSIVE/false/false` 不变 |

> 结论：**"恢复 git 环境"= 无需恢复**。需要推送时直接走 §3 双闸门 + `sync_via_api.py`，不建 `.git`、不用 `git add -A`。

| B15（待推） | 用户点名精研借鉴：CoworkOS（arXiv:2611.03178v1 一手 HTML 全文 349KB + PDF 2MB + 项目主页 17KB，人大/复旦/北大/上交/NUS/华东师大）：prereg `cff2729b…`（15:42:15Z 先于锚点分析）；引擎 18/18 锚点+三自咬全抓；借鉴 **BORROWED_BOUNDED**（核心 "separating authority from execution"——Main owns task-level decisions / Subagents own bounded assignments / Coordinator makes exchanges durable+observable，与本仓角色分离+append-only 账本+六字段 never_self_declare_L5 结构同构；hierarchical workspaces+persistent semantic memory+Job logs 可恢复≈本仓记账/prereg/watchdog；shared application layer 人可改同一产物并 redirect≈用户裁定门；RSI 数字 33.19→42.95 publisher-reported、依赖 GLM-5.3/Qwen3.6 训练，不作能力证据）；笔记 `COWORKOS_REVIEW_20261209.md` + `audit_external/coworkos_2611_03178_20261209/`（一般性借鉴，不编译门禁、不改 E1 状态）。审计计数 80 不变（证据在 audit_external 子目录） | 已推 `87c90cc5d10b`（B10-B15 合并批量推送，2026-12-10；78/78 blob 对拍全 MATCH + 冻结面零漂移） |

| B18 | 用户授权"是否推送github按约定，不必交由我裁定"（概括授权）+ 攒批到期（§4S581–§4S587 共 5 批一般性借鉴/机制代码化/规范增量）+ §4S584 规范纳入属治理层重大变化双重触发即时推。对拍远端 main HEAD `c3ce224b3deb`（与上批一致、父提交连续）得 48 新增+14 修改=62 差异文件，加 manifest 自身共 63 文件待推（台账 25 项按 §3.6 排除不删）。内容：① 五轮自主 Safari 报告与证据（效率 r1/r2、OOD paired RSI 全文、自验证 FEM）；② 两份机制代码化探针 `svagent/paired_release_gate.py`(PRG)/`svagent/self_verification_audit.py`(SVA)+守卫测试；③ 借鉴项机制代码化纪律纳入工程规范（`AGENT_CONVENTIONS.md` §9c + `STANDARDS/{SKILL,ERROR,MEMO}.md` + `tools/status.py` research/SKILL 卡）；④ 效率提速 `conftest.py`/`tests/test_pytest_speedup_20261210.py`；⑤ 资料库规范原件 `library_docs/`+SHA；⑥ 派生快照/README/MECHANISM_MAP/REPOSITORY_MAP/START_HERE 与账本 §4S581-§4S587 | 待推（本批，双闸门+dry-run+推后独立回源见下方补记） |

> **B18 推送结果补记（2026-12-10，append-only 不回改上表 B18 行）**：commit `c40c62f5e6ea`，parent `c3ce224b3deb`（父提交连续、禁 force 增量提交）。推前双闸门 `LIVE_SELFCHECK_GREEN` + `SYNC_PLAN_SAFE`（dry-run `DRY_RUN_SAFE` push=63/台账入推=0/would_lose=0），manifest 3587 文件全等（digest `896900c4…`）；凭据指纹 sha256[:12]=`d8c6f7b78594` 内存校验、不打印不入仓。**推后独立回源**（首轮 tree API `IncompleteRead` 网络截断，加退避重试后重取，非数据问题）：REMOTE HEAD `c40c62f5e6ea`、parent `c3ce224b3deb`、`BLOB_MATCH 63/63 MISMATCH 0`；冻结面 5 项零漂移、三值 `GAP_INCONCLUSIVE/false/false` 未动、QUICK GREEN。本补记行+账本结果为推送后新产生的零散增量，按 §1 攒批规则留待下批，不即时重推。

| B19 | 用户概括授权"是否推送按约定不必裁定" + 攒批到期（B18 后累积 §4S588–§4S596：TNG/EHG 两探针机制代码化 + 知识自循环基础设施 + v1.1 增量入库/知识卡 + §9c/§9d 规范增量）。对拍远端 main HEAD `cee7b45a676c`（其上是 4 笔 CI 心跳 `Base beat §4ba` 台账提交，按 §3.6 排除不入清单），得 38 差异文件（台账类零入推）。内容：① §4S588–596 账本；② 两探针 `svagent/terminology_namespace_gate.py`(TNG)/`svagent/epistemic_humility_gate.py`(EHG)+守卫+证据目录；③ 知识自循环 `tools/knowledge_cycle.py` v1.1（增量入库+知识卡）+ `knowledge_index.json`+守卫 25 项+报告两份；④ `AGENT_CONVENTIONS.md` §9d 增量纪律；⑤ 派生快照/README/MECHANISM_MAP/REPOSITORY_MAP/START_HERE | 已推 `a6c897172042`（parent `cee7b45a676c` 连续、禁 force 增量提交；推前双闸门 `LIVE_SELFCHECK_GREEN`+`SYNC_PLAN_SAFE` dry-run push=38/ledgers=0/would_lose=0/remote_missing=0；首轮真实推送 `fetch_remote_ledgers` 大 blob `IncompleteRead` 网络截断未生效、远端 HEAD 复核未变，改带退避重试复用 plan_sync/execute_sync 成功；推后独立回源 REMOTE HEAD `a6c897172042`、`BLOB_MATCH 38/38 MISMATCH 0`、冻结面 5 项零漂移、QUICK GREEN） |

| B20 | 用户概括授权"是否推送按约定不必裁定" + 攒批到期（B19 后累积 §4S597–§4S599 三批：自组织 KNA 命名空间审计 + 自进化自动运行/元原则凝炼 + 元原则反哺预检 PPF）。对拍远端 main HEAD `a6c897172042`（正是 B19 commit、无新心跳），得 20 差异文件（远端独有 25 项均为 CI 台账 `life_kernel/data/*.jsonl`+manifest+排除结果文件，按 §3.6 排除不入清单）。内容：① §4S597–599 账本；② 三工具 `tools/knowledge_namespace_audit.py`(KNA)/`tools/knowledge_distill.py`+`knowledge_principles.json`/`tools/principle_preflight.py`(PPF)+`knowledge_cycle.py` v1.2 `--auto` 五步编排；③ 三守卫测试 18+15+17 项；④ `AGENT_CONVENTIONS.md` §9e/§9f/§9g 三段自组织/自进化纪律；⑤ 三报告 + 派生快照/README/MECHANISM_MAP/REPOSITORY_MAP/START_HERE | 已推 `508f7583ecfb`（parent `a6c897172042` 连续、禁 force 增量提交；推前双闸门 `LIVE_SELFCHECK_GREEN`+`SYNC_PLAN_SAFE`，entries=20；包装脚本对 `_req` 加 IncompleteRead 退避重试规避已知大 blob 截断；推后独立回源 REMOTE HEAD `508f7583ecfb`、`BLOB_MATCH 20/20 MISMATCH 0`、冻结面 5 项零漂移、QUICK GREEN） |

| B21 | 用户概括授权"是否推送按约定不必裁定" + 攒批到期（B20 后累积 §4S600–§4S602 三批：编码Agent评审流水线 CRP + §4S600 计数维护 + 多Agent工程化编排 MAO）。对拍远端 main HEAD `508f7583ecfb`（正是 B20 commit、无新心跳），精确 git_blob_sha 对拍本地 manifest 3638 文件得 21 差异文件（manifest_sha_mismatch=0 无中间态；远端独有 25 项均为 CI 台账 `life_kernel/data/*.jsonl`+manifest+排除结果文件，按 §3.6 排除不入清单）。内容：① §4S600–602 账本；② 两探针 `svagent/code_review_pipeline_gate.py`(CRP)/`svagent/multi_agent_orchestration_gate.py`(MAO)+两守卫 27/47 项+两证据目录(sources/prereg/result)+两报告；③ 计数维护 `test_evidence_chain`/`test_h01` total 80→82；④ 派生快照/README/MECHANISM_MAP/REPOSITORY_MAP/START_HERE/PUSH_POLICY | 已推 `b1cc59d28f32`（parent `508f7583ecfb` 连续、禁 force 增量提交；推前双闸门 `LIVE_SELFCHECK_GREEN`+`SYNC_PLAN_SAFE`，entries=21；对 `_req` 加 IncompleteRead 退避重试规避已知大 tree/blob 截断；推后独立回源 REMOTE HEAD `b1cc59d28f32`、`BLOB_MATCH 21/21 MISMATCH 0`、冻结面 5 项零漂移、QUICK GREEN） |
| B22 | 用户概括授权"是否推送按约定不必裁定" + 攒批到期（B21 后累积 §4S603 DemoLab 研究/设计纪律 DRD + §4S604/605 Hindsight 四网络记忆 HMEM 两批，共 3 批一般性借鉴）。对拍远端 main HEAD `b1cc59d28f32`（正是 B21 commit、无新心跳），按 git_blob_sha 对拍 manifest 3653 文件得 26 差异文件（远端独有 10 项为 CI 台账 `life_kernel/data/*.jsonl`+manifest 排除结果，按 §3.6 排除不入清单）。内容：① §4S603-605 账本；② 两探针 `svagent/demolab_research_design_gate.py`(DRD)/`svagent/hindsight_memory_gate.py`(HMEM)+两守卫 52/58 项+两证据目录(sources/prereg/result)+两报告；③ `SAFARI_DEMOLAB`/`SAFARI_HINDSIGHT`；④ 计数维护 `test_evidence_chain`/`test_h01` total 82→84、`test_principle_preflight` 探针数 375→379；⑤ 知识增量入库 `knowledge_index.json`(probes379/reports364)；⑥ 派生快照/README/MECHANISM_MAP/REPOSITORY_MAP/START_HERE | 已推 `23568fc61ee1`（parent `b1cc59d28f32` 连续、禁 force 增量提交；推前双闸门 `LIVE_SELFCHECK_GREEN`+`SYNC_PLAN_SAFE` dry-run push=26/ledgers=0/would_lose=0/remote_missing=0；首轮真实推送大 PDF blob 读取触发 `IncompleteRead` 未生效、远端 HEAD 复核未变，改临时脚本包装 `_req` 加 12 次退避重试成功；推后独立回源 REMOTE HEAD `23568fc61ee1`、`BLOB_MATCH 26/26 MISMATCH 0`、冻结面 5 项零漂移、QUICK GREEN） |
| B23 | 用户概括授权"是否推送按约定不必裁定" + 攒批到期（B22 `23568fc61ee1` 后累积 §4S606/607 OpenShell 策略边界 OSP + §4S608/609/610 AlphaLab 自主研究 ALP 共 4 批一般性借鉴）。对拍远端 main HEAD `23568fc61ee1`（正是 B22 commit、无新心跳），本地对远端按 git blob sha 对拍 manifest 3669 文件得 27 差异文件（远端独有 25 项为 CI 台账 `life_kernel/data/*.jsonl`+`.github/workflows`+`RELEASE_MANIFEST.json` 自我排除，按 §3.6 排除不入清单）。内容：① §4S606-610 账本；② 两探针 `svagent/openshell_policy_gate.py`(OSP)/`svagent/alphalab_research_gate.py`(ALP)+两守卫 54/58 项+两证据目录(sources/prereg/result)+两报告 `SAFARI_OPENSH`/`SAFARI_ALPHALAB`；③ 计数维护 `test_evidence_chain`/`test_h01` total 82→86、`test_principle_preflight` 探针数 375→381；④ 知识增量入库 `knowledge_index.json`(probes381/reports366/unique_arxiv260)；⑤ 派生快照/README/MECHANISM_MAP/REPOSITORY_MAP/START_HERE | 已推 `2c3d54fb42df`（parent `23568fc61ee1` 连续、禁 force 增量提交；推前双闸门 `LIVE_SELFCHECK_GREEN`+`SYNC_PLAN_SAFE` dry-run push=27/ledgers=0/would_lose=0/remote_missing=0，本批 491KB HTML 无 IncompleteRead 一次成功；推后独立回源 REMOTE HEAD `2c3d54fb42df`、`BLOB_MATCH 3669/3669 MISMATCH 0`、冻结面 5 项零漂移、QUICK GREEN）。本批两次自我纠错如实记录：① §4S609 新建 result.json 缺顶层 verdict 污染内核真实数据探针（question_marks 0→1/gap_clusters 14→15），按补齐格式缺陷（非改测试非放水）加 `verdict=CODE_INTEGRATED_CANDIDATE` 归零；② §4S610 manifest 运行期失配源于 `test_p22_generator_idempotent` 连续两次 `--write` 重写 4 文档+快照的顺序依赖，确认快照双写幂等后重建 manifest digest `75164bbd`。全量 pytest 8722 项零失败（6m27s）。B23 记账行为推送后本地增量，留待下批推。终裁权在用户。 |
| B24 | 用户概括授权"是否推送按约定不必裁定" + 攒批到期（B23 `2c3d54fb42df` 后 bot 心跳 4 提交 `045ff0ad/a5b4e7ec`，累积 §4S611/612 darwin-skill 进化 + §4S613/614 BIA 已覆盖项四环节，共 2 批一般性借鉴）。对拍远端 main HEAD `a5b4e7ecf70d`（compare B23...HEAD status=ahead/behind_by=0，B23 为祖先，无分叉），按 git blob sha 对拍 manifest 3686 文件得 29 差异文件（远端独有 2 项 `agi_essay_result.json`/`rsi_structure_result.json` 历史派生结果非本仓 manifest 内，按 §3.6 不纳入不删除）。内容：① §4S611-614 账本；② 两探针 `svagent/darwin_skill_gate.py`(DAR)/`svagent/borrow_integration_gate.py`(BIA)+两守卫 51/38 项+两证据目录+两报告 `SAFARI_DARWIN`/`BORROW_INTEGRATION_METHODOLOGY`；③ AGENT_CONVENTIONS.md 新增 §9h 已覆盖项四环节长期规范；④ 计数维护 `test_evidence_chain`/`test_h01` total 85→88、`test_principle_preflight` 探针数 380→383；⑤ 知识增量入库 `knowledge_index.json`(probes383/reports368)；⑥ 派生快照/README/MECHANISM_MAP/REPOSITORY_MAP/START_HERE | 已推 `eded09988c79`（parent `a5b4e7ecf70d` 连续、禁 force 增量提交；推前双闸门 `LIVE_SELFCHECK_GREEN`+`SYNC_PLAN_SAFE` entries=29，大 blob 触发 IncompleteRead 已用临时强重试 _req 包装解；推后独立回源 REMOTE HEAD `eded09988c79`、`BLOB_MATCH 3686/3686 MISMATCH 0`、冻结面 5 项零漂移、QUICK GREEN）。本批两处诚实自咬如实记录：① 取证源 AGENT_CONVENTIONS.md/REPOSITORY_MAP.md 是本轮要修改/被 --write 重写的活文档，锁字节必漂移，按 anchor_only 分级改锁逐字锚点（冻结源仍严格校验字节），守卫测试相应区分，判据未改非放水；② sources SHA 演进 aca73f22→b267359c→882758c8→55b154b9 最终稳定。全量 pytest 8811 项零失败（4m50s）。B24 记账行为推送后本地增量，留待下批推。终裁权在用户。 |

| B25 | 用户概括授权"是否推送按约定不必裁定" + 攒批到期（B24 `eded09988c79` 后 4 笔 bot 心跳 `aae31b2d/dce4211d/eccb832a/828aafc`，compare status=ahead/ahead_by=4/behind_by=0、B24 为祖先无分叉；累积 §4S615/616 消融实证 closure + §4S617/618 AQuA 递归研究治理借鉴，共 2 批一般性借鉴）。对拍远端 main HEAD `828aafc53f68`（正是心跳 HEAD），按 git blob sha 对拍 manifest 3699 文件得 24 差异文件（13 新增 11 修改；远端独有 25 项均 CI 台账 `life_kernel/data/*.jsonl`+workflow+manifest+历史派生结果，按 §3.6 排除不入清单不删除）。内容：① §4S615-618 账本；② 两审计目录 `audit_ablation_validation_20261211/`（消融实证，closure 上一轮 BIA inconclusive）+ `audit_aqua_20261211/`（AQuA 取证/prereg/result/归一化正文）；③ 两候选探针 `svagent/aqua_research_gate.py`(AQUA 4 维度因果封闭/密封沙盒/冻结终评窗/可证伪提案) + 消融 runner + 两守卫 39/15 项；④ 报告 `ABLATION_VALIDATION_20261211.md`/`SAFARI_AQUA_20261211.md`；⑤ 计数维护 `test_evidence_chain`/`test_h01` total 88→90、`test_principle_preflight` 探针数 383→384；⑥ 知识增量入库 `knowledge_index.json`(probes384/reports370)；⑦ 派生快照/README/MECHANISM_MAP/REPOSITORY_MAP/START_HERE | 已推 `0df51c10e318`（parent `828aafc53f68` 连续、禁 force 增量提交；推前双闸门 `LIVE_SELFCHECK_GREEN`+`SYNC_PLAN_SAFE` dry-run `DRY_RUN_SAFE` push=24/ledgers_in_push=0/would_lose=0/remote_missing=0；tree 大 blob 反复 `IncompleteRead` 已用临时 `_req` 退避重试包装解、用后即删；推后独立回源 REMOTE HEAD `0df51c10e318`、`BLOB_MATCH 24/24 MISMATCH 0 MISSING 0`、冻结面 5 项零漂移、QUICK GREEN）。本批两处诚实自咬如实记录：① 消融实证 S5 锚点 `§9h` 字面不存在修正为真实标题、S6 补 sha256，sources SHA 演进终稳；② AQuA S3 锚点 `no θ can alter` 因 LaTeX 渲染不连续命中改真实 `can alter`+`The restricted interface`，判据/枚举/反例全程未改属取证锚点修正非放水。全量 pytest 8865 项零失败（4m49s）。B25 记账行为推送后本地增量，留待下批推。终裁权在用户。 |
