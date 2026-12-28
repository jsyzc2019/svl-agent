# §4S836 · 云端 dispatch 授权实测 + RSI Roadmap 机制化

> 用户裁定（2026-12-28 18:56）：「授权小权限 PAT 用于云端 workflow dispatch（且其 scope `repo, write:packages` 缺 `workflow`，实际大概率 403）。此后，请精研并借鉴机制化：What Improves, Who Drives It: A Roadmap Towards Reliable Recursive Self-Improvement（arXiv 2611.37168）at DEEP-JLU/Awesome-RSI。」
> 一手源与分析前锁：`audit_rsi_roadmap_20261228/prereg.json`（SHA256 `031126155bb4…`，旁车同目录）。

## 一、云端 workflow dispatch 授权实测（预判 403，实测 204）

按指纹白名单（SHA12 `b37508a257f5`，40B，mode 600）在内存中读取已登记小权限 PAT，仅作为 Authorization header 发往 `POST /repos/jsyzc2019/svl-agent/actions/workflows/429714564/dispatches`，未打印、未入仓、未入日志；全权限 PAT 与未登记第三份未触碰。

| 项 | 一手回执 |
|---|---|
| HTTP | **204**（非预判的 403；`X-OAuth-Scopes: repo, write:packages` 实际已允许该 workflow dispatch） |
| nonce | `RSI_AUTH_TEST_20261228T105904Z` |
| workflow run | `52280726103`，`status=completed`，`conclusion=success` |
| 远端心跳链 | `life_kernel/data/base_beat_log.jsonl` 末条推进至 `2026-12-28T10:59:37Z`，`woken_by=github_actions:run=52280726103`，nonce 完全匹配 |
| 远端停滞真相 | `resolve_stall(tok)` → `authoritative_source=remote_main`，`stall_hours=0.02`，`over_threshold=false` |
| 本地读数 | `read_stall()` 仍为 `2026-11-30T16:08:58Z`（666.86h），因本沙箱未 pull 远端文件；自愈判据本就以远端真相为准，未改判据 |
| 远端七件套 | 基线逐项匹配（大文件 `heartbeat_log.jsonl` 因体积超限按既有降级规则跳过） |

回执落盘：`audit_self_evolution_rootfix_20261228/dispatch_auth_receipt.json`（含 `closure_verification`）。

### 授权落地（不破默认拒绝护栏）

- `tools/heartbeat_self_heal.py`：新增 `USER_AUTHORIZED_DISPATCH = True` 与 `AUTHORIZATION_RECEIPT`，CLI 新增 `--authorized-dispatch` 显式开关；**直接调用 `self_heal_once()` 或不带开关的 CLI 仍默认 `ALERT_ONLY / dispatch_not_authorized`**，授权模式亦仅经指纹白名单读取小权限 PAT。
- `tools/unified_scheduler.py`：`self_heal` 角色命令带 `--authorized-dispatch`，purpose 同步授权来源。
- 授权模式下当前远端心跳已恢复，真实运行 `NOOP_STALL_WITHIN_THRESHOLD`（`remote_main` 0.06h），未产生多余 dispatch。
- 守卫：`tests/test_heartbeat_self_heal_boundary_20261228.py::test_07`、`tests/test_heartbeat_self_heal_20261227.py::test_08` 精确锁定授权链与默认拒绝不变。

## 二、论文与 Awesome-RSI 一手取证

| 源 | 字节 / SHA256 |
|---|---|
| arXiv PDF（完整 10945115 B） | `5f33d76a442e3062b04a968858a1724191c29eb0d2339a9a124cbcfce5f17645` |
| arXiv HTML 全文（1244032 B） | `ab916f7ea523e7844866fd58f56639e9eabccff75fa4a92f871c969324d1af05` |
| Awesome-RSI README（91627 B，936 行） | `6c2124e15fc6636b20517a4498d5d1b57d3daec238c8eb0a04f04081eee0db5a` |
| Awesome-RSI tree | 11 blob（README + LICENSE + 9 图） |

12 条逐字唯一锚点（P1–P10 论文，R1–R2 README）在分析前锁中固定，HTML 全文逐字 `count=1`，PDF 全文交叉核验 7/10 逐字一致，3 处因 PDF 分页脚注插入与连字符断词（`bene- fits` / `capabili- ties`）不连续，**不因此放宽逐字判据**。

核心判断（对齐本仓「不能仅看标签」的一贯纪律）：
- **P2**：`Generating stronger successors does not establish that the revised improver is better at producing future gains.` —— 任务表现提升 ≠ 改进者变强，也 ≠ 递归自改进成立。
- **P5/P6**：`Its anchor-removal results further show that downstream skill gains do not necessarily establish the validity of an evolved evaluation metric.` —— 下游增益不能证明评估指标有效，评估器替换必须独立锚定。
- **P7**：经验转为持久记忆/技能/工具之前须经安全约束与权限要求筛查。
- **P9/P10**：What Improves × Who Drives Improve 是正交双轴；只改 task artifact 即便保留，也不构成持久化 agent 改进。

## 三、四机制代码化与严格去重

新模块 `svagent/rsi_roadmap_gates.py`（stdlib-only、确定性纯函数、AST 守卫无网络/写盘/spawn、六字段守恒、`auto_adopt_allowed=False`、不进判定链）：

