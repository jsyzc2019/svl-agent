# verdict-rationale 层级掩盖深读报告（2026-12-03 Safari 第八十轮）

> 一手来源：arXiv 官方 abs 全文。落地只读探针 `svagent/verdict_rationale_gap_probe.py`。
> 纪律见 `SESSION_HANDOFF.md` §4S290 RD-1～RD-5。

## 一、一手取证

**arXiv:2612.00409《Source Exclusion and Datamarking in Scientific Claim Verification
under Prompt Injection》**
Kainan Zhou / Janet Sung / Lu Yi / Zhaoyi Li / Hang Xiao；2026-11-30；BigData 2026。

- 问题：事实验证器是否会在相关摘要仍在视野内时丢失结论的证据？
- 20 条 SciFact claim，固定两摘要、变化第三个程序性 note；Qwen3-8B 对 15 条给出正确 verdict 和完整标注 rationale；
- 直接排除 note 致目标来源遗漏、15 条中 11 条错判；加安全警告降到 6；标记所有来源文本并加系统指引降到 5 和 1；组合 note 下六条原始失败全消但另一条失败；
- **clean verdict 不变，即使一个正确答案失去完整 rationale、另一个获得**；
- 160 次验证调用中六条截断响应都在关闭推理块前耗尽输出预算；
- BM25 在 100 条额外 clean claim 中 82 条把完整 rationale 排进前三句；在 11 条直接-note 失败中的 10 条 clean packet 也排进前三——验证器后来省略的来源，其支撑段落本就容易定位。

## 二、RD-1 对照

`citation_provenance`（引文出处错配）、`cot_evidence_chain`（属性分离）、
`trustworthiness_accuracy`（证据完整性）、`tool_failure_fabrication`（失败回源）都不覆盖
"verdict 正确却掩盖 rationale 静默丢失"这一**层级掩盖**维度。全仓 grep verdict rationale/
source exclusion/rationale truncated/datamark 探针层无命中。**真缺项。**

## 三、落地七维（VRG）

verdict-rationale 分离审计 / 来源遗漏核查 / 证据在视野仍丢失（受控枚举）/ 输出预算截断披露 /
定位可得性对照 / 组合修复副作用 / 安全警告有效性。gap code 见 `VRG.*`。真 bool + 受控枚举
`evidence_in_view`(yes/no/partial)，四值边界固定，flag `VRG_SCORED` 不自封 GREEN。

## 四、验证与修复诚实性

初稿 selfcheck 13/14：`audit_clean` 失败，根因 A3 的 `_GOOD_CODES` 误列 gap code
`EVIDENCE_LOSS_CONFIRMED` 为 good，而 clean 应为 `EVIDENCE_LOSS_IGNORED`（证据不在视野或未丢失）。
修正 `_GOOD_CODES` 后跨 seed 0/1/2/42/random 全 14/14，新测试与 `citation_provenance`/
`cot_evidence_chain`/`trustworthiness_accuracy` 零回归全通过，`VRG` 定义唯一、15 码，token 全 0。

## 五、RD-3 沉淀

实验层数字不代码化：20 claim、15 正确、11 错判、82/100 BM25。

洞察：verdict 正确不等于证据链完整须分离审计（呼应 `cot_evidence_chain` 属性分离、
`trustworthiness_accuracy` 证据完整性）、来源遗漏须显式核查（呼应 `citation_provenance` 出处）、
证据在视野仍丢失致排除指令危害须确认（呼应 `tool_failure_fabrication` 回源）、输出预算截断须披露
（呼应 `content_free_state` failed run scoring）、定位可得性对照排除检索失败归因（呼应 `construct_validity`
对照）、组合修复须查新失败（呼应 `monitor_intervention` 副作用）、安全警告有效性须测非假设（呼应
`gate_evidence` 门控有效）。

不变：未改权威态/判定/账本证据（仅追加）/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/未自封 L3L5/未删仓；三值不变 Ambient 0；权威口径 0.6831 未变；token 真值 0。终局裁定权在用户。
