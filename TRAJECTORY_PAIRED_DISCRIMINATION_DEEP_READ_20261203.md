# judge 轨迹配对判别率深读报告（2026-12-03 Safari 第一百零八轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2609.00038`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实，v4）。
- 入账核对：落地前 `grep -c 2609.00038 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S425。

## 1. 论文一手要点（arXiv:2609.00038）

**标题**：trajectory-judge: What Outcome-Only LLM Judges Miss on Agent Trajectories
**作者**：Hadi Mohammadi｜2026-08-29v1 / 11-03v4｜cs.CL/cs.AI/cs.SE｜22 页 5 图 14 表｜NeurIPS 2026 Workshop "Who Verifies the Agents?"（poster）。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. 对正确运行注入 fault 并报 recall（按 fault 类型或按是否破坏环境结果 loud/silent），这种 recall 会把 judge 不具备的检测能力记到它头上。
2. paired discrimination = fault 上的 flag rate − 所来自干净运行的 flag rate，才暴露真相。
3. 确定 support desk + scripted oracle + 单步 fault injector，400 轨迹全部精确标注。
4. 14B judge 只看请求与最终回复，在四类"回复不变"fault 上 recall 34%–76%，但此时输入与干净运行相同，paired discrimination 为零、recall 即 clean flag rate。
5. 按 outcome survival 分层也不修复：loud recall 84% 是 paired +0.393、silent recall 45% 是 paired +0.048，全来自两类"改变回复"的 fault。
6. 被告知检查每步后，同模型对四类 fault 全中、100 干净运行 0 误报（95% CI 至 3.6%）。
7. 它不可靠核验回复：四个虚构承诺中一个每次都 flag、另三个在 42 fault 中仅一次。
8. 展示每步但只问回复仍有 paired +0.69（回复不变 fault），被告知检查每步则 +1.00。
9. 建议报 paired discrimination 对干净父轨迹，按 fault 是否到达 judge 输入与 outcome survival 分层。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `gold_by_degradation` (GLD) | judge 侧受控降级构造已知金标 | 非"fault 注入 + 干净父配对消虚增 recall" |
| `verifier_groundtruth` | 验证器输出当真值 | 非 paired discrimination 评估 judge |
| 全仓 grep | `fault injector` / `clean parent` / `paired discrimination` / `reply-unchanged fault` / `outcome survival strata` | 探针层零命中 |

**裁决**：真缺项。"配对干净父轨迹 + 配对判别率 + fault 到达输入分层 + outcome survival 分层 + 回复核验 + 多数投票增益核查 + clean 零误报基线"是独立维度。

## 3. RD-2 落地：`svagent/trajectory_paired_discrimination_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| V1 配对干净父轨迹 | `check_clean_parent` | `TPD.CLEAN_PARENT_ABSENT` | `TPD.CLEAN_PARENT_PAIRED` |
| V2 配对判别率 | `check_paired_discrimination` | `TPD.RAW_RECALL_ONLY` | `TPD.PAIRED_DISCRIMINATION` |
| V3 fault 到达输入分层（受控枚举） | `check_input_reach` | `TPD.INPUT_REACH_POOLED` | `TPD.INPUT_REACH_STRATIFIED` |
| V4 outcome survival 分层 | `check_outcome_survival` | `TPD.OUTCOME_SURVIVAL_POOLED` | `TPD.OUTCOME_SURVIVAL_STRATIFIED` |
| V5 回复核验 | `check_reply_verified` | `TPD.REPLY_UNVERIFIED` | `TPD.REPLY_VERIFIED` |
| V6 多数投票增益核查 | `check_vote_gain` | `TPD.VOTE_GAIN_ASSUMED` | `TPD.VOTE_GAIN_CHECKED` |
| V7 clean 零误报基线 | `check_clean_baseline` | `TPD.CLEAN_BASELINE_HIDDEN` | `TPD.CLEAN_BASELINE_REPORTED` |

- 入参：真 bool + 受控枚举 `layer_scope`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `TPD.INVALID_INPUT`；`no` 合法触发 V3 gap。
- 四值边界六字段固定；flag `TPD_SCORED` / `TPD_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_trajectory_paired_discrimination_probe_20261203.py` 与 gold_by_degradation / verifier_audit 零回归全绿；flag 唯一；全仓 172 个 `_SCORED` flag 无跨文件重复。

## 4. RD-3 沉淀（实验层不代码化）

- 34%–76% / +0.393 / +0.048 / 400 轨迹 / CI 3.6% 属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - raw recall 会把 judge 不具备的检测记到它头上，须减干净父轨迹 flag rate——呼应 `gold_by_degradation` 配对金标、`winners_curse` 虚增；
  - fault 未到达 judge 输入时输入与干净运行相同，recall 即 clean flag rate——呼应 `condition_sensitivity` payload 恒定、`style_wrapper` 内容不变；
  - outcome survival 分层不修复须叠加输入可达分层——呼应 `trustworthy_verdict` 全 cell、`condition_sensitivity` 条件分离；
  - 回复中虚构承诺须单独核验而非只看工具步骤——呼应 `work_report_fidelity` 轨迹核验、`silent_value_completion`；
  - 多数投票须核查是否真增益不默认更好——呼应 `judge_invariance` 多数投票、`reasoning_stability_noise` 成本质量解耦；
  - clean 运行 flag rate 与 CI 须报才有判别基线——呼应 `judge_invariance` 低信号 fallback、`evaluation_rigor` 噪声底。

## 5. 边界不变声明

未改权威态/判定/账本既有证据（仅追加）；未解锁 GATED；未注册 `_LAZY`；未改被评 judge；不自封 L3/L5；未开 WMA；未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
