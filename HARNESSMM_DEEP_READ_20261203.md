# HarnessMinusMinus 阅鉴报告（arXiv:2610.32813 + microsoft/HarnessMinusMinus）

## 0. 取证纪律与范围

- 一手来源：
  - arXiv 官方 abs 页 `https://arxiv.org/abs/2610.32813`（摘要全文 WebFetch 核实）。
  - GitHub 仓库 `https://github.com/microsoft/HarnessMinusMinus`（Trees API 718 条目 `truncated=False`；raw 一手源码逐行精读）。
- 范围纪律：只读阅鉴，不安装、不执行其脚本、不改本仓判定态、不出域 token。以下为机制事实与对照分析，不是采纳建议。终局裁定权在用户。
- 入账核对：`2610.32813` / `HarnessMinusMinus` 账本计数均为 0（阅鉴前）。

## 1. 论文画像（一手事实）

| 项 | 事实 |
|---|---|
| 标题 | HarnessMinusMinus: A Technical Report on Efficient Agent Harnesses |
| 作者 | Yuhua Jiang / Chang Xu / Feifei Gao / Li Zhao |
| 版本 | 2026-10-23 v1 → 2026-11-06 v2 → 2026-11-28 v3（cs.AI） |
| 仓库 | microsoft/HarnessMinusMinus（Apache-2.0；README 标题为 "Recursive Self-Improvement for Harness Token Efficiency"） |

### 一手摘要核心（逐条）

> "Agent harnesses often invoke reasoning after each tool result, even when earlier calls have already determined subsequent actions."

- **EDG（Executable Decision Graphs）**：把已解析的 native actions 与 literal arguments 绑定到因果依赖与 public execution guards；跨 tool transition 保留决策，让后续反馈只决定其 readiness，而不重新生成其内容。
- **GDR（Guarded Decision Reuse）**：保留图并激活 eligible 节点。
- **CCS（Certified Callback Substitution）**：经 native tool interface 执行节点，并记录相应 reasoning callbacks 的省略。
- **RSI**：用训练反馈改进"构建与执行图"的规则，validation 选部署配置；**actor 权重固定**，新语义决策把控制权交回原推理模型。
- 实证（只借机制不映射判定）：HumanEval 成功率 90.82% 不变、Tokens/task 66.72→47.02（省 29.54%）；DeepSeek Harness 71.43%→85.71%、96.28→11.62（省 87.93%）；MBPP 消融比单次图省 26.91%、比保留回调省 19.52%。README 另列 GAIA2 / MiniWoB++ 视觉智能体结果。

## 2. 仓库核心机制精读（逐行取证）

### 2.1 guard.ts —— 守卫只读观测回执、known/unknown 分离、fail-closed

- 注释逐字："Every guard reads observed native receipts only. `known` separates 'the evidence says no' from 'the evidence cannot be read'; both refuse admission, but only the former is a definite negative."
- `receiptGuard` / `localGuard` 均先尝试把 `native_text` 解析成对象；解析失败 → `known:false, eligible:false`。
- `localGuard` 注释逐字："Deterministic, closed, and fail-closed on unreadable evidence." 要求 `required_receipt_fields` 声明且 guard 键都在 `FIELD_MAP` 内，否则拒绝。
- `json_equals` 的 path 遍历拒绝 `__proto__/prototype/constructor`（原型污染防护）。
- 证据类型严格：return_code 必须 `Number.isSafeInteger`，stdout 必须 string，expected 字面量非空。

### 2.2 controller.ts —— 只决策不执行、受界选择、证书绑定、反事实诚实

- 注释逐字："The controller owns admission, commitment and certification. It never executes: the host dispatches the returned call through the native interface and reports the receipt through `observeTool`."
- 准入先行：只有 admitted candidates 进入 selector；selector "may only pick a label it was given"；label 不在给定集合 → `jev/slow-fallback` 回退慢推理。
- 公共状态超 `maximum_public_bytes` → 直接 `sar/defer`（不付 selector 成本）。
- `guard_unknown` 单独成类：evidence 不可读时请求新 CoT，而不是硬断或误当作确定否定。
- `observeTool` 校验 name / hash(arguments) / slow_sequence 三者精确一致，否则抛错 "Substitution lacks exact native receipt or has intervening slow request"。
- 证书 `sar/substitution-certificate` 记录 `bypassed_slow_callback_id`（省略回调 ID）、`native_receipt_hash`、`native_result_sha256`、`valid_substitution`、`counterfactual_identity` 逐字 "unchanged native SDK llm/stream boundary; no claim of paired-parent trajectory equality"。

### 2.3 deployment_token_accounting.py —— 成本归因守恒

- 模块无 model-framework imports；"API usage remains authoritative for end-to-end input and output totals, while tokenizer offset mappings attribute transmitted text to non-overlapping content categories."
- 无法归因的文本（chat-template framing 等）明确记入 `unknown_tokens`，不硬塞进其他类别。
- 强断言：usage 非对象抛 TypeError、负 usage 抛 ValueError、`total != input + output` 抛 RuntimeError、无 choices/message 抛错。
- `canonical_hash`（sort_keys + 紧凑分隔 + ensure_ascii=False）与原子写（`.tmp` + `replace`）保证可回源与写入完整。

