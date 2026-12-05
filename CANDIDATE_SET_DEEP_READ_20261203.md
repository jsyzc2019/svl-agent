# 候选集/menu 敏感性深读报告（2026-12-03 Safari 第八十二轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2611.38264`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 交叉确认：WebSearch 命中 arxiv.org/abs 与 arxiv.org/html/2611.38264v1 一手页；Lacuna/arxiv-troller 为二手 digest，仅作定位不作事实来源。
- 入账核对：`grep -c 2611.38264 SESSION_HANDOFF.md` = 0（落地前），确认未重复入账（§4S356 教训已应用）。
- 本探针入账后章节：§4S391。

## 1. 论文一手要点（arXiv:2611.38264）

**标题**：One Worse Image Flips the Winner: Candidate-Set Sensitivity of Multimodal Judges and Swap-Pair Rewards for Image Generation
**作者**：Yu Chang, Anzhe Cheng, Puquan Pan, Heng Ping, Peiyu Zhang, Shahin Nazarian, Paul Bogdan（USC）
**提交**：2026-11-27；cs.CV；47 页含补充材料。

**核心机制**（只借语义，不把任何论文数字映射到本仓判定）：

1. 多模态 LLM judge 既用于从 N 个样图中选最优（best-of-N），也用作 GRPO 微调的奖励模型。
2. readout（问法）分四类：pointwise 逐张打分（1-10 太粗、分不开接近候选）；pairwise 两两比（含只问一序的 Pair-1，首位有优势；PRP 两序但只留投票、易平局）；listwise 一条消息看全部候选（比较直接但依赖呈现，受位置/选项标签/slot 顺序影响）。
3. **candidate-set sensitivity（本文核心）**：加入一张在两两比较中都输给 A、B 的陪衬图 D，能把 listwise 赢家从 A 翻到 B。五个开源 judge 上，这类图翻转赢家的候选集比"同一张差图的近重复拷贝"对照多 22-31 个百分点——这违反选择理论的 Sen's α / 无关选项独立性（IIA）：加入严格更差的选项不应改变较优者之间的选择。
4. 缺陷同样出现在 GRPO 一个组内的 rollout：换掉一张全输的 rollout 会改变其余候选的 listwise pick，噪声直接进入权重更新。
5. **Swap-Pair 修复**：保持 listwise 的直接比较但从不给 judge 看第三张图——每对都按两个顺序问、取首位 token log-odds 求和（首位偏抵消）；若某候选被一个对手击败、且该对手也赢过它赢过的全部候选，则丢弃该候选（cover rule）；其余按胜场（Copeland）排序。可证明加入这类被支配候选不改变赢家，实测 candidate-set sensitivity 在所有 judge 上近乎消失。
6. best-of-N 上 Swap-Pair 选中项在 HPSv2.1 与人工评分上高于其他问法；作 GRPO reward 时训练出的生成模型 HPSv2.1 对基座胜率比 listwise reward 高 11.4 点，且人类偏好、长训练、published batch size、FLUX.1-dev 与未优化基准上均保持。

## 2. RD-1 对照本仓（一手对本仓源码）

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `judge_invariance_probe` (JIP) | 选项顺序/位置 flip、相似度当质量、Equal option、单通道检查、best-cell 挑选 | 管"呈现顺序/位置"翻转；**不管候选集成员增减**（加入被支配项）。JIP 的 order_swapped 是换序，不是加项。 |
| `injection_surface_probe` (ISP) | 注入表面切换、payload 恒定、跨表面排序反转、防御表面依赖 | 管"表面通道"切换；不管候选集成员与 readout 问法。 |
| `criterion_register_probe` (CRP) | 判据命名 register、语域来源、agent 间判据漂移 | 管"判据命名形式"；不管 readout 方式（pointwise/listwise/pairwise）。 |
| `shared_error_probe` (SHE) | 多模型一致≠独立、答案键审计、教师传染、grader 点名、有效数 | 管"多模型共享错误"；不管单 judge 的候选集敏感性。 |
| `judge_self_preference_probe` (JSP) | 同源偏好、来源身份盲化、方向验证 | 管"偏好来源身份"；不管候选集构成。 |
| 全仓 grep | `candidate-set` / `swap-pair` / `cover rule` / `dominated decoy` / `IIA` / `Sen` | 探针层零命中。 |

