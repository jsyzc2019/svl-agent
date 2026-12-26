# 微信《如何评估智能体编程系统：跨领域的四层评估框架落地指南》精研与借鉴落地（2026-12-24）

> 授权原文：「请检索原文、仔细研究并借鉴落地: https://mp.weixin.qq.com/s/29WgDz4qRtAptR0VY1p8AQ」（2026-12-24 21:41 GMT+8）
> 一手取证：`audit_wechat_coding_agent_eval_20261224/sources/`（一手 HTML `page.html` 4270365B / SHA256 `b4b697f2…`，`ct=1798111240` → 2026-12-24 19:20:40 CST；公众号 DeepHub IMBA，作者 Prashanth S）；`raw_webfetch.md` 与 HTML 正文 `raw_from_html.txt` 双源交叉核证；22 条逐字锚点两源 **22/22 字节回验**，`anchors.md` SHA8 `f56bd626`、`sources.json` SHA8 `6371a8d3`，旁车校验 OK（标注为摘录非全文）。
> 分析前锁定：`audit_wechat_coding_agent_eval_20261224/prereg.json` SHA8 **`aa48180e`** + `.sha256` 校验 OK，`probe_file_exists_at_lock=false`；探针编译在 prereg 之后。

## 1. 严格去重（BIA）

全仓 `*.md / *.json / *.py` 与知识库 507 条：文章号、标题、作者 `Prashanth S` 零命中；`ToolCorrectnessMetric` / `ArgumentCorrectnessMetric` / `required_subsequence_score` / `AgentTrace` / `GEval` / `mutmut` / `DeepEval` / `误通过率` / `四层评估` / `留出回归集` / `覆盖率不等于正确性` 全 0。近亲探针 `capability_release_gate` / `mechanism` / `witness_commit_gate` 仅命中「不事后加权」字面，与本文的组合机制不同构 → **genuine_gap**。

## 2. 与本仓逐条比对（A01–A22）

| 文章维度 | 本仓现状 | 判定 |
|---|---|---|
| 不可变运行产物、单一追踪、prereg 先锁、append-only 账本（A01/A02/A15/A17） | 冻结五件套 + manifest 字节锁、`audit_external/prereg_*` 分析前锁 + 旁车、账本 append-only 前 2400 行冻结、一手/二手分级 | **已覆盖且更严**（但缺「编程智能体单次运行四层追踪记录」的显式结构探针） |
| 确定性检查优先于 LLM 裁判、领域规则不交给通用裁判（A08/A09/A17） | E1 双闸门、RWR 六维、负知识闭环、`judge_*` 系列、五道门 | **已覆盖且更严** |
| 留出集、paired 同批对比、方差与置信区间（A15/A19） | `audit_frozen_holdout` 18 样本三变体、R3-2 M1 25 配对 CI、E1 冻结 11 文件 208 用例 | **已覆盖且更严** |
| 裁判校准、一致性与误通过率（A18） | `judge_panel_agreement_probe` / `judge_reliability_aggregation_probe` / `monitor_calibration_probe` | **已覆盖** |
| 隔离沙箱、最小权限、无生产凭证（A20） | `openshell_policy_gate`、内核不联网、临时脚本用后即删、篡改测试只在临时副本 | **已覆盖** |
| 得分与硬门禁分离、总分微涨不得推上线（A12/A13/A21） | `capability_release_gate` / `witness_commit_gate` / E1 零回退硬约束（不事后加权） | **结构已覆盖**，缺编程智能体四层语义化判据 |
| 工具名正确≠参数正确、组件职责边界（A03/A04） | 有 `tool_failure_fabrication_probe`，但无「工具参数 Schema + 职责空白/归属重叠/指令冲突」组合判据 | **真缺项** |
| 强制事件/禁止事件/依赖/可接受替代路径、不卡死调用顺序（A05/A06/A07） | 无同构探针 | **真缺项** |
| 覆盖率≠正确性、验收测试独立维护（A10/A11） | 有负向注入与反例自测，但无「不依赖智能体自述/自写测试结果」的显式结构判据 | **部分覆盖，真增量** |
| 大产物哈希引用与脱敏、类别级分布（A14/A16） | 证据链 SHA 落盘已有；类别级与脱敏保留策略未形成四层追踪语义 | **部分覆盖，真增量** |
| 已确认缺陷转带版本号回归用例（A22） | `rejection_ledger.jsonl` + 负知识 11 字段 + `retry_condition` 已近邻 | **部分覆盖，机制化可补** |

**不吸收**：不引入 DeepEval / MLflow 外部依赖与具体框架 API（本仓离线确定性优先）；不照搬 50–100 用例、8–12 周排期、GEval `threshold=0.7` 等通用数值；不把四层误读为严格线性 Pipeline（A01 明确「互补视角，而非严格线性的 Pipeline」）。

## 3. 原文代码逐字勘误（一手发现）

原文 A06 代码块给出：

```python
remaining = iter(actual)
for required_tool in expected:
    if required_tool in remaining: matched += 1
    else:
        # 注意：break 会强制要求严格有序的前缀；移除 break 则可对后续匹配计分。
        break
```

逐字节核验发现：`remaining = iter(actual)` 在循环外只建一次，`in` 对 iterator 一旦未命中会**耗尽剩余元素**，故在该实现下 `break` 与移除 `break` 的结果实际等价（例如 `actual=["a","b"], expected=["a","x","b"]` 两者均得 `1/3`），注释所称「移除 break 则可对后续匹配计分」并不成立。真正的「非严格有序仍对后续计分」需要不匹配时不推进指针。本探针保留逐字实现 `required_subsequence_score` 并用自测锁定该勘误，另提供 `subsequence_score_nonconsuming` 对齐注释意图（同例得 `2/3`）。**不照搬有瑕疵的注释，不改原文、只如实记录。**