| 机制 | 论文锚点 | 与既有机制的非同构边界 |
|---|---|---|
| `two_axis_change_classifier` | P1/P2/P9/P10 | 现有 `determine_stage` 按提案数判阶段；本门按 What×Who 双轴分类，并要求 `modifies_improver_procedure / retained / executed_after_revision / followup_gain_measured` 四项结构证据才判 `improver_layer_touched`，否则 `IMPROVER_LABEL_WITHOUT_EVIDENCE` + `false_rsi_risk` |
| `evaluator_anchor_check` | P5/P6 | 现有 `criterion_backtest` 判据-样本拟合、`replay_drift_guard` 规格指纹、`adversarial_verify` 发现-反驳；本门判评估器版本替换在独立锚上的分歧与锚移除翻转，无独立锚时 `NO_INDEPENDENT_ANCHOR` fail-closed，`downstream_gain_not_validity=True` 恒定 |
| `improvement_at_k` / `controlled_continuation_delta` | P2/P3/P4 | 现有 canary/Beta 判单次上线胜率、`meta-improver-pair` 判单轮 heldout 差分；本门显式度量共同起点+固定预算 k+冻结评估器下的 successor 测试增益（区分 selection/test 防子集泄漏），及同起点同预算双臂多代累计/边际增益；缺双臂如实 `INSUFFICIENT_CONTROLLED_DATA` |
| `experience_promotion_gate` | P7 | 现有 `static_check` 查代码改动静态护栏、`policy_hygiene` 查策略卫生、`correction_to_rule` 转规则；本门专管经验/记忆/技能/工具入库前凭据形态字面、污染指令、临时路径与权限 allowlist 的 pre-commit 筛查 |

**明确未造**：不重复实现 canary/Beta/回放/资产版本回滚/12 项交接门；不引入 LLM-as-a-judge；不把论文中的 7.2 vs 4.9、0.780 vs 0.782 当本仓实测；不改冻结五件套、判定三值六字段、推送双闸门与凭据边界。

## 四、真实台账只读盘点与接线

- `tools/heartbeat_evolution.py` 新增 `RSI_ROADMAP_POSTURE` 只读姿态事件（附 `axes_seen / improver_layer_evidenced / independent_anchor_pass / experience_promotions / signal_sha`，`auto_adopt_allowed=False`，六字段守恒）。
- `audit_rsi_roadmap_20261228/posture_receipt.json`：以真实 `evolution_governance_log.jsonl`（311 行）与 `heartbeat_evolution_log.jsonl`（30 行）只读盘点，四门均 `READY_NO_LIVE_INPUT` / `INSUFFICIENT_CONTROLLED_DATA`，**无真实双臂对照、无独立锚评估器替换、无经验入库候选事件，不伪造任何输入或分数**。
- 守卫：`tests/test_rsi_roadmap_gates_20261228.py`（7 例）覆盖 prereg 锚点唯一性、标签冒充 improver、独立锚 fail-closed 与锚移除翻转、预算与泄漏、双臂起点/预算不匹配、污染/权限 pre-commit、AST 纯函数与 posture fail-closed。

## 五、验收

- **最终全量 pytest**：`13322 passed + 2 skipped + 13 subtests passed + 0 failed`（13324 collected，9m56s，回执 `/tmp/rsi_roadmap_final_full_pytest.txt`）。
- 相关守卫：精确计数/旁车/新机制/授权 dispatch 共 91 例全绿；`test_deep_mechanisms_20261227.py` 与 `test_heartbeat_evolution_push_20261226.py` 共 45 例全绿。
- 精确同步：按 `audit_rsi_roadmap_20261228/sync_plan.json` 完成 169→170（RDB-34 / E1-35，E1 验收通过），Tier-1 21 / Tier-2 149；`_attest_scan()` 缺失 0、失配 0（已补齐 3 个一手回执 `.sha256` 旁车）。
- 首轮全量暴露 1 例 `test_20_heartbeat_wiring_isolated_ledger` 失败：根因是 `_deep_reference_graph` 的 `declared` 只扫描 `*.json/*.py`，未覆盖本轮一手 PDF/HTML/MD 源，导致真实存在的一手字节被误判 `UNDECLARED_REFERENCE`。按「锚点 miss 改工具/分级，不放水、不改规则」扩展声明集合至 `.json/.py/.html/.htm/.md/.pdf/.pdftxt/.txt`，`validate_references` 判据未动；修复后 `violations=0`，全量全绿。
- `status --quick` **QUICK GREEN**：冻结五件套 `b030e858 / fe56291b / 5f7a2584 / 0f3ccb13 / b7a34ffd` 逐字节一致，判定三值 `GAP_INCONCLUSIVE / false / false` 与六字段零漂移，看板 `PASS=5 / GAP=0 / NO_LIVE_INPUT=7`；manifest 6748 文件全等（digest 以现场输出为准，避免文档自指漂移）。

## 六、仍需真实输入才能闭环的部分

1. `improvement_at_k` 与 `controlled_continuation_delta` 需要本仓真实记录「共同起点、固定候选预算 k、冻结评估器」及「同起点同预算的有/无 meta-update 双臂」；当前无此台账，按 fail-closed 不编造对照。
2. `evaluator_anchor_check` 需要真实的评估器版本替换与独立锚判定事件；`experience_promotion_gate` 需要真实的经验/技能入库候选流。
3. 平台侧常驻调度与旧定时任务停用仍需平台 API 授权；本仓不自行建 `.git`、不改冻结面、不解除红线。
