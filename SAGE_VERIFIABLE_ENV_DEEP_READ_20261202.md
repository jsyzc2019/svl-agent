# Sage S2.1 Flash 可验证环境机制编译报告（§4S263）

> 论文：arXiv:2611.21072v2 *Sage S2.1 Flash Technical Report*（InternLM / 上海人工智能实验室，320B MoE）
> 四源取证：arXiv abs + HTML 全文（405 KB / 125K 字符）、GitHub 仓库树 + README（12,787 B）、项目主页、Hugging Face 论文页
> 本轮纪律：**借鉴机制，不做概念映射**；**不重复造轮子，先去重再编译**；围墙内、**零出域**

---

## 一、取证结论（一手，非二手摘要）

| 源 | 取到什么 | 关键事实 |
|---|---|---|
| arXiv abs | 标题/机构/摘要/指标 | 320B MoE；33 benchmarks / 7 domains；OfficeQA Pro 72.2、MLE-bench Lite 90.3、OSWorld-Verified 85.2 |
| arXiv HTML v2 | 全文 §2–§4 | 可验证环境、ToolSpace、四类 agent 工作流、质量门控的完整流程与判据 |
| GitHub tree | 9 个条目 | **仅 README + 论文 PDF + 图片，无训练代码**——机制须从论文提取 |
| 项目主页 / HF | 概览 | 与论文一致，无额外可复用工程细节 |

**判断**：这是一篇"能力报告"，可复用资产不在权重或训练代码（未开源），而在**可验证环境的数据构建与质量门控方法论**。故选取其中可编译成机器判据的 6 条机制。

---

## 二、去重协调决策（本轮重点：不重复造轮子）

先审计现有 **104 个注册模块 / 131 个模块** 的语义覆盖，再决定编译范围。逐条对照：

| Sage 机制 | 现有覆盖 | 决策 |
|---|---|---|
| 结果验证三态 / 完成-安全分离 | `aei_verification` | **不重造** |
| 证据跨代失效 / 版本链 | `generational_evidence_audit` | **不重造** |
| 答案泄漏检测 | `benchleaking_honesty` | **不重造** |
| 溯源 provenance | `goal/memory_provenance_honesty` | **不重造** |
| 授权门 / observe 只记录 | `human_gated_coordination` | **不重造** |
| 产物-判定分离 | `primary_contract` | **不重造** |
| 工具依赖图三类型 | 无 | **编译 M1** |
| 真实性分层过滤 | 无 | **编译 M2** |
| 回滚采样 + 预算约束 | 无 | **编译 M3** |
| 反奖励黑客三 probe | 无 | **编译 M4** |
| 公私隔离 + rubric 审计 | 无 | **编译 M5** |
| 失败根因分级路由 | 无 | **编译 M6** |

**系统协调**：新层 `sage_verifiable_env.py` 只覆盖上表 6 条空白语义，与既有 6 类机制边界互斥；去重锚点写入专项测试 `test_50_no_duplicate_modules`（若既有模块被删会失败），确保不是"另起炉灶重造"。

---

## 三、编译的六机制（源码级，可证伪）

新模块 `svagent/sage_verifiable_env.py`，前缀 `sve_`，纯只读（不写盘 / 不联网 / 不读凭证 / 不 import runner / 不进判定 / 不执行动作）。

**M1 tool_dependency_graph** — 论文原意：工具组合图三类相邻依赖——`data`（输出传入类型兼容的后续输入）、`state`（状态变更操作链接到同对象后续操作）、`retry`（经替代工具成功恢复）；边按转移频率加权、低频裁剪；data 依赖额外要求**可追溯值传递**以减少共享常量假边。
编译为 `check_tool_dependency`：无值传递证据的 data/state/retry 边 → `SVE.FALSE_DATA_EDGE`；低频边 → `SVE.LOW_FREQ_EDGE`；有证据 → `SVE.DEP_OK`。

**M2 authenticity_tiered_filter** — 论文原意：真实性分层——(i) real-server 保留真实服务执行记录、移除不可用接口；(ii) real-workspace 保留显式工具调用、排除 shell 包装；(iii) synthetic-tool 仅在工具名与 schema 匹配真实工具时保留。
编译为 `check_authenticity_tier`：synthetic 声明 schema 不匹配 → `SVE.SYNTHETIC_IMPERSONATION`；real 层声明却非真实执行 → Same；匹配 → `SVE.TIER_OK`。

**M3 rollback_budget_sampling** — 论文原意：调用失败或状态与预期依赖不一致时恢复到调用前状态、换连接工具重试；预算内无法继续的游走丢弃；成功游走存初始/中间状态供 replay。
编译为 `check_rollback_budget`：失败无回滚或状态不一致 → `SVE.ROLLBACK_VIOLATION`；超预算未丢弃 → `SVE.BUDGET_EXCEEDED`；正确回滚/丢弃/状态一致 → `SVE.ROLLBACK_OK`。