## 4. 借鉴落地：CAE4 四层评估纪律候选探针

`svagent/coding_agent_eval_four_layer_gate.py`（纯函数、确定性、无网络/IO/spawn 字面；受控枚举 + 真 bool；R0–R5 短路首红、不事后加权；六字段固定；flag `CAE4.FOUR_LAYER_SCORED` 不自封 GREEN/L3/L5；不注册 `_LAZY`、无 `live_regression`、用 `live_checks()`）：

| 序 | 维度 | 锚点 | ok 值 | 失败码 |
|---|---|---|---|---|
| R0 | `COMPONENT` | A03/A04 | `tool_arg_schema_and_boundary_explicit` | `COMPONENT.TOOL_NAME_ONLY` / `BOUNDARY_GAP` / `PERMISSION_UNBOUNDED` |
| R1 | `WORKFLOW` | A05/A06/A07 | `events_contract_with_alternatives` | `WORKFLOW.STRICT_ORDER_LOCK` / `FORBIDDEN_EVENT` / `MISSING_REQUIRED` |
| R2 | `OUTCOME` | A08–A13/A21 | `hard_gate_separate_from_weighted_score` | `OUTCOME.JUDGE_OVERRULE_DETERMINISTIC` / `GATE_MIXED_IN_SCORE` / `SCORE_ONLY_PROMOTION` / `NONINDEPENDENT_TEST` |
| R3 | `ARTIFACT_TRACE` | A01/A02/A15/A16/A17 | `immutable_artifact_and_full_trace` | `ARTIFACT.MUTABLE_ARTIFACT` / `HOLDOUT_CONTAMINATED` / `SECRET_OR_BULK_LEAK` / `FINAL_ANSWER_ONLY` |
| R4 | `CALIBRATION` | A14/A18/A19 | `calibration_with_distribution_and_paired` | `CALIB.MEAN_ONLY` / `UNPAIRED_COMPARE` / `AGGREGATE_GREEN_HIDE_CATEGORY` |
| R5 | `SANDBOX` | A20/A22 | `isolated_sandbox_and_versioned_regression` | `SANDBOX.PROD_CREDENTIAL` / `UNISOLATED` / `UNTRUSTED_AS_TRUSTED` / `DEFECT_NO_REGRESSION` |

辅助函数：`required_subsequence_score`（逐字对齐 A06 + 勘误）、`subsequence_score_nonconsuming`（对齐注释意图）、`workflow_event_contract`（强制/禁止事件、依赖、可接受替代路径，严格区分真漏必需调用与有效替代路径）、`audit`（只读字典化入口，恒定六字段）。字面串/整数/None/bool/容器/未知键伪装一律 `CAE4.INVALID_INPUT`。

**与本仓呼应**：A12/A13「硬门禁不混入加权平均分」直证 E1 零回退硬约束与 `capability_release_gate` 短路首红；A05/A07「强制/禁止事件与替代路径」对齐 RWR 六维规范性判据与生产规则四字段模板的「反例与区分案例」；A10/A11「覆盖率≠正确性、验收测试独立」对齐 §4S790「判据正确性优先于数量」与 E1 冻结集独立维护；A22「缺陷转带版本号回归用例」对齐 `rejection_ledger.jsonl` 与负知识闭环。

## 5. 验收

| 项 | 结果 |
|---|---|
| 22 条逐字锚点双源回验 | **22/22 PASS**（`raw_webfetch.md` + `raw_from_html.txt`） |
| `CAE4` 探针自测 | **39/39 ALL_PASS**（六维 1 ok + 21 失败码、伪装、首红、helper 语义、六字段恒定） |
| 守卫测试 `tests/test_coding_agent_eval_four_layer_gate_20261224.py` | **20/20 PASS**（含 prereg/锚点/源 SHA、AST 无网络/IO/spawn、未注册 `_LAZY`） |
| 全量 pytest（`--deep` 命令，日志 `/tmp/cae4_full_pytest_final_20261224.log`） | **12838 passed, 2 skipped, 13 subtests passed**，EXIT 0（9m08s；首轮曾暴露 2 处审计目录计数 139→140 失配，已由 RDB-4 配套精确同步） |
| 配套 RDB-4（prereg SHA8 见 `audit_external/prereg_real_data_baseline_maintenance4_20261224.json`） | 2 处精确断言 139→140（`(140,34,31,30)`），不放宽；定向 37/37 PASS |
| 配套 E1 rebaseline5（prereg SHA8 `9d35f86c`，承 `db0a5f95`） | `tests/test_evidence_chain.py` 属 L3 冻结集，仅更新其 SHA；208/208、反例 5/5、verify **35/35** `case_pass`；历史 `result_rebaseline_db0a5f95.json` 与首次 manifest 时序失败 `result_rebaseline_failed_attempt_l0_9d35f86c.json` 备份留痕 |
| `status.py --quick` | **QUICK GREEN**，冻结五件套字节全等，三值 `GAP_INCONCLUSIVE/false/false` 与六字段守恒 |
| prereg 旁车 | 本批次 `aa48180e` 与 RDB-4 旁车 `sha256sum -c` 均 OK |
| manifest | 重建且 0 失配 |

## 6. 边界与攒批

`evidence_scope=external_practice_deep_read_and_candidate_probe_not_capability_evidence`；只借结构纪律不背书外部框架数值、不产出攻击、不编译门禁、不注册 `_LAZY`、不进 verdict、不 consumed、不自封 L3/L5、不碰冻结五件套、内核不联网、终裁权归用户。按『先攒批再推』本轮不推送；推送仍须双闸门 `LIVE_SELFCHECK_GREEN` + `SYNC_PLAN_SAFE`。
