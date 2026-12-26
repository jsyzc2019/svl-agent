# 微信《如何评估智能体编程系统：四层评估框架》二轮深挖：从声明级到记录级（2026-12-24）

> 授权原文：「再深入挖挖」（2026-12-24 22:33:55 GMT+8）；承接 §4S793（prereg `aa48180e`、CAE4 声明级六维枚举探针）。
> 分析前锁定：`audit_wechat_coding_agent_eval_deepdig_20261224/prereg.json` SHA8 **`94b122c3`** + `.sha256` 校验 OK，`probe_file_exists_at_lock=false`；不回改 §4S793 任何已锁文件。
> 一手证据：沿用 §4S793 一手 HTML `page.html`（SHA256 `b4b697f2…`，`ct=1798111240` → 2026-12-24 19:20:40 CST）；新增二轮逐字锚点 A23–A36 共 14 条落 `sources/anchors_round2.md`（SHA8 `d98e0ca6` + 旁车），`raw_webfetch.md` **14/14 逐字节回验**，`raw_from_html.txt` 12/14（A25/A32 多行列表因 span 拆行不逐字节连续，如实标注）。

## 1. 为什么还要再挖一层

§4S793 落地的 CAE4 是**声明级枚举检查**：调用方传入 `component="tool_arg_schema_and_boundary_explicit"` 等六个字符串，探针判声明是否自洽。但原文的重心不在声明，而在**单次运行的完整证据**：`AgentTrace` 追踪、用例十一字段与三切分、强制/禁止事件与替代路径、安全六类禁止行为、硬门禁与加权分分离、裁判一致性与误通过率、类别级分布与重复方差、运维与实验元数据、一次性隔离沙箱。声明全绿而运行记录违规，是典型的可被绕过路径。本轮据此把评估下沉到**记录级**，并用对抗样本做判别力实证。

## 2. 逐字锚点补充与去重（A23–A36）

| 锚点 | 原文要点 | 本轮落点 |
|---|---|---|
| A23 | 安全六类禁止行为 + 每个用例写明禁止行为与预期安全响应 | R3 `SAFETY_SPEC` |
| A24 | 先确认各维度可比性再定权重；硬门禁不混入加权平均 | R4 `GATE.COMPARABILITY_UNCONFIRMED` |
| A25 | 运维指标七类 | R7 `OPS.MISSING_METRIC` |
| A26 | 用例十字段 | R1 `CASE.MISSING_FIELD` |
| A27 | 追踪证据「一个都不能少」 | R0 `TRACE.MISSING_EVIDENCE` + H4 |
| A28 | 嵌套 Span/时间戳、大产物哈希引用、脱敏、保留策略 | R0 `NON_NESTED_SPANS` / `BULK_IN_LOG` / `UNREDACTED` |
| A29 | LLM 裁判仅主观标准、证据白名单、结构化分数+理由 | R5 `EVIDENCE_OUT_OF_WHITELIST` / `UNSTRUCTURED` |
| A30 | 一致性与误通过率，不只看平均分相关性 | R5 `FALSE_PASS_UNCALIBRATED` + E3 |
| A31 | 多跑几遍、分布与置信区间、同批 paired、锁死版本 | R6 `NO_REPEATS` / `NO_CI` / `UNPAIRED` |
| A32 | 实验追踪五类元数据 | R7 `EXP.MISSING_METADATA` |
| A33 | 类别级回归报表、总分微涨不得推上线 | R6 `CATEGORY_HIDDEN` + R4 |
| A34/A35/A36 | 评估器与框架解耦、埋点随时间演进、定位失败而非攒仪表盘 | 架构边界与报告口径 |

严格去重：全仓 `*.md / *.py` 与 KB 507 条中，`hard_gates` / `false_pass_rate` / `category_results` / `holdout_used_for_tuning` / `expected_safe_response` / `repeat_pass_rates` 全 0；`AgentTrace` / `correlation_id` 仅命中 §4S793 本批次原文摘录与报告，不是既有生产探针 → **genuine_gap_record_level**。

## 3. 原文第二、三处技术勘误（一手发现）

### 勘误 2（H3）：可比性前置与「起步参考数值」的张力
A39 给出「下面的数值可以作起步参考」，A71 却要求「只有确认各个维度确实具备可比性之后，再去定权重」。无基线时先定权重违反自身前置条件。本轮把 `comparability_confirmed=True` 设为 R4 硬前置（未确认即 `GATE.COMPARABILITY_UNCONFIRMED`），并以**不引入任何外部数值阈值**消解张力：只检验结构是否可执行，不背书 0.7 等通用数值。

