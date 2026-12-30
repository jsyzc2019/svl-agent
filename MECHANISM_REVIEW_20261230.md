# 本仓 Agent 自学习 / 自进化 / 自组织机制执行评估（2026-12 阶段性）

> 用户指令：「请你开展本仓Agent自学习自进化自组织的各类机制执行情况总结评估，不要惧怕自揭己短。总体感觉，现在全栈运行效率不高，时常出现反复，没有一次性把工作做正确，效率至少应提高10倍以上。阶段性总结评估工作应每月执行一次。」
>
> 结论先行：**治理护栏与质量守门是真的，能力闭环与执行效率是弱的**。本仓把大量精力花在「不越界、不自封、证据可溯源」上（这部分做到了），但把「一次做对、少返工、快闭环」当作手工纪律而非机制，导致一次仅 **3 条 KB 候选写回** 就耗时约 **40 分钟**、触动约 **95 个文件**、经历 **4 类假红** 与 **2 轮全量 pytest（约 19 分钟）**。用户「效率至少提升 10 倍」的判断有充分一手证据支撑，且有明确可机制化的根因。

---

## 0. 评估口径与负面断言覆盖声明

遵循 AGENTS.md §1 负面断言覆盖律（凡称「无 / 没有 / 0 / 不存在」，先声明工具与覆盖范围）：

| 否定断言 | 取证工具 | 覆盖范围 | 未覆盖 |
|---|---|---|---|
| 212 条自动提案 0 条自动采纳 | `jsonl` 全量扫描 `evolution_proposals.jsonl`（212 行） | `source_kind=knowledge_base` 全部提案 | 人工临时提案、PR |
| 本轮 3 个真实缺陷 0 条 shift-left 落账 | `jsonl` 全量扫描 `shift_left_log.jsonl`（8 行，末条 2026-12-30T02:12:05Z） | 已显式落账的左移记录 | 未落账的人工返工（本工具不能看见） |
| 冻结五件套零漂移 / 判定三值不动 | `tools/status.py --quick` 五项字节对拍 + 三值抽取 | kernel/宪法/权威态/result/账本前 2400 行 | 仓外平台态 |
| 无自动强制 CI 左移门禁 | 检索 `.github/workflows/ci.yml` + `svagent/shift_left_gate.py` | 仓内 5 个 workflow 与 gate 模块 | 平台面板隐藏配置 |

自动采集脚本：`tools/monthly_mechanism_review.py`（只读、0.7s、advisor-only），当月输出 `audit_constraint_weekly_20261228/monthly/2026-12.json` 与 `.md`（含完整指标与否定断言覆盖声明）。**本节所有计数均现场抽取，不采信 `SESSION_HANDOFF.md` 散文权威行。**

---

## 1. 机制全景执行盘点

### 1.1 自学习（知识获取、蒸馏、经验回流）

| 机制 | 一手证据 | 执行实况 | 诚实判定 |
|---|---|---|---|
| KB 主库 | `knowledge_base_store.json` | **525 条**，sha16 `402014a6346aa74c`，schema 525/525 clean | 内容增长真实；但外源洞察全部 `addressable=false / WEAK_SIGNAL_GRADED`，**不进判定链** |
| 蒸馏写回 | `distillation_log.jsonl`（7 行） | 6 次成功写回共 +24 条（KB-DIST 6 / EVAL 4 / BBM 1 / DAR 4 / BWS 3）+ **1 次 `WRITEBACK_RETRACTED`** | 每次均需用户 R2 终裁 + 信任根确认串；护栏有效、吞吐低（2 天 6 批） |
| Safari 取料 | `safari_log.jsonl`（145 轮） | 145 轮，135 条 `verdict_unchanged=True`，10 条带 `REFINE,LEFT_OPEN_FOR_USER` | 取料真实、可溯源；与能力增益之间无因果证据 |
| 夜间巩固 | `consolidation_log.jsonl`（14 行）、`circadian_log.jsonl`（23 行） | 近 3 日每日补跑 cover_date 2026-12-28/29/30 | 有幂等落账；属机制自证，非能力增长 |
| 经验回流 | `experience_use.jsonl`（9）、`gain_attribution_samples.jsonl`（3） | 全部停在 **2026-11-24 ~ 11-27**，近一个月零新增 | **反馈稀疏是真实瓶颈**：增益归因样本 3 条且全为 11-27，无法驱动跨代对照 |
| 外部审计/精研 | 185 个 `audit_*` 目录、`audit_external/` 220 文件 | 2026-12-30 新增 4 个审计目录（darwin / pcc / safari×2） | 一手取证纪律扎实；但审计产物→可执行改进的转化率低，多数止于 KB 洞见 |

