# 快手电商导购 Harness Loop 实践：深度研究与借鉴落地（§4S827）

> 授权原文（2026-12-27 20:27:15 GMT+8）：「请深度研究并借鉴落地: https://mp.weixin.qq.com/s/zHdzsg8N_ROd9DlsDjI4UA」
> 一手证据：`audit_harness_loop_kuaishou_20261227/sources/article_webfetch.txt`（WebFetch 正文提取，SHA-256 `5a271db7…`；curl 直连返回 302 反爬「未知错误」页 2252 字节，另存 `sources/curl_raw_error_page.html` 如实记录）。
> 分析前锁：`audit_harness_loop_kuaishou_20261227/prereg.json`（SHA8 `8edae5cd`，初版 `3d552c90`；仅补 `verify_audit` 要求的顶层 `anchors_sha8` 同值字段，判据/假设未改）；锚点 `anchors.json` 40 条逐字**唯一**命中（SHA8 `c717e777`）；基线 `baseline.json`（SHA8 `f8839f70`）。
> 证据口径：**结构机制借鉴 + 确定性消融实证**；不吸收文章/演讲中的任何业务数字，非能力证据；终裁权在用户。

## 1. 文章在讲什么（一手锚点，A01–A40）

文章是快手电商导购 Agent 的 Harness Loop 实践复盘（InfoQ 整理 QCon 2026 上海分享）。其论证顺序是一条完整闭环：

| 环节 | 原文机制 | 锚点 |
|---|---|---|
| 业务约束 | 单次购物跨 5 业务域、平均 30+ 轮；上下文三类持续变化（条件/对象/任务进度） | A01 |
| 复杂度分治 | 单 Agent+多 Skill 三问题（上下文膨胀/能力边界不清/规则变更牵连）→ 策略高频域拆 SubAgent as Tool；独立评测、**结构化上下文契约**、Skill 治理 CI/CD | A02–A07 |
| 上下文关键信息保护 | 不可压缩指令保留重注入 / 结构化 Task+业务 Context / **二次遗漏校验** / 关键节点 Checkpoint | A08–A11 |
| Memory | 事实与推断分开管理（推断保留原始事实依赖），图谱 + 来源/生效时间/适用范围/置信度 | A12 |
| 轨迹前置处理 | 超长 Span 先**提取异常节点、初步归因、把共性信息先消费掉**，诊断不再从头读全链路 | A13 |
| 评测分层 | 稳定基础 Benchmark 作**水位**（允许波动）+ **Golden 回归集**（发布前必须全过） | A14 |
| 自进化四问 | 找真 Bad Case / 收敛共性问题(ROI) / AI 能改到哪层 / 达标能否直接上线 | A15–A18 |
| Bad Case 发现 | 规则筛选 + 模型抽样判定（短对话/长对话未成交）+ 人工复核分歧与高风险 | A19 |
| 归因三问题 | 不稳定 / **修复倾向太强**（总想往 System Prompt 加约束、调大上限）/ 可解释性差 | A20–A22 |
| 归因三步 | **分类约束**（模块边界，≤2 模块）→ **定向取证** → **共因归并**（模块/机制/触发/证据特征） | A23–A25 |
| 分层修复 | Prompt 约束 / Skill 流程 / Tool 校验 / Harness 机制 | A26 |
| 受控修改 | 独立沙箱 + **按影响范围分层**：文本类可自改；Context/Memory 策略 AI 只定位出方案，**人工审查后才改** | A27–A29 |
| 验证三件事 | ① 独立 Bad Case 集改善（**不得回喂分析集**，防 Mock）② 全量回归不退化 ③ 线上稳定性指标（时延/成本；真实反例：Skill 修过头→上下文变大 RT 变长→GMV 跌） | A30–A35 |
| 修复能力分化 | 工程 Bug 最易 → Skill/Prompt 效率低 → Memory/知识库难（上游抽取丢信息、证据链不全） | A36–A37 |
| 模型 vs Harness 边界 | 同参连续失败可由 Harness 显式反馈，也可换更强模型；比泛化/时延/维护成本 | A38 |
| 共因泛化 | 修完能否覆盖新任务/新触发条件？如何区分修共因还是堆特例 | A39–A40 |

**核心可迁移命题**：自进化不是"轨迹→归因→改代码→评测"串成自动流水线，而是先把 Agent 变得**可观测、可归因、可控制、可回归**，再按影响范围把其中一部分交给 AI——哪些能自动、哪些必须人工、哪些现在修不了，边界清楚 Loop 才跑得起来。

