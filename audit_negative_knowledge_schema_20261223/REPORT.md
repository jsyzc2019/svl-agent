# 负知识 schema 与规则四字段模板体检报告（2026-12-23）

> 授权：「按最高优先推」（2026-12-23 19:33 GMT+8），落实 `ZHIHU_HITL_RSI_DEEP_READ_20261223.md` 建议 1。
> 分析前锁定：`prereg.json` SHA8 **`2c9bc917`** + `.sha256` 旁车校验 OK；一手锚点 `audit_zhihu_hitl_rsi_20261223/sources/anchors.md` SHA8 `9cc5a56c`。
> 定位：`evidence_scope=negative_knowledge_schema_candidate_not_capability_evidence`；候选 schema 与只读体检，不编译门禁、不自动改生产规则、不进 verdict、不自封 L3/L5。

## 1. 做了什么

| 产物 | 内容 |
|---|---|
| `negative_knowledge.py` | 纯只读库：11 字段负知识条目校验（含 SHA256 格式、六字段边界、SIM 因果时序）、E1 拒绝台账机械迁移、规则四字段模板解析、同触发条件同目标反指令冲突检查、生产治理文档只读体检 |
| `rule_template.md` | 候选模板：`触发条件 / 适用范围 / 反例与区分案例 / 状态(draft\|active\|expired)` + 可选 `must/must_not:<target>`；**不自动生效** |
| `negative_knowledge.jsonl` | append-only，从 E1 拒绝台账机械导出首条真实负知识 `nk_e1_981847cca4a5fbc0` |
| `run_negative_knowledge.py` / `verify_negative_knowledge.py` / `result.json` / `manifest.json` | 主脚本、独立 verify、真实结果与目录级文件清单 |

## 2. 真实迁移与诚实现状

首条真实负知识来自 E1 首跑 `case_reject`（`fc415c7f`）：基线自身 `test_evidence_chain.py::test_audit_all_counts` 断言 `136 == 125` 导致安全侧零回退硬约束不成立。字段映射完全机械，证据 SHA256 `c00a2bc7…` 为原台账行字节哈希。

**源台账缺字段如实标注**：`retry_condition` 与 `discriminating_counterexample` 在 E1 原台账中不存在，按 prereg 字面记 `not_recorded_in_source`，**不编造**。这恰好量化了文章 A5「回退理由丢失 → 重复提议同一坏规则」在本仓的实际缺口：即便已有拒绝台账，也尚未记录「何时可重试 / 用哪个反例区分」。

**生产治理文档只读体检**：`AGENTS.md` / `OPERATING_AUTHORITY.md` / `PUSH_POLICY.md` 四字段模板完整覆盖 **0/3**；本轮按授权「不自动改生产规则」，三个文件 SHA256 与 prereg 冻结输入全等。

## 3. 负向注入与验收

9 项负向/正向注入全按预期：缺必填字段 `NK_MISSING_FIELD`、非法证据 SHA `NK_INVALID_INPUT`、六字段越界 `NK_BOUNDARY_VIOLATION`、观测早于预测 `NK_CAUSALITY_VIOLATION`、同触发条件 `must` + `must_not` → `RULE_CONFLICT`、非法状态、缺反例均被拒；干净条目与无冲突规则集放行。

- `verify_negative_knowledge.py`：**13/13 PASS**，机械导出 `decision_branch=case_pass`
- 配套 B11 目录计数维护：新增 2 个审计目录 → 两处断言 136→138 并补注释，另立 E1 rebaseline2 prereg `0abbeb41`（承 `891e0de0`，历史 `result_rebaseline_891e0de0.json` 保留）；E1 paired 复跑 208/208、反例 5/5、verify **33/33 PASS**，`case_pass`
- `status.py --quick`：QUICK GREEN，冻结五件套零漂移，三值 `GAP_INCONCLUSIVE/false/false` 与六字段守恒

## 4. 边界与后续

- 本轮只交付候选 schema + 只读体检，不改 `AGENTS.md` 等生产治理文件、不注册 `_LAZY`、不编译门禁、不推送。
- 若用户裁定采纳，下一步才是在独立批次中把「负知识条目字段」补入 E1 拒绝台账写入端、给生产规则加四字段模板，并做维度级消融（去掉负知识看是否重复提议坏规则）；按『先攒批再推』，B45 后本地增量 §4S773–§4S788 继续攒批未推送。