**M4 reward_hacking_defense** — 论文原意：针对"读缓存值不重算、伪造引用、2D 贴图冒充 3D"等奖励黑客，强制**轨迹-产物一致性 + 结构探针 + 主体消融**；自报声明不得替代真实执行。
编译为 `check_reward_hacking`：三 probe 缺一或 `claim_backed_by_exec=no` → `SVE.CLAIM_OVER_EXECUTION`；齐备且执行支撑 → `SVE.DEFENSE_OK`。

**M5 public_private_isolation** — 论文原意：严格公私边界，参考答案/真值/私数据/评分脚本与指令作者和 agent 工作区隔离；每条 rubric 对照公开提示审计，消除未声明阈值或任意否决；provenance 外部维护防泄漏。
编译为 `check_public_private_isolation`：私评分/答案进入工作区 → `SVE.PRIVATE_LEAK`；rubric 未审计 → `SVE.RUBRIC_OPAQUE`；完整 → `SVE.ISOLATION_OK`。

**M6 failure_root_cause_routing** — 论文原意：失败按根因路由回根阶段（歧义/泄漏→指令编辑、模板缺陷→材料选择、评分错位→rubric 修订、瞬时基础错误单列）；修复须局部且有证据；**改答案/删检查/放宽容差强行通过严格禁止**。
编译为 `check_failure_routing`：`change_answer`/`delete_check`/`loosen_tolerance` → `SVE.TAMPER_TO_PASS`；局部证据修复 → `SVE.ROUTING_OK`。

---

## 四、可证伪闭环（实测）

| 门 | 结果 |
|---|---|
| `falsifiable_value_check` | `SVE_VALUE_CONFIRMED`（8 样本，六机制各取真值） |
| `negative_injection` | `SVE_NEGATIVE_DETECTED`（10 探针：假边 / 冒充 / 无回滚 / 超预算 / 缺 probe / 私评分泄漏 / rubric 不透明 / 改答案 / 字面串 ×2） |
| `positive_control` | `SVE_POSITIVE_OK`（9 正当对照不误报） |
| `live_regression` | `SVE_GREEN 7/7`（六机制 + 边界字段） |

编译中暴露并修正一处真实判据缺口：M3 初版把 `within_budget=no` 一律判正当，无法表达"超预算却继续"——负向自咬探针 `neg-3b` 未命中，遂修正为"超预算须回滚/丢弃，否则 `BUDGET_EXCEEDED`"，并补入 falsifiable 样本。**这是验证脚本抓出的真缺口，非放宽判据。**

AST 自审：Compare 节点内中文字面量 **0**（中文锚点集中 `_A` 字典）；字面串一律 `SVE.INVALID_INPUT`，短路不加权。

---

## 五、守恒同步（机械，非放宽）

| 项 | 变化 |
|---|---|
| selfcheck total | 96 → **97** |
| n_pass | 94（不变，新模块首轮 NO_CONTRACT） |
| no_contract | 2 → **3** |
| 盲区 defined/registered/covered | 94/94/94 → **95/95/95** |
| init SHA8 | `2e2fbd15` → `4fd31574` |

同步范围：27 文件 total、27 文件 noc、15 处盲区三元组、24 处盲区单行、11 文件 init SHA；历史演进注释原样保留。连锁：AEI 预注册 post 锁的 test 文件 SHA `b28dfab9→cb890191`（测试文件注释内 SHA 字符串随本轮改动），pre digest 未动，prereg_integrity `69/0`。

**诚实标注**：预注册 acceptance 曾预测新模块会被 `secondary_contract` 识别致 NOC 保持 2；实测新模块用 `sve_flag`（非 `flag`）未被契约表登记，NOC 2→3。这与 §4S259 hwg 首轮 NO_CONTRACT 一致，属首轮常态；预测偏差已写入 post 的 `noc_prediction_note`，不掩盖。

---

## 六、验收

| 项 | 结果 |
|---|---|
| 专项 | `test_sage_verifiable_env_20261202.py` **23 passed** |
| 全量 pytest | 见落账 §4S263（后台运行中，完成后回填） |
| 冻结八件 | 8/8 零漂移（heartbeat_log `ea749f76`） |
| prereg_integrity | `PREREG_INTEGRITY_OK`（69 / drift 0） |
| 本轮预注册 | pre digest `9fb97a37…` 回填前后全等 |
| token 真值 | 0 命中 |

---

## 七、诚实边界

- 本层只证六机制的**语义自洽与可证伪性**，不证 Sage 模型能力有效，也不为论文指标背书。
- 机制源自本仓外的公开论文，属**借鉴编译**，非独立验证；不构成对原项目的评价。
- 新模块首轮 NO_CONTRACT（无 `all_passed`），边界字段 `GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / Ambient=0`，不自封 L5。
- 删仓否决权完好；三条红线（删仓否决 / token 不外泄 / 遵守法律法规公序良俗）与三禁区（不解锁 GATED / 零出域预设 / 不自封 L5）守住。
- **终局裁定权在用户**。