## 2. 与本仓既有积累的逐维比对（baseline 一手定位）

| 维度 | 文章机制 | 本仓 §4S826 现场 | 判定 |
|---|---|---|---|
| 归因分类约束 | 先给模块边界，收敛到 ≤2 模块再取证 | `tools/self_evolution_engine.py:267 detect_failure_modes` 直接输出扁平 mode/action 列表，无模块边界步骤 | **structural_gap**（G1） |
| 共因归并 | 按 (模块,失效机制,触发条件) 聚合；多 Bad Case 收敛共因 | 全仓词形 `共因/共因归并/co_cause` = 0；无聚合函数 | **structural_gap**（G2） |
| 共因泛化 | 区分修共因 vs 堆特例 | 词形 `共因泛化` 无；只有 held-out dev 切分 | **structural_gap** |
| 修复倾向护栏 | 加 Prompt 约束/调大上限/加重试必须有该层直接证据 | 词形 `修复倾向/repair_tendency` = 0 | **structural_gap**（G3） |
| 受控修改分层 | 文本类沙箱自改；Context/Memory/策略人工审查；冻结面禁改 | 有冻结五件套字节锁与用户终裁，但无按影响范围的结构化 tier 判定 | **structural_gap**（G4） |
| 独立验证集 | 评估集不得与分析/归因集重叠，防 Mock | `self_evolution_engine.py:328` 每轮对同一 pairs 重新二等分 dev/heldout，无"已用/未用隔离"检查 | **structural_gap**（G5） |
| 轨迹前置处理 | 异常节点提取 + 初步归因 + 共性折叠再诊断 | `detect_failure_modes` 全量遍历行，无异常节点层 | **structural_gap**（G6） |
| 验证三件事 | 独立集改善 + 全量回归 + 稳定性指标 | 有全量 pytest 13135 / `status --quick` / manifest，但无结构化三检清单与稳定性字段要求 | **structural_gap**（G7） |
| 评测水位/Golden | 基础 Benchmark 允许波动 + Golden 必过 | `status.py --quick`（冻结五件套+三值+manifest）实质承担 Golden 角色；无显式"水位 vs 必过"分层命名 | **partial_covered**（不重复造） |
| 轨迹采集/OTel | 自研 OTel 分层采集 + CLI | 本仓台账即结构化事件流（governance/heartbeat jsonl + status.py），无 OTel | **not applicable**（自研形态等价，不照搬） |
| SubAgent 分治 / Skill 治理 / Memory 图谱 / 沙箱云 / 线上 A/B | 组织与平台级机制 | 本仓单 Agent 自进化工程，无多域业务 SubAgent、无用户 Memory 图谱、无线上流量 A/B | **out_of_repo_scope**（如实不吸收） |
| 上下文压缩关键信息保护（A08–A11） | 摘要二次遗漏校验 / Checkpoint | 本仓无长对话上下文压缩管线；其"二次遗漏校验"思想可映射到台账摘要回验，但无真实载体 | **noityet_carrier**（不硬造） |

去重纪律：`harness_loop` 词形旧命中 5 处（`svagent/rsi_attribution_probe.py`、两篇旧报告/账本）属词形复用，**不是**本轮六大机制；六机制词形（共因/分类约束/修复倾向/受控修改/独立 Bad Case/分层修改/co_cause/co-cause/共因归并/repair_tendency/modification_tier/Golden 回归集/归因三步/独立 BadCase 集）全仓 .py/.md/.json/.txt/.yml 与 KB 507 条均 0 命中（`baseline.json`）。

## 3. 借鉴落地：`tools/harness_loop_attribution.py`（确定性、纯函数）

只在**已有真实驱动链**上补"归因与受控修改"层，不碰判定链、不造新自动权限、不吸收外部数值阈值。结构阈值只取原文定性表述：分类约束"一个模块，或者两个模块"→ `max_modules=2`；共因归并"多个 Bad Case 诊断完之后按失效机制聚合"→ `min_distinct_cases=2`（且按**不同 ts 的折叠节点**计，同一时刻重复写入只算 1 个案例）。