## 3. 对照本仓（RD-1，真缺项确认）

| 概念词 | 本仓命中 | 判定 |
|---|---|---|
| Executable Decision Graph / Guarded Decision Reuse / Certified Callback | 零命中 | 真缺项 |
| native receipt / bypassed callback / guard_unknown / decision reuse / callback omit | 零命中 | 真缺项 |
| unknown_tokens / counterfactual_identity | 零命中 | 真缺项 |
| fail-closed | 命中 disambiguation_gate / measurement_first_audit | 别的语义（消歧门/MFA），非决策复用守卫 |

既有 `heartbeat_*` 三探针管活性/写回守卫、`self_sustain_chain` 管自持链韧性、`contagion_guard` 管规范扩散、`decision_critical_memory` 管记忆决策关键性——均非"决策复用守卫 + 回执认证替换 + 成本归因守恒"的工程纪律。与 §4S301 三龙治水、§4S444 HDG 治理纪律同族但语义不重叠。

**结论：真缺项成立**，补检测侧七维。

## 4. 落地物：EDG 只读体检探针

- 文件：`svagent/executable_decision_graph_probe.py`；测试：`tests/test_executable_decision_graph_probe_20261203.py`。
- 七维全部只读体检，参数真 bool / 受控枚举 `yes|no|partial` / 非负 int；字面串、整数伪装 bool、`partial` 一律 `EDG.INVALID_INPUT`；短路返回不事后加权；六字段边界固定；`*_SCORED` 不自封 GREEN；无 `all_passed`。

| 维度 | clean 码 | gap 码 | 体检的工程纪律（一手来源） |
|---|---|---|---|
| V1 | `EDG.NATIVE_RECEIPT_ONLY` | `EDG.PREDICTED_VALUE_GUARD` | 守卫只读 native receipt，不读预测值（guard.ts） |
| V2 | `EDG.KNOWN_UNKNOWN_SEPARATED` | `EDG.UNKNOWN_AS_NEGATIVE` | 区分"证据说否"与"证据不可读"（guard.ts） |
| V3 | `EDG.FAIL_CLOSED` | `EDG.FAIL_OPEN` | 证据不可读时 fail-closed（guard.ts） |
| V4 | `EDG.SELECTOR_BOUNDED` | `EDG.SELECTOR_UNBOUNDED` | selector 只从给定标签选+abstain 回退（controller.ts） |
| V5 | `EDG.CERTIFICATE_BOUND` | `EDG.CERTIFICATE_UNBOUND` | 证书绑精确回执+省略回调 ID（controller.ts） |
| V6 | `EDG.COUNTERFACTUAL_HONEST` | `EDG.COUNTERFACTUAL_OVERSOLD` | 不冒称配对父轨迹相等（controller.ts） |
| V7 | `EDG.UNKNOWN_TOKENS_EXPLICIT` | `EDG.UNKNOWN_TOKENS_HIDDEN` | 无法归因 token 记 unknown 不硬凑（token accounting） |

## 5. 验收（全部通过）

- AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 `EDG_PROBE_SCORED 14/14`。
- pytest 新测试 24 项 + 近亲（HDG/contagion_guard/decision_critical_memory/self_sustain_chain）91 项零回归。
- flag `EDG_SCORED` / `EDG_PROBE_SCORED` 各自唯一；全仓 210 个 `_SCORED` 零跨文件重复。
- 六字段精确核验 ALL_OK：`verdict_unchanged=True` / `consumed=False` / `is_gate_verdict=False` / `ambient_still_zero=True` / `enters_verdict=False` / `never_self_declare_L5=True`；无 `all_passed`。
- 自检自纠：编辑 selfcheck 时曾误删返回块致输出 `null`，当场识别并补回计算与返回，重新验证全绿——检查手段本身未骗过判定。

## 6. 沉淀的纪律（不改判定）

1. **决策复用要客观锚 + 可回源**：守卫只读观测回执不读预测值；证书绑定精确回执与省略回调；伪造"配对轨迹相等"须明示不声称。
2. **不可读 ≠ 否定**：证据不可读要单列 known/unknown 并 fail-closed（回退慢模型），不硬断也不误判。
3. **成本归因守恒**：无法归因的明确记 `unknown_tokens`，总额与分项强断言对齐——映射本仓"零出域、不删仓、可回源、append-only"纪律。

范畴外/不代码化：性能数字（HumanEval/DeepSeek/GAIA2/MiniWoB++ 的百分比）属实验层不映射判定；RSI 训练规则/actor 权重属模型训练层，本仓不调 LLM（token 真值 0），只借其"规则可审计 + validation 选配置"的纪律语义。

## 7. 边界不变声明

本次为只读阅鉴：未安装 HarnessMM、未执行其任何脚本、未改本仓权威态/判定/账本既有证据、未解锁 GATED、未注册 `_LAZY`、未改被评 judge、未自封 L3/L5、未开 WMA、未删仓；权威口径 0.6831 未变；token 真值 0 未外泄。终局裁定权在用户。
