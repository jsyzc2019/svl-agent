# 广泛借鉴下的本仓自进化能力深度挖掘与闭环实现（§4S810）

> 用户授权原文：「请在广泛借鉴基础上，再深度挖挖本仓自进化能力提升途径和实现。」（2026-12-26 13:39 GMT+8）
> 证据边界：`structural_audit_and_discipline_borrowing_not_capability_evidence`；纯能力层闭环接线，不进 verdict、不 consumed、不自封 L3/L5、不编译门禁、内核不联网、不推送（先攒批再推）。终裁权在用户。

## 1. 分析前锁与一手取证

`audit_self_evolution_deepening_20261226/`：prereg 前锁 `3753a03b`（`probe_file_exists_at_lock=false`）、60/60 逐字节唯一锚点 `87b8ae30`（全部落在 `tools/heartbeat_evolution.py` 前 60 行，接线从 `safari_once` 之后开始，零 miss / 零豁免）、`baseline.json` + 全部 `.sha256` 旁车，`verify-audit all_ok=true`。开工 `QUICK GREEN`、`PUSH_NOT_DUE`、冻结五件套与三值六字段零漂移。

## 2. 广泛借鉴（一手 arXiv Atom，非二手转述）

在 `egress_forager.ALLOWLIST` 内只读 GET `https://export.arxiv.org/api/query?id_list=...`，原始字节 **20254 B / SHA256 `689c4fcc2185…`**，6/6 论文 `<id>/<title>` 逐字锚点回验通过，落盘 `external_borrowing.json`。

| 一手论文 | 本仓借鉴点 |
|---|---|
| **Ratchet: How Reliable Must an LLM Judge Be to Retire a Skill?** (2605.22148) | 一手摘要给出**精确定理**：裁判把失败误判为通过速率 ≥ `(1-τ)/2` 时，任意样本量都不淘汰任何技能；LLM 自写技能相对无技能 `+0.0pp`，人工整理 `+16.2pp`——瓶颈在生命周期管理而非生成。据此落地**裁判可靠性闸门 + 有界活跃上限 + 超龄结果驱动淘汰**，且满额保守拒新、不误删未成熟项（证据底线） |
| **MetaSkill-Evolve** (2607.05297) | 双时间尺度递归：任务技能快循环 + 元技能慢循环。据此加 `meta_cycle()`，每 ≥2 次快循环汇总预测命中率、复发提案与退步事件，产出加严型元层提案（不自动改判据/配额） |
| **RecurSciBench** (2611.32508) | 演化状态在 held-out 逐任务配对差、退步归因到具体规则；总体为正仍可能大量任务退步。据此加 `pairwise_regression()` 逐指标方向性配对差与退步归因，任何退步即 `REGRESSION_DETECTED` 并禁止自动采纳 |
| **RSIBench** (2612.41450) | 递归 harness 自改进，训练选择修订不总泛化到 held-out、跨领域迁移不对称。据此把心跳提案一律保持 `auto_accepted=False`，裁定权归主会话/用户 |
| **Darwin Gödel Machine** (2505.22954) | 档案保留谱系与「踏脚石」（暂时退步可能是后续改进必经）；按内容寻址的幂等提案 ID 与 append-only 状态历史，不删除被淘汰项 |
| **AI4AI-Bench** (2608.20318) | 区分执行层与算法层改进，不只看单一总分。据此治理事件按类型拆解统计，不把「计数单调递增」冒充能力增益 |

## 3. 本仓深度挖根因（一手现场 `first_hand_evidence.json`）

本仓**器官齐备、闭环未通**：`svagent/` 有 488 个模块，含 `improvement_memory.py`（SIM 四要素、预测命中率、回归、因果门禁、迁移决策）、`evolution_closure.py`、`self_evolving.py`，`tools/evolution_cycle.py` 已有 12 子命令，`tools/heartbeat_evolution.py` 已有夜间 1–2 次实质动作。但真实运行链路存在五处结构性缺口：

| 编号 | 缺口 | 一手现场证据 |
|---|---|---|
| **G1** | 提案生命周期缺失 | `evolution_proposals.jsonl` **212 条全 `proposed`**，时间全停在 `2026-11-30T04:01:15Z`；无 ID、无活跃上限、无淘汰；心跳 1 条提案无预测/观测字段 |
| **G2** | SIM 四要素未接线到心跳/执行器 | `tools/knowledge_cycle.py` 仅在关键词表里提到 `improvement_memory`/`self_evolving`，**运行态零 import 调用**；`evolution_closure.py` docstring 自述「真实心跳从不调用」 |
| **G3** | 无非退化配对守卫 | 心跳每夜仅输出当夜绝对值，无与上夜逐指标配对差与退步归因；单调递增审计目录/RDB 序号不等于能力不退步 |
| **G4** | Safari 无跨夜去重与候选库 | 固定 `cat:cs.AI OR cat:cs.SE` query，只留最新 3 条 Atom，无 arXiv id 去重、无与仓内 156 个 `audit_*` 目录的去重提示、无 `SIGNAL→DEEP_DIG→COMPILED` 状态 |
| **G5** | 无元层慢循环 | 改进「如何改进」仍靠主会话手工调参，缺双时间尺度的元层统计与加严提案 |

## 4. 落地实现

新增 `tools/evolution_governance.py`（纯函数 + 单一 append-only 写盘入口），并最小侵入接线 `tools/heartbeat_evolution.py`（窗口/配额/allowlist/受控枚举/常量零改动）：

