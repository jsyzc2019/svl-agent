# 审计报告整改落地记录（2026-12-07）

> 用户指令：「刚才第三方进行了审计，新文件在 /workspace：SELF_EVOLUTION_AUDIT_20261207.md。请查阅，并据此进行改进。」
> 依据：`SELF_EVOLUTION_AUDIT_20261207.md`（sha12 `76c4d6a2…`，F1–F9）+ prereg `prereg_audit_remediation_20261207.json`（SHA `d50d68dd…` 先锁后改）。
> 一条铁律贯穿全程：**改数据不放宽工具、地基锚再基线须用户裁定**。本轮真正落地 **F7** 一项；F1/F4/F5 撞地基锚红线后回退并降级为需裁定；F2/F3/F8/F9 本就在 prereg 排除表；F6 部分满足。

## 1. 结论摘要

| 项 | prereg 决定 | 实际结果 |
|---|---|---|
| **F7**（4 条模拟线补 EVIDENCE_SCOPE） | 自主整改 | ✅ **已落地**：`evolution/insight/pdca/experiment` 的 `main()` 开头补 `emit(...)`，四线真跑首行均输出 `[EVIDENCE_SCOPE] synthetic` |
| **F1**（record=False 零污染） | 自主整改 | ⛔ **撞地基锚红线，已回退**：修复点在 `kernel.py`，该文件 sha8 `2cd9fdbe` 被 7 源码模块 + 40+ 测试硬编码为地基锚；改后 7 个 `foundation_zero_drift` 入口 RED、selfcheck 94→87 |
| **F4**（verified 披露字段） | 自主整改 | ⛔ 同上，同在 `kernel.py`，随 F1 一并回退 |
| **F5**（SEEK 常量方向披露） | 自主整改 | ⛔ 同上，随 F1 一并回退 |
| F6（提案来源区分） | 部分满足 | 台账已有 `source_kind=knowledge_base`，不重复造轮子 |
| F2（自检通道误报） | 排除 | 需用户裁定（牵 CI + 冻结七件套设计，与 F3 同根） |
| F3（进化台账冻结取舍） | 排除 | 需用户裁定（须写入宪法） |
| F8（宪法修正案 A2） | 排除 | 需用户确认是否本意 |
| F9（知识库回写/schema） | 排除 | 需单独立项 |

**一句话**：这条 prereg 的不利预测条款起了作用——它把一个"技术上可行、纪律上越界"的整改拦在了地基锚前。

## 2. F1/F4/F5 为何回退（核心决策过程）

1. 取证确认 F1 根因真实：`circadian_live(record=False)` 只挡自己那本 `circadian_log`，下游 `execute_agenda → evolve / pareto_walk / autonomous_agenda` 不接收 `record`，裸调时仍写真实 `heartbeat_log`（冻结七件套之一）与 `agenda_log`。审计现场已实测污染（心跳 11→12、议程 14→15）。
2. 实施 F1（临时目录派生）/F4（`verified_scope` 披露）/F5（SEEK `honesty` 字段）后，20 项回归测试全绿、裸调 `base_beat(record=False)` 零污染实证通过。
3. 但 **selfcheck 从 GREEN(94) 掉到 RED(87)**。诊断出 7 个源码自审入口（`adversarial_criteria_audit` / `boundary_attestation` / `evidence_quality_audit` / `foundation_anchor_consistency` / `idempotency_unlock` / `probe_registry` / `remediation_convergence`）全部 `foundation_zero_drift` 失败。
4. 根因：`life_kernel/kernel.py` 的 sha8 被这些模块以 `'life_kernel/kernel.py': '2cd9fdbe'` 硬编码为**地基锚**；改 kernel.py 使哈希变 `11c100bc`，触发零漂移告警。
5. `life_kernel/baselines.json` 的 `_doc` 明文规定：**「再基线（动字节）属做实层，须用户裁定并按再基线流程执行。」**
6. 据 prereg 不利预测「若任何改动触碰判定三值/宪法/权威态 → 立即停手」，将 kernel.py 三处改动**精确回退**至 sha8 `2cd9fdbe`，selfcheck 恢复 GREEN(94)。

