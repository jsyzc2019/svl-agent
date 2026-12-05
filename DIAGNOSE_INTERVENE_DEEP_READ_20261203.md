# 诊断-干预两次法则深读（2026-12-03 · Safari 狩猎第六轮）

> 承 §4S307。用户“请持续至中午12时”——本轮锁定 arXiv:2610.11655。
> 按 §4S290 RD-1～RD-5，不进判定、不解锁、不自封。

## 0. 一句话结论

arXiv:2610.11655 给出**两次 diagnose-then-intervene**：先按失败成分（process vs content）选干预手段，再读"被接受的编辑改了什么"决定保留哪些增益；并用 placebo adapter（答案打乱训练）跌破 base 的阴性对照证明"不是随便训点什么都能涨"。本仓 `component_attribution` 只归因失败到组件，不含"按类型选干预 + 安慰剂证伪"。已落 `diagnose_intervene_probe.py`（5 维、selfcheck 13/13、跨 5 seed 稳定）。

## 1. 证据分级

| 来源 | 级别 | 取证 | 采信 |
|---|---|---|---|
| arXiv:2610.11655 摘要 | **S1 一手摘要** | 官方 abs 全文（21 页/7 图/15 表） | 两次法则、失败二分、placebo 对照、机制结论 |
| RSI 清单 | S2 线索 | 发现入口 | 只提供 ID |

> 本轮只取一手摘要（HTML 正文未抓，避免超时后臆造）；性能数字（0.16→0.30、+0.13、+0.09）**不进判定**（KB-RSI07）。

## 2. 高价值机制（RD-1）

1. **失败成分标注**：按 first signal that fires 给失败轨迹打标——process failures（blocked calls / loops / exhausted step budgets）vs content failures（交付了但计划差）。
2. **第一次法则**：process failures 由 harness 演化修复；content failures 才是训练权重的事。
3. **第二次法则**：读"被接受的编辑改了什么"，决定哪些 harness 增益可 train-in 进权重。
4. **placebo 阴性对照**：用答案打乱的轨迹训练 adapter，结果跌破 base model——证明增益必须对应真实失败成分，不是任意干预都有收益。
5. **范畴边界**：本仓冻结权重、只改判据/harness，故"训练权重"那半范畴外（RD-3）；通用语义（诊断→选对干预→证伪非安慰剂）适用于本仓。

## 3. 与本仓逐条对照（RD-1 → 分流）

| 他方机制 | 本仓现状 | 判定 | 处置 |
|---|---|---|---|
| 失败成分二分（process/content） | `component_attribution` 归因到 Prompt/Memory/Skill/Harness，非 process/content | 真缺项 | RD-2 → D1 |
| process 失败→harness/判据修复 | 本仓改判据范式的隐含做法，无显式分类 | 真缺项 | RD-2 → D2 |
| content 失败→承认非 harness 能补 | 无（易拿判据硬凑能力） | 真缺项 | RD-2 → D3 |
| 第二次诊断：读编辑改了什么 | 无 | 真缺项 | RD-2 → D4 |
| placebo 阴性对照 | 无 | 真缺项 | RD-2 → D5 |
| 训练权重/ LoRA internalize | 本仓冻结权重、只改判据 | 范畴外 | RD-3，不代码化 |
| 失败归因到组件 | `component_attribution` 已实现 | 已覆盖 | RD-3，不重造 |

**去重**：`component_attribution` / `gain_attribution_probe` 均无 D1–D5 语义（失败类型二分 + 干预匹配 + 二次诊断 + 安慰剂对照），新探针非重复。

## 4. RD-2 落地：`svagent/diagnose_intervene_probe.py`

| 维度 | 函数 | 检出反例 → code |
|---|---|---|
| D1 失败成分 | `check_failure_composition` | 不分 process/content 就统一干预 → `COMPOSITION_UNREAD` |
| D2 process→harness | `check_process_to_harness` | process 失败用错手段 → `PROCESS_MISMATCH` |
| D3 content 承认 | `check_content_acknowledged` | content 失败也声称靠判据解决 → `CONTENT_OVERCLAIMED` |
| D4 二次诊断 | `check_edits_read` | 不知编辑改了什么就全盘采纳 → `EDITS_UNREAD` |
| D5 安慰剂对照 | `check_placebo_control` | 无阴性对照 → `PLACEBO_MISSING`；安慰剂反超 base → `PLACEBO_NOT_BELOW_BASE` |

纪律：受控枚举 + 真 bool，字面串/整数伪装/partial 一律 `DIP.INVALID_INPUT`；短路不加权；中文锚点 `_A` 集中；四值边界固定；`DIP_SCORED` 不自封 GREEN；无 `all_passed`。

**验收**：selfcheck 13/13；跨 5 seed 全稳；`tests/test_diagnose_intervene_probe_20261203.py` 18 passed；相关既有（component_attribution/falsification_gated_memory/gain_attribution）合计 **90 passed 零回归**；token 真值 0；未注册 `_LAZY`。

## 5. RD-3 沉淀（不进判定）

1. **诊断先于干预**：本仓每轮"发现弱项→代码化探针"要先问这是 process 失败（流程/门禁缺失，可用探针拦）还是 content 失败（能力/证据不足，探针补不了）——后者不该靠堆探针硬凑。
2. **安慰剂对照是必要的证伪**：论文用打乱答案的 adapter 证明增益真实；本仓"新增探针全绿"也需问：如果换个无关的假探针，selfcheck 是不是也全绿？若也全绿，说明 selfcheck 没在测真东西。
3. **二次诊断**：采纳一个改动后要读它到底改了什么，而不是"测试过了就全收"——与 §4S306 增益归因互补。
4. **权重训练范畴外**：本仓冻结权重的纪律决定了"train-in"那半不适用，记录边界即可。

## 6. 边界

未动权威态/判定/账本证据、未解锁 GATED、未注册 `_LAZY`、未改被评 judge、不自封 L3/L5、未开 WMA、未删仓；三值不变、Ambient=0、权威口径 0.6831 未变、token 真值 0 未驻留。终局裁定权在用户。
