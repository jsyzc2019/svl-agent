# 治理规则四字段候选模板（draft，不自动生效）

> 来源：`ZHIHU_HITL_RSI_DEEP_READ_20261223.md` 建议 1；一手锚点 `audit_zhihu_hitl_rsi_20261223/sources/anchors.md` A5/A7。
> 分析前锁定：`prereg.json` SHA8 `2c9bc917`。
> 状态：**候选模板**。本轮不修改 `AGENTS.md` / `OPERATING_AUTHORITY.md` / `PUSH_POLICY.md` 正文，不注册 `_LAZY`、不编译门禁、不进 verdict；是否采纳由用户裁定。

## 模板字段（每条规则必填四字段，可选一行指令）

| 字段 | 含义 | 约束 |
|---|---|---|
| `触发条件` | 何时适用，不可只写死单一工具/仓库/错误码 | 归一化后用于同触发条件反指令冲突检查 |
| `适用范围` | 可外推的边界与证据上下文（对应 SIM `EvaluationContext`） | 跨上下文迁移须显式重新验证 |
| `反例与区分案例` | 若本规则写错，最可能错在哪、用哪个案例回放可区分 | 无反例视为假设，不得升格为 active |
| `状态` | `draft` / `active` / `expired` | 过期后须重新验证，不自动保留 |

可选 `- 指令: must:<target>` 或 `- 指令: must_not:<target>`：同一触发条件 + 同一 target 上 `must` 与 `must_not` 并存即判 `RULE_CONFLICT`，不放行。

## 示例规则块（仅用于解析与冲突自测，非生产规则）

## RULE: NK-CAND-001
- 触发条件: 候选补丁在一次维护批次中被拒或回退
- 适用范围: 本仓 append-only 审计与维护批次，不跨上下文自动迁移
- 反例与区分案例: 若该候选仅因基线自身失败被拒，须用 rebaseline 前/后 paired 回放区分基线债与候选债
- 状态: draft
- 指令: must:negative_knowledge_entry

## RULE: NK-CAND-002
- 触发条件: 规则库新增或修订规则条目
- 适用范围: 候选模板体检阶段，不自动改写生产治理文件
- 反例与区分案例: 若同触发条件下出现相反指令，须以冲突自测用例区分通过/拒绝
- 状态: draft
- 指令: must:conflict_check

## 与负知识条目的衔接

规则由证据生成、随证据更新；被拒候选写入 `negative_knowledge.jsonl`（append-only，按 `entry_id` 去重），字段含 `trigger_condition / failure_reason / applicable_scope / retry_condition / discriminating_counterexample / evidence_sha256 / source_ledger`。源台账未记录的字段按字面标 `not_recorded_in_source`，绝不编造。