### 1.2 自进化（提案、采纳、夜间改进、左移）

| 机制 | 一手证据 | 执行实况 | 诚实判定 |
|---|---|---|---|
| 提案→消费→采纳漏斗 | `evolution_proposals.jsonl` 212、`evolution_consumption.jsonl` 212、`proposal_decisions.jsonl` 23、`improvement_adoptions.jsonl` 7 | **212 提案全部 `status=proposed`、0 自动采纳**；212 消费记录被治理日志归档为 `ARCHIVED_FACT`；23 次裁定中 18 拒 / 3 纳；6 采纳 + 1 撤销 | **这是最大的机制空转面**：消费 ≠ 采纳，回放 ≠ 进化；真正落地的采纳需逐次用户裁定 |
| 夜间自进化 | `heartbeat_evolution_log.jsonl`（31 行，12-26~12-30） | 30 SUCCESS / 1 FAILED；SAFARI 18 / CRITERION_IMPROVE 13；`evo_status=JUDGED` 仅 6 例（均在 12-26~27） | 调度真跑，但近 3 日无新 JUDGED 判定；verdict 31/31 恒 `GAP_INCONCLUSIVE` |
| 统一调度 | `unified_scheduler_log.jsonl`（16 行） | 12 OK / **4 FAILED**（3 次 `push_watch` 连续告警 + 1 次 watchdog QUICK RED）；`self_heal` 5 条含 1 次 `SELF_HEALED`（stall 705.89h） | 4/6 角色真实工作；`push_watch` 只告警不执行，欠账 23 批后才由主会话人工推送（B62） |
| 内核守护 | `daemon_cycle_log.jsonl`（106 ticks：SEEK 40 / REORIENT 66） | 内核不联网、不 spawn、不自摄食 | 红线护栏正确（防自封/失控），且**不是**低效根因 |
| Shift-Left 左移 | `shift_left_log.jsonl`（8 条，全 `ACCEPTED`、`WITNESS_PROVEN`） | 8 条红→绿见证覆盖 12-28~12-30 02:12；CI 仅跑 pytest，无强制左移门禁 | 方法论有效，但**仅覆盖被主动记录的部分缺陷**（见 §2.3 复发证据） |
| 流程型 Skill | `svagent/skill_workflows.py` + `tools/skill_workflow.py` | 7 项 Δ>0 流程技能机制化，全部 advisor-only | 有路由/假设/检查表达；无强制阻断，靠操作者自觉 |

### 1.3 自组织（治理、交接、推送、看板）

| 机制 | 一手证据 | 执行实况 | 诚实判定 |
|---|---|---|---|
| 治理闭环 | `evolution_governance_log.jsonl`（341 行） | 212 条 `HISTORICAL_REPLAY` 集中在 11-30；12-24~29 共 129 条真实事件；340/341 `verdict_unchanged=True` | 审计与去重严谨；事件密度低且 12-30 当日尚无新事件 |
| 交接看板 | `tools/status.py --handover-board` | 12 行：11 PASS / 0 GAP / 1 NO_LIVE_INPUT，sha `be856e48` | 只读看板有效；但 1 项长期无真实输入 |
| 攒批推送 | `PUSH_POLICY.md`（B1–B62，表内 40 行 + 补记） | B62 单次 245 文件 / 116.8s / 推后回源 7453/7453 blob 全等；此前累积 23 批欠账 | 双闸门与回源验证是真本事；**推送频率与账期管理被动** |
| 发布清单 | `RELEASE_MANIFEST.json`（7493 文件） | digest `756882dc`；每次改动需重建，否则 QUICK RED | 一致性守卫强；但重建频率高（本轮 5 次） |
| 账本 | `SESSION_HANDOFF.md` | **4705 行 / 2.89 MB / 235 超长行 / 232 节标记 / 11 条「权威现状」行**；§4S855 补记 15 次 | append-only 纪律守住；但已膨胀为「路标不再是路标」，每次任务仍需多命令现场核验 |

---

## 2. 自揭己短：效率损耗与反复的量化尸检

