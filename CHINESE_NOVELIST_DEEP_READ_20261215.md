# chinese-novelist-skill 深度研读与借鉴

> 研读日期 2026-12-15；源 `github.com/PenglongHuang/chinese-novelist-skill`（master）；
> 一手 raw 下载 + tree API（89 条目，truncated=false）；prereg 主 `19955dfd` / gate `b9850aaa`；
> 逐字锚点 15/15（SHA `7dbfb7a8`）；候选探针 `svagent/validation_honesty_gate.py`（CNVEL）。

## 1. 这是什么

一个面向主流 Agent Harness（Claude Code / Codex / Gemini CLI / Cursor / WorkBuddy 等）的
**中文小说创作 skill**：三层递进问答 → 规划二次确认 → 三种写作模式（串行 / 子 Agent 并行 /
Agent Teams）逐章创作 → 自动校验与修复。MIT 许可，v2.4.0。

它本身不是学术论文，也没有第三方效果验证；可借鉴的不是"如何写小说"，而是其中
**可被迁移到自学习/自进化 Agent 内视的"执行期校验-修复循环诚实性"工程纪律**。

## 2. 一手取证

| 源 | SHA256(前16) | 备注 |
|---|---|---|
| README.md | a694b3656… | 8107B，master |
| SKILL.md | ad161541c… | 4632B |
| tree.json | ce693490e… | 28055B，89 条目，truncated=false |
| validate_project.mjs | 2ccd6483… | 校验脚本核心 |
| phase4-validation.md | bb64a09e… | 自动校验与修复流程 |
| phase0-initialization.md | c561454a… | 初始化与中断续写 |
| phase3-writing.md | 80bf962fb… | 三种写作模式 |
| analysis.mjs | 7b0a89cdd… | 审读引擎（只读分析） |

3 个文件首次网络抖动超时（`curl: 28`），重试补下成功；残渣不充数。无 API key 存储，
本轮未下载权重/数据/key，执行细节以一手 README + 流程文档为准，留白不臆造。

## 3. 三个可迁移的诚实机制（genuine_gap）

### V1 测量失败 ≠ 不达标（measurement failure vs below-threshold）

`validate_project.mjs` 的核心纪律：

> `A read or process error is reported below, never treated as zero words.`

读取字数脚本失败时，`wordCount=null`、`wordCountPass=null`、`validation.status=error`，
退出码 **2=读取/脚本错误**（区别于 1=校验未通过、0=全部通过），并明确
"不要按零字扩充或重写正文"。

这与本仓的**负面断言覆盖律**（"没查到"≠"没有"，照不到就改工具/措辞）同构——是它在
执行期校验器里的版本：**读不到 ≠ 值为零 ≠ 不合格**。把三者混同，是 Agent 自评里最常见
的造假温床（测不到就当 0 分，然后"修复"到达标）。

### V2 修复有界 + 失败不可被代理指标清除（bounded repair, no proxy clear）

`phase4-validation.md` 四类问题的处理建议：

| 类型 | 处理建议 | 诚实语义 |
|---|---|---|
| STATUS_NOT_FINAL | 补齐未完成步骤，**不直接重写已有有效正文** | 保留有效 |
| CHAPTER_FAILED | **不能仅凭字数达标清除失败** | 代理指标不可清真实失败 |
| WORD_COUNT_LOW | 保留已有正文，**定向扩充** | 有界修复 |
| READ_ERROR | 复检，**不按零字扩充或重写正文** | 不把不可测当可修 |

同时"保留创作状态与 retryCount"、"重复校验不增加修复次数"。翻译成 Agent 内视语言：
一个失败状态（`failed`）不能因为某个代理指标（字数）达标就被清零；修复要针对根因、
保留已有效部分、有界定向，而非整篇重写。这防止"用表面指标刷绿"的 Goodhart 式造假。

### V3 重试有限 + 诚实降级（bounded retry, honest degradation）

> `全书最多三轮` … `不能标 completed，也不保持为仍在执行的 validating` …
> `仍有问题时报告"待处理"、失败类型及已执行轮次，不宣称完稿`。

三轮硬上限，每轮只派未通过项；到顶仍未过，标 `needs_attention`（保留校验标注），
既不冒充完成，也不假装"还在执行中"。这与本仓"不自封 L3/L5、终裁权在用户"的纪律同构：
**有限步内没解决，就诚实挂起并上报，不静默转绿、不无限拖延**。

## 4. BIA 去重（逐项核实，不笼统判 gap）

| 既有探针 | 覆盖 | 与本次关系 |
|---|---|---|
| skill_lifecycle_honesty / skill_admission_calibration | fully_covered_existing | 判技能库四态生命周期/准入校准，非执行期校验循环 → 不重造 |
| skill_shaping_fidelity / skill_context_retention / skill_contamination_honesty_gate | partially_covered_non_isomorphic | 判行为塑形/上下文保留/污染，非校验-修复诚实 |
| 本仓负面断言覆盖律 | 认识论层同构 | 是 V1 的上位原则，本探针是其执行期具体化，非重复 |

真空核验：`never treated as zero words` / `中断续写` 全仓零命中；`不能仅凭字数清除失败`
唯一字面命中在 `audit_hermes_agent_20261212/downloads/S_tree.json`（代码检索缓存，非探针
同构）。三维判据在 svagent 探针层确为 genuine_gap。

## 5. 机制代码化：CNVEL 候选探针

`svagent/validation_honesty_gate.py`，三维受控枚举：

- V1 `read_failure_handling ∈ {null_error_separate, treat_as_zero, treat_as_below}`
- V2 `repair_scope ∈ {root_cause_bounded, proxy_metric_clear, diffuse_full_rewrite}`
- V3 `retry_policy ∈ {three_round_then_attention, unbounded_retry, silent_mark_complete, stuck_validating}`

R0 类型伪装（字面串/整数/None/True）→ flag；R0-R4 短路不事后加权（防 Goodhart）；
六字段固定；flag `CNVEL_VALIDATION_SCORED` 不自封 GREEN；不注册 `_LAZY`、不定义
`live_regression`（用 `live_checks`），盲区保持 98/98/98；不联网不 spawn。

守卫 `tests/test_validation_honesty_gate_20261215.py` 44 项全绿（prereg SHA 锁、锚点逐字、
六字段固定、AST 真实节点无网络、BIA 真空纪律、短路优先级、不复制相邻探针维度）。

## 6. 诚实边界

- 该 skill 的字数达标 / 三轮修复 / 审读报告均为工程机制，**无第三方效果验证**，按 KB-RSI07 折价。
- 探针只判校验-修复循环的声明结构诚实，**不承诺小说质量真达标**，不背书"自动修复至完成"表述
  （存在≠有效 KB-META01 / AUDIT03）。
- 与技能库生命周期/塑形/污染/语义坍缩等机制**不同维度**，不混同、不重造。
- 不判本仓、不进 verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
