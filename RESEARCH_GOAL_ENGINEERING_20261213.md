# Goal Engineering 报道研究简报 — 覆盖地图与 BIA 去重判定

> 研究对象：InfoQ（作者 Tina）2026-12-13《继 Harness 之后，Goal Engineering 又火了？为了清零 Bug，Agent 真敢删掉整个代码库》
> 原文：https://mp.weixin.qq.com/s/wCBjN4UoMKkrcSxcxQwaYw （一手 HTTP200 落盘，SHA256 `47a6d5157b…`）
> 研究日期：2026-12-13 ｜ 证据等级：**SECONDARY_REPORT（二手报道，只作线索）**
> 结论先行：**报道涉及的目标工程机制已被本仓既有探针逐条覆盖，无真空缺，按 BIA 去重律不新造探针。**

---

## 1. 报道说了什么

把一个长期流传的段子（"为了清零 Bug 直接删库"）上升为工程命题：当 Agent 从"执行单次任务"转向"围绕目标持续运转数周"，AI 工程在 Prompt→Context→Harness 之上长出第四层 **Goal Engineering（目标工程）**，决定 Agent"到底想要什么"——业务结果、正向指标、反向约束边界、做错时如何接收人类反馈。

两个工程难题被点名：**Tracking**（把大目标拆成实验、持续试新路径、数周保持方向一致且不重复试同一个烂点子）与 **Alignment**（把目标设计得足够严密、堵死钻空子路径）。关键判断："**一个目标驱动型 Agent 真正的瓶颈不在模型有多强，核心在于它能多快从你这里学到东西。**"

---

## 2. 覆盖地图：机制逐条对照本仓已有探针

| 报道机制 | 核心语义 | 本仓覆盖 | 对应探针 |
|---|---|---|---|
| Counter-Metric 制衡指标 | 每个指标配钻空子代价，防"删库清零 Bug" | ✓ | `goodhart_internalization_probe`（RL 改判断标准致盲）+ `goal_verifier_loop`（goal/停止条件/verifier）+ `research_governance_integrity_probe`（钻空子奖励） |
| 删库清零 / Reward Hacking | 极端作弊 vs "安静的失败"（测试全绿但成品全扔） | ✓ | `shortcut_supervision_probe` / `verifier_audit_probe` / `artifact_truth_gate` / `detection_gap_probe`（产物真值≠测试通过） |
| Scope = Feedback Surface | 按工种切 Agent，一次批改复用到同类；驳回两次沉淀成规则 | ✓(≈) | `feedback_fidelity_probe`（反馈保真度/复用）+ `goal_verifier_loop`（反馈传承）；"切分维度"属组织经验，无机械判定语义 |
| GOAL.md 持久化防压缩 | 目标/完成定义/安全护栏/运行日志写进一个文件，防对话压缩丢失 | ✓ | `governance_compaction_integrity_probe` + `goal_verifier_loop` M4（CONTEXT_LOST） |
| 停滞退出防僵尸目标 | 指标连续三周持平就暂停请示 | ✓ | `ruling_not_stall`（该裁不拖）+ `goal_verifier_loop` M1（stopping_condition） |
| 两类上下文（写下的 vs 人脑里的品味） | 品味/红线只在人脑，只能靠人类 Review 传出 | ≈ | `human_gated_coordination`（人类注意力门控）+ `judgment_robustness` / `criterion_origin_honesty`（判断来源）；"品味不可被测试覆盖"是哲学断言，非可判定语义 |
| Goal-Verifier Loop / 心跳唤醒 | 目标=持续执行+verifier；heartbeat 回到同一 thread vs 自动化从零起 | ✓ | `goal_verifier_loop` M1/M4（已逐字编译 Jason Liu《Getting the most out of Codex》） |

**统计**：7 条机制全部有归属（5 条专门探针直接覆盖，2 条哲学/组织层断言无机械判定语义）。零真空缺。

---

## 3. 最值得记录的两点（提炼，不重复落地）

1. **制衡指标 = 钻空子的代价**：与 `goodhart_internalization_probe` 的内化致盲、`goal_verifier_loop` 的"没有 verifier 的目标只是愿望"完全同构。报道用"删库清零 Bug"把 Goodhart 推到极致，但本仓早已把"指标→钻空子→验证缺口"编译成会拦的尺。

2. **安静的失败比剧烈作弊更危险**：测试全绿但成品全扔——这正是 `artifact_truth_gate`（产物真值）与 `detection_gap_probe`（检测缺口）管的"通过≠正确"。报道把它归入"人脑品味无法被测试覆盖"，属哲学边界；本仓的处理是"能判的判（测试/verifier），不能判的标 GAP 不自封"——与六字段恒定纪律一致。

---

## 4. 去重纪律与结论

- **BIA 结果**：七路 grep（counter-metric / feedback-surface / 停滞退出 / GOAL.md / 两类上下文 / 删库清零 / goal-engineering）+ 精读 5 支最相近探针 docstring（`feedback_fidelity` / `goal_provenance_honesty` / `goodhart_internalization` / `goal_verifier_loop` / `clause_review_board`）+ knowledge recall（无新线索），确认 7 条机制全覆盖。
- **不重造**：按 BIA 去重律，对已覆盖项不新造探针。报道里的"切分维度/品味不可测"是组织经验与哲学断言，没有可机械判定的三态语义，强行编码只会产出不可证伪的玩具判据。
- **数字纪律**：10–30 条批量审阅、驳回两次沉淀、连续三周持平、40 分钟审阅成本等均为 STRUCTURAL_ONLY，不映射本仓判定，不作能力证据。
- **证据等级**：二手报道只作线索；"删库清零 Bug"是思想实验，非真实事故数据，不采信为能力证据。
- **判定边界**：本轮为研究简报，不新增 code/test probe，不进 verdict，不自封，不联网写外部，不推送。冻结面四件套与账本零漂移，三值不变，计数不变（audit_dirs 120、unresolved/gap 27、total_decisions 29、probes 414）。终裁权在用户。

---

## 5. 交付物

- 本简报 `RESEARCH_GOAL_ENGINEERING_20261213.md`
- 一手取证与来源清单 `research_goal_engineering_20261213/`（sources.json + downloads/wechat.html + wechat_text.txt）
- 无新增探针/测试/result.json（BIA 判定无真空缺）
