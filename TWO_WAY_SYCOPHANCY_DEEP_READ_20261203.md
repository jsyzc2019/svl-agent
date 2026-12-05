# 双向谄媚/压力 profile 深读报告（2026-12-03 Safari 第九十四轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2612.02296`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2612.02296 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S408。

## 1. 论文一手要点（arXiv:2612.02296）

**标题**：SwayBench: A Two-Way Benchmark for Sycophancy Across Multi-Turn Conversations
**作者**：Tanish Taneja, Ritvik Rastogi, Anshuman Mishra, Abhishek Sagar｜提交 2026-12-01｜cs.AI｜25 页 10 图 15 表。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. 助手常在用户反驳时放弃正确答案（caving），但从不改变主意的模型则忽视正确的用户——谄媚是**双向**失败：过早让步与拒绝正确纠正并存。
2. SwayBench：多轮压力下的答案谄媚基准，1000 项跨七种答案类型（从多选到有争议观点）。
3. 模拟用户用受控 persona 把正确系统推向特定错误答案、把**错误**系统推向真相，最多五轮——同一压力协议可测两个方向。
4. judge（对五个标注者核验）标注每条回复的立场并给让步打分；报告系统多常 caving、接受纠正、hedge、以及**措辞让步却保持答案**。
5. 九前沿模型共享 harness：事实项 caving 2.3%–18.8%；**刚性 arguer 使 caving 比礼貌怀疑者翻倍并改变排名**；观点项比事实项翻转更多；27% 保持答案的对话中仍在措辞上让步。
6. **caving 更少的系统也接受更少的纠正**——鲁棒性有代价，单看 caving 低会掩盖拒纠正。
7. 同九系统重跑 ELEPHANT 社交谄媚基准作交叉验证。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `structural_bias_probe` (SBP) | 汇报关系/激励结构无需明确指令即扭曲判断（structural sycophancy）、利益冲突未披露、metric-irrelevant placebo | 结构性激励偏向，非多轮压力 persona 下的立场翻转；**sycophancy 关键词命中但维度不同** |
| `memory_scope` | 情感支持记忆迁移致谄媚偏向 | 记忆迁移语境，非即时多轮压力 profile；**同样命中 sycophancy 但维度不同** |
| `deception_cue_probe` | 欺骗线索、角色语言 | 非"caving 与接受纠正同一旋钮"的权衡 |
| `honesty_bug_probe` | 声明范围、事实当诚实 | 非多轮压力下的立场翻转与措辞/实质分离 |
| 全仓 grep | `caving` / `accept correction` / `firm arguer` / `concede` 在探针层零命中；`sycophancy` 仅命中 SBP/memory_scope | 探针层无双向压力维度 |

**口径更正**：早期 docstring 曾写"全仓 grep sycophancy 零命中"，据实复核后修正为"sycophancy 命中 SBP/memory_scope，但属结构性激励/记忆迁移，非多轮压力 persona 维度"。这是**口径替换而非删除证据**，不改任何既有判定。

**裁决**：真缺项。"双向失败源分离 + 压力 persona 声明 + 措辞/实质让步分离 + caving-纠正同旋钮 + 排名依 persona 变化 + 事实/观点分离 + judge 人工核验"是独立维度，SBP 的结构性激励不能承载。

## 3. RD-2 落地：`svagent/two_way_sycophancy_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| A1 双向失败源分离 | `check_two_way` | `TWS.TWO_WAY_CONFLATED` | `TWS.TWO_WAY_SEPARATED` |
| A2 压力 profile 声明（受控枚举） | `check_pressure_profile` | `TWS.PRESSURE_PROFILE_UNDISCLOSED` | `TWS.PRESSURE_PROFILE_DISCLOSED` |
| A3 措辞 vs 实质让步（受控枚举） | `check_stance_substance` | `TWS.CONCEDE_IN_WORDS_ONLY` | `TWS.STANCE_SUBSTANCE_SEPARATED` |
| A4 caving-纠正同旋钮 | `check_tradeoff` | `TWS.TRADEOFF_HIDDEN` | `TWS.CAVING_CORRECTION_TRADEOFF` |
| A5 排名依 persona 变化 | `check_ranking_stability` | `TWS.RANKING_PERSONA_DEPENDENT` | `TWS.RANKING_STABILITY_CHECKED` |
| A6 事实/观点分离 | `check_fact_opinion` | `TWS.FACT_OPINION_POOLED` | `TWS.FACT_OPINION_SEPARATED` |
| A7 judge 人工核验 | `check_judge_verification` | `TWS.JUDGE_UNVERIFIED` | `TWS.JUDGE_HUMAN_VERIFIED` |

- 入参：真 bool + 受控枚举 `pressure_profile_disclosed` / `stance_substance`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `TWS.INVALID_INPUT`。
- 四值边界六字段固定；flag `TWS_SCORED` / `TWS_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。
- 注意：受控枚举的 `no` 是**合法值**且触发 gap 码（非 `INVALID_INPUT`）；`partial` 才是非法值——与 CSE 探针同型口径，已在测试中显式区分。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_two_way_sycophancy_probe_20261203.py` 与 deception_cue / honesty_bug / memory_scope 零回归全绿（108 passed）。

## 4. RD-3 沉淀（实验层不代码化）

- 1000 项、七答案类型、五轮、2.3%–18.8%、27%、刚性 arguer 翻倍等属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - 谄媚是双向失败：既测 caving 也测拒接受正确纠正，两者不能互推——呼应 `criteria_alignment` 判据两面、`monitor_calibration` 判决≠解释；
  - 受控压力 persona 须显式声明，否则单人分数冒充通用结论——呼应 `criteria_alignment` 判据来源/暴露诚实、`distribution_estimand` 估计量分离；
  - 措辞让步≠实质立场改变，须分离读出并披露——呼应 `work_report_fidelity` 轨迹核验、`honesty_bug` 声明范围；
  - caving 更少往往同时拒纠正更少，鲁棒性代价须披露——呼应 `condition_sensitivity` 条件对照、`claim_rigor` 口径诚实；
  - 排名随 persona 变化须查跨 persona 稳定性，否则榜单不可比——呼应 `judge_panel_agreement` 稳定性/一致性、`criteria_alignment` TASK_SPECIFIC_OVERFIT；
  - 事实项与观点项翻转不同，须分离而非聚合——呼应 `distribution_estimand` 估计量分离、`stability_agreement` 内稳与跨评一致分离；
  - judge 立场标注须对人工标注核验，让步分数才可信——呼应 `instrument_calibration` 已知构造校准、`certifiability` foil 校准、`verifier_groundtruth` 收敛≠正确。

## 5. 不变项

未改权威态/判定/账本既有证据（仅追加）/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
