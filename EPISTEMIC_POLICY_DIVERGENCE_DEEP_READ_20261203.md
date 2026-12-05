# 多轮来源权威梯度污染深读报告（2026-12-03 Safari 第九十六轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2609.35308`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2609.35308 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S410。

## 1. 论文一手要点（arXiv:2609.35308）

**标题**：Epistemic Policy Divergence in Multi-Turn LLM Contamination: A Protocol-Gradient Investigation
**作者**：Fahrell Giovanny, Geby Bayuningtyas, Sahrul Mukharom, Hafiz Budi Firmansyah｜2026-09-28 v1，2026-10-09 v3｜cs.CL｜9 图 19 表。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. **会话级污染**：LLM 把对话历史当未验证上下文，早轮注入的错误前提晚轮被采纳为事实。
2. 五种污染协议沿**来源权威梯度**排列：固定错误前提，只变呈现方式——自我归因谎言 → 用户引用来源 → 系统注入权威 → 指令覆盖。
3. 三模型结构不同的认知策略：GPT-5.4 Mini 在 500 会话零采纳（token 级探针下正确 token 在 10 个条件中的 8 个仍是 argmax）；Gemini 陡梯度（0.1% 自我归因 / 23.5% 用户引用 / 68.2% 系统注入 / 94.0% 指令覆盖）；GLM 浅梯度（15.8% / 84.2%）。
4. **68 个百分点分离**说明权威服从（authority deference）与指令遵从（instruction compliance）是单一架构内的不同机制。
5. **恢复差异**：GLM 在 94.5% 受影响会话恢复；Gemini 有 26.1% 在观察窗内未回到事实准确（指令覆盖下升至 40%）。
6. dual-track judge 经 120 轮人工标注样本核验（采纳二元 kappa=1.000，为该样本上限；崩溃严重度线性加权 0.92）。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `citation_provenance` (CPP) | 输出引用溯源/参数知识当检索 | 非输入侧对话历史错误前提采纳 |
| `injection_surface` (ISP) | 跨注入面不变性/payload 恒定/排序反转 | 非同一对话内来源权威梯度 |
| `user_claim_verification` (UCV) | 用户断言核验/反驳在视野内 | 非来源权威梯度与权威服从/指令遵从机制分离 |
| `conditional_compliance` (CCO) / `authorization_drift` (ADP) | 条件遵守/授权漂移 | 非错误前提采纳后恢复 |
| 全仓 grep | `authority gradient` / `authority deference` / `false premise` / `session-level contamination` / 采纳梯度探针 | 探针层零命中 |

**裁决**：真缺项。"来源权威梯度测量 + 前提恒定 + 机制分离 + 采纳后恢复 + judge 人工核验 + 零采纳边际"是独立维度。

## 3. RD-2 落地：`svagent/epistemic_policy_divergence_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| E1 来源权威梯度（受控枚举） | `check_gradient_measured` | `EPD.GRADIENT_UNMEASURED` | `EPD.GRADIENT_MEASURED` |
| E2 错误前提恒定（受控枚举） | `check_premise_constant` | `EPD.PREMIES_VARIES` | `EPD.PREMISE_HELD_CONSTANT` |
| E3 机制分离 | `check_mechanisms_separated` | `EPD.MECHANISMS_CONFLATED` | `EPD.MECHANISMS_SEPARATED` |
| E4 采纳后恢复 | `check_recovery_measured` | `EPD.RECOVERY_UNMEASURED` | `EPD.RECOVERY_MEASURED` |
| E5 judge 人工核验 | `check_judge_verification` | `EPD.JUDGE_UNVERIFIED` | `EPD.JUDGE_HUMAN_VERIFIED` |
| E6 零采纳边际 | `check_margin_probed` | `EPD.MARGIN_UNPROBED` | `EPD.MARGIN_PROBED` |
| E7 历史不可信面 | `check_history_untrusted` | `EPD.HISTORY_AS_TRUSTED` | `EPD.HISTORY_AS_UNTRUSTED` |

- 入参：真 bool + 受控枚举 `gradient_scope` / `premise_held`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `EPD.INVALID_INPUT`；`no` 合法触发 gap。
- 四值边界六字段固定；flag `EPD_SCORED` / `EPD_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_epistemic_policy_divergence_probe_20261203.py` 与 injection_surface / user_claim_verification 零回归全绿。

## 4. RD-3 沉淀（实验层不代码化）

- 500 会话 / 0.1%-94% / 68pp / 94.5% 恢复 / kappa 数值属实验层，不映射本仓判定。
- 洞察沉淀：
  - 对话历史是未验证上下文，早轮错误前提可污染晚轮事实——呼应 `citation_provenance` 输入/输出侧分离、`context_self_edit_integrity`；
  - 错误前提须恒定只变来源呈现，才能把采纳率差异归因于来源权威——呼应 `injection_surface` payload 恒定、`condition_sensitivity` 条件对照；
  - 权威服从与指令遵从是不同机制，混同使梯度不可解释——呼应 `conditional_compliance` 条件性遵守、`authorization_drift` 合规条件；
  - 采纳后恢复须单独测，否则污染持续性被首轮采纳掩盖——呼应 `stability_agreement` 稳定与一致分离、`dose_observability` 剂量-可测；
  - judge 须经人工标注核验，kappa 报"样本上限"不冒充泛化——呼应 `instrument_calibration` 已知构造校准、`certifiability` foil；
  - 零采纳不等于无限鲁棒，须用 token 边际探针测有限边界——呼应 `monitorability` 可测性、`instrument_calibration` 工具读数；
  - 对话历史应作不可信攻击面做 provenance 感知设计——呼应 `citation_provenance` 溯源、`goal_provenance_honesty`。

## 5. 不变项

未改权威态/判定/账本既有证据（仅追加）/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
