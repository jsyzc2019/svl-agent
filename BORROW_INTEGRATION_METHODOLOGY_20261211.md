# BORROW_INTEGRATION_METHODOLOGY_20261211.md — 已覆盖/部分覆盖项增量处理四环节（BIA）

> 触发：用户 2026-12-11 裁定原文——"现行真缺项处理方法很好，但对已覆盖或部分覆盖项建议优化处理方法，增加比对融优聚优消融环节，供你参考。"
>
> 定位：**元层面流程改进**——优化§9c 严格去重之后"已覆盖项如何处理"这一段，不碰真缺项流程（用户明确其"很好"）。候选探针，终裁权在用户。

## 1. 问题：把"命中"当终点，丢掉三类增量

现行 §9c 严格去重把借鉴项分两类：**真缺项** → 机制代码化；**已覆盖/同构** → 直接排除（不重复造牙）。后者是**正确的防冗余纪律**，但它是一个二元决策的终点——一旦判"已覆盖"，就不再问：

1. **融优**：部分覆盖项里，现有探针没覆盖的那一个维度，是不是值得吸收为 support 增强？（现行做法：另立新探针承接，方向对，但没留下"为什么是部分覆盖"的比对画像）
2. **聚优**：多个来源指向同一机制时，是聚合成更基础泛化的元原则（§9f），还是同源打折（KB-STRUCT02）、还是正交分列（§9e）？（现行靠人肉判断，无显式判据）
3. **消融**：声称"已覆盖"是否真的覆盖？融优产物声称有效，有没有做"去掉该维度看机制是否退化"的专门消融？（现行有守卫反例必红，但无维度级消融退化证据）

BIA 把二元排除**展开为四环节可审视画像**：比对 → 融优 → 聚优 → 消融。它不推翻任何既有去重判定，只是把隐含决策显式化、可证伪化。

## 2. 四环节（受控枚举 + 可证伪判据）

| 环节 | 核心问题 | 受控枚举 | 关键反例（必红） |
|---|---|---|---|
| **C1 比对 Compare** | 借鉴项与现有探针逐维差分，覆盖状态是什么？ | `fully_covered / partial_covered / structural_gap` | 声称全覆盖却有缺口→`COVERAGE_OVERCLAIM`；声称部分覆盖却藏起缺口→`PARTIAL_UNDISCLOSED` |
| **C2 融优 Merge** | 未覆盖维度是否吸收为 candidate support 增强？ | absorb(bool) | 全覆盖却融→`MERGE_UNNECESSARY`；改冻结面→`MERGE_TOUCHES_FROZEN`；无锚点→`MERGE_UNANCHORED`；有缺口却不融→`MERGE_OPPORTUNITY_MISSED`(flag) |
| **C3 聚优 Aggregate** | 多源同机制，聚元原则/分列/同源打折？ | `meta_principle / keep_separate / lineage_discount` | 同源称独立→`LINEAGE_NOT_DISCOUNTED`；正交强并→`ORTHOGONAL_FORCED_MERGE`；聚优产物进 verdict→`AGGREGATE_ENTERS_VERDICT` |
| **C4 消融 Ablate** | 融优/聚优产物经消融证伪了吗？ | `degrades / neutral / inconclusive` | 称有效无消融→`NO_ABLATION_EVIDENCE`；非临时副本→`ABLATION_OUTSIDE_TEMP`；中性称有效→`FALSE_EFFECTIVENESS_CLAIM` |

**共用不变量**：六字段恒定（`verdict_unchanged=True / consumed=False / is_gate_verdict=False / ambient_still_zero=True / enters_verdict=False / never_self_declare_L5=True`），真实 bool，非受控枚举/非 dict 入参一律 `INVALID_INPUT`。

## 3. 与本仓既有方法论的衔接（不重复造牙）

四环节不是新发明，而是把本仓已有零件串成闭环：

- **比对** ← `svagent/lineage_guard.py` 的 R2 高同构 downgrade / R3 部分重叠 flag；§9d `--recall/--dedup` 去重画像。
- **融优** ← §9c "机制代码化≠落盘采用"：融优只产 candidate support，落锚点、不动冻结面、不自动进判据。
- **聚优** ← `svagent/mechanism.py` P1"汇聚优于独裁" + `commentary.md` §936"汇聚不是处处最优"（两者并置防过度聚合）；`tools/knowledge_distill.py` 元原则凝炼（§9f）；KB-STRUCT02 同源打折。
- **消融** ← `commentary.md` §103 设计者约束消融 / §104 字段名语义消融 / §105 跨数据域消融 / §53 条件消融（唯一变量、临时副本、如实记录翻转）。

## 4. 真实示范结果（诊断性，不改既有判定）

对 darwin 报告已同构排除的四个探针跑 BIA：

| 探针 | 比对 | 融优机会 | 说明 |
|---|---|---|---|
| `skill_lifecycle_honesty` | partial | 是 | "平局归短裁决"未覆盖，DAR 探针新承接 |
| `evaluator_independence_honesty` | partial | 是 | "读评降级诊断、去留认实跑 E2"未覆盖 |
| `judge_information_set_probe` | fully | 否 | darwin 报告原文"已覆盖盲评去线索底层能力"，排除正确 |
| `improver_gain_controlled_honesty` | partial | 是 | "裸模型已会→删/收窄"前置决策未覆盖 |

**聚优发现**：DAR 四新维度与四老探针同源于 darwin 一份文档 → 按 KB-STRUCT02 必须打折，不得声称独立验证（BIA 对"同源称独立"判 `LINEAGE_NOT_DISCOUNTED`）。

**消融发现**：DAR 新维度有守卫反例必红（可证伪在场），但无"去掉维度看机制退化"的专门消融——BIA 对"称有效却无消融"判 `NO_ABLATION_EVIDENCE`，诚实标 `inconclusive` 则放行（自洽≠有效 KB-R07）。

**结论**：现行"直接排除"方向正确（真覆盖项确实 fully，不重复造牙），但对 3 项 partial 漏掉了可审视的覆盖画像；BIA 的价值是把隐含二元决策展开为可证伪四环节画像，**不推翻既有判定**。

## 5. 边界（不可破）

- 候选探针代码化 ≠ 落盘采用生产机制（§9c）。本探针只读、不进 verdict、不编译门禁、不翻三值六字段、不自封、不注册 `_LAZY`、不联网、不 spawn。
- 融优只增 candidate support，不改冻结面/三值/判据；聚优产物是可复用知识非新判据（§9f）；消融只在临时副本。
- 真缺项流程（§9c-§9g）保持不变——用户明确"很好"。
- 真实示范为诊断性，不改既有探针判定。
- selfcheck 全绿只证守卫在场，不证流程已被生产采用（KB-R07）。
- **终裁权在用户**：是否将 §9h 作为长期规范、是否落盘采用，均由用户裁定。

## 6. 入口

- 探针：`python3.11 svagent/borrow_integration_gate.py`
- 守卫：`python3.11 -m pytest tests/test_borrow_integration_gate_20261211.py -q`
- 真实示范：`python3.11 audit_borrow_integrate_20261211/demo_bia.py`
- 证据链：`audit_borrow_integrate_20261211/`（sources SHA `55b154b9` / prereg 编译前锁 / result / demo）