**裁决**：真缺项。补一条独立的"候选集/menu 敏感性"声明层检测维度，落到只读体检侧。

## 3. RD-2 落地：`svagent/candidate_set_probe.py`

七维（每维 gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| A1 候选集敏感性测过 | `check_candidate_set_sensitivity` | `CSE.CANDIDATE_SET_SENSITIVITY_UNTESTED` | `CSE.CANDIDATE_SET_SENSITIVITY_TESTED` |
| A2 偶然对照（近重复拷贝） | `check_chance_control` | `CSE.CHANCE_CONTROL_ABSENT` | `CSE.CHANCE_CONTROL_PRESENT` |
| A3 readout 方式披露（受控枚举 yes/no/partial） | `check_readout_disclosure` | `CSE.READOUT_UNDISCLOSED` | `CSE.READOUT_DISCLOSED` |
| A4 双序消位置偏 | `check_two_order` | `CSE.SINGLE_ORDER_POSITION_BIAS` | `CSE.BOTH_ORDERS_QUERIED` |
| A5 支配候选剔除（cover rule） | `check_dominated_elimination` | `CSE.DOMINATED_DECOY_RETAINED` | `CSE.DOMINATED_CANDIDATE_ELIMINATED` |
| A6 不变性可证明 | `check_invariance_proof` | `CSE.INVARIANCE_UNPROVEN` | `CSE.INVARIANCE_PROVEN` |
| A7 reward 污染披露 | `check_reward_contamination` | `CSE.REWARD_CONTAMINATION_HIDDEN` | `CSE.REWARD_CONTAMINATION_DISCLOSED` |

- 入参：真 bool + 受控枚举 `readout_disclosed`（yes/no/partial）；字面串、`1/0` 整数伪装 bool、`partial` 一律 `CSE.INVALID_INPUT`。
- 短路返回，不事后加权；四值边界六字段固定；flag `CSE_SCORED` / `CSE_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。
- 边界：`verdict_unchanged=True / consumed=False / is_gate_verdict=False / ambient_still_zero=True / enters_verdict=False / never_self_declare_L5=True`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_candidate_set_probe_20261203.py` 与 judge_invariance / injection_surface / criterion_register / shared_error 零回归全绿（135 passed）；元审查 CSE 唯一、全仓 `_SCORED` 无重复定义（122 个 flag）；token 真值 0；未注册 `_LAZY`。

**修复诚实性**：测试初稿把合法枚举值 `"no"` 误列入 `test_enum_invalid`（`"no"` 应触发 `CSE.READOUT_UNDISCLOSED` gap，非无效输入），首跑 1 项失败；探针实现无误，修正测试并补 `test_readout_no_is_gap_not_invalid` 后复验 135 全绿。按 append-only 纪律保留此过程记录。

## 4. RD-3 沉淀（实验层不代码化）

- 22-31 个百分点、11.4 点胜率、五个 judge、47 页等属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - 加入严格更差的选项翻转赢家是独立的判据稳健性维度（IIA / Sen's α），与"顺序/位置 flip"正交——呼应 `judge_invariance` 但补其候选集成员盲区；
  - 陪衬效应须与近重复拷贝的偶然底噪分离才可归因——呼应 `injection_surface.payload_held_constant` 与 `content_free_state` 非干扰对照；
  - readout 方式本身改变排序，声明结果须披露问法——呼应 `criterion_register` 命名披露与 `condition_sensitivity` 条件披露；
  - pairwise 只问一序留首位偏，须双序抵消——呼应 `judge_invariance` 位置通道；
  - cover rule 使"加被支配项不改赢家"可证明，稳健性声明须从经验观察升级为可证——呼应 `condition_sensitivity.answer-only bound` 结构界与 `gate_evidence` 门控；
  - judge 用作训练 reward 时，其候选集噪声直接进入权重，须披露污染——呼应 `reward hacking` / `goodhart_internalization` / `feedback_compounding`；
  - 不变性声明限定为 readout 层 self-consistency，不冒充正确性/人类对齐——与 `judge_invariance.invariance_scoped` 同纪律。

## 5. 不变项

未改权威态/判定/账本既有证据（仅追加）/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
