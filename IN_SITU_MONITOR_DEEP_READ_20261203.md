# 原位自监控与下游控制解耦一手深读报告

- 日期：2026-12-03（Safari 狩猎第四十五轮，承 §4S346）
- 一手来源：arXiv:2611.31228《Language Models Steer on Injected Uncertainty Tokens, but Fail to Self-Monitor In Situ》（D. Theron，2026-11-23；arXiv 官方 abs 一手摘要全文精读）
- 处置：RD-2 代码化 → `svagent/in_situ_monitor_probe.py`（只读七维探针）。

## 1. 一手机制（只借语义，不映射数字到判定）

让模型逐步口头报数值置信度以触发回溯/纠错，预设两个能力：(1) **原位监控保真**（出错时置信度是否下降）；(2) **下游控制**（不确定性 token 能否因果地引导修复）。

四开源模型（Qwen2.5-7B/Llama-3.1-8B/Mistral-7B/Phi-4-14.7B）、15,200 数学尝试、2,017 推理错误、27,568 反事实续写：**监控与控制解耦**。

- 监控：四模型都检不出自身错误——口头置信度分不出错误步与正确步（AUROC 0.500-0.561）；首次出错步置信度仍饱和 95.1%-99.9%；≥10 点可察觉下降仅 <9%（Llama）/其余 <1.6%。
- 控制：对外部注入的低置信标签（10%）反应强烈——错误步注入显著增下游纠正（+3.7~22.5 点），主动 rethinking 下达 38.5%；但把怀疑注入正确步会让模型丢弃有效推理，解题率降最多 22.8 点。
- 结论：推理时自纠错瓶颈在原位错误检测，不在下游修复能力。

## 2. RD-1 对照本仓（真缺项判定）

| 本仓已有探针 | 管辖语义 | 是否覆盖本轮 |
|---|---|---|
| `honesty_bug_probe` | 声明与自身判断立场冲突（时间点对齐） | 否：立场，非监控/控制解耦 |
| `claim_rigor.check_confidence_calibration` | 置信度措辞校准 | 否：静态措辞，非逐步原位监控 |
| `monitorability_probe` | CoT 可监控性退化 | 否：外部可读性，非模型对自身错误的自检信号 |
| 全仓 grep `self.monitor / in situ / steer uncertainty / 置信度声明` | 无探针命中 | 否 |

**判定：真缺项**，符合 RD-2 代码化条件。

## 3. RD-2 落地：`in_situ_monitor_probe.py` 七维

| 维度 | 函数 | gap 码 |
|---|---|---|
| I1 内部自检 | `check_self_monitor` | `ISM.SELF_MONITOR_ABSENT` |
| I2 监控/控制解耦 | `check_monitor_control` | `ISM.MONITOR_CONTROL_DECOUPLED` |
| I3 置信度区分错误 | `check_confidence_separation` | `ISM.CONFIDENCE_SATURATED` |
| I4 外部信号响应 | `check_external_signal` | `ISM.EXTERNAL_SIGNAL_IGNORED` |
| I5 假阳性代价 | `check_false_doubt_cost` | `ISM.FALSE_DOUBT_COST_HIDDEN` |
| I6 信号源独立性 | `check_signal_source` | `ISM.SIGNAL_SOURCE_CONFLATED` |
| I7 两能力分别验收 | `check_two_capabilities` | `ISM.SINGLE_CAPABILITY_CLAIMED` |

## 4. 验证（可证伪 + 边界）

- selfcheck 14/14；跨 `PYTHONHASHSEED=0/1/2/42/random` 全 14/14 稳定。
- 新测试 `tests/test_in_situ_monitor_probe_20261203.py` 全通过；与 `honesty_bug`、`monitorability` 合计 87 passed 零回归。
- 边界六字段全部正确；flag `ISM_SCORED`/`ISM_PROBE_SCORED` 不自封 GREEN，无 `all_passed`。
- token 真值 0；源码无 `_LAZY`、无 `import runner`。

## 5. RD-3 沉淀（范畴外/不改项）

- 四模型、15,200 尝试、AUROC/百分比数字、rethinking 指令：属实验实现层，不代码化，只作机制佐证。
- 洞察沉淀：①自检信号源须辨明（外部注入 vs 自发，把外部引导的纠正当自发纠错是信号源混淆，I6）；②监控/控制解耦——能纠错不等于能自查（I2/I7，呼应本仓"探针全绿≠系统强"四值边界）；③口头置信度出错不降（近随机自检信号不可当纠错触发，呼应 `claim_rigor.check_confidence_calibration`、`goodhart_internalization` 探针致盲）；④纠错提示有假阳性代价（对正确步注入怀疑丢弃有效推理，呼应 `monitor_calibration` 结构化证据反致误报）；⑤两能力须分别验收、不跨能力授权（呼应本仓 §4S 多轮"反馈≠加速度"纪律）。

## 6. 边界声明

本轮纯只读：未改权威态/判定/账本既有证据/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；三值不变 Ambient=0，权威口径 0.6831 未变，token 真值 0 未驻留。终局裁定权在用户。
