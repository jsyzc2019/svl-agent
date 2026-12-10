# STANDARDS/SKILL.md — Skill 规范（分层）

> 管辖：能力（工具/探针/机制）的准入、校准、退役、生命周期。一手源 `svagent/skill_admission_calibration.py:70`、`skill_lifecycle_honesty.py:75`、KB-AUDIT25。

## L0 · 红线（不可破）

1. **技能不自升格为判据**：任何 skill/探针的 flag 不得成为 `is_gate_verdict`、`enters_verdict` 或触发 verdict 变化；旁路见证保持旁路。
2. **三分离**：准入（admission）≠ 校准（calibration）≠ 退役（retire）——三者独立判定，不得用其一替代其二。
3. **不自封能力**：skill 的效果声明只判机制自洽，不承诺实际有效（提出框架≠证明有效，自洽≠有效）。
4. **不改冻结面**：skill 落地不得触碰 kernel/宪法/权威态/result 字节。

## L1 · 制度

- **准入门槛**：新机制须有唯一入口函数 + `live_regression`（`_LAZY` 注册于 `svagent/__init__.py:26`）+ AST 自审（`detect_registration_blindspot:139` 查"定义了却未注册"）。
- **校准纪律**：skill 的自检校验"能否检出注入反例"，不是"声明是否干净"（负向自咬，见 ERROR 规范）。
- **退役诚实**：退役/没落地的 skill 如实标注，不假装仍活跃；KB 条目 improvement_class 的 fix/vanity/preserve 三分法。
- **借鉴折价**：外部 skill/论文数字一律自报折价、一手/二手分级，不作能力背书、不编译门禁（除非用户裁定）。
- **借鉴必机制代码化（2026-12-10 用户裁定，长期遵守）**：声称"可借鉴"的外部项不得只写同构映射表/对照报告——须编译为可运行、可证伪的机制（探针/判据 + 守卫测试 + selfcheck/live 自咬）才算完成借鉴闭环；纯纸面映射不结项。**代码化 ≠ 落盘采用**：前者本纪律强制（落 candidate 即可），后者须单独立项 + prereg + 用户授权，不自动进门禁/verdict/判据。详见总纲 §9c。

### 采纳自跨项目通用规范（见 STANDARDS/ADOPTION_MATRIX_20261210.md §4.2）

- **何时建**：同一流程重复 **≥3 次**且能写出"成功长什么样"才建；一次性任务不建。
- **先定义成功再写**：结果目标 / 过程目标 / 效率目标各 1–2 条，**must-pass 清单 ≤5 条**；只放触发条件与核心步骤，详细资料放 `references/`。
- **确定性优先**：能用确定性脚本（`py scripts/validate.py --input X`）就不用语言指令；不得只 `strings.Contains` 假绿。
- **可证伪**：每个 skill 至少配一个变异用例，改坏必须红。
- **回归四类**：must-pass 集 + 一次对抗用例；Evals 四类（正常 / 边界 / 对抗 / 恢复）至少覆盖前两类。
- **命名诚实**：输出标 `candidate`（本仓用 `REFINE/DEFENDED/OVERTHROW` 三态等价），合成/模拟数据标 `evidence_scope: synthetic`，不冒充真实绩效、不作能力背书。
- **明确不建**：为一次审计写一堆一次性脚本；把一条 grep 能完成的检查包装成 Skill；把一个 Agent 能做的事拆成多个。

## L2 · 操作（新增一个 skill 的标准动作）

1. 立意：先判"是否真缺项"（严格去重，避免造轮子），写清与本仓已有机制的边界。
2. prereg：分析/实现前锁 `.json`+`.sha256`（含命题、判据、边界四值）。
3. 实现：中文锚点集中 `_A` 字典；真 bool 拒绝 `"yes"` 字面串；只读不写外部、不读 key、不发网络（除非授权域外）。
4. 自检：`live_regression()` 通常 7 活体样例 + 负向自咬；注册 `_LAZY`。
5. 门禁：跑 `run_mechanism_selfcheck()` 确认 `LIVE_SELFCHECK_GREEN`；确认新 skill 未被 `_loading_tests_recomputed`（锁存 22）误计。
6. 落账：独立 `audit_*/` 目录 + manifest/prereg/result；append 账本；重建 manifest。
7. 借鉴项：先判严格去重（真缺项），一手逐字锚点 SHA 留痕 → 编译机制代码 + 可证伪守卫（注入反例必红）→ 补充 prereg 锁 artifact SHA 防掉包；只写对照表不算完成（见总纲 §9c）。

## 自检清单

- [ ] 新机制有 `live_regression` 且已注册 `_LAZY`
- [ ] flag 不进 verdict、`is_gate_verdict=False`
- [ ] 负向自咬能检出注入反例
- [ ] 三分离判定齐全、无自封能力
- [ ] 未误触全局加载计数探针（22）