### 2.1 典型样本：本轮 3 条 KB 写回的真实成本

以 2026-12-30 12:22:42 用户指令「把 KB 候选写回 KB」为样本（3 条候选、KB 522→525）：

| 维度 | 现场实测 | 应有的量级 |
|---|---|---|
| 端到端耗时 | **约 40 分钟**（12:22 → 13:02 终验） | ≤ 4 分钟（10x） |
| 直接改动文件 | **约 95 个**（mtime 统计 99 个，含 ~4 个整点调度器写入） | 3–6 个（KB + 派生钉 + 账本 + manifest） |
| 改写轮次 | **6 轮同步**（含四模块互钉不动点 5 轮收敛） | 1 轮原子重排 |
| 假红次数 | **4 类**（见下表） | 0 |
| 全量 pytest | **2 次完整跑**（9m21s + 9m35s）+ 1 次 -x（38s）+ 多轮子集 ≈ **22 分钟纯测试** | 定向 ≤ 2 分钟；全量仅推送前 1 次 |
| manifest 重建 | **5 次** | 1 次 |
| 历史行误改 | **1 次**（批量替换误伤 §4S855 补记十一的四模块值，后逐字恢复） | 0 |

### 2.2 四类假红的根因（都不是判据问题，是工程结构问题）

1. **`baselines.json` 双处镜像漏改**：顶层有 `"knowledge_base_store.json"`，`seven_piece` 嵌套内还有一份；loader 与测试实际读后者。只改顶层 → loader 读旧值 → `test_baseline_single_source` 假红。旧账本（§4S855 补记十一）已写明「顶层 + seven_piece 双处更新」，本轮仍靠人记，没机制化。
2. **四模块互钉自引用链**：48 文件钉 baselines sha8；4 个 `svagent` 模块内嵌 baselines 钉 + 彼此互钉，改 baselines → 模块字节变 → 32/10/17/8 文件里的模块 sha8 钉全过期 → 必须不动点迭代 5 轮收敛。
3. **正则漏匹配 dict 形态钉**：`foundation_anchor_consistency.py` 的钉在部分测试中以 `"path": "sha8"` 字典形态出现，收敛循环只匹配 `sha8("path") == "sha8"` 形态，漏掉 8 文件 → FAC `current_consistent=False` 假红。
4. **测试运行中改账本 + manifest 过期**：中途修正 handoff 表述后未立即重建 manifest，一次全量 pytest 尾部 8 个用例同时假红；并非逻辑回归，重建后同子集 71 全绿。

**结构根因量化**：1096 个 `.py` 文件中 **395 个含 SHA 检查、1257 处调用点**；单次 KB 写回牵动 baselines 钉 48 文件、KB 钉 36 文件、四模块钉 67 文件次（重叠后 ~78 唯一文件）。`WORK_ITEMS.md` 第 105 行早在 2026-12-29 就把此列为「遗留结构债①：地基互钉网络每次再基线需全仓扫钉」，**登记了却没根治，今天原样复付一次**。

### 2.3 同类缺陷复发：左移纪律没有覆盖日常写回

`shift_left_log.jsonl` 中 2026-12-28T23:13:19Z 已有一条红→绿记录：「**批量注入 prereg 冻结 SHA 覆盖块时用文本替换误删了 6 个测试文件 test_03 循环体内的 assertEqual**」（fingerprint `2ddc342e`）。

本轮（2026-12-30）**重复了完全同一类缺陷**：批量文本替换误改历史行 §4S855 补记十一的四模块 sha8。并且本轮发现的 3 个真实缺陷（baselines 双处漏改、历史行误改、候选旁车漏刷）**全部 0 条 shift-left 落账**（末条记录停在 12-30T02:12:05Z，早于本轮）。这说明 §8「缺陷修复必须左移并红→绿见证」目前仍是**主动回忆型纪律**，不是**不可绕过的检查**。

### 2.4 其它反复与空转