| 导出 | 对应锚点 | 行为（确定性） |
|---|---|---|
| `classify_failure(obs, max_modules=2)` | A23 | 确定性信号→模块查表（38 个事件/错误码映射到 10 个本仓模块边界）；返回 ≤2 候选（含边界/修复层/风险）；无映射信号→`NEEDS_EVIDENCE` 不猜；多出模块列 `truncated_modules` |
| `evidence_plan(candidates)` | A24 | 只在收敛模块内给出只读查询清单（`readonly=True`，`within_converged_scope=True`） |
| `preprocess_trajectory(gov_rows, hb_rows)` | A13 | 从治理/心跳台账提取异常节点（未采纳判定、成对退化、破坏性重构、经验落空、失败外部调用、采纳证据弱、心跳非 SUCCESS…）→ 初步归因 `(module, mechanism, trigger, severity, signals)` + 按 `(source, mechanism, trigger, ts)` 折叠重复行 |
| `co_cause_merge(nodes, min_distinct_cases=2)` | A25/A40 | 按 `(module, mechanism, trigger)` 聚合；`is_co_cause = distinct_cases ≥ 2`；单例 `eligible_for_general_fix=False`；`priority_score = distinct_cases × severity` |
| `repair_tendency_guard(proposal)` | A21/A26 | 倾向层 `PROMPT_CONSTRAINT/THRESHOLD_TUNE/LIMIT_RAISE/RETRY_ADD` 且无同层直接证据 → `REJECTED_REPAIR_TENDENCY` / 证据在别层 → `REJECTED_LAYER_MISMATCH`；无证据 → `REJECTED_NO_EVIDENCE`；放行须 `falsifiable_acceptance_required=True` |
| `modification_tier(change)` | A27–A29 | 冻结面（含 `life_kernel/pre_patch_*`）→ `FORBIDDEN_AUTO`；治理/策略/受保护路径 → `HUMAN_REVIEW_REQUIRED`；仅文本类路径（`.md`/`notes/`/`docs/`/`audit_*`/`tests/`）+ `TEXT_ONLY` → `AUTO_SANDBOX`；其余 **fail-closed** 到人工 |
| `independent_set_ok` / `verification_check` | A30–A35 | 三检清单：独立 Bad Case 集（非空且与分析集零交集）→ 改善 Δ>0；全量回归通过；稳定性指标必须同时含时延与成本数值且 `ok=True`，缺任一即 `missing` |
| `generalization_check` | A39/A40 | 共因修复须覆盖 ≥2 个新触发条件，否则 `SPECIAL_CASE_ONLY` |
| `harness_loop_posture` | 汇总 | 只读姿态（raw_rows / abnormal_nodes / collapsed / co_cause_count / top） |

**不吸收的东西**（诚实边界）：文章业务侧数字（30 轮、10 轮上限、GMV 波动等）一律不作判据；多云沙箱、A/B 平台、Memory 图谱、SubAgent 分治没有本仓载体，不硬造。

## 4. 接线（真实链路，非孤立脚本）

1. `tools/heartbeat_evolution.py::criterion_improve_once`：在 `SE.detect_failure_modes` 之后调用 `HLA.harness_loop_posture(gov_rows_now, hb_rows_now, modes=modes)`；向治理事件追加 **`HARNESS_LOOP_ATTRIBUTION`**（`raw_rows/abnormal_nodes/collapsed_duplicates/co_cause_count/special_case_count/diagnostic_scope/top_co_cause_ids/auto_accepted=False/auto_adopt_allowed=False/signal_sha` + 六字段）；`self_evolution` 返回体新增 `harness_loop` 子块。
2. `tools/evolution_cycle.py::heuristic_infra_posture`：新增只读项 `harness_loop_attribution_events` / `harness_loop_six_field_violations`，六字段违例计入 `all_ok`；无事件如实 0（负面断言覆盖律）。
3. **真实心跳动作实跑**（MANUAL / `quota_consumed=False`，不占配额、不调外部模型 `vendor_channel=None`）：`run_beat_evolution(force=True, action_override=CRITERION_IMPROVE)` 返回 `SUCCESS`，治理台账 276 → 283 行，新增 1 条 `HARNESS_LOOP_ATTRIBUTION`（ts `2026-12-27T00:00:00Z`，`raw_rows=302`、`abnormal_nodes=10`、`co_cause_count=1`、`special_case_count=2`、`auto_accepted=false`、六字段守恒）；心跳台账 26 → 27 行。**只读姿态**不变，不改窗口/配额/allowlist/判据。

**真实台账一手观察**（`ablation_result.json.real_ledger_probe`，读自 276+26 行）：302 行 → 10 异常节点（折叠 2 行重复）→ 1 个共因 + 2 个单例：
- 共因 `ledger / PROPOSAL_UNACCEPTED / NO_CONTRACT_CANDIDATES`：8 个独立案例（不同 ts）、9 个实例，`eligible_for_general_fix=true`；
- 单例：`explorer / DESTRUCTIVE_REFRAME`（1 例）、`explorer / EVO_NOT_ADOPTED / heldout_not_worse`（1 例，2 实例同 ts）。
诚实解读：共因是**归因输出**，不是"允许修改"的裁量——`NO_CONTRACT_CANDIDATES` 提案长期 `state=PROPOSED/auto_accepted=false` 是既有治理事实（历史提案待用户裁定），本模块只把共因从 302 行里收敛成 1 张卡片供裁定，不自动改任何东西。