1. **Ratchet 裁判可靠性闸门** `judge_reliability_gate()`：冻结反例回放全绿才 `RELIABLE`；否则按 `fpr >= (1-τ)/2`（τ=0.8）拒绝任何淘汰。
2. **SIM 四要素提案生命周期** `propose()` / `observe()` / `retire_stale()`：复用 `svagent.improvement_memory.ImprovementRecord` 计算 `prediction_hit_rate / has_regression / causality_ok`；规范化幂等 ID；活跃上限 12（满额拒新，不误删）；因果门禁（observed ≥ predicted）；有回归禁止 `ACCEPTED`；超龄 7 天且裁判可靠才 `RETIRED`。
3. **非退化配对守卫** `pairwise_regression()`：逐指标带方向的配对差（反例回放、心跳自咬、ERROR 模块数）+ 冻结反例/自咬失败归因，任一项退步即 `REGRESSION_DETECTED` 且 `auto_adopt_allowed=False`。
4. **Safari 去重候选库** `dedup_safari()`：arXiv id / 内容签名跨夜幂等，对照仓内目录 id 给出 `repo_id_hits`，状态 `SIGNAL` 且 `auto_compiled=False`。
5. **元层慢循环** `meta_cycle()`：≥2 次快循环后产出 `META_PROPOSAL`，携带预测命中率、复发提案、退步统计，按夜幂等；只提案不自动改生产判据与配额。

**边界**：台账 `life_kernel/data/evolution_governance_log.jsonl` 被 `LEDGER_RE` 覆盖，不进 manifest / 推送；不 import `life_kernel.kernel`、不联网于内核层、不编译门禁、不进 verdict、不翻三值六字段、Ambient 恒 0。

## 5. 真实演练与判据自咬

四步 `MANUAL` 演练（不消耗夜间配额，落盘 `live_rehearsal.json`）：两夜 `CRITERION_IMPROVE` 均 `RELIABLE / NO_REGRESSION`，第 2 夜触发 `META_PROPOSAL`；两次 `SAFARI` 同 id 由 `SAFARI_SIGNAL` 正确转为 `SAFARI_DUPLICATE`。治理台账 9 行（激活提案 2）。

**判据自咬（发现缺陷即改工具，不放宽）**：
- 演练暴露 `PAIRWISE_CHECK` 缺 `ts`，导致次夜配对检查被 `append_events` 幂等去重吞掉 → 给 `pairwise_regression` 增 `ts` 参数并在接线处传入，守卫断言两夜 `ts` 不等；修复前已落盘 1 条无 `ts` 历史行按 append-only 不回改，夜 3 演练 `post_bite_rehearsal.json` 证实修复后独立落盘、`META_DUPLICATE` 幂等生效。
- 单测暴露 `propose` 阶段把未观测命中率记为 `0.0`（冒充预测全落空）→ 改为未观测时 `None`。
- 单测暴露 `observe` 未拦截对已关闭提案的二次观测 → 增加既有 `OBSERVATION` 事件检查。

## 6. 验收与后续途径

- 守卫测试 `tests/test_evolution_governance_20261226.py` **10/10** + 既有心跳守卫 **13/13** = **23/23**；审计 `verify-audit` **60/60 锚点、零 miss、all_ok=true**；
- 冻结五件套、判定三值 `GAP_INCONCLUSIVE/l3=false/absolute=false` 与六字段零漂移；不推送，按「先攒批再推」。

**后续提升途径（按杠杆排序，均需用户逐项裁定）**：
1. 把 212 条历史 `proposed` 提案按本轮生命周期状态机做一次**只读回放治理**（不回改历史台账，另立迁移回执），量化真实复发率与淘汰候选；
2. 将治理闭环从心跳扩展至 `tools/evolution_cycle.py` 的 `sync/finalize`，使每轮精确同步也带事前预测与事后配对观测；
3. 在 E1 正式立项的冻结 paired 集与双向阈值获用户裁定后，把当前影子配对守卫与 E1 双向阈值对接（当前不越权实施 E1 阈值化）；
4. 元层慢循环累积 ≥7 夜真实统计后，由用户裁定是否将某类加严提案编译为新守卫（今日不自动改判据）。

## 7. 最终验收（append-only，2026-12-26 现场）

- 前锁 `audit_self_evolution_deepening_20261226/`：`prereg 3753a03b`、`anchors 60/60 逐字节唯一命中 87b8ae30`、零 miss / 零豁免，`verify-audit all_ok=true`；
- 守卫测试 `tests/test_evolution_governance_20261226.py` **10/10** + 既有心跳守卫 `tests/test_heartbeat_evolution_push_20261226.py` **13/13** = **23/23**；
- 真实台账增长另立 **RDB-20 / E1 rebaseline22**（208/208、反例 5/5、verify 35/35、三值六字段守恒），Tier-1 10→11 等既有基线按单调递增同步，旁车 514 条零缺失零失配；
- 全量 pytest **12983 passed / 2 skipped / 12985 collected，0 failed**，`finalize FINALIZE_ALL_OK`、`accept all_ok=true`、`QUICK GREEN`、`PUSH_NOT_DUE`；冻结五件套与三值 `GAP_INCONCLUSIVE/l3=false/absolute=false`、六字段零漂移。
- **运行节拍量化**：心跳 workflow 每小时 4 个 UTC 错峰拍（:07/:22/:37/:52），北京夜间 22:00–06:00 共 8 小时 → **32 拍/夜**；每夜配额 2 次（1 SAFARI + 1 CRITERION_IMPROVE）由前 2 拍执行，其余 30 拍幂等返回 `QUOTA_FULL`，失败不消耗配额允许下拍重试。知识资产现场 459 探针 / 449 报告 / 142 知识卡 / 308 唯一 arXiv。本轮按「先攒批再推」不推送。