> 我没有做的是：把 `2cd9fdbe` 批量改成新值去"让工具通过"——那正是"改基准迎合改动"，是纪律明令禁止的。地基锚之所以是锚，就是不能由被审计方自行改写。
> F1/F4/F5 的完整代码补丁与 20 项回归测试草案已存 `artifact/…/audit_evo/` 备用，待用户授权再基线后可直接启用。

## 3. F7 落地实证

- **改动**：4 个模块各加一行 `from .evidence_scope import emit; emit("模块名")` 于 `main()` 开头，与既有 6 条线模式完全一致；不改任何算法、判据、数据。
- **验证**：4 条线 `python3 -m svagent.<m>` 真跑，首行均为：
  `[EVIDENCE_SCOPE] {"scope": "synthetic", "module": "...", "seed_based": true, "external_input": false, "validity": "method_demo_only", ...}`
- **回归**：`tests/test_audit_remediation_20261207.py` 10 项（源码含 emit + 真跑输出 + 边界 + 基线）全绿。
- **隔离修正**：`repo_root()` 取包路径父目录、忽略 cwd，故 subprocess 即使 chdir 到 tmp 仍写仓库根 `.svl_env.json`；回归测试改设 `SVL_REPO_ROOT=<tmp_path>` 才把演示写盘导向临时区。全量 pytest 因此从 1 failed（P26 manifest added `.svl_env.json`）恢复 100% 通过——这是测试隔离修正，非放宽工具。
- **副产物**：`pdca` 演示会向 cwd 写 `.svl_env.json`（审计已知工程债，本次再次复现）——回归测试已改在临时 cwd 运行，真跑后仓库根 `.svl_env.json` 已清理。

## 4. 过程中的两次意外写入（均已恢复）

| 时点 | 事件 | 处置 |
|---|---|---|
| 回退 kernel.py 后、收敛测试前跑旧 F1 测试 | 无修复的 kernel 被 `test_f1_bare_base_beat_norecord` 裸调，污染 `heartbeat_log`（+2 行）与 `agenda_log`（+1 行），时间戳 06:21:58 | 从审计前字节快照恢复，21/21 台账字节一致，heartbeat 回 `ea749f76` |
| F7 四条线真跑 + 回归测试 | `pdca` 在仓库根写 `.svl_env.json` | 已删除；回归测试改在 tmp cwd 运行 |

收敛后的 F7 测试重跑一次，验证 21 本台账运行前后字节零变化。

## 5. 基线与数据完整性

- kernel.py sha8 `2cd9fdbe`（地基锚未动）；冻结前 2400 行 `b7a34ffd95bb`；权威态 `5f7a2584`；heartbeat `ea749f76`；selfcheck `LIVE_SELFCHECK_GREEN 94/100`；盲区 98/98/98；`_LAZY=279`；prereg 完整性 123→124/124/0（+整改 prereg 本体）。
- 21 本台账与审计前快照字节一致；六字段固定边界未动；判定三值（`GAP_INCONCLUSIVE`/`l3=false`/`absolute=false`）未动；宪法未动。
- 整改 prereg `d50d68dd…` 先于任何代码改动锁定；实际执行与原预测的差异如实记于本报告 §1–§2。

## 6. 需用户裁定（本轮不动）

| # | 事项 | 需要的裁定 |
|---|---|---|
| F1/F4/F5 | 是否授权**再基线** `kernel.py`（同步 7 源码模块 + 40+ 测试的地基锚 `2cd9fdbe`） | 授权则启用 artifact 中备用补丁；不授权则维持现状 |
| F2 | 自检通道自伤式误报（56/119）如何解耦 | 牵 CI + 冻结七件套，与 F3 同根 |
| F3 | `heartbeat_log` 是否移出冻结七件套 | 须写入宪法 |
| F8 | 宪法修正案 A2（"默认自动放行，沉默不构成否决"）是否你的本意 | 是则统一 `START_HERE` 表述；否则走否决路径 |
| F9 | 知识库回写 + schema 清洗（341/507 漂移） | 单独立项 |

## 7. 一句话给用户

审计列的 9 项里，能安全做的只有 F7（已落地并验证）；F1/F4/F5 技术上能修，但修复点在 `kernel.py` 地基锚上——仓规明写"再基线须用户裁定"，所以我按 prereg 不利预测条款回退了，没有擅自改基准去换绿灯。**是否授权再基线，请你定。**