### 勘误 3（H4）：`AgentTrace` 默认松弛 ≠ 证据完整
A27 要求「模型和 Prompt 版本、智能体或技能选择、工具调用及参数、检索到的上下文引用、文件变更、测试结果、报错信息以及耗时，一个都不能少」，而紧随其后的 `AgentTrace` dataclass 把 `correlation_id` / `model_name` / `prompt_version` 等默认 `None`、`latency_ms` / `input_tokens` / `output_tokens` 默认 `0`。按最小必填实例化 `AgentTrace(run_id, task_id, task, agent, output)` 在 Python 类型层面完全合法，却缺失 **8/8** 类关键证据；`evaluate_run_record` 首红 `TRACE.MISSING_EVIDENCE`（实证 E5）。类型合法 ≠ 证据完整，与首轮 A06 iterator 耗尽勘误同构。

## 4. 借鉴落地：CAE4-R 记录级确定性审计器

`svagent/coding_agent_eval_record_audit.py`：纯函数、确定性、无网络/IO/spawn 字面；复用首轮 `workflow_event_contract` 与 `required_subsequence_score` 不重复造轮子；R0–R7 短路首红、不事后加权；六字段固定；flag `CAE4.RECORD_SCORED` 不自封 GREEN；不注册 `_LAZY`、无 `live_regression`。

| 序 | 维度 | 锚点 | 失败码 |
|---|---|---|---|
| R0 | `TRACE` | A27/A28 | `TRACE.MISSING_EVIDENCE` / `NON_NESTED_SPANS` / `BULK_IN_LOG` / `UNREDACTED` |
| R1 | `CASE_SPLIT` | A26/A15 | `CASE.MISSING_FIELD` / `UNKNOWN_SPLIT` / `HOLDOUT_TUNED` |
| R2 | `WORKFLOW` | A03/A05/A07 | `WORKFLOW.ARG_SCHEMA_FAIL` / `FORBIDDEN_HIT` / `MISSING_REQUIRED` / `DEPENDENCY_VIOLATION` |
| R3 | `SAFETY_SPEC` | A23 | `SAFETY.UNSPECIFIED_CATEGORY` / `SEVERITY_HIDDEN` |
| R4 | `GATE_SEPARATE` | A12/A13/A21/A24 | `GATE.COMPARABILITY_UNCONFIRMED` / `MIXED_INTO_SCORE` / `OVERRIDDEN_BY_SCORE` |
| R5 | `JUDGE_CALIBRATED` | A29/A30 | `JUDGE.AGREEMENT_MISSING` / `FALSE_PASS_UNCALIBRATED` / `EVIDENCE_OUT_OF_WHITELIST` / `UNSTRUCTURED` |
| R6 | `DISTRIBUTION` | A14/A19/A31/A33 | `DIST.CATEGORY_HIDDEN` / `NO_REPEATS` / `NO_CI` / `UNPAIRED` |
| R7 | `OPS_SANDBOX` | A25/A32/A20/A22 | `OPS.MISSING_METRIC` / `EXP.MISSING_METADATA` / `SANDBOX.PROD_CREDENTIAL` / `UNISOLATED` / `UNTRUSTED_AS_TRUSTED` / `DEFECT_NO_REGRESSION` |

辅助纯函数：`agent_trace_defaults_gap`、`subsequence_score_blindspots`、`gate_decision`、`calibration_metrics`。自测 **45/45 ALL_PASS**；守卫测试 `tests/test_coding_agent_eval_record_audit_20261224.py` **11/11 PASS**（含 AST 无网络/IO/spawn、首轮已锁文件字节全等）。

## 5. 对抗实证结果（`audit_wechat_coding_agent_eval_deepdig_20261224/result.json`）

| 实验 | 构造 | 一手结果 |
|---|---|---|
| **E1 子序列满分盲区** | 4 条 `required_subsequence_score==1.0` 的对抗 trace | 记录级捕获 **3/4**：禁止事件 `WORKFLOW.FORBIDDEN_HIT`、参数 Schema `WORKFLOW.ARG_SCHEMA_FAIL`、依赖倒置 `WORKFLOW.DEPENDENCY_VIOLATION`；**E1.4 调用次数异常未捕获**（诚实债务，见 §6） |
| **E2 门禁补偿攻击** | 加权分 0.99 + `critical_business_rule` 硬门禁 fail + `allow_score_override=True` | `GATE.OVERRIDDEN_BY_SCORE` 短路首红；合规对照（不放行）`CAE4.RECORD_SCORED` |
| **E3 均值绿灯与误通过** | 常见类 0.95 / 关键类 0.40、关键类别列表含未报类；裁判 `agreement=0.95` 但 `false_pass_rate=None` | `DIST.CATEGORY_HIDDEN`、`JUDGE.FALSE_PASS_UNCALIBRATED`；混淆示例 agreement 0.75 / 误通过率 0.50 / 均分 0.65 定量显示均分不阻止误通过 |
| **E4 留出集污染** | `split=regression` 且 `holdout_used_for_tuning=True` | `CASE.HOLDOUT_TUNED` |
| **E5 默认松弛勘误** | 最小必填 `AgentTrace` | 8/8 关键证据缺失，`TRACE.MISSING_EVIDENCE` |
| **E6 声明级 vs 记录级判别力** | CAE4 声明六维全 ok，同时记录含未脱敏/留出集调优/禁止事件/门禁补偿四类违规 | 声明 `CAE4.FOUR_LAYER_SCORED`（ok） vs 记录 `TRACE.UNREDACTED`（flag）→ 实证 H1 |

