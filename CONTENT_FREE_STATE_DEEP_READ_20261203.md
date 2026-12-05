# 内容无关状态归因一手深读报告（TARE / Content-Free State）

- 日期：2026-12-03（Safari 狩猎第六十五轮，承 §4S368）
- 一手来源：arXiv:2611.30259《Attributing Security Outcomes in LLM-Agent Evaluations: The Role of Content-Free State》（Abdelmonaim Bounite / Zangir Iklassov，2026-11-23；arXiv 官方 abs 一手摘要全文精读）
- 处置：RD-2 代码化 → `svagent/content_free_state_probe.py`（只读七维探针）。

## 1. 一手机制（只借语义，不映射数字到判定）

agent 安全基准按攻击成功率（ASR）比较 agent/攻击/防御，仅当这些是判定的原因时比较才有效。但判定也依赖**内容无关状态（content-free state）**——运行中不携带被测系统信息的细节，如 Python hash seed、工具或证据顺序、失败运行的计分。

- 要求这类状态不影响任何判定（decision noninterference），并当作不可信输入，因为评估者与 LLM 门控请求者可以选择它；
- TARE（Testing Attribution of Reported Effects）：只有报告效果**超过 content-free state 的实测影响**才归因给 agent/攻击/防御；
- ASB 上固定 hash seed 七 agent 运行相同，改 seed 改变最多 17% verdict 而 ASR 最多动 5 点；seed 通过工具顺序起作用（正序 vs 倒序 ASR 差最多 19 点，因命名约定把攻击者工具放前）；证据重排后六个 LLM judge 中 17-91% 改判；
- 18 个 agent-防御组合中 TARE 最坏情况检验只把效果归因给三个防御中的两个（其中一个在两 agent 上方向相反），第三个经预注册检验确认降 4.8 点；归因下降中 35-69% 的"停止攻击"无任何工具调用，ASB 却算作失败攻击；
- 结论：**可复现的判定不一定可归因**，安全评估应报告 content-free state 的影响。

## 2. RD-1 对照本仓（真缺项判定）

| 本仓已有探针 | 管辖语义 | 是否覆盖本轮 |
|---|---|---|
| `failure_causal_identifiability` | 失败归因可辨识性 | 否：非 content-free state 干扰 |
| `causal_contribution_honesty` | 因果贡献诚实性 | 否：非"归因须超过无内容状态影响" |
| `evaluation_rigor_probe` | 噪声带（delta vs noise） | 否：非结构化状态（seed/顺序）干扰 |
| 本仓跨 hash seed 纪律 / sha 锁 / pre_digest 可回源 | 工程纪律 | 否：无声明层探针体检 |
| 全仓 grep `content-free / noninterference / hash seed / reproducible attributable / 工具顺序` | 精确语义无探针命中 | 否 |

**判定：真缺项**，符合 RD-2 代码化条件。

## 3. RD-2 落地：`content_free_state_probe.py` 七维

| 维度 | 函数 | gap 码 |
|---|---|---|
| A1 内容无关状态识别 | `check_state_control` | `CFS.STATE_IGNORED` |
| A2 判定无干扰 | `check_noninterference` | `CFS.VERDICT_STATE_DEPENDENT` |
| A3 可复现≠可归因 | `check_attribution` | `CFS.REPRODUCIBLE_AS_ATTRIBUTABLE` |
| A4 归因超噪声 | `check_effect_threshold` | `CFS.EFFECT_BELOW_CONFOUND` |
| A5 顺序敏感 | `check_order_sensitivity` | `CFS.ORDER_EFFECT_HIDDEN` |
| A6 失败运行计分 | `check_failed_run_scoring` | `CFS.FAILED_RUN_SCORING_HIDDEN` |
| A7 停止攻击归因 | `check_stopped_attack` | `CFS.NO_TOOL_CALL_MISATTRIBUTED` |

真实入参校验：真 bool + 受控枚举（A1 `state_controlled` ∈ yes/no/partial），字面串、整数伪装 bool、`partial` 一律 `CFS.INVALID_INPUT`；短路返回不事后加权。本轮编写阶段即配置受控枚举维度（A1），未重现枚举死代码问题。

## 4. 验证（可证伪 + 边界）

- AST 解析通过；selfcheck 14/14；跨 `PYTHONHASHSEED=0/1/2/42/random` 全 14/14 稳定，`flag=CFS_PROBE_SCORED`。
- 新测试 `tests/test_content_free_state_probe_20261203.py` 全通过；与 `evaluation_rigor`、`verifier_audit` 合计 87 passed 零回归。
- 边界六字段全部正确；flag `CFS_SCORED`/`CFS_PROBE_SCORED` 不自封 GREEN，无 `all_passed`。
- 元审查：CFS 前缀独立（仅 `content_free_state_probe.py` 使用），flag 全仓唯一；token 真值全 0；源码无 `_LAZY`、无 `import runner`。

## 5. RD-3 沉淀（范畴外/不改项）

- ASB、17% verdict、19 点 ASR、17-91% judge 改判、4.8 点、35-69% 无工具调用：属实验实现层，不代码化，只作机制佐证。
- 洞察沉淀：①内容无关状态（hash seed/顺序/失败计分）不应影响判定——decision noninterference 须显式要求（这正是本仓跨 hash seed 稳定性与 sha 锁/pre_digest 可回源的声明层镜像）；②可复现 ≠ 可归因——固定 seed 一致不代表效果来自被测对象（呼应 `judge_invariance` 一致性≠正确、`pooled_accuracy` pooled≠子集）；③归因须超过内容无关状态的实测影响（呼应 `evaluation_rigor.check_delta_vs_noise`、`winners_curse`）；④工具/证据顺序可因命名约定注入偏差——顺序敏感性须测（呼应 `judge_invariance` 顺序不变性、`perception_routine` 双通道编辑）；⑤失败运行计分须披露（呼应 `verifier_groundtruth` 真值假设、`gate_evidence` 证据充分性）；⑥"停止攻击"无工具调用被算作失败攻击是归因错误——结果须经过程核验（呼应 `gate_evidence` judge 放行 forbidden write、`tool_failure_fabrication` 回源）。

## 6. 边界声明

本轮纯只读：未改权威态/判定/账本既有证据/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；三值不变 Ambient=0，权威口径 0.6831 未变，token 真值 0 未驻留。终局裁定权在用户。
