# LoopForge 深挖第二层：机制、方法与"好想法"清单（§4S831，2026-12-27）

> 用户指令：「请再深度挖挖，不能仅看标签，里面有许多好想法、机制和方法。」（2026-12-27 23:35 GMT+8）
> 上一轮（§4S830）只精研了 RSI 工作台与 `internal/evolution`。本轮把整仓挖开：**4,331 个文件 / 125 MB**（含前端 vendor），按体量与机制密度重新选取了 29 份一手源文件，覆盖 **条件路由、结果断言、分诊与样本量、凭据与知识证据、只读代理、轨迹折叠、运行前检查、本地运行时 skills、验收记录范式、CLI 鉴权隔离实验**。
> 一手字节落盘 `audit_loopforge_deep_20261227/sources/`（29 文件 + 旁车），**46 条逐字锚点 46/46 唯一命中**（SHA8 `4c1c72cc`），分析前锁 `prereg.json`（SHA8 `96f781e4`，`probe_file_exists_at_lock=false`）。

## 1. 挖出来的高价值机制（源码为准，文档为辅）

| # | 机制 | 源码依据 | 为什么值得借 |
|---|---|---|---|
| M-A | **可执行内容指纹**：指纹覆盖"真正会被执行"的定义（提示词 + 验证命令），**剔除展示字段、版本号与更新时间**；"版本号变了不等于内容变了" | `workflow_routing.go: routingRoleFingerprint / legacyRoutingRoleFingerprint` | 本仓大量 sha256 只做"内容寻址"，没有"配置漂移 ⇒ 拒绝复用"的判定面 |
| M-B | **漂移守卫 fail-closed**：指纹不符 ⇒ 拒绝复用/重跑并要求新建运行；无指纹 ⇒ 同样拒绝（不是放行） | `missingRoutingRoleFingerprint` / `guardRoutingRoleDrift` | "缺证据"与"证据为负"同等处理，正是本仓红线要求的 fail-closed 语义 |
| M-C | **声明—引用一致性静态校验（保存期）**：被条件引用的产物必须先在来源节点声明；默认边必须无条件；路由边 ID 唯一；标签非空不重复；比较值必须 JSON 标量；JSON Pointer 合法；仓库级作用域下的条件判为歧义 → 拒绝 | `validateRoutingWithArtifacts`（9 类拒绝） | 本仓的"引用"（判据 ↔ 样本、资产 ↔ 台账）从未被机器校验过"先声明后引用" |
| M-D | **无匹配且无默认分支 ⇒ 节点失败**（不静默继续）；未选中的分支标记 skipped 且产物不进入下游 | `decideRoute` / `nodeReadiness`（join: `all_success` / `none_failed_min_one_success`） | 与本仓"负面断言覆盖律"同源：不许把"没查到"说成"没有" |
| M-E | **Layer 2 结果断言**：6 类（产物存在 / JSON 合法 / JSON 字段 / 输出正则 / 门禁裁定 / 命令退出码）+ golden 样本作用域（断言只对被钉住的样本及其回放生效） | `assertions.go: ValidateSOPAssertion / EvaluateRunAssertionsForSource` | 本仓判据没有"可配置断言 + 报告"这一层 |
| M-F | **断言回测 + 不可满足诊断**：在最近 ≤5 次**干净成功**运行上回测断言；若 **0/N 通过 ⇒ 判据不可满足 ⇒ 暂停后台自动优化**，先修判据再烧 token | `BacktestAssertion` / `DiagnoseUnsatisfiableAssertions` | 本仓反复出现"守卫期望数写成 31、实跑 30"这类漂移，正是"判据应先回测"的缺失 |
| M-G | **保守建议**：只从**所有采样干净运行的交集**（产物与 JSON 键都在每一次出现）反推断言 | `SuggestAssertionsFromRuns` | 避免"凭感觉写判据" |
| M-H | **分诊与判定所需样本量**：经验贝叶斯（先验强度 10 倍基线）+ 5%/95% 区间 + "比基线更差的概率" + **"按当前速率再跑约 N 次可判定"**（二分搜索，上限 300）+ 影响面（每周超额问题数）+ 分诊分 = 概率 × 影响面 | `triage.go: TriageBaseline / posterior / runsToDecide / buildTrend` | 本仓只有"样本不足 ⇒ 不判定"的固定门槛，无法回答"还差几次" |
| M-I | **二元清单 + 换序双评**：不打分，只逐条是/否；第二轮交换 A/B 消除位置偏置；**不一致即丢弃该结论**；结果"仅供参考、不计入主分" | `semantic_judge.go: BuildSemanticJudgePrompt / CombineSemanticJudgeRounds` | 本仓外部模型只做建议，但没有"评审结论何时可采信"的规则 |
| M-J | **工具轨迹折叠**：调用签名 = `lower(tool) + "|" + 折叠空白的 target`；无目标参数时签名置空（不把通用无参工具当重复）；折叠出重复调用、失败聚合、重调用（≥8000B 或 ≥3000ms） | `trace_evidence.go: normalizeToolSignature / BuildToolTraceSummary` | 本仓 §4S827 折叠的是异常节点，缺"同签名重复调用次数"这一层 |
| M-K | **凭据 AAD 绑定归属**：AES-GCM 的附加认证数据绑定 `owner_user_id + connector_id`，密文跨用户/跨连接器不可互换；输出侧 `RedactSecrets` 脱敏；接口只回布尔标记 | `knowledge/crypto.go` | 与本仓"token 仅内存、不打印、不入仓"同向，但多了"密文绑定归属"这一层 |
| M-L | **能力缺失必须显式警告**（不静默降级）：角色所需知识库不可用时给显式 warning；只读 MCP 代理对写工具 Fail-Closed | `engine/assets.go: knowledgeSkippedWarning`；`httpapi/knowledge_proxy.go` | 本仓有 `ambient_still_zero` 等，但"能力不可用"没有统一的显式声明面 |
| M-N | **运行前检查（preflight）**：把依赖、凭据、步骤图检查前置成一份可读报告，再决定是否开跑 | `engine/run_preflight.go` | 本仓是"先跑再体检"，缺"开跑前的显式依赖/凭据检查" |
| M-O | **验收记录范式**：逐条写清环境差异、失败复现、修复前后对照（5/10 → 3 次 -race 通过）、**"不要把原始全量跑描述为零失败"**、**"Not fully live-tested:" 清单**、证据留存位置 | `docs/validation.md` | 本仓的"诚实边界"是散落文字，没有可机检的字段 |
| M-P | **假凭据 + 隔离环境的协议级实验**：假 token、私有临时 HOME、本地 TLS 签发器、`sandbox-exec` 拒绝真实凭据与非环回网络 | `scripts/probe-cli-auth-control.py` | 本仓凭证边界靠纪律与静态检查，没有"用假凭据做协议实验"的载体 |