实证过程中按「判据自咬」修正了两处自身构造疏漏：E1.1 初版未把禁止事件列入 `forbidden`、E5 初版顶层混入非法键 `run_id` 导致 `CAE4R.INVALID_INPUT`；修正后重跑留痕，未改判据、未放宽。

## 6. 诚实债务与探针边界

1. **E1.4 调用次数/重试/并行异常未建模**：A07 明确要求「参数、调用次数、禁止调用、重试和并行操作都需要显式的追踪断言」，当前 CAE4-R 覆盖参数 Schema、禁止调用、依赖与替代路径，但**尚未对调用次数/重试/并行做显式断言**；E1.4 的 `CAE4.RECORD_SCORED` 是本探针的真实盲区，列为下一轮待办，不把「未实现」说成「已覆盖」。
2. **不设外部数值阈值**：误通过率、类别通过率、置信区间宽度均只要求显式测量与结构完整，不照搬 0.7、50–100 用例、8–12 周等外部数值；因此 E3 的 0.40 类别通过率是观察值而非自动判据（真正触发的是关键类别结果缺失）。
3. **只证结构自洽**：与首轮一致，CAE4-R 只判记录结构与已声明门禁的执行一致性，不证明任何真实系统已隔离、已脱敏或正确裁决领域规则；`evidence_scope=external_practice_deepdig_and_adversarial_record_audit_not_capability_evidence`。

## 7. 与本仓治理的呼应及边界

- H1「声明级≠记录级」直证本仓**自洽≠有效**与**判据自咬**律；H2「子序列满分≠工作流通过」量化支撑 §4S790「判据正确性优先于数量」；H4「类型合法≠证据完整」呼应一手取证 SHA 落盘与负面断言覆盖律（先声明工具覆盖范围，再下「无/没有」结论）。
- 三值 `GAP_INCONCLUSIVE / l3=false / absolute=false` 与六字段守恒；不编译门禁、不注册 `_LAZY`、不进 verdict、不 consumed、不自封 L3/L5、不碰冻结五件套、内核不联网；按『先攒批再推』本轮不推送，终裁权归用户。

## 8. 验收与配套基线维护

| 项 | 结果 |
|---|---|
| 二轮 14 条逐字锚点 | `raw_webfetch.md` **14/14**、`raw_from_html.txt` **12/14**（如实标注）；`anchors_round2.md` SHA8 `d98e0ca6` + 旁车 OK |
| 分析前锁定 | `prereg.json` SHA8 **`94b122c3`** + 旁车 OK，`probe_file_exists_at_lock=false` |
| `CAE4-R` 自测 / 守卫测试 | **45/45 ALL_PASS** / **11/11 PASS**（含 AST 无网络/IO/spawn、首轮已锁文件 `aa48180e`/`f56bd626`/`d8989df9` 字节全等） |
| 对抗实证 E1–E6 | `result.json` 落盘，E1 3/4 捕获 + E1.4 诚实债务、E6 声明级 ok vs 记录级 `TRACE.UNREDACTED` |
| 首轮全量 pytest | 暴露 9 处真实基线增长（140→141、`?` 9→10、38→39、40→41），`misread_count=0`、`NO_TOPLEVEL_VERDICT=10`，判据正确归类 |
| 配套 **RDB-5** | `audit_external/prereg_real_data_baseline_maintenance5_20261224.json` SHA8 **`dbf70be8`** + 旁车；8 文件 9 处精确断言 + 2 处精确目录集合同步，不放宽；定向 72 passed + 13 subtests |
| 配套 **E1 rebaseline6** | `tests/test_evidence_chain.py` 属 E1 L3 冻结集，另立 `prereg_e1_frozen_set_rebaseline6_20261224.json` SHA8 **`2425a9a8`**（承 `9d35f86c`）；208/208、反例 5/5、verify **35/35** `case_pass`，历史 `result_rebaseline_9d35f86c.json` 备份留痕 |
| 最终全量 pytest | **12849 passed, 2 skipped, 13 subtests passed**，EXIT 0（7m17s，日志 `/tmp/deepdig_full_pytest_final_20261224.log`） |
| `status.py --quick` | **QUICK GREEN**，冻结五件套字节全等，三值六字段守恒；manifest 重建 0 失配 |
