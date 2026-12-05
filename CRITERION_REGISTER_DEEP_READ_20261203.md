# 判据命名/register 敏感性深读报告（2026-12-03 Safari 第七十四轮）

> 一手来源：arXiv 官方 abs 全文。落地只读探针 `svagent/criterion_register_probe.py`。
> 纪律见 `SESSION_HANDOFF.md` §4S290 RD-1～RD-5。

## 一、一手取证

**arXiv:2612.00597《One Construct, Many Names: Synonyms Yield Divergent LLM Judgements》**
Alexander Spangher / Daniel E. Ho / Sanmi Koyejo / Diyi Yang；2026-12-01。

- LLM judge 由 prompts/constitutions/rubrics 引导，规范性判据可用不同方言/格式/语域编码；
- 评估词库大规模分析：11 创意领域、53,413 判据、跨约公元前 350 年到当代文本；
- 发现(1) 语域(formality)因来源而异：社区自写规则比机构判据更不正式；
- 发现(2) 被要求命名判据的 LLM 在所有模型都说机构级或更高语域——一个 LLM 给另一个写
  prompt 时判据更多以正式语域到达；
- 发现(3) **命名选择改变 judge 测什么**：只换 register 变体的名字会扰动 judge 排序，而保持
  名字不变只改写整段周边 prompt 却不扰动；
- 结论：agent 指示另一个 agent 时选择的 register 可测量地改变其行为。

## 二、RD-1 对照

`judge_invariance`（顺序/位置、相似度当质量）、`criteria_alignment`（判据来源、暴露膨胀）、
`structural_bias`（答案长度等表面特征）都不覆盖"同一构念换名字"导致的判据漂移。
全仓 grep naming choice/register variant/synonym/one construct 探针层无命中。**真缺项。**

## 三、落地七维（CRP）

命名敏感性测过 / 名字换而上下文固定 / 改写对照 / register 来源披露（受控枚举）/
agent 间判据漂移 / 语境保持 / 单构念多形式声明。gap code 见 `CRP.*`。真 bool + 受控枚举
`register_disclosed`(yes/no/partial)，四值边界固定，flag `CRP_SCORED` 不自封 GREEN。

## 四、验证与沉淀

AST OK；跨 seed 0/1/2/42/random 全 14/14；新测试与 `judge_invariance`/`criteria_alignment` 零回归全通过；
`CRP` 定义唯一、15 码；token 全 0。

沉淀：命名选择是独立于措辞的判据漂移源（呼应 `judge_invariance`）、须换名+固定上下文才可归因
（呼应 `perception_routine` 双通道编辑）、agent 间判据传递须查 register 漂移（呼应 `contagion_guard`）、
同一构念多表面形式须声明（呼应 `cot_evidence_chain` 三要素）。实验层数字不代码化。

不变：未改权威态/判定/账本证据（仅追加）/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未删仓；三值不变 Ambient 0；权威口径 0.6831 未变；token 真值 0。终局裁定权在用户。
