# 月度运维协同视图（ops_digest）— 2026-12

> 生成口径：确定性聚合多侧受管工件（advisor-only，不进判定链）。MISSING = 协同断链（AGENTS.md §14）。

## 上游工件寻址

| 侧 | 状态 | 工件 | sha8 |
|---|---|---|---|
| kb_consumption_probe | OK | `audit_kb_depth_20261231/probe_v3_baseline.json` | `4ceb9db7` |
| distill_discovery | OK | `audit_kb_depth_20261231/distill_discovery_post_sweep.json` | `12605093` |
| monthly_mechanism_review | OK | `audit_constraint_weekly_20261228/monthly/2026-12.json` | `28e08047` |
| gain_curve | OK | `audit_constraint_weekly_20261228/gain_curve/curve.jsonl` | `2a29d6e2` |
| organism_graph | OK | `audit_symbiosis_20261231/organism_graph.json` | `711f4bb2` |
| scheduler_runtime | OK | `life_kernel/data/scheduler_runtime.jsonl` | `1a1823a8` |

## KB 消费健康度
- dormant addressable: **321**，消费新鲜度: **31.0 天**，覆盖率: 0.3779，practice_rate（strong）: 0.6729，claim_only: 7

## 蒸馏缺口
- audit 目录（有结论产出）: 154，declared: 6，KB 已引用: 141，**undistilled: 13**
- 内部运维教训（shift_left）: 累计 18 条，本月 18 条——是否蒸馏按 §13.6.② 处置

## 有机体器官图（互为客户，AGENTS.md §15）
- ORGANISM_GAP_MEASURED：工具 63 个，受管工件 46 个，跨工具消费边 114 条
- 孤儿工件: **25**（orphan_rate 0.5435），孤立工具: 25，互为客户对: 2

## 增益曲线最新点
- 2026-12: delta=-0.0144（详见 curve.jsonl（本摘要只读最后一行））

## 调度 runtime 健康度（exit code/耗时/失败归因，AGENTS.md §18 同期评审建议#2）
- 真实执行 1 次：OK=1；最慢: change_eval (32ms)
- 无失败记录（FAILED/TIMEOUT/ERROR = 0）

