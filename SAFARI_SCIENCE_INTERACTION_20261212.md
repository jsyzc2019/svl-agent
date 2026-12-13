# SAFARI §4S634 — Science Robotics 交互机制边界判据 SRI（2026-12-12）

> 用户 2026-12-12「请自行Safari吧」授权，对上一轮 Science Robotics 研究走完整借鉴流程。
> 主题来源：Xu/Zhu/Song/Chalvatzaki/Goldberg/Fazeli, *Robot learning: From the decade of action to the decade of interaction*, Science Robotics Vol11 Issue121, 2026-12-09, DOI 10.1126/scirobotics.aej9312。

## 1. 一手取证（三源交叉，用户描述全中）
- **Science 官网全文** WebFetch 逐段精读落盘（`S_science_fulltext` 97458 B）：Abstract/双透镜历史/三时钟/三关口/四类交互/三把尺子/共享基底/闲时巩固/具身能力累积/OUTLOOK/作者贡献/利益冲突/79 参考文献。
- **PubMed E-utilities efetch XML**（PMID 43159454）：标题、六作者顺序、2026-12-09、DOI 一手题录。
- **Crossref API**：Science Robotics Vol11 Issue121、2026-12-09、六作者，二次独立核实。
- 用户描述（日期/六作者顺序/卷期/DOI/通讯作者）与一手题录**逐项一致**。sources SHA `2489f5c5…`，5 源逐条 selfcheck PASS。

## 2. BIA 对照（比对—融优—聚优—消融）
底稿为上一轮研究报告（`5b1ab185…`，已逐项 BIA）。已覆盖项借用不重造：
| 文章机制 | 本仓已覆盖 | 处理 |
|---|---|---|
| 闲时巩固/refactor in sleep | `sleep_consolidation_gate`+`consolidation_promotion_gate`（§4S629/630 已转正） | 借用不重造 |
| Steering 中途改道 | `goal_verifier_loop` M2（Steering vs Queuing） | 借用，本探针只判四形式齐备 |
| Refining 运行中修复 | `online_repair_honesty`+`skill_admission_calibration` | 借用 |
| Probing 置信分层 | `epistemic_humility_gate`+`confidence_stratified_audit_probe` | 借用，本探针只判"置信预测成功"新度量 |
| 信用分配/灾难性遗忘 | `gain_attribution_probe`+账本 §941（不同 substrate） | 不碰 |

**四类真增量代码化**（全仓此前无这些判据）：D1 四类交互齐备+语义边界；D2 三把交互专用尺与任务成功率分离；D3 共享基底缺口；D4 交互≠控制 + 组织化交换前提。

## 3. 机制代码化：svagent/science_interaction_gate.py（SRI）
- **D1 four_interaction_forms**：`forms` 须恰含 STEERING/PROBING/REFINING/TRANSFERRING 四类；steering 须 MIDTASK（QUEUED→`steering_queued_not_midtask`）；probing 须 REPORT_AND_ASK（REPORT_ONLY→`probing_no_ask`）；refining 须 IN_CONTEXT_NO_FINETUNE；transferring 须 CROSS_BODY_PACKAGED；PURE_CONTROL→`command_following_not_counted`。
- **D2 three_interaction_metrics**：三把尺 `CORRECTIONS_TO_STICK`/`CONFIDENCE_PREDICTS_SUCCESS`/`RETENTION_CROSS_BODY` 须齐备且与 task_success 分离；`TASK_SUCCESS_ONLY`→`task_success_only_flagged`。
- **D3 shared_substrate**：`SEPARATE_IMPLICIT`（隐式锁权重）→`substrate_separate_implicit`；`SHARED_UNCHECKABLE`→`substrate_empty_claim`；`SHARED_CHECKABLE` 须有可检查访问接口。
- **D4 interaction_not_control_and_organized_exchange**：交互始于出错、信息交换用于 inspect/redirect/adapt；`PURE_CONTROL` 或 `begins_at_failure=False`→`command_following_not_counted`；`UNORGANIZED`→`unorganized_exchange_flagged`。
- **纪律**：受控枚举+真 bool，字面串/整数伪装 partial→`SRI.INVALID_INPUT`；中文锚点集中 `_A`；六字段固定；`audit()` 短路取首红（D4→D3→D2→D1）不加权；flag `SRI_PROBE_SCORED` 不自封 GREEN；不注册 `_LAZY`、无 `live_regression`（用 live_shots）、不联网不 spawn、不读 key、不写外部。

## 4. 证据链与自检
- prereg `e982041e…` 与 sources `2489f5c5…` **编译前锁定、全程零改**；verdict 恒 `CODE_INTEGRATED_CANDIDATE`。
- **selfcheck 50/50 GREEN**；**live 14/14 GREEN**（audit_first_red=NONE）。
- **守卫测试 73/73 passed**；5 seed（0/1/2/42/random）全稳定。
- 相关既有零回归：sleep_consolidation/twmi_bench/goal_verifier/evolution_frameworks **237 passed**。
- 判据自咬留痕：test_07 锚点句号→逗号（一手真实形态），改测试断言锚定一手真实子串、prereg 不改、不放水；test_76 补 audit 吃 subject→MISSING_CODE 断言，验证不重蹈 NON_DICT。

## 5. 诚实边界
- 候选≠采用：本探针只做机制同构边界判定，不实现机器人本体/世界模型/策略训练/基准数据（存在≠有效性 KB-META01）。
- 不进判定/门禁、不注册 `_LAZY`、verdict 恒 GAP_INCONCLUSIVE、不自封 L3/L5、内核不联网不 spawn。
- 文章文尾的"信用分配笨拙需要巨模型"是神经网络优化命题，不同 substrate，本仓已由 `gain_attribution_probe` 等承接（元问题层），本探针不碰、不混称。
- **终局裁定权在用户**。
