# 共享错误独立性幻觉深读报告（2026-12-03 Safari 第七十七轮）

> 一手来源：arXiv 官方 abs 全文。落地只读探针 `svagent/shared_error_probe.py`。
> 纪律见 `SESSION_HANDOFF.md` §4S290 RD-1～RD-5。

## 一、一手取证

**arXiv:2612.02380《Taught Alike, Graded Alike: Why Better Models Make the Same Mistakes》**
Liang Yue / Eric A. Vance；2026-12-01。

- 十二个前沿模型对 MMLU 某题一致反对答案键时，专家或公开来源可裁定的 63 题键全错；
- 17 个开发者的 142 个公开奖励模型错误方式雷同，只相当于 2.6 个独立模型；
- 十三个 grader 给十三组奖励模型排名，冠出十一个不同冠军；
- 共享错误与排名被读成关于模型的事实，实由 key/teacher/grader 造成，一条规律统一三者：
  模型改进、向教师学习、被 grader 汇总时，**独立错误被冲掉、共享偏斜集中**——模型越强，
  它们共享的越多是人为制造的；
- Keys：按专家更正键，前沿模型错误一致度不高于最好的早期模型(0.50 vs 0.51)；
- Teachers：分配 144 个奖励模型教师的实验中，每个 LLM judge 把错误传给其学生，超过同精度
  同长度偏好的安慰剂，30 例中 28 例超过最像它的真实 judge；
- Graders：judge 偏好自己厂商的模型，无 judge 把人票训练的奖励模型排进十三组前五；
- Recusal 只用与该模型无关的 judge 评分（从 judge 自身一致性找出、无需人工标签），把这些模型
  排第一，与人类排序相关从 0.19 升到 0.69；
- 口号：**查 key、回避 teacher、点名 grader**。

## 二、RD-1 对照

`contagion_guard`（跨任务/邻域规范污染）、`judge_panel_agreement`（agreement 依赖 panel）、
`judge_self_preference`（来源身份偏好）、`benchmark_claim`（难≠未知、答案键状态）都不覆盖
"多模型共享错误被当独立证据 + 独立性有效数被高估"。全仓 grep shared error/independent model/
recusal/answer key wrong 探针层无命中。**真缺项。**

## 三、落地七维（SHE）

一致性≠独立证据 / 键错误核查 / teacher 传递审计 / grader 点名（受控枚举）/ recusal 隔离 /
共享偏斜披露 / 独立性有效数估计。gap code 见 `SHE.*`。真 bool + 受控枚举
`independence_claimed`(yes/no/partial)，四值边界固定，flag `SHE_SCORED` 不自封 GREEN。

## 四、验证与沉淀

AST OK；跨 seed 0/1/2/42/random 全 14/14；新测试与 `contagion_guard`/`judge_panel_agreement`/
`benchmark_claim` 零回归全通过；`SHE` 定义唯一、15 码；token 全 0。

沉淀：多模型一致不等于独立证据须估有效数（呼应 `contagion_guard` 共享污染、ranking_integrity）、
一致反对键须先查键（呼应 `benchmark_claim` 答案键状态、`verifier_groundtruth` 真值假设）、
teacher 错误传递须审计（呼应 `feedback_compounding` 反馈累积）、grader 须点名（呼应
`judge_panel_agreement` panel 命名、`judge_self_preference` 厂商偏好）、recusal 隔离共享偏斜
（呼应 `content_free_state` noninterference）、越强越共享人为偏斜须披露（呼应 `monitor_calibration`
判对≠解释）。实验层数字不代码化。

不变：未改权威态/判定/账本证据（仅追加）/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未删仓；三值不变 Ambient 0；权威口径 0.6831 未变；token 真值 0。终局裁定权在用户。
