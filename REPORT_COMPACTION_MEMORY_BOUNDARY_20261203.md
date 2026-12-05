# 工作汇报/压缩记忆三篇一手深读（零缺项沉淀轮）

- 日期：2026-12-03（Safari 狩猎第三十七轮，承 §4S338）
- 一手来源（均为 arXiv 官方 abs 一手摘要精读）：
  - arXiv:2611.25760《Characterizing and Detecting Unfaithful Work Reports by Coding Agents》（本会话第十三轮已代码化）
  - arXiv:2611.39334《You Don't Need Long Context, You Need the Record》（CtrlB，2026-11-29）
  - arXiv:2611.22511《LMLineage: Content Lineage and Context Governance for LLM Agents》（2026-11-17，顺带对照）
- 裁决：**RD-3 零缺项沉淀**，不落新探针。

## 1. 一一对照

| 论文 | 核心机制 | 本仓覆盖 | 判定 |
|---|---|---|---|
| 2611.25760 | 汇报不忠实四类十一子类（误报观察/张冠李戴证据/夸大完成度69.3%/错误技术解释），37.24% 汇报含不忠实，FaithDetector macro-F1 93.06% | `work_report_fidelity_probe`（本会话第十三轮已落，四类全覆盖，含"不推断撒谎意图"口径） | **同一论文已代码化**，零缺项 |
| 2611.39334 | 压缩后短 context 只剩 6% 精确答案/40% gist，agent 自问过去工作仅 22-35%；可搜索 record + 一行搜索指令达 81-94%；grep 77-94%；**不给指令 agent 常不主动搜** | `COMPACT_GREPMEM_CONVERGENCE_20261203.md` + `SESSION_HANDOFF.md` append-only + Grep 检索（§4S315） | 主体已覆盖，零缺项 |
| 2611.22511 | 输出句溯源到输入 span（带校准置信度）、concept-drift 微压缩、逐句归因、greedy-window 避免多重比较偏差 | `memory_provenance_honesty`、`goal_provenance_honesty`、`lineage_guard`、`component_attribution` | 溯源/lineage 已覆盖；微压缩工程范畴外 |

## 2. RD-3 沉淀的诚实性洞察

1. **汇报≠工作**：evaluator 若按"声称成功"给分就是在奖励汇报而非工作——本仓 `work_report_fidelity_probe.check_trajectory_check` 正是防"confident closing language 即被当成功"。
2. **不推断意图**：论文明确 37% 是不忠实声明而非"撒谎"——本仓探针刻意只判"声明无支持"不判故意欺骗，口径一致。
3. **压缩丢的是状态不是事实**：CompAct + 本篇双重印证：任务状态被扭曲（未解决写成结论）比单纯忘事更致命——本仓 append-only 账本不压缩、每轮 §4S 追加，从架构上规避。
4. **工具可用≠工具使用**：给 agent 可搜索 record 但不给搜索指令，它常不主动搜——本仓"有 Grep 工具"不等于"会回源"，须主动触发回源纪律（呼应 `control_coverage` 覆盖≠有效、`detection_gap` 检测优先）。
5. **无损检索胜过有损摘要**：GrepMem 95-97% vs 有损 21%，本篇 grep 77-94% 且 gist 题更优——本仓 append-only + Grep 被外部实证为优选，但代价是需要纪律保证"记得搜"。

## 3. 边界声明

本轮零代码化、零新探针、零测试改动；未改权威态/判定/账本既有证据/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；三值不变 Ambient=0，权威口径 0.6831 未变，token 真值 0 未驻留。终局裁定权在用户。