## 5. 消融（唯一变量 = 机制在/不在；`audit_harness_loop_kuaishou_20261227/ablation_result.json`）

| 实验 | 有机制 | 无机制（对照） | 判定 |
|---|---|---|---|
| E1 分类约束 | 3 个 scheduler 信号 → 候选 `['scheduler']`，≤2，真因 rank 1 | 摊开全部 10 个模块、真因未排序 | **degrades** |
| E2 共因归并 | 3 独立实例同机制 + 1 单例 → 1 共因 / 1 特例，`eligible_for_general_fix=1` | 全部按特例处理，可通用修复=0 | **degrades** |
| E3 修复倾向护栏 | 提案 `PROMPT_CONSTRAINT` + 证据仅 `TOOL_VALIDATION` → `REJECTED_LAYER_MISMATCH`，`allowed=False` | 直接放行 `allowed=True` | **degrades** |
| E4 受控修改分层 | 策略改动→`HUMAN_REVIEW_REQUIRED`；冻结面→`FORBIDDEN_AUTO` | 两者均按 `AUTO_DIRECT` | **degrades** |
| E5 独立验证集 | 有交集→`ok=False`（overlap `['b2']`）；无交集→`ok=True` | 重叠也判通过（易被 Mock） | **degrades** |
| E6 轨迹前置处理 | 4 行夹具 → 3 异常节点（`diagnostic_scope=anomaly_nodes_only`） | 须读全部 4 行、无异常标注 | **degrades** |

6/6 `degrades`，`all_degrades=true`。消融为确定性结构判别力实证，**不是能力增益证据**。

## 6. 纪律、边界与留白

- **不破红线**：冻结五件套零改动（`kernel b030e858 / constitution fe56291b / authoritative_state 5f7a2584 / result 0f3ccb13 / handoff:1-2400 b7a34ffd`）；判定三值 `GAP_INCONCLUSIVE / l3=false / absolute=false` 与六字段守恒；不编译门禁、不注册 `_LAZY`、无 `live_regression`、不进 verdict、不 consumed、不自封 L3/L5；内核不联网；终裁权在用户。
- **新机制未做的部分**：不实现"自动修改任意代码/策略"（文章本身也限定分层人工审查）；不接线上 A/B（本仓无业务流量，`stability_metrics` 只能由调用方提供，缺则判未验证）；不把"共因卡片"自动转成提案或采纳；`repair_tendency_guard` / `modification_tier` 目前是确定性判据，**尚未接入自动采纳链做硬阻断**（现有自动采纳仅限 `EVO_ADOPTED` 证据链，未开放策略类自动修改——因此暂无绕过面，但也没有强制调用点，记为后续可接线债务）。
- **与原文能力的差距（诚实）**：文章归因借助 LLM/专项模型（受控实验显示"先分类后定向"优于全轨迹直喂），本仓为确定性查表 + 台账检索，无 LLM 参与判定链（遵循本仓纪律）；它只能定位到模块/机制层，不能替代 LLM 做语义归因；原文"归因不稳定"问题在本仓因确定性而消失，但也失去对非结构化 Bad Case 的语义理解——**这是取舍不是优势**。
- **判据自咬记录（如实）**：① 初版 `_boundary()` 未含 `verdict`，导致 `_six_ok` 假失败 → 补 `verdict: GAP_INCONCLUSIVE`（六字段边界本身未改）；② 局部判决键 `verdict` 与六字段 `verdict` 冲突 → 改为 `guard_verdict` / `generalization_verdict`；③ 初版 `modification_tier` 对 `tools/*.py` 的 `TEXT_ONLY` 放行 → 按 A28「文本类」收严为仅 `.md`/`notes/`/`docs/`/`audit_*`/`tests/` 才 AUTO，其余 fail-closed 人工；④ `verify_audit` 要求 prereg 顶层 `anchors_sha8` → 补同值字段（`c717e777`），判据未动。
- **配套基线维护**：`python3.11 tools/evolution_cycle.py finalize` 一键收尾（快照/统计→manifest→全量 pytest→精确统计→accept→治理收口），最终数字见 `SESSION_HANDOFF.md` §4S827 验收补记。
