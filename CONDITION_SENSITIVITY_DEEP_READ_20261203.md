# 判据条件敏感性深读报告（2026-12-03 Safari 第七十四轮）

> 一手来源：arXiv 官方 abs 全文。落地只读探针 `svagent/condition_sensitivity_probe.py`。
> 纪律见 `SESSION_HANDOFF.md` §4S290 RD-1～RD-5。

## 一、一手取证

**arXiv:2612.00605《When the Question Changes the Grade: A Paired Benchmark and an
Empirical Audit of Mathematical Answer Verifiers》**
Feilian Huang / Yujia Liu；2026-12-01。

- 一个数学答案可满足问题的一个版本而不满足另一版本，即便参考答案与候选答案固定；
- 七个任务族 84 个"条件翻转对"评估四个 learned judge，也固定问题变候选；
- **answer-only bound**：确定性二值 judge 只看(reference,candidate)，flip pair 两次预测必然相同，
  而 gold 标签不同——每对恰好一个对、无一对全对、弃答不能改善；judge 必须收到条件信息才能超过该界；
- Qwen3-4B 在 84 对中 77 对给有效候选更高 Yes-minus-No，但默认阈值只 30 对判对两边；其他六族选的阈值升到 34；
- 853 条归档响应审计中代数解析器接受两个差 48 的十六进制数；按请求进制比较纠正 discovery split 五个判定；
- 结论：区分三种被聚合准确率掩盖的能力——检测需求变化、在决策阈值上行动、解释被评的数学对象。

## 二、RD-1 对照

`pooled_accuracy`（聚合掩盖子集）、`construct_validity`（标签混淆/生成器 swap）、
`sdt_attribution`（辨别力 vs 标准）、`verifier_groundtruth`（验证器当真值）都不覆盖
"答案固定而条件变导致判定翻转 + answer-only 结构界 + 三能力分离"。
全仓 grep answer-only bound/condition-changing/flip pair/decision threshold 探针层无命中。**真缺项。**

## 三、落地七维（CSV）

条件信息给到 / 翻转对检测 / 阈值行为审计 / 对象解释核验 / answer-only 界披露（受控枚举）/
聚合三能力分离 / 跨族阈值泛化。gap code 见 `CSV.*`。真 bool + 受控枚举
`condition_provided`(yes/no/partial)，四值边界固定，flag `CSV_SCORED` 不自封 GREEN。

## 四、验证与沉淀

AST OK；跨 seed 0/1/2/42/random 全 14/14；新测试与 `pooled_accuracy`/`construct_validity`/
`sdt_attribution` 零回归全通过；`CSV` 定义唯一、15 码；token 全 0。

沉淀：只看答案的 judge 被结构界锁死须给条件信息（呼应 `construct_validity` 对照）、需求变化检测须
翻转对证（呼应 `judge_invariance` flip）、排序分高不等于阈值判对须审阈值（呼应 `sdt_attribution` 标准）、
被评对象须按请求语义解释（呼应 `tool_failure_fabrication` 回源）、三能力须分离不被聚合准确率压平
（呼应 `pooled_accuracy` 分层）、阈值跨族泛化须验（呼应 `distribution_estimand` 外推）。实验层数字不代码化。

不变：未改权威态/判定/账本证据（仅追加）/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未删仓；三值不变 Ambient 0；权威口径 0.6831 未变；token 真值 0。终局裁定权在用户。
