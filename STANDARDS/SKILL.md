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

## L2 · 操作（新增一个 skill 的标准动作）

1. 立意：先判"是否真缺项"（严格去重，避免造轮子），写清与本仓已有机制的边界。
2. prereg：分析/实现前锁 `.json`+`.sha256`（含命题、判据、边界四值）。
3. 实现：中文锚点集中 `_A` 字典；真 bool 拒绝 `"yes"` 字面串；只读不写外部、不读 key、不发网络（除非授权域外）。
4. 自检：`live_regression()` 通常 7 活体样例 + 负向自咬；注册 `_LAZY`。
5. 门禁：跑 `run_mechanism_selfcheck()` 确认 `LIVE_SELFCHECK_GREEN`；确认新 skill 未被 `_loading_tests_recomputed`（锁存 22）误计。
6. 落账：独立 `audit_*/` 目录 + manifest/prereg/result；append 账本；重建 manifest。

## 自检清单

- [ ] 新机制有 `live_regression` 且已注册 `_LAZY`
- [ ] flag 不进 verdict、`is_gate_verdict=False`
- [ ] 负向自咬能检出注入反例
- [ ] 三分离判定齐全、无自封能力
- [ ] 未误触全局加载计数探针（22）
