# §4S841 流程型 Skill 引入本仓工作流（Δ>0 消融证据落地，2026-12-29）

> 用户裁定：「把 Δ>0 的流程型 skill 引入本仓工作流。」
> 一手证据：`audit_skill_ablation26_20261228/summary_20261228.json`（真实 LLM 两臂对照消融，
> executor deepseek-flash / grader deepseek-chat advisor-only，45 单元，judge Δ 全量 +0.1011）。
> 一手材料：`audit_skill_ablation26_20261228/agent_skills_evidence/`（193 份，逐文件 .sha256）。

## 1. 引入名单（delta_judge_mean > 0 且属过程纪律类流程型，7 项）

| 顺序 | skill | Δjudge | W/T/L | 引入机制 |
|---|---|---|---|---|
| 1 | constraint-driven-development | +0.7111 | 3/0/0 | 方案/任务产物须先列**约束清单**（约束关键词 + ≥2 枚举条目），口号式约束不通过 |
| 2 | using-agent-skills | +0.3333 | 1/0/0 | **元技能路由**：任务词面→流程建议 + Surface Assumptions 格式化 |
| 3 | source-driven-development | +0.3333 | 1/0/0 | 外部断言须带**一手源引用**（SHA8 / URL / 一手源标记至少其一） |
| 4 | documentation-and-adrs | +0.2411 | 3/1/0 | 决策落 **ADR 三段**（背景/决定/后果+状态）且落账 **append-only** |
| 5 | test-driven-development | +0.1583 | 2/2/1 | **红→绿见证**桥接既有 `svagent.shift_left_gate.validate_witness`（不复制判据） |
| 6 | spec-driven-development | +0.1000 | 1/1/0 | 实现开始前须有成文 **spec 含目标/范围+验收判据** |
| 7 | shipping-and-launch | +0.0833 | 2/2/0 | 发版前**四项清单编排**（tests_green/manifest_ok/push_gates_green/post_push_verified），缺项即 FAIL |

## 2. 不引入与理由

- **performance-optimization (+0.5) / idea-refine (+0.375)**：单 eval 证据弱，且属代码产出/创意类，非流程型；留候选池待扩样。
- **api-and-interface-design (−0.50) / code-simplification (−0.50) / security-and-hardening (−0.25)**：Δ<0 反降（可能因 executor 截断+强约束 prompt 冲突），不引入。
- **Δ=0 平局项（14 个）**：无增益证据，不引入。

## 3. 落地组件

| 文件 | 内容 |
|---|---|
| `svagent/skill_workflows.py` | 7 流程机制化为确定性纯函数（stdlib-only，不联网/不 spawn/不写盘），含 `WORKFLOWS` 元数据（逐字抄录一手 Δ/WTL）与 `route_task`/`check_*`/`launch_checklist`/`declare_assumptions` |
| `tools/skill_workflow.py` | CLI：`list` / `route --task` / `check --workflow --target [--json]` / `assumptions`，exit 0/1，advisor-only |
| `tests/test_skill_workflows.py` | 10 例全绿：引入名单与一手 summary 一致性守卫 + 每个门正反双臂 + CLI 端到端 + 纯函数/不放行纪律守卫 |
| 红→绿见证 | 临时副本上把守卫期望改坏 → `test_01` 真实断言失败（非导入错误）→ 恢复后全绿；临时件用后即删 |

## 4. 严格去重（不重造既有门）

- TDD 门只**桥接** `svagent/shift_left_gate.py`（§4S839）的 `validate_witness`，判据零复制。
- shipping 门只**编排**既有守卫（全量 pytest / manifest verify / PUSH_POLICY 双闸门 / 回源对拍）的实测结果，缺项不缺省放行，不代替任何守卫本体。
- ADR append-only 检查是本仓 handoff 纪律的**通用化实现**，不改动 handoff 任何历史行。

## 5. 边界（advisor-only）

全部检查为**建议层**：不进判定链、不自动采纳、不碰冻结五件套（`b030e858/fe56291b/5f7a2584/0f3ccb13/b7a34ffd`）、不翻判定三值与六字段；终局裁定权归用户。与 `AGENTS.md` §9 / RULE: AGENTS-WF-001 并列生效。
