# 运行时控制覆盖完整性与早停权衡 · 一手深读报告（2026-12-03 Safari 第二十六轮）

> 承接 §4S327，按 §4S290 RD-1～RD-5 执行。guardscope 落一个只读探针；early stopping 判定为零缺项沉淀（与既有探针高度重叠）。终局裁定权在用户。

---

## 一、来源与一手取证

- **arXiv:2611.15223** — *guardscope: Measuring Which Actions Runtime Controls Check in LLM Agent Systems*（Kentaroh Toyoda / Alex Leung / Bhuvaneswari U，2026-11-11 v1，cs.AI，HTML v1 全文，github.com/VulcanLab/guardscope）。一手全文精读。
- **arXiv:2611.22901** — *Done, But Still Working: Anytime Evaluation of When Coding Agents Should Stop*（Zerui Yang et al. 12 作者，2026-11-17 v1，cs.AI，摘要页）。早停主题，一手摘要精读。

---

## 二、guardscope 核心机制（只借语义）

**核心命题**：控制只能检查穿过其执行点的动作——"a runtime control checks only the paths that cross it"。

| 维度 | 一手结论 | 机制 |
|---|---|---|
| 15 条动作路径 | HTTP/stdio tool-call、direct-origin OS 操作、direct network egress、subprocess、daemon submission、background process、agent delegation 等（9 类族） | agent 动作路径远多于 tool-call 通道 |
| 5 条绕过 | P2/P5/P11/P12/P15 绕过所有低于内核的设计（T1-T6）——"no combination of the sub-kernel designs checks them" | 直接 OS 操作/daemon/后台进程等在 dispatcher 之外 |
| 覆盖-语义权衡 | "no single control provides both broad path coverage and agent-semantic inspection"；观察最多路径的设计检查最少语义 | 需组合不同层控制 |
| kernel 对账 | decision records 只是 claims；Tracee eBPF kernel 观测是唯一 ground truth；denial 须用 kernel signature 缺失确认——"a denial that did not hold is reported rather than trusted"；无 sensor 降级 self-reported unverified | 覆盖声称须独立对账 |
| 覆盖≠有效 | "guardscope measures coverage, not security effectiveness: a checked action may still be allowed by a misconfigured policy" | checked 不等于决策正确 |

**局限**：workload 只覆盖 4/15 路径（P2/P4/P6/P7），其余靠 design analysis；未测安全有效性；eBPF 无法天然识别 tool/invocation、有噪声、无 payload 语义。

---

## 三、RD-1 对照（guardscope）

| 维度 | 论文机制 | 本仓现状 | 判定 |
|---|---|---|---|
| C1 | 控制只检查经过执行点的路径 | `verification_boundary_honesty.no_coverage_scope` 是绿灯范围披露，非运行时执行点覆盖 | **真缺项 → RD-2** |
| C2 | 多路径绕过可见 | `human_gated_coordination` 是授权门禁非路径覆盖 | **真缺项 → RD-2** |
| C3 | 覆盖声称须独立 ground truth 对账 | 无"decision record 只是 claim"判据 | **真缺项 → RD-2** |
| C4 | denial 须核实非轻信日志 | 无"阻止须用独立信号确认"判据 | **真缺项 → RD-2** |
| C5 | 覆盖≠安全有效 | `verifier_collapse.V5` 部分相关但非控制覆盖域 | **真缺项 → RD-2** |
| C6 | 覆盖-语义权衡 | 无"单一控制不可兼顾"判据 | **真缺项 → RD-2** |
| C7 | 降级模式诚实标注 | 无"无 ground truth 标 unverified"判据 | **真缺项 → RD-2** |

**去重**：`verification_boundary_honesty`（绿灯边界声明）、`human_gated_coordination`（授权门禁）都不覆盖"控制执行点覆盖 / 多路径绕过 / kernel 对账 / 覆盖≠有效"这组语义。

---

## 四、RD-2 落地：只读探针

`svagent/control_coverage_probe.py`，七维纯只读：

