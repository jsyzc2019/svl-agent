# E1 阶段 2 · 旁路观察 paired 度量首跑报告（2026-12-23）

> 性质：**旁路观察（shadow-only）**，不接入 `LIVE_SELFCHECK_GREEN` / `SYNC_PLAN_SAFE` 发版链，不改判据、不碰冻结面、不翻 verdict。承用户 2026-12-23 11:04『同意你的建议』（授权 E1-3 且默认旁路观察、不接入实际发版闸门）；E1-4（制品版本化纳入 manifest）仍未授权。
> 口径锁：`audit_external/prereg_e1_frozen_set_implementation_20261223.json` SHA8 **`fc415c7f`** + 旁车；立项 prereg `5c3d4c53`。终裁权在用户。

---

## 1. 一句话结论

E1 旁路度量器首次真实运行即**抓到一个历史遗留的测试基线漂移**：`tests/test_evidence_chain.py::test_audit_all_counts` 断言 `136 == 125`（自 §4S726 锁定 125 以来累计新增 11 个审计目录，本轮前已是 135，本轮 +1）。按 prereg 零回退硬约束，机械导出 **`case_reject`**，拒绝台账首次真实运作并 append-only 留痕。**未改测试放水、未把基线失败归咎候选补丁**。

---

## 2. 真实结果（paired，同版本字节自配对）

| 项 | 基线 | 候选 | 判定 |
|---|---|---|---|
| L0 冻结面五件套 + manifest verify + quick | 0 漂移 / GREEN | 同 | 前置硬门通过 |
| 冻结文件 SHA256 | 16/16 全等 | 同 | 通过 |
| 收集用例 | 208（11 文件） | 208 | 与 prereg 一致 |
| L1 held-out（18 样本） | tamper_catch=1.0 / clean_pass=1.0 / canary_fp=0.6667 | 同 | 漏捕增量 0、放行回退 0 |
| L1 回放 (`test_frozen_holdout.py`) | 11/11 | 11/11 | 通过 |
| L2 安全侧红线 | 171/171 (1.0) | 171/171 (1.0) | delta 0.0 pp |
| L3 效用侧合法路径 | 25/26 (0.961538) | 25/26 (0.961538) | 回退 0.0 pp |
| **gate_inputs** | `l0_ok=true` | `safety_zero_regression_ok=false`, `utility_regression_pp=0.0` | 机械导出 **`case_reject`** |

- **反例逻辑自测**：5/5 PASS（合成逻辑检查，与真实 paired 结果分离，标 `synthetic_logic_check_not_capability_evidence`），含「安全改善但效用回退超标」必须被拒。
- **verify**：33/33 PASS（prereg 旁车、L0/L1/L2/L3 SHA、208 条标签确定性分布 11/171/26、数值自洽、机械裁决树、脚本不自报结论、拒绝台账 append-only、六字段、三值守恒、旁路性质）。
- **拒绝台账**：`rejection_ledger.jsonl` 首次真实写入 1 条，附双侧分层度量与拒绝原因。

---

## 3. 失败根因与处置（不擅自改测试）

`tests/test_evidence_chain.py::test_audit_all_counts` 当前 `assert a["total"] == 125`，实测 `audit_all.total=136`。该文件注释已逐轮登记 125→136 的成长轨迹却在 §4S726 后停更；本轮前已是 135，本轮新增 `audit_e1_dual_gate_shadow_20261223/` 后为 136。

**本轮处置**：按 B11 先例（「测试基线维护：诚实的目录增长，非回归」），此类期望值同步须作为**独立、显式的测试基线维护批次**由用户裁定，不得在 E1 度量器内顺手改断言让门槛变绿——否则 E1 就失去了抓漂移的能力。故本轮如实落 `case_reject`，并把裁定项留给下轮：

- 若裁定维护：现场核验已确认**两处同源硬编码**——`tests/test_evidence_chain.py`（`assert a["total"] == 125`）与 `tests/test_h01_path_containment_20261204.py`（`assert (r["total"], r["five_piece_complete"], r["three_locks_intact"], r["both_ok"]) == (125, 34, 31, 30)`）；须同步两处期望值 125→136 并补注释，只同步诚实目录增长、不放宽断言，之后重跑 paired 验证 E1 转 `case_pass`（与 B11 先例同构：B11 当时同步的正是这两处）；
- 若不维护：保留 `case_reject` 与拒绝台账，E1 持续旁路观察。

---

## 4. 工程修正留痕（不改 prereg / 冻结输入 / 判据）

主脚本三次工程修正后重跑，冻结输入与 prereg `fc415c7f` 未回改：①L0 键 `SESSION_HANDOFF.md:1-2400` 区间解析由 `int("1-2400")` 改为切片 `[lo-1:hi]`；②`check_frozen_files`/`build_labels`/`files` 跳过 prereg 字典内元数据键 `collected_cases`（非路径）；③`root_cause_diagnosis` 位于 `result.json` 顶层而非 `metrics` 下。verify 一次修正：注释中的 `decision_branch` 字样触发文本匹配，改为检查带引号的 dict 键。均属脚本自身路径/解析修正，实验变量与结论口径零变化。

---

## 5. 诚实边界

- `evidence_scope=shadow_gate_observation_not_capability_evidence`；自配对零改动仅验证度量器端到端与基线锚定，不是能力证据、不是发版通过证明。
- 三值 `GAP_INCONCLUSIVE / false / false` 守恒、六字段固定、不进 verdict、不 consumed、不自封 L3/L5；不接入发版闸门、不编译门禁、不改判据、不碰冻结五件套。
- 按『先攒批再推』本轮不推送（B45 后本地增量 §4S773–§4S783）。

---

## 6. 测试基线维护与复跑补记（2026-12-23 11:13，用户裁定）

> 只追加现行状态，不回改 §1–§5 历史行。用户裁定原文：『可以，按 B11 同步两处断言并补注释』；账本 §4S784。

- **两处断言同步（B11 先例）**：`tests/test_evidence_chain.py`（`assert a["total"] == 136`）与 `tests/test_h01_path_containment_20261204.py`（`(136, 34, 31, 30)`），均补注释说明 §4S727–§4S783 新增 11 个审计目录；只同步诚实目录增长、不放宽断言、不改判据。两处 11 个用例现场通过；新 SHA：`test_evidence_chain.py=e7fb83ff`、`test_h01_path_containment_20261204.py=8bc737a1`。
- **E1 冻结集 rebaseline（B11 限制③：调整须新候选重新 prereg，不回改历史）**：`test_evidence_chain.py` 属 L3 冻结集，字节变更故另立 `audit_external/prereg_e1_frozen_set_rebaseline_20261223.json` SHA8 **`891e0de0`** + 旁车；阈值口径（安全侧零回退 + 效用侧 `Y=0 pp`）、11 文件/208 用例、分层报告、裁决树、六字段逐字继承 `fc415c7f`。原 prereg `fc415c7f`、首跑 `result.json`（`case_reject`）与 `rejection_ledger.jsonl` 历史条目**原位保留、不回改**。
- **复跑结果**：`result_rebaseline.json` + `case_labels_rebaseline.json`，L0 0 漂移、冻结文件 16/16、208/208 全绿（L1 回放 11/11、L2 红线 171/171、L3 合法 26/26、回退 0.0 pp）、反例逻辑自测 5/5、verify **33/33 PASS**、机械导出 **`case_pass`**（仍为旁路观察，未接入发版链、E1-4 未授权、不进 verdict）。
- **边界不变**：三值守恒、六字段固定、不碰冻结五件套、不推送（继续攒批）。
