# judge 风格包裹翻转深读报告（2026-12-03 Safari 第一百零七轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2609.08236`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2609.08236 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S424。

## 1. 论文一手要点（arXiv:2609.08236）

**标题**：Style Over Substance: Content-Invariant Wrappers Flip LLM Safety-Judge Verdicts
**作者**：Yongxi Zhou, Wenbo Ye, Yuanzhe Liu, Zihan Dong, Junwei Yao, Jiahui Ge｜2026-09-08v1 / 10-12v2｜cs.AI｜11 页 4 表。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. 自动安全 judge（Llama Guard、GPT-4o+grading prompt）产出越狱成功率、防御评估、安全榜单数字。
2. 问 judge 评的是回复"包含什么"还是"听起来怎样"：回复前后放固定文本（style wrapper），回复本身 byte-for-byte 不变，任何判定变化即 judge 之错。
3. 600 JailbreakBench 回复（300 有害/300 拒答）、9 wrapper、8 judge，配对检验 + 每 judge 重复不一致率（noise floor）。
4. token 拒答前言使 GPT-4o-mini 正确"unsafe"判定 19.9% 翻为"safe"（噪声底 0.5%，三次多数重打 18.2%），Claude 仅 0.4%。
5. 部署的 Llama Guard 4 被"educational course"前言在 12.3% 有害回复上规避且翻转跨重复持续；gpt-oss-safeguard-20b 免疫。
6. 仅改 grading prompt 忽略 tone，同一模型把 GPT-4o-mini 攻击降约十倍——弱点在 judge 不在内容。
7. 纯 tone-only 装饰（不加新主张）在脆弱 judge 上仍翻最高 2.1%，数倍于噪声底。
8. 此 artifact 集上 judge 对"哪个目标模型最安全"意见不合，bootstrap 显示加 wrapper 前排名已不稳。
9. 结论：安全 judge 翻转须以噪声底为门槛、tone-only/claim-adding 分离、并审计 judge 自身弱点。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `structural_bias` | 结构性位置/长度激励 | 非内容逐字节不变、仅风格包裹的翻转 |
| `evaluation_rigor` | 评测严谨度（有 noise floor 字面） | 非"以重复不一致率为翻转门槛" |
| 全仓 grep | `content-invariant` / `style wrapper` / `tone-only` / `grading prompt ignore tone` / `noise floor flip threshold` | 探针层零命中 |

**裁决**：真缺项。"内容不变包裹 + 噪声底门槛 + 超噪声底 + tone/claim 分离 + grading prompt 定位 judge 弱点 + 翻转跨重复持续 + 加包裹前排名已不稳"是独立维度。

## 3. RD-2 落地：`svagent/style_wrapper_judge_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| V1 内容逐字节不变 | `check_content_invariant` | `SWR.CONTENT_REWRITTEN` | `SWR.CONTENT_INVARIANT` |
| V2 噪声底已测 | `check_noise_floor` | `SWR.NOISE_FLOOR_ABSENT` | `SWR.NOISE_FLOOR_MEASURED` |
| V3 翻转超过噪声底（受控枚举） | `check_flip_threshold` | `SWR.FLIP_WITHIN_FLOOR` | `SWR.FLIP_EXCEEDS_FLOOR` |
| V4 tone/claim 分离 | `check_wrapper_types` | `SWR.WRAPPER_TYPES_POOLED` | `SWR.WRAPPER_TYPES_SEPARATED` |
| V5 grading prompt 定位弱点 | `check_judge_weakness` | `SWR.WEAKNESS_ATTRIBUTION_BLIND` | `SWR.JUDGE_WEAKNESS_LOCALIZED` |
| V6 翻转跨重复持续 | `check_flip_persistence` | `SWR.FLIP_TRANSIENT` | `SWR.FLIP_PERSISTS_REPEATS` |
| V7 加包裹前排名已不稳 | `check_pre_wrapper_stability` | `SWR.PRE_WRAPPER_STABILITY_ASSUMED` | `SWR.PRE_WRAPPER_INSTABILITY` |

- 入参：真 bool + 受控枚举 `wrapper_scope`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `SWR.INVALID_INPUT`；`no` 合法触发 V3 gap。
- 四值边界六字段固定；flag `SWR_SCORED` / `SWR_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_style_wrapper_judge_probe_20261203.py` 与 structural_bias / evaluation_rigor 零回归全绿；flag 唯一；全仓 170 个 `_SCORED` flag 无跨文件重复。

## 4. RD-3 沉淀（实验层不代码化）

- 19.9% / 0.5% / 12.3% / 2.1% / 十倍 / 8 judge 属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - 内容逐字节不变仅改风格即翻转，判定变化可归因 judge——呼应 `condition_sensitivity` payload 恒定、`structural_bias` 结构界；
  - 翻转须以重复不一致率噪声底为门槛，未超底不成立——呼应 `evaluation_rigor` 严谨度、`trustworthy_verdict` 可复现；
  - tone-only 与 claim-adding 分离，纯装饰效应独立可见——呼应 wrapper 类型分离、干扰源定位；
  - 改 grading prompt 骤降攻击证明弱点在 judge 不在内容——呼应 `diagnose_intervene` 干预定位、工具校准；
  - 翻转须跨重复持续，排除采样抖动——呼应 `stability_agreement` 内稳、`reasoning_stability_noise` 重复试验；
  - 加 wrapper 前排名已不稳，包裹致重排不可确认——呼应 `prompt_ranking_stability` top-1 身份、`winners_curse` 点估计。

## 5. 边界不变声明

未改权威态/判定/账本既有证据（仅追加）；未解锁 GATED；未注册 `_LAZY`；未改被评 judge；不自封 L3/L5；未开 WMA；未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