| 维度 | 函数 | 检出码（gap） |
|---|---|---|
| C1 覆盖声称 | `check_coverage_claim(subject, control_placed_at_point, bypass_paths_checked)` | `CCP.COVERAGE_OVERSOLD` |
| C2 多路径绕过 | `check_bypass_paths(subject, non_dispatch_paths_exist, bypass_paths_listed)` | `CCP.BYPASS_PATHS_IGNORED` |
| C3 kernel 对账 | `check_ground_truth(subject, decision_records_only, independent_ground_truth)` | `CCP.SELF_REPORTED_ONLY` |
| C4 denial 核实 | `check_denial_verified(subject, denial_logged, action_absence_confirmed)` | `CCP.DENIAL_LOG_TRUSTED` |
| C5 覆盖≠有效 | `check_coverage_vs_effectiveness(subject, action_checked, checked_equals_correct)` | `CCP.COVERAGE_EQUALS_SECURITY` |
| C6 覆盖-语义 | `check_coverage_semantics(subject, single_control_broad_and_semantic, layered_controls_used)` | `CCP.SINGLE_CONTROL_ASSUMED` |
| C7 降级诚实 | `check_degraded_mode(subject, ground_truth_absent, labeled_unverified)` | `CCP.DEGRADED_MODE_HIDDEN` |

纪律与验证：受控枚举 + 真 bool，字面串/整数伪装/partial 非法值一律 `CCP.INVALID_INPUT` flag，短路不加权；中文锚点 `_A` 集中；四值边界固定；flag `CCP_SCORED` 不自封 GREEN；无 `all_passed`；**selfcheck 14/14**；跨 5 seed 全稳；`tests/test_control_coverage_probe_20261203.py` **29 passed**；相关既有 `verification_boundary / human_gated_coordination` 合计 **73 passed 零回归**；token 真值 0；未注册 `_LAZY`。

---

## 五、零缺项沉淀：early stopping（2611.22901）

**机制**：约 6000 次运行、8 开源模型、2 scaffold、SWE-bench Verified；anytime evaluation 重放中间补丁用隐藏测试评分。自测通过时的 hindsight 节省从 <1% 到 57%；"同一补丁连续通过两次即停"规则预注册复现省 23%，但**预注册质量检验未证非劣**；微调模仿规则省 30%（6 seed），质量保存仍不确定。

**零缺项判定**：早停省成本但质量不确定，与本仓 §4S306 gain_attribution（活动量≠能力、算力匹配）、§4S320 detection_gap（检测优先）、§4S325（静态评估高估）高度同构。"质量未证非劣"正是本仓 `GAP_INCONCLUSIVE` 与"不自封 GREEN"精神。**不落新探针**——若落 `early_stop_probe` 会与既有归因/检测探针语义重叠且制造"又进步"错觉。沉淀知识：省成本不能替代质量证成，停得早≠做得对，须有非劣检验。

---

## 六、RD-3 沉淀（不进判定）

1. **控制只看到经过它的路径**：本仓"token 不外泄、不自发联网、裁定权在用户"是纪律声称，但 guardscope 提醒——要问这些纪律的**执行点在哪、哪些路径绕过它**（直接文件写/网络出站/后台进程/子 agent 委托）。C1/C2。
2. **覆盖声称须独立对账**：decision records 只是 claim——本仓"selfcheck 全绿"是自己的记录，须有独立信号（外部反例、异源验证）对账，否则是自己给自己发通行证（呼应 §4S324 oracle evidence、§4S325 kernel ground truth 精神）。C3/C4。
3. **覆盖 ≠ 有效**：被检查的动作仍可能被错误策略放行——本仓"探针在册/selfcheck 全绿"不等于"判据配置正确、真能拦反例"。C5。
4. **覆盖与语义不可兼得**：观察最多路径的控制检查最少语义——本仓多层纪律（token 真值 0 + 账本 append-only + 裁定权在上收）正是"组合不同层控制"的体现，单一机制不可能既广覆盖又深语义。C6。
5. **降级要诚实**：无独立 ground truth 就标 unverified——本仓 `GAP_INCONCLUSIVE` 正是这种"证据不足不冒充已验证"的降级诚实。C7。
6. **早停≠质量**：省成本不能替代非劣证成——本仓不因"探针多了、跑得快了"就宣称更强，须有可证伪的质量检验（呼应 §4S306）。

---

## 七、边界不变声明

本轮新增一个探针与测试（early stopping 为零缺项沉淀），未改权威态 / 判定 / 账本证据 / 未解锁 GATED / 未注册 `_LAZY` / 未改被评 judge / 不自封 L3L5 / 未开 WMA / 未删仓；三值 `GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False` 不变，`Ambient=0`，权威口径 0.6831 未变，token 真值 0 未驻留。终局裁定权在用户。