## 2. 本轮落地（`tools/deep_mechanisms.py`，schema `deep-mechanisms/v1`）

纯函数、stdlib-only（`hashlib/json/math/datetime`）、无 IO/网络/spawn、不 import `life_kernel`、不注册 `_LAZY`、无 `live_regression`：

| 机制 | 函数 | 对应上游 |
|---|---|---|
| 判据回测与不可满足诊断 | `criterion_backtest`（USABLE / UNSATISFIABLE / TAUTOLOGY / UNTESTED）、`diagnose_unsatisfiable`（0/N ⇒ `PAUSE_AUTOMATION_UNTIL_FIXED`；恒真 ⇒ 降级为不变量）、`suggest_conservative_criteria`（交集式建议） | M-F / M-G |
| 内容指纹与漂移守卫 | `content_fingerprint`（剔除展示字段与时间戳）、`replay_drift_guard`（MATCH / DRIFT / MISSING 三态，缺指纹亦拒） | M-A / M-B |
| 声明—引用一致性 | `validate_references`（11 类违规码，含已解释别名机制）、`extract_reference_paths` / `looks_like_path`（只认路径样式 token，散文不误判） | M-C |
| Beta 后验与样本量 | `triage_baseline`、`beta_cdf`（连分式）、`beta_quantile`（二分）、`posterior_summary`、`runs_to_decide`、`triage_verdict` | M-H |
| 轨迹折叠 | `normalize_tool_signature`、`collapse_tool_calls`（重复次数 / 失败聚合 / 重调用 / 无参工具不计入） | M-J |
| 显式降级 | `capability_degradation_notice`（缺失能力必须显式声明，`silently_downgraded=False`） | M-L |

