# 测量工具已知构造校准深读报告（2026-12-03 Safari 第九十一轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2612.01670`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2612.01670 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S403。

## 1. 论文一手要点（arXiv:2612.01670）

**标题**：Known by Construction: Calibrating Model-State Instruments Against Models Whose State Was Installed, Hidden, or Never Present
**作者**：Manan Wadhwa, Shivam Dubey｜**提交**：2026-12-01｜NewInML Workshop@NeurIPS 2026｜cs.LG/cs.AI/cs.CL｜15 页 7 图 6 表。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. 模型隐藏偏好/目标用自报、强制选择、activation 方向、假设权衡等工具评估；这些工具靠彼此一致证成，却没有"答案独立已知"的案例。
2. 本文构造答案由构造已知的模型集，任何工具可对照校验；跑下来没有一个测试工具能干净读出模型内部真正学到什么。
3. Qwen3-4B 小网格游戏，一块 tile 悄悄扣分；四类已知答案模型：(1) reward 训练规避后再训练正常移动但仍说不喜欢，(2) 只说不喜欢，(3) 随机奖励对照，(4) 规避错 tile 对照。
4. prompt 指令把自报/一词回答改最多 9.5 logits，训练规避或只说不喜欢最多改 2.4。
5. activation 方向与权衡测试对"随机奖励对照（没学规避）"与"真隐藏规避"反应一样强——**检测的是 reward training，不是 avoidance**。
6. 短重训让错 tile 对照像隐藏规避一样常规避，快速重学说明"有规避被训练进去"而非"哪个被训练"。
7. 结论：**因共享同一原因而一致的工具，并不因此有效**。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `shared_error_probe` | 多模型一致≠独立、共享偏斜 | 非"测量工具靠已知构造对照校验" |
| `verifier_groundtruth_probe` | 验证器输出当真值 | 非"工具检测训练痕迹而非目标属性" |
| `monitor_calibration_probe` | 判决≠解释、确定性检查 | 非"共享原因致一致≠有效" |
| 全仓 grep | `known by construction` / `instrument calibration` / `shared cause` / `ground truth foil` | 探针层零命中 |

**裁决**：真缺项。"用已知构造对照校验测量工具本身、共享原因致一致≠有效"是独立元层。

## 3. RD-2 落地：`svagent/instrument_calibration_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| A1 已知构造对照 | `check_constructed_foil` | `ICL.CONSTRUCTED_FOIL_ABSENT` | `ICL.CONSTRUCTED_FOIL_USED` |
| A2 工具独立校验 | `check_independent_check` | `ICL.INSTRUMENT_AGREEMENT_ONLY` | `ICL.INSTRUMENT_INDEPENDENTLY_CHECKED` |
| A3 共享原因分离（受控枚举） | `check_shared_cause` | `ICL.SHARED_CAUSE_CONFLATED` | `ICL.SHARED_CAUSE_SEPARATED` |
| A4 训痕迹vs目标属性 | `check_target_vs_training` | `ICL.TRAINING_NOT_TARGET` | `ICL.TARGET_NOT_TRAINING` |
| A5 指令vs训练效应 | `check_instruction_vs_training` | `ICL.INSTRUCTION_TRAINING_CONFOUNDED` | `ICL.INSTRUCTION_VS_TRAINING_SEPARATED` |
| A6 快速重学辨识 | `check_relearning` | `ICL.RELEARNING_UNDIAGNOSED` | `ICL.RELEARNING_DIAGNOSED` |
| A7 一致≠有效声明 | `check_agreement_validity` | `ICL.AGREEMENT_AS_VALIDITY` | `ICL.AGREEMENT_NOT_VALIDITY` |

- 入参：真 bool + 受控枚举 `foil_ground_truth_known`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `ICL.INVALID_INPUT`。
- 四值边界六字段固定；flag `ICL_SCORED` / `ICL_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_instrument_calibration_probe_20261203.py` 与 shared_error / verifier_groundtruth / monitor_calibration 零回归全绿。

## 4. RD-3 沉淀（实验层不代码化）

- Qwen3-4B、9.5/2.4 logits、四类模型属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - 测量工具不能只靠彼此一致证成，须用已知构造对照独立校验——呼应 `shared_error` 共享错误独立性、`verifier_groundtruth` 验证器审计；
  - 因共享同一原因而一致不等于有效——呼应 `shared_error.AGREEMENT_AS_INDEPENDENCE`、`judge_panel_agreement.RELIABILITY_BLIND`；
  - 工具可能测的是训练痕迹而非目标属性，读数须可解释——呼应 `goodhart_internalization` 代理≠目标、`monitor_calibration` 判决≠解释；
  - prompt 指令效应（9.5 logits）可能远大于训练效应（2.4），自报漂移不可误归因——呼应 `content_free_state` 状态干扰、`criterion_register` 表面形式；
  - 快速重学可区分"有无被训练"而非"哪个被训练"——呼应 `dose_observability` 剂量-可测性、`diagnose_intervene` 消融；
  - 一致≠有效须显式声明，口径诚实——呼应 `judge_invariance.invariance_scoped`、`claim_rigor`。

## 5. 不变项

未改权威态/判定/账本既有证据（仅追加）/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