- **推送欠账反复**：`unified_scheduler_log` 中 `push_watch` 在 01:38:45 / 01:38:55 / 01:39:02 连续 3 次 FAILED 告警而不执行，直到 01:43:45 人工推送后才转 `PUSH_NOT_DUE`；B61→B62 间累积 23 批才清账。
- **写回撤回**：`distillation_log` 有 1 次 `WRITEBACK_RETRACTED`（12-29 04:10），写后回退也是返工。
- **反馈稀疏**：`gain_attribution_samples` 3 条、`experience_use` 9 条均停在 11 月底；212 条提案全部 `proposed`，无真实 held-out 能力曲线（`R3-2` 立项未实施，`E1` 阈值 X/Y 为 `null`）。
- **全量测试成本**：13416 收集用例约 9.5 分钟/次；`status.py --deep` 保守标 18 分钟。每轮交付反复触发，占真实耗时的大头。
- **真实并发竞态（L0 验收时现场捕获）**：整点统一调度在全量 pytest 运行期间重写 `README.md`/`REPOSITORY_MAP.md`/`MECHANISM_MAP.md`/`START_HERE.md`/`LIVE_STATE_SNAPSHOT.json` 五个派生文档，使 `RELEASE_MANIFEST.json` 中途失配，尾部 4 个用例假红；重建 manifest 后同子集全绿。建议 L3 给统一调度加「全量 pytest 期间不重建派生文档」租约，或把派生文档纳入写事务。

---

## 3. 不能全盘否定：已验证有效的机制

诚实评估同样要承认做对的部分，否则改进会失焦：

1. **推送路径效率根治有 10x+ 先例**：B60 实测 `plan_sync` 349.03s→1.71s（**204.38x**）、完整推送 290.8s→43.8s（6.64x）；B61 `--all` >900s→168.8s。能力具备，只是**从未把同一工程方法用在写回级联与测试分层上**。
2. **两类快照硬编码已根治**：§4S855 补记十三/十四把 `proof_claim_comparator` 漂移集与 `push_due` 欠账改为动态口径，附 `tools/shift_left.py witness` 红→绿见证，后续增长零手工同步。
3. **护栏真实有效**：冻结五件套零漂移（b030e858 / fe56291b / 5f7a2584 / 0f3ccb13 / b7a34ffd）、判定三值 `GAP_INCONCLUSIVE / false / false` 不动、`QUICK GREEN`、`evolution_cycle accept all_ok=True`、`FAC CONSISTENT`；R2 信任根确认串确实挡住了无裁定写回。
4. **判据自咬有实例**：B59 曾为提速裁剪 `remote_ledgers` → 守卫以 `SYNC_PLAN_INCOMPLETE` 拒绝 → 回退裁剪改用并发；本轮 darwin/Safari 锚点 MISS 时改锚点不改判据。

---

## 4. ≥10 倍效率改进路线（按杠杆排序）

目标：把「3 条 KB 写回」从 ~40 分钟 / ~95 文件 / 4 类假红，压到 **≤4 分钟 / ≤6 文件 / 0 假红**；把「日常改动验证」从 ~10 分钟全量 pytest 压到 **≤60 秒定向**。

| 优先级 | 改进 | 机制形态 | 预期杠杆 | 是否需用户裁定 |
|---|---|---|---|---|
| **L0（核心）** | **消灭手工级联钉网络**：`baselines.json` 顶层镜像改为由 `seven_piece` 单向派生（或删镜像）；所有测试/模块的 SHA 钉改为从单一 `PIN_MANIFEST` 读取，提供 `tools/rebase.py` 原子重排（KB→baselines→四模块→manifest 一次事务算完不动点） | 单点事实源 + 原子重排器 | 95 文件→≤6 文件，5 轮→1 轮，**≥15x** | 是（动测试钉结构；红线面不动） |
| **L1** | **一键写回事务 `tools/kb_writeback.py`**：授权引用→dry-run→ingest→双处再基线→原子重排→旁车→manifest→quick→定向测试；内置「历史行只读白名单」校验（禁止跨 append 边界替换） | 脚本化 SOP + 历史行守卫 | 消除 4 类假红与历史行误改，**≥5x** | 否（能力层） |
| **L2** | **Shift-Left 强制门禁**：CI 接入 `shift_left.py validate` + 缺陷修复 manifest 校验；无红→绿见证的修复类提交在 CI 真红（先 advisor 观察 1 个月再 enforce） | CI gate（最高阶梯） | 阻断同类缺陷复发 | 建议先观察，enforce 需裁定 |
| **L3** | **分层测试档位**：`quick`（核心钉/判定/守卫 ≤60s）、`pin`（写回/再基线 ≤3min）、`full`（~10min，仅发版/推送前）；禁止日常写回跑 2 次全量 | pytest marker + 脚本 | 22 分钟→≤2 分钟，**≥10x** | 否（不减用例，只分层） |
| **L4** | **真实反馈闭环**：把 `proposal_decisions` / `gain_attribution_samples` 接到真实 held-out 差分（R3-2 阶段 A/B），让「采纳」有可证伪增益，否则 212 提案回放永远只是治理记账 | 真实基准 + 自改对照 | 从「机制自证」跃迁到「能力可证」 | 是（R3-2 阶段授权） |
| **L5** | **月度评估自动化**：每月 1 日 09:00 只读跑 `tools/monthly_mechanism_review.py`，产出当月指标/反复/耗时/漏斗对比与改进建议，自动重建 manifest + QUICK 复核 | 定时任务 + 固定受管目录 | 评估从手工数小时→秒级 | 需确认排期 |

