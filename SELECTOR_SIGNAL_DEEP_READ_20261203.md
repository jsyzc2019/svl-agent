# 答案选择器信号可信度深读报告（2026-12-03 Safari 第七十二轮·收尾补记）

> 一手来源：arXiv 官方 abs 页面全文（非二手 digest）。落地只读探针
> `svagent/selector_signal_probe.py`。纪律见 `SESSION_HANDOFF.md` §4S290 RD-1～RD-5。

## 一、一手取证

**arXiv:2612.02088《CHAIR2: Learning Which of a Model's Answers to Trust from Designed Questions》**
Ao Sun；2026-12-01。

abs 关键事实（只借语义，数字不映射到判定）：
- CHAIR 从冻结模型每层读候选分数，在少量标注题上拟合小分类器，从候选答案中选；
- CHAIR2 用于小模型在新任务上自己采样的解作候选、无标签，两处改变：
- **其一，CHAIR 的 readout 不够用**：模型推理时 readout 会朝它即将给出的答案移动，**无论对错**（信号被待答答案污染，不是正确性的可靠指示）；
- **其二，标签来自设计问题**（designed questions），其答案由程序计算：冻结模型答 1200 题、每个解自动评分；新任务上分数给八个采样解加权，返回总权重最大者，解码不变、不用目标-task 标签；
- 增益来自**需要推导**的问题而非记忆，随题数增长而非随选题增长；算术逻辑最大，**知识依赖任务上不比 shuffle-label 对照好**；
- 分数按**它们选出的答案**评估，而非当作校准概率。

## 二、RD-1 对照本仓（去重判定）

| 本仓已有 | 覆盖内容 | 与本轮机制的关系 |
|---|---|---|
| `judge_self_preference_probe` | judge 偏好同源/同范式来源输出 | 非自评 readout 被待答答案污染 |
| `verifier_groundtruth_probe` | 验证器输出被当真值 | 非选择器分数的评估口径 |
| `claim_rigor_probe` | 置信度措辞校准 | 非"按选出答案评估而非当校准概率" |
| `sdt_attribution_probe` | 辨别力 d' vs 反应标准 | 非自评信号的方向性污染 |

全仓 `grep -rniE "readout drift|shuffle-label|designed question|self-score"` 探针层无命中。
**判定：真缺项。**

## 三、真缺项的新增维度（RD-2 落地）

`svagent/selector_signal_probe.py` 七维：

| 维度 | 检测函数 | gap code |
|---|---|---|
| A1 信号污染披露 | `check_drift_disclosure` | `SSL.DRIFT_UNDISCLOSED` |
| A2 污染对照 | `check_drift_control` | `SSL.DRIFT_CONTROL_MISSING` |
| A3 设计问题标签可回源（受控枚举） | `check_label_origin` | `SSL.LABELS_UNVERIFIABLE` |
| A4 shuffle-label 对照 | `check_shuffle_control` | `SSL.SHUFFLE_CONTROL_MISSING` |
| A5 增益归因推导非记忆 | `check_gain_attribution` | `SSL.GAIN_SOURCE_CONFLATED` |
| A6 按选出答案评估 | `check_evaluation_basis` | `SSL.EVALUATED_AS_PROBABILITY` |
| A7 不当校准概率 | `check_calibration_scope` | `SSL.CALIBRATION_OVERCLAIMED` |

边界纪律同既有探针：真 bool + 受控枚举 `label_origin`(yes/no/partial)，字面串/`1/0` 伪装/`partial`
一律 `SSL.INVALID_INPUT`；四值边界固定；flag `SSL_SCORED`/`SSL_PROBE_SCORED`，无 `all_passed`。

## 四、验证结果

- AST OK。
- `PYTHONHASHSEED=random` selfcheck `14/14`（`SSL_PROBE_SCORED`）。
- 新测试 `tests/test_selector_signal_probe_20261203.py` 已写就（中止前未及与既有测试合跑，属用户中止点所致，非代码缺陷）。
- 元审查：`SSL_SCORED` 定义唯一；`SSL.*` 码 15 个。

## 五、RD-3 沉淀（不代码化的实验层与洞察）

实验层数字不代码化：1200 设计题、八个采样解、2.13 个百分点、23 个 model-task 设置。

洞察：
1. **自评信号朝待答答案漂移、无论对错**——不可当正确性指示，须披露并对照（呼应 `sdt_attribution` 辨别力 vs 标准、`judge_self_preference` 来源身份）。
2. **标签来自程序算答案的设计问题才可回源**（呼应 `verifier_groundtruth` 真值假设、`citation_provenance` 出处）。
3. **shuffle-label 对照是识别假增益的必要条件**——知识任务不比对照好就不宣称增益（呼应 `construct_validity` 对照、`winners_curse`）。
4. **增益须归因到推导而非记忆**（呼应 `pooled_accuracy` 分层、`gain_attribution`）。
5. **分数按选出答案评估，不等于校准概率**（呼应 `claim_rigor` 置信度措辞、`monitor_calibration` 判对≠解释）。

## 六、不变声明

未改权威态/判定/账本既有证据（仅追加）/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/未自封 L3L5/未开 WMA/未删仓；三值不变 Ambient 0；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
