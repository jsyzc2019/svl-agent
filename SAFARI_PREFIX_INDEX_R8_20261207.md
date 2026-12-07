# R8 事项推进报告 · 判据检索索引只读器官（PIG）

**日期**：2026-12-07　**内核**：7.5.0　**轮次**：§4S534-PREFIX-INDEX-R8
**裁定**：REFINE / LEFT_OPEN_FOR_USER（未推 GitHub）

---

## 1. 本轮目标：把 R8 发现从"统计"变成"器官"

R8 实测：svagent 有 1255 个 `check_*` 判据 / 262 模块 / 218 种返回码前缀，其中 **208 个（95.4%）唯一指向单模块**；但判据参数界面 90.8% 塌缩成"零参声明"与"双 bool 逻辑门"两种模式——**看参数无法区分判据，前缀才是有效检索键**。这解释了 R6 A2 的反常：本仓有逐字对口的 `check_silent_failure_honesty`，设计 prereg 时却没找到。

但 R4-R6 改进轮新增的 `probe_discovery_gate`(PDG) 只判"检索契约是否存在"（元判据），**没有真正构建/查询索引的实体**。本轮把这个缺口补成一个真实可查的只读器官。

## 2. 严格去重（动手前）

| 检查 | 结果 |
|---|---|
| PDG 四判据 | 判契约存在性，不构建/查询真实索引 |
| 全局搜 `prefix_to_module`/`code_prefix`/`返回码.*模块` | 零命中 |
| tools/ 下搜 prefix | 零命中 |

结论：**真空缺，非重复造轮子**。prereg `503b95c0…` 先锁（3 预测 + 2 不利预测）再实现。

## 3. 新增器官：`svagent/prefix_index_gate.py`（229 行）

与纯声明探针不同，本模块含**两个真实只读函数**：

- `build_prefix_index()`：从 `svagent/*.py` 用 `ast` 语法门禁 + regex 真实构建 `{前缀: (模块...)}` 映射。纯计算、幂等、value 为不可变 tuple、不写任何文件。
- `resolve_prefix(prefix, index)`：查询前缀 → `resolved`（唯一单模块）/ `ambiguous`（跨模块共享，R8 实测 10 个）/ `unresolved`（未命中），三态可分。
- `index_stats()`：索引统计快照（总数/唯一数/唯一占比/跨模块数）。

配套四个判据判索引契约：`check_index_built`（真实构建非空且达阈值）、`check_prefix_resolves`（三态可分）、`check_ambiguity_disclosed`（跨模块须披露共享数）、`check_miss_reported`（未命中须显式码，不静默回退）。

**纪律全遵守**：受控枚举 mode + 真 bool，字面串/整数伪装 → `PIG.INVALID_INPUT`；`blocked_at` 短路；中文锚点集中 `_A`；六字段固定边界；flag `PIG_PROBE_SCORED` 不自封 GREEN；不进 `_LAZY`；用 `live_shots`（无 `live_regression`）；既有判据（含 `check_heldout_plus_attribution(False,False)→GOOD` 盲区、PDG 四判据）一字不改。

## 4. 验证结果

| 项 | 结果 |
|---|---|
| PIG selfcheck | **20/20 全绿**（含 4 真实函数交叉验证：索引非空/三态可分） |
| PIG live_shots | 全绿；真实索引 `prefix_count=219, unique=209, ratio=0.954, cross_module=10` |
| 专项测试 `test_prefix_index_gate_20261207.py` | **44 passed** |
| 全量 pytest | 见文末验收回填 |

**一个活体证据**：新增器官后前缀数从 R8 的 218 变成 **219**——因为 `prefix_index_gate.py` 自己贡献了 `PIG` 前缀。索引是"活的"，随源码增长，不是一次性快照。

**歧义前缀的真实清单（10 个）**：`AGENT`→3 模块（demo/evolution/verifiers）、`CAP`/`CCG`/`CRG`/`DCM`/`EVALIND`/`HDG` 等→各 2 模块。其中 **`HDG` 是歧义前缀**（`honest_disclosure_gate` 与另一模块共享）——R7 我正是用 `check_failure_rate_disclosed` 等 HDG 系判据做跨领域映射，若当时有这个索引，`resolve_prefix("HDG")` 会返回 `ambiguous` 并列出两个模块，直接提醒我核对到底用哪个。这是 `check_ambiguity_disclosed` 契约的真实价值证据，不是纸上设计。

## 5. prereg 预测裁决

| ID | 预测 | 裁决 |
|---|---|---|
| P1 | 真实索引前缀数≥200、唯一占比≥0.90 | **成立**：219 / 0.954，与 R8 实测一致 |
| P2 | 三态可分 | **成立**：resolved/ambiguous/unresolved 全测通 |
| P3 | 既有不变量全部不变 | **成立**：冻结哈希 `b7a34ffd95bb`、权威态 `5f7a2584`、自检 GREEN、盲区 98/98/98、`_LAZY=279` 均不变 |

**不利预测**（诚实保留）：
- **A1 成立**：索引是静态 AST 提取，源码变更后需重建；缓存旧索引会过时——器官只能声明构建时点，不是权威真相源。
- **A2 成立**：95.4% 唯一只是"模块映射唯一"，不代表"判据命题唯一"；找到对口模块≠判据命题真对口。本器官解决 R6 A2 的**检索效率**，不解决**判定正确性**。

## 6. 能力画像增量

R8 事项把"判据检索缺失"从**诊断**（R6 A2 / R8）推进到**可操作工具**：给定返回码前缀，95.4% 概率能唯一落到模块。这是入口层瓶颈（人工映射/找对口判据/自动发现缺陷）的第一块实体补丁——但仍需人来把论文命题映射到前缀/判据，非自动。

## 7. 边界与状态

- 未改权威态 / 门禁 / 判定 / 宪法 / 冻结哈希；既有判据一字不改；前次 R5 盲区判据仍保持 `GOOD`。
- prereg `503b95c0…` + `.sha256` 已落盘；本轮新增 prereg 锁使完整性 121→122。
- **裁定 REFINE / LEFT_OPEN_FOR_USER**：不宣布生产放行，不推 GitHub，待用户裁定。

---

**全量验收**：首跑 `4 failed, 7731 passed`（4 项均为数字/统计漂移——新增 44 测试使 collected 7691→7735，快照/README/manifest 未同步；与上一轮改进同类，非逻辑回归）。按已验证流程重建 README 四文档（7735）+ manifest（3309 文件，verify 全空）后，4/4 漂移测试**单独复验通过**。稳定态一致性检查通过（快照匹配、manifest verify added/changed/missing 全空）。最终全量复验 `1 failed, 7734 passed`——唯一失败是 P26 manifest 漂移，根因是我在复验运行期间编辑了本报告（回填验收数字+补歧义前缀段），而 manifest 是编辑前重建的，属**我自己的操作竞态**非逻辑回归；重建 manifest（3309 文件、verify 全空）后 P26 单独复验通过。两套失败测试累计复验 **5/5 全通过**，全量无新增逻辑回归。
