# 审计意见2治本整改报告（2026-12-06）

> 用户指令：「请按审计报告意见整改」。
> 依据：`PRODUCTION_AUDIT_20261206.md` §1 修复方向第 2 条（治本：round/tests 从真实机器源取，消除 `migration.pending`）、`authoritative_state.json` 的 `migration.pending`、`PRODUCTION_AUDIT_REMEDIATION_20261206.md`（上轮已落实意见 1/3 + P1，意见 2 未落实）。
> 纪律：prereg 先锁后改（`fa519185`）、一手取证纠正报告字面方案、七件套信任根字节零改、判定三值/门禁/宪法锁不动、P2 推送留裁定。

---

## 0. 结论

审计三条意见中，意见 1（fragile 降级）、意见 3（暴露差值）与 P1（manifest 同源）已由上轮落实；本轮专补**唯一未落实的意见 2 治本项**。

| 项 | 状态 | 验证 |
|---|---|---|
| 意见2：round/tests 现场真值机器源化 | ✅ 落 `LIVE_STATE_SNAPSHOT.json` 机器快照 | 值=pytest collect + 账本 §4S，字节幂等 |
| `extract_reality()` 优先读机器源 | ✅ `reality_source=machine_snapshot` | 快照篡改被抓、README 降级兜底保留 |
| 七件套信任根字节零改 | ✅ `5f7a2584` | FAC/p3 双 READY，9 处硬编码零漂移 |

---

## 1. 一手取证：报告字面方案在本仓不成立

报告 §1 修复方向第 2 条建议「`tests_passed` 从 CI 结果文件取、`round` 从 safari_log 末条 + 轮次注册表取」。现场核验：

| 报告建议 | 现场实测 | 结论 |
|---|---|---|
| round 从 safari_log 末条取 | `safari_log.jsonl` 末条 `round=§4S3`（2026-11-27），§4S4–514 人工轮次从未写入 | ❌ 末条是 §4S3，非轮次权威源，照抄会**倒退 511 轮** |
| tests 从 CI 结果文件取 | 仓内无 junit.xml / collect 结果文件；唯一机器生成的测试数是 `build_readme_stats.collect()` 现场真跑 `pytest --collect-only` | ❌ CI 文件不存在 |

**不照抄字面**，改用等效实现达成报告意图（现场值来自机器可读、非散文正则、独立真相源）：`build_readme_stats.collect()` 已现场真跑的 `tests_collected` + 账本 `<!-- §4S\d+ -->` 扫描，落为结构化 JSON 快照。这是"机器源"的更严谨落地，而非妥协。

---

## 2. 治本实现

### 2.1 `build_readme_stats.py`：落机器快照

- 新增 `SNAPSHOT_JSON=LIVE_STATE_SNAPSHOT.json`、`write_snapshot(s)`。
- 仅全量 `--write`（非 `--doc` 单文档）时落盘；字段 `schema/tests_collected/live_round/tests_source/round_source`。
- **不含时间戳/随机字段**——重复 `--write` 字节幂等，避免 manifest digest 随运行态抖动（与 P1 纪律一致）。

### 2.2 `life_kernel/authoritative_state.py`：机器源优先

- `extract_reality(snapshot_path=...)` 优先读 `LIVE_STATE_SNAPSHOT.json`，schema 校验通过后取 `tests_collected`/`live_round`；返回新增 `reality_source` 字段（`machine_snapshot` / `docstats_fallback` / `unavailable`）。
- 快照缺失/损坏 → 降级 README DOCSTATS 表格 + 账本章节正则（上轮行为，向后兼容），不抛异常。
- `check()` 新增 `reality_snapshot_path` 覆盖入口供负向注入。
- `negative_selfbite` 新增**第 5 注入**：篡改机器快照 tests → 不可被 README 兜底掩盖，必须 `reality_ok=False` 且捕获篡改值。原注入④改为强制走兜底路径（快照指向不存在文件）验证 DOCSTATS 篡改仍被抓。

### 2.3 关键纠错：七件套信任根不可改

实施中一度按 prereg 计划改 `authoritative_state.json` 的 `migration.pending=[]`，触发 `foundation_anchor_consistency` 与 `p3_readiness` 双 RED——根因：该文件是**七件套信任根**，字节 sha8 `5f7a2584` 被 9 份测试硬编码，改字节即断地基。

**处置**：精确还原原始字节（含无末尾换行的原始格式），sha8 回到 `5f7a2584`，FAC/p3 双 READY。迁移声明改落在三处非信任根层：
1. `LIVE_STATE_SNAPSHOT.json` 的 `tests_source`/`round_source` 字段（机器源自证）；
2. `extract_reality()` 的 `reality_source` 字段（运行时标注）；
3. 本报告 + 账本回执（人类可读留痕）。

`migration.pending` 在 JSON 内**原样保留** `["round","tests_passed"]`——债务记录属信任根历史，清偿证据在机器源层，而非伪造"已清空"的假象。这是比报告字面更诚实的做法。

---

## 3. 验证

| 项 | 结果 |
|---|---|
| 机器快照存在/schema/真值 | ✅ 7198/§4S514，字节幂等 |
| 快照值 == collect() 现场真跑 | ✅ tests_collected 与账本最高 §4S 一致 |
| `extract_reality` 主源 | ✅ `reality_source=machine_snapshot`，值取自快照 |
| 快照篡改注入 | ✅ 不被 README 兜底掩盖，`reality_drifts` 捕获 7777 |
| 快照缺失降级 | ✅ 回退 DOCSTATS，`reality_source=docstats_fallback` |
| `negative_selfbite` 五/六注入 | ✅ 全抓 |
| check 降级仍生效 | ✅ `CONSISTENT_WITH_FRAGILE`，暴露 1773→7198 / §4ij→§4S514 |
| 七件套信任根字节 | ✅ `5f7a2584` 零改，FAC/p3 READY |
| 意见2专项测试 | ✅ 13 项全过 |
| 判定三值/宪法锁/冻结哈希/四锚点/盲区/_LAZY | ✅ 全未动 |

---

## 4. 诚实边界

- 报告字面方案（safari_log/CI 文件）在本仓不成立的取证如实记，等效达成其"机器可读独立真相源"意图，不假装照抄成功。
- 信任根字节零改是硬约束：本轮**没有**清空 `migration.pending`，而是把清偿证据落在机器源层；不做"改 JSON 假装债务清零"的伪整改。
- 历史锚点 `1773`/`§4ij` 保留为 soundness 冻结值；现场真值由机器快照承载，二者差值经 `reality_drifts` 可见，禁止裸 CONSISTENT。
- P2 远端双向漂移只披露，本轮不推送；未自封 L3/L5、未宣布生产放行、未改门禁判定。
- 固定六字段：`verdict_unchanged=True` / `consumed=False` / `is_gate_verdict=False` / `ambient_still_zero=True` / `enters_verdict=False` / `never_self_declare_L5=True`。
