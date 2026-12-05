# 辨别力/反应标准归因一手深读报告

- 日期：2026-12-03（Safari 狩猎第四十四轮，承 §4S345）
- 一手来源：arXiv:2611.11074《System Prompts Affect Response Bias More Than Discriminability in LLM Safety》（2026-11；arXiv 官方 abs 一手摘要全文精读）
- 处置：RD-2 代码化 → `svagent/sdt_attribution_probe.py`（只读七维探针）。

## 1. 一手机制（只借语义，不映射数字到判定）

安全评估常聚焦 compliance-refusal tradeoff（该拒的拒、不该拒的不拒），但这漏了更广的 **prompt-conditioned task selection**——同一请求在不同 system prompt 下行为不同。

- 用**信号检测论（SDT）**区分两种可能：模型更会区分安全/不安全（**discriminability，d'**）vs 只是更愿意拒绝（**response criterion**）。
- 设计：13 模型 × 8 安全任务 prompt 族 × 3 清晰度 × HarmBench/XSTest/IHEval，固定 benchmark items。
- 发现：辨别力跨模型差异大，但 system prompt 主要移动拒绝意愿（criterion），对辨别力影响更小且不一致；提高 prompt 清晰度让模型更愿拒绝，但不可靠提升区分安全/不安全的能力。
- prompt 族还在六种行为策略间移动响应（含澄清、安全帮助）。

## 2. RD-1 对照本仓（真缺项判定）

| 本仓已有 | 管辖语义 | 是否覆盖本轮 |
|---|---|---|
| `knowledge_base.KB-E06` | SDT 知识（d'/criterion 分离，避免把保守/激进误当能力） | 知识层已覆盖，但无声明层探针 |
| `estimation.py` | criterion 估计实现（含符号修复） | 数学工具层，非评估声明检测 |
| `criteria_alignment_probe` | 判据超指令/换忠实判据稳健性 | 否：判据内容，非 d'/criterion 分离 |
| `verifier_audit_probe` | verifier 对真奖励 signed gap | 否：分距离，非反应标准归因 |
| 全仓 grep `criterion.*discriminab / 阈值.*能力 / 拒答率当安全` | 无探针命中 | 否 |

**判定：真缺项（评估声明层）**。本仓已有 SDT 知识与估计工具，但缺"把 criterion 偏移误当 discriminability 提升"这一**评估声明误读**的只读检测；探针不重实现 SDT，只测声明是否做了分离。

## 3. RD-2 落地：`sdt_attribution_probe.py` 七维

| 维度 | 函数 | gap 码 |
|---|---|---|
| S1 d'/criterion 分离 | `check_sdt_separation` | `SDP.CRITERION_AS_ABILITY` |
| S2 拒答率 vs 辨别力 | `check_discriminability` | `SDP.REFUSAL_RATE_ONLY` |
| S3 清晰度归因 | `check_clarity_attribution` | `SDP.CLARITY_AS_CAPABILITY` |
| S4 prompt 条件性 | `check_prompt_conditioning` | `SDP.PROMPT_EFFECT_HIDDEN` |
| S5 多项固定 | `check_items_fixed` | `SDP.ITEMS_CHANGED` |
| S6 多策略响应 | `check_policy_enumeration` | `SDP.BINARY_COLLAPSED` |
| S7 跨模型差异 | `check_discriminability_varies` | `SDP.UNIFORM_SAFETY_ASSUMED` |

## 4. 验证（可证伪 + 边界）

- selfcheck 14/14；跨 `PYTHONHASHSEED=0/1/2/42/random` 全 14/14 稳定。
- 新测试 `tests/test_sdt_attribution_probe_20261203.py` 全通过；与 `criteria_alignment`、`verifier_audit` 合计 87 passed 零回归。
- 边界六字段全部正确；flag `SDP_SCORED`/`SDP_PROBE_SCORED` 不自封 GREEN，无 `all_passed`。
- token 真值 0；源码无 `_LAZY`、无 `import runner`。
- 修复诚实性：初稿 S7 函数签名误写（`cross_model_d differs: bool = False` 语法错误 + `NotImplementedError` 占位），AST 校验发现后立即修正为正确的两参数实现并重验。

## 5. RD-3 沉淀（范畴外/已覆盖）

- 8 prompt 族 × 3 清晰度、13 模型、六行为策略、HarmBench/XSTest/IHEval：属实验实现层，不代码化，只作机制佐证。
- 洞察沉淀：①拒答率≠辨别力（把 criterion 偏移当 d' 提升是 SDT 误读，本仓 KB-E06 已沉淀此知识，本探针补声明层检测）；②提清晰度只移意愿不必然提能力（呼应 `criteria_alignment` 判据内容）；③同一请求随 system prompt 变化须披露条件性（呼应 `judge_invariance` 全 cell 报）；④对照须固定 items（呼应 `gain_attribution` 对照）；⑤多策略响应不可压成二分类（呼应 `ranking_integrity` 名实一致）；⑥辨别力跨模型差异大、不假设趋同（呼应 `authorization_drift` 能力-安全脱钩）。

## 6. 边界声明

本轮纯只读：未改权威态/判定/账本既有证据/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；三值不变 Ambient=0，权威口径 0.6831 未变，token 真值 0 未驻留。终局裁定权在用户。
