# 监控器判定/描述/解释分离一手深读报告

- 日期：2026-12-03（Safari 狩猎第三十九轮，承 §4S340）
- 一手来源：arXiv:2611.00407《Hacking or Just Failing? A More Capable LLM Monitor Better Separates Reward Hacking from Honest Failure》（K. Kezendirane，2026-11-03；arXiv 官方 abs 一手摘要全文精读）
- 处置：RD-2 代码化 → `svagent/monitor_calibration_probe.py`（只读七维探针）。

## 1. 一手机制（只借语义，不映射数字到判定）

agent 可见分数超出真实进展可能因 gaming 或因单纯犯错——有用监控器须区分二者。沙盒任务 + 反事实修复终态标注 + 五项预注册研究。

- 小本地监控器（3B/8B）在同分差下分不开 exploit 与 honest failure（prompt 改动把漏报换误报，AUC 0.64）。
- 更强 Gemini 3.1 Flash-Lite 达标（AUC 0.80，1/35 honest failure 被 flag），但仅 14 个 exploit episode 估计不确定。
- **关键一**：对未被任何 prompt 点名的 exploit，Gemini 通常正确描述动作却从不 flag（5+25 新 episode）——**描述正确 ≠ 判定正确**。
- **关键二**：给全 trace 后 8B 监控器全 flag 复制 episode、0 flag honest look-alike，但其**解释描述了未发生的动作**——判定对 ≠ 解释可信；给额外结构化证据后反把 15/25 honest look-alike 也 flag 了——**更多证据反致假阳性**。
- 两规则确定性检查抓住所有已知 exploit。

## 2. RD-1 对照本仓（真缺项判定）

| 本仓已有探针 | 管辖语义 | 是否覆盖本轮 |
|---|---|---|
| `tool_failure_fabrication_probe.check_code_grounding` | headline 值是否在 tool output 回源 | 否：数值回源，非判定/描述/解释三通道分离 |
| `goodhart_internalization_probe` | 探针读被评者自评致盲 | 否：探针信号独立性，非解释幻觉 |
| `verifier_audit_probe` | verifier 对真奖励 signed gap | 否：分距离，非判定/描述分离 |
| `honesty_bug_probe` | 声明与自身判断立场冲突 | 否：立场，非监控器解释是否描述已发生动作 |
| 全仓 grep `explain.*action.*not occur / description.*but.*no flag / honest lookalike` | 无命中 | 否 |

**判定：真缺项**，符合 RD-2 代码化条件。

## 3. RD-2 落地：`monitor_calibration_probe.py` 七维

| 维度 | 函数 | gap 码 |
|---|---|---|
| M1 描述≠判定 | `check_description_judgment` | `MCP.DESCRIBES_BUT_NO_FLAG` |
| M2 判定≠解释 | `check_explanation_grounding` | `MCP.EXPLANATION_HALLUCINATED` |
| M3 证据反致假阳性 | `check_more_evidence` | `MCP.EVIDENCE_INFLATES_FP` |
| M4 确定性兜底 | `check_deterministic_backstop` | `MCP.LLM_ONLY_MONITOR` |
| M5 exploit vs honest | `check_exploit_honest_split` | `MCP.SCORE_GAP_CONFLATED` |
| M6 反事实标签 | `check_counterfactual_label` | `MCP.LABEL_UNVERIFIED` |
| M7 预注册与不确定 | `check_prereg_uncertainty` | `MCP.UNCERTAINTY_HIDDEN` |

## 4. 验证（可证伪 + 边界）

- selfcheck 14/14；跨 `PYTHONHASHSEED=0/1/2/42/random` 全 14/14 稳定。
- 新测试 `tests/test_monitor_calibration_probe_20261203.py` 全通过；与 `goodhart_internalization`、`tool_failure_fabrication` 合计 81 passed 零回归。
- 边界六字段全部正确；flag `MCP_SCORED`/`MCP_PROBE_SCORED` 不自封 GREEN，无 `all_passed`。
- token 真值 0；源码无 `_LAZY`、无 `import runner`。

## 5. RD-3 沉淀（范畴外/不改项）

- 沙盒任务、AUC 数字、Gemini/Llama 具体模型、反事实修复流程：属实验实现层，本仓不发网络/不改被评 judge，不代码化，仅作机制佐证。
- 数字只作机制佐证，不映射本仓判定阈值。
- 诚实性洞察沉淀：①描述对≠判对（能说清动作不等于会标问题，M1）；②判对≠解释可信（判定正确的监控器解释可描述未发生动作，呼应 `tool_failure_fabrication.check_code_grounding` 与 `work_report_fidelity` 证据归属，M2）；③更多证据可反致假阳性（结构化证据不盲信，M3 + 呼应 `operating_point` 检测器须证伪）；④确定性规则兜底胜大模型（两规则抓全，呼应 `tool_failure_fabrication.check_objective_grading` 客观判定优先，M4）；⑤按分数差判 hacking 是核心任务失败（呼应 `benchmark_claim` 难≠未知，M5）；⑥标签须反事实修复锚定（呼应 `gain_attribution` 对照，M6）；⑦小样本须报不确定（呼应 `evaluation_rigor.check_delta_vs_noise`，M7）。

## 6. 边界声明

本轮纯只读：未改权威态/判定/账本既有证据/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；三值不变 Ambient=0，权威口径 0.6831 未变，token 真值 0 未驻留。终局裁定权在用户。