> **注**：L0 直接对应 `WORK_ITEMS.md` 遗留结构债①，是唯一能一次给出 ≥10x 的杠杆；L1/L3 是使其稳定兑现的工程护栏。L0 之下任何「更小心地手工同步」都只能省几分钟，不能改变数量级。

### 4.1 L0 已落地实证（用户 2026-12-30 授权立项后同日完成）

- **分析前锁**：`audit_constraint_weekly_20261228/l0_pin_single_source/prereg.json`（sha8 `0c3fa52b`）
- **红→绿见证**：`witness_spec.json`（sha8 `84a8068c`）实跑 `WITNESS_PROVEN`（legacy 散点替换断言失败 exit 1 / 原子单遍不动点 exit 0）；shift-left 第 9 条落账 fingerprint `893212bf`
- **原子重排**：`tools/rebase.py --apply` **0.9s / 4 轮不动点 / 50 文件一次写齐 / 0 假红**，对比同一性质手工重排 ~40 分钟、6 轮、4 类假红 → 重排环节 **>2000x**；端到端写回（含 ingest、测试、manifest）降至定向验证量级
- **单一事实源**：消除 `baselines.json` 顶层 KB 镜像，`seven_piece` 唯一源；派生 `PIN_MANIFEST.json` 作 O(1) 漂移快照，**测试仍独立硬编码交叉验证，不放宽任何精确 SHA 断言**；守卫 `tests/test_rebase_atomicity_20261230.py`（5 例）
- **实测钉终值**：baselines `8f24873e`；四模块 `5a0fe45e / 0ef76a08 / 23d0109a / 2980e7b7`
- **边界**：冻结五件套、判定三值、audit_all `[185,34,31,30]`、sidecar tier2 164 均不变

---

## 5. 月度评估机制（本次落地）

- **脚本**：`tools/monthly_mechanism_review.py`（只读、0.7s、六字段恒定、advisor-only）
- **输出目录**：复用既有受管目录 `audit_constraint_weekly_20261228/monthly/`，只追加 `YYYY-MM.json` / `YYYY-MM.md` + `.sha256` 旁车；**不新增顶层 `audit_*` 目录**，因此不触动 `audit_all_exact=[185,34,31,30]` 与 `sidecar tier2=164` 精确计数
- **固定指标**：KB 条目/写回/撤回、提案→裁定→采纳漏斗、夜间自进化/Safari/统一调度失败率、shift-left 落账、增益归因与经验使用新鲜度、SHA 钉暴露面、测试与 manifest 规模、账本膨胀、否定断言覆盖声明
- **已创建定时任务**：ID `22187235`，每月 1 日 09:00（Asia/Shanghai，首次 2027-01-01）执行脚本 → 重建 manifest → `status.py --quick` → 输出 ≤20 行中文月度摘要（含本月与上月的指标差分），QUICK RED 如实报告不放宽判据
- **边界**：只读、不进判定链、不自动采纳、不碰冻结面、不翻 verdict；终局裁定权归用户

---

## 6. 一句话自评

**这个 Agent 的「刹车系统」（红线、双闸门、证据链、判据自咬）做得比「发动机」（提案落地率、一次做对率、级联效率）好得多；下一步应把 B60 已证明有效的根因工程方法，从推送路径复制到写回与验证路径，先根治 L0 单点钉网络，再谈 10 倍。**

*本报告由 `tools/monthly_mechanism_review.py` 现场指标 + append-only 台账一手计数生成，不进判定链；终局裁定权归用户。*