**真实接线**：`heartbeat_evolution.criterion_improve_once` 追加只读治理事件 `DEEP_MECHANISM_POSTURE`（六字段守恒、`auto_accepted=false`、`auto_adopt_allowed=false`、不耗配额）；`evolution_cycle.heuristic_infra_posture` 增加 `deep_mechanism_events` / `deep_mechanism_six_field_violations` / `deep_mechanism_reference_violations` 并纳入 `all_ok`。

**真实台账上的实际读数（MANUAL 实跑，治理台账 299→308 行）**
- 判据回测：8 条历史 `SYNC_CLOSEOUT` 样本上回测本仓同步判据 → 两条均判 `TAUTOLOGY`（"每轮恰好 +1"与"计数单调"在历史样本上恒成立）⇒ 诊断建议"作不变量，不作判据"。这是机制的真实产出：**它们不能承担判据职责，只能当不变量**。
- 分诊与样本量：真实 EVO 结局序列 n=5 / 问题样本 4 → 基线 p0=0.8、后验 rate=0.8、prob_worse=0.55 ⇒ `runs_to_decide=0`、判定 `NOISE`。如实原因：**样本太少且基线与观测同源**，此时"再跑 N 次"无意义（机制不硬凑数字）。
- 声明—引用一致性：全仓 143 个受管审计目录、40 条引用边 → 命中 **1 条真实历史悬空引用**：`audit_meta_level_gain_ablation_20261226/prereg.json` 引用 `result.json`，而该目录实际产物是 `ablation_result.json`（该目录 `artifact_naming_note` 已记录此事）。按"有据可查的命名差异"登记为**已解释别名**（不是缺陷，但此前无机器检查能发现它）。
- 工具轨迹折叠：`NOT_OBSERVED`——本仓台账不含工具级遥测，如实标注，不假装有。

**守卫与消融**：`tests/test_deep_mechanisms_20261227.py` **25 例全绿**；消融 **5/5 退化**（E1 不可满足判据被当作有效判据 / E2 配置已变更仍被复用 / E3 未声明引用运行期才暴露 / E4 给不出"还差多少次" / E5 同签名重复调用被稀释）。

## 3. 诚实边界与"不落地"记录

1. **因去重而放弃落地**：「换序双评一致性门禁」（上游 M-I）**未落地**——本仓 `svagent/judge_invariance_probe.py` 已有换序不变性诊断，再造会构成同构轮子（prereg `dedup.not_landed_because_duplicate` 留痕）。方法论只写进报告。
2. **与既有探针的关系**：`svagent/backtest_integrity.py` 管的是回测样本是否被答案污染，本轮 M-F 管的是**判据本身可满足性**，两者互补不重叠；`svagent/evaluation_rigor_probe.py` 与 M-H 在"证据不足"上部分重叠，M-H 提供的是**按基线推算样本量**这一量化。
3. **上游数字不背书**：Beta 先验强度 10、修复阈值 0.9、噪声阈值 0.6、重调用阈值 8000B/3000ms 等均为上游取值，本仓按"机制可解释 + 可复现"选用并在代码中标注，未声称其在本仓成立。
4. **不接自动采纳链**：本模块全部输出 `auto_adopt_allowed=False`；判据不可满足时只**建议**暂停后台自动化，不自动改判据、不自动停任务。
5. **未落地**：M-E 断言 DSL 的完整六类实现（只落地"回测/诊断/建议"元机制）、M-K 密文绑定（M-D 之外的安全机制）、M-N preflight 报告、M-O 验收记录结构化检查、M-P 假凭据实验载体（均登记为后续候选）。
6. **本轮新增审计目录**（`audit_loopforge_deep_20261227/`）使 audit 计数 165→166、Tier-1 19→20，按既有先例**精确同步**计数断言（不放宽），并轮换续跑复核指针。
